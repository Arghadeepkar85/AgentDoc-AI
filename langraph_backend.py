import tempfile
import os
from typing import Dict, Any, Optional
from langchain_core.runnables.config import RunnableConfig
from langchain_core.tools import tool
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_google_genai import GoogleGenerativeAIEmbeddings
import datetime
from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_community.tools.tavily_search import TavilySearchResults
from langchain_core.tools import Tool
from dotenv import load_dotenv
import sqlite3
import requests

load_dotenv()
llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")
embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")

_THREAD_RETRIEVERS: Dict[str, Any] = {}
_THREAD_METADATA: Dict[str, dict] = {}

def _get_retriever(thread_id: Optional[str]):
    """Fetch the retriever for a thread if available."""
    if thread_id and thread_id in _THREAD_RETRIEVERS:
        return _THREAD_RETRIEVERS[thread_id]
    return None

def ingest_pdf(file_bytes: bytes, thread_id: str, filename: Optional[str] = None) -> dict:
    """Build a FAISS retriever for the uploaded PDF and store it for the thread."""
    if not file_bytes:
        raise ValueError("No bytes received for ingestion.")

    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_file:
        temp_file.write(file_bytes)
        temp_path = temp_file.name

    try:
        loader = PyPDFLoader(temp_path)
        docs = loader.load()

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000, chunk_overlap=200, separators=["\n\n", "\n", " ", ""]
        )
        chunks = splitter.split_documents(docs)

        vector_store = FAISS.from_documents(chunks, embeddings)
        retriever = vector_store.as_retriever(search_type="similarity", search_kwargs={"k": 4})

   
        _THREAD_RETRIEVERS[str(thread_id)] = retriever
        _THREAD_METADATA[str(thread_id)] = {
            "filename": filename or os.path.basename(temp_path),
            "documents": len(docs),
            "chunks": len(chunks),
        }
        return _THREAD_METADATA[str(thread_id)]
    finally:
        try:
            os.remove(temp_path)
        except OSError:
            pass

@tool
def rag_tool(query: str, thread_id: str) -> dict:
    """
    Retrieve relevant information from the uploaded PDF for this chat thread.
    You MUST pass the current thread_id when calling this tool.
    """
    retriever = _get_retriever(thread_id)
    if retriever is None:
        return {"error": "No document indexed for this chat. Tell the user to upload a PDF first."}

    result = retriever.invoke(query)
    context = [doc.page_content for doc in result]
    return {"query": query, "context": context}

search_tool = TavilySearchResults(max_results=3)
tools = [
    Tool(
        name="web_search",
        func=search_tool.invoke,
        description="Search the web for latest and real-time information."
    ),
    rag_tool
]

llm_with_tools = llm.bind_tools(tools)
tool_node = ToolNode(tools)

class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

def chat_node(state: ChatState, config: RunnableConfig):
    messages = state["messages"]
    
    thread_id = config.get("configurable", {}).get("thread_id", "unknown")
    today_date = datetime.date.today().strftime("%B %d, %Y")

   
    system_prompt = system_prompt = f"""You are a helpful but focused AI Assistant. You have two main jobs: answering questions about uploaded documents, and searching the web for current events.
    
    CRITICAL RULES:
    1. The current date is {today_date}. Do NOT say 2026 events are in the future.
    2. Your current conversation thread_id is: '{thread_id}'.
    3. If the user asks about live news, sports, or current events, use `web_search`.
    4. If the user asks a question about an uploaded document, PDF, or context, you MUST use `rag_tool` and pass the thread_id exactly as '{thread_id}'.
    5. GREETING EXCEPTION: If the user says "hi", "hello", "hii", or engages in basic small talk, you MUST politely greet them back. DO NOT use the refusal message.
    6. STRICT GUARDRAIL: For ALL other general knowledge questions, recipes, or trivia that fall outside your tools, you MUST refuse to answer. Reply exactly with: "I am configured to only answer questions related to your uploaded document or current web events."
    """

    if not messages or getattr(messages[0], "type", "") != "system":
        messages = [SystemMessage(content=system_prompt)] + messages

    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}


conn = sqlite3.connect(database="chat_history.db", check_same_thread=False)
checkpointer = SqliteSaver(conn=conn)

graph = StateGraph(ChatState)
graph.add_node("chat_node", chat_node)
graph.add_node("tools", tool_node)

graph.add_edge(START, "chat_node")
graph.add_conditional_edges("chat_node", tools_condition)
graph.add_edge("tools", "chat_node")

chatbot = graph.compile(checkpointer=checkpointer)

def retrieve_all_threads():
    all_threads = set()
    for checkpoint in checkpointer.list(None):
       all_threads.add(checkpoint.config["configurable"]["thread_id"])
    return list(all_threads)

def delete_thread_history(thread_id: str):
    """Hard deletes a thread's history from the SQLite database."""
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM checkpoints WHERE thread_id = ?", (thread_id,))
        cursor.execute("DELETE FROM checkpoint_writes WHERE thread_id = ?", (thread_id,))
        conn.commit()
    except Exception as e:
        print(f"Error deleting thread: {e}")
        