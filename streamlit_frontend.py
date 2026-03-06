import streamlit as st
from langraph_backend import chatbot, retrieve_all_threads, delete_thread_history, ingest_pdf
from langchain_core.messages import HumanMessage, AIMessage
import uuid


def generate_thread_id():
    return str(uuid.uuid4())

def reset_chat():
    thread_id = generate_thread_id()
    st.session_state['thread_id'] = thread_id
    add_thread(thread_id)
    st.session_state['message_history'] = []

def add_thread(thread_id):
    if thread_id not in st.session_state["chat_threads"]:
        st.session_state["chat_threads"].append(thread_id)

def load_thread(thread_id):
    state_snapshot = chatbot.get_state(config={'configurable': {'thread_id': thread_id}})
    return state_snapshot.values.get('messages', [])

# --- Session Setup ---
if 'message_history' not in st.session_state:   
    st.session_state['message_history'] = []

if "chat_threads" not in st.session_state:
    st.session_state["chat_threads"] = retrieve_all_threads()

if 'thread_id' not in st.session_state:
    st.session_state['thread_id'] = generate_thread_id()
    add_thread(st.session_state['thread_id'])

# --- Sidebar ---
st.sidebar.title("Chatbot Configuration")
if st.sidebar.button('new chat'):    
    reset_chat()
    st.rerun()

# --- NEW: Delete Thread Button ---
current_thread = st.session_state.get('thread_id')
if current_thread and current_thread in st.session_state["chat_threads"]:
    if st.sidebar.button("🗑️ Delete Current Thread", type="primary"):
        delete_thread_history(current_thread)
        st.session_state["chat_threads"].remove(current_thread)
        reset_chat()
        st.rerun()

# --- NEW: PDF Upload Section (RAG) ---
st.sidebar.markdown("---")
st.sidebar.subheader("📄 Document Chat (RAG)")

# Unique key forces the uploader to reset when you switch threads
uploader_key = f"uploader_{st.session_state.get('thread_id')}"
uploaded_file = st.sidebar.file_uploader("Upload a PDF to chat with it", type=["pdf"], key=uploader_key)

if uploaded_file:
    if "ingested_files" not in st.session_state:
        st.session_state["ingested_files"] = set()
        
    file_id = f"{st.session_state['thread_id']}_{uploaded_file.name}"
    
    if file_id not in st.session_state["ingested_files"]:
        with st.sidebar.status("Processing PDF..."):
            ingest_pdf(
                file_bytes=uploaded_file.getvalue(), 
                thread_id=st.session_state['thread_id'], 
                filename=uploaded_file.name
            )
            st.session_state["ingested_files"].add(file_id)
        st.sidebar.success(f"Indexed: {uploaded_file.name}")

st.sidebar.markdown("---")

st.sidebar.header('My Conversations')

for thread in list(st.session_state["chat_threads"][::-1]): 
    
    col1, col2 = st.sidebar.columns([4, 1])
    
    with col1:
        if st.button(f"💬 {str(thread)[:8]}...", key=f"load_{thread}"):
            st.session_state['thread_id'] = thread
            messages = load_thread(thread)
            temp_messages = []
            
            for message in messages:
                if isinstance(message, HumanMessage):
                    temp_messages.append({'role': 'user', 'content': message.content})
                
                elif isinstance(message, AIMessage):
                    content = ""
                    # Sometimes the AI content is a string
                    if isinstance(message.content, str):
                        content = message.content
                    # Sometimes the AI content is a list of blocks
                    elif isinstance(message.content, list):
                        for block in message.content:
                            if isinstance(block, dict) and 'text' in block:
                                content += block['text']
                            elif isinstance(block, str):
                                content += block
                    if content.strip():
                        temp_messages.append({'role': 'assistant', 'content': content})

            st.session_state['message_history'] = temp_messages
            st.rerun()
            
    with col2:
        if st.button("❌", key=f"del_{thread}"):
            delete_thread_history(thread)
            st.session_state["chat_threads"].remove(thread)
            if st.session_state['thread_id'] == thread:
                reset_chat()
            st.rerun()


for message in st.session_state['message_history']:
    with st.chat_message(message['role']):
        st.markdown(message['content'])

if user_input := st.chat_input("Type your message here..."):
    
    if not user_input.strip():
        st.warning("Message cannot be empty!")
        st.stop()
    with st.chat_message("user"):
        st.markdown(user_input)
    st.session_state['message_history'].append({'role': 'user', 'content': user_input})

    CONFIG = {'configurable': {'thread_id': str(st.session_state['thread_id'])}}

    with st.chat_message('assistant'):
        
        def ai_only_stream():
            for message_chunk, metadata in chatbot.stream(
                {'messages': [HumanMessage(content=user_input)]}, 
                config=CONFIG,
                stream_mode="messages"
            ):
                if isinstance(message_chunk, AIMessage) and message_chunk.content:
                    
                    if isinstance(message_chunk.content, str):
                        yield message_chunk.content
                    
                    elif isinstance(message_chunk.content, list):
                        for block in message_chunk.content:
                    
                            if isinstance(block, dict) and 'text' in block:
                                yield block['text']
                            elif isinstance(block, str):
                                yield block

        ai_message = st.write_stream(ai_only_stream())

    if ai_message:
        st.session_state['message_history'].append({'role': 'assistant', 'content': ai_message})