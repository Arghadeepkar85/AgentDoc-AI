# 🤖AgentDoc-AI (LangGraph + Gemini + Streamlit)

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![LangChain](https://img.shields.io/badge/LangChain-Agentic-green)
![LangGraph](https://img.shields.io/badge/LangGraph-Agent_Workflow-orange)
![Gemini](https://img.shields.io/badge/LLM-Google_Gemini-red)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

A **Retrieval-Augmented Generation (RAG) AI chatbot** that allows users
to:

-   📄 Upload PDFs and ask questions about them
-   🌐 Search the internet for current information
-   💬 Maintain multiple chat threads
-   ⚡ Stream AI responses in real-time

The system uses **LangGraph to orchestrate an AI agent workflow**,
**FAISS for vector search**, and **Google Gemini for LLM + embeddings**.

------------------------------------------------------------------------

# 🚀 Demo Capabilities

### Document Q&A

Upload a PDF and ask questions like:

• "Summarize this document"\
• "What is the main idea of section 2?"

### Web Search

Ask live queries such as:

• "Latest AI news"\
• "Current cricket scores"

### Multi-Conversation Threads

Each chat session gets a **unique thread_id**, allowing:

-   Separate conversations
-   Different documents per thread
-   Stored chat history

------------------------------------------------------------------------

# 🧠 System Architecture

                    User
                     │
                     ▼
            Streamlit Chat Interface
                     │
                     ▼
                LangGraph Agent
                     │
            ┌────────┴────────┐
            ▼                 ▼
       Web Search Tool     RAG Tool
         (Tavily)          (FAISS)
            │                 │
            └────────┬────────┘
                     ▼
                Gemini LLM
                     │
                     ▼
                  Response

------------------------------------------------------------------------

# ⚙️ Tech Stack

  Component         Technology
  ----------------- -------------------
  LLM               Google Gemini
  Agent Framework   LangGraph
  Tool Framework    LangChain
  Vector Database   FAISS
  Embeddings        Gemini Embeddings
  Frontend          Streamlit
  Memory            SQLite
  Web Search        Tavily API

------------------------------------------------------------------------

# 📂 Project Structure

    ai-rag-chatbot
    │
    ├── backend.py
    ├── streamlit_app.py
    ├── chat_history.db
    ├── requirements.txt
    ├── .env
    └── README.md

------------------------------------------------------------------------

# 🛠 Installation

## Clone the repository

    git clone https://github.com/Arghadeepkar85/AgentDoc-AI
    cd ai-rag-chatbot

## Create virtual environment

    python -m venv venv

Activate:

Windows

    venv\Scripts\activate

Mac/Linux

    source venv/bin/activate

## Install dependencies

    pip install -r requirements.txt

------------------------------------------------------------------------

# 🔑 Environment Variables

Create `.env` file

    GOOGLE_API_KEY=your_google_api_key
    TAVILY_API_KEY=your_tavily_api_key

------------------------------------------------------------------------

# ▶️ Run the Application

    streamlit run streamlit_app.py

Open browser:

    http://localhost:8501

------------------------------------------------------------------------

# 📚 RAG Pipeline

1️⃣ Upload PDF\
2️⃣ Extract text using PyPDFLoader\
3️⃣ Split into chunks\
4️⃣ Convert chunks to embeddings\
5️⃣ Store vectors in FAISS\
6️⃣ Retrieve relevant chunks\
7️⃣ Gemini generates final answer

------------------------------------------------------------------------

# 🧩 LangGraph Workflow

    START
      │
      ▼
    Chat Node (LLM)
      │
      ├── If tool needed → Tool Node
      │
      ▼
    Return response
      │
      ▼
    END

------------------------------------------------------------------------

# 🔮 Future Improvements

• Persistent vector database (Chroma / Pinecone)\
• User authentication\
• Multi-document retrieval\
• Docker deployment\
• Voice assistant integration

------------------------------------------------------------------------

# 👨‍💻 Author

**Arghadeep Kar**

AI / ML Developer interested in **Agentic AI, RAG systems, and
automation tools**.

------------------------------------------------------------------------

# 📜 License

MIT License
