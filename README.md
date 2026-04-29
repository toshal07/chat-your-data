# Smart File Assistant

A modern AI-powered PDF workspace built with Streamlit, LangChain, FAISS, and OpenAI.

Users can:
- Sign up / log in
- Upload one or more PDF files
- Ask natural-language questions about uploaded documents
- Get context-aware answers using a Retrieval-Augmented Generation (RAG) pipeline
- Manage multi-session chat history in a SaaS-style 3-panel UI

## Features

- Modern SaaS UI (dark theme + glassmorphism)
- 3-panel chat layout
  - Left: Document Library
  - Center: AI Chat Workspace
  - Right: Chat Sessions
- PDF preview cards with active-document selection
- Per-session chat history with timestamps
- Suggested starter questions
- Typing animation for assistant replies
- RAG stack with:
  - PDF loading + chunking
  - OpenAI embeddings
  - FAISS vector retrieval
  - LLM answer generation

## Tech Stack

- Frontend/App: Streamlit
- LLM + RAG: LangChain, langchain-openai, langchain-community
- Vector DB: FAISS (CPU)
- PDF Processing: PyMuPDF + pypdf
- Auth/Data: SQLite (basic local auth)

## Project Structure

```text
smart_file_assistant copy/
├── app.py
├── assets/
│   └── styles.css
├── auth/
│   └── auth.py
├── pages/
│   ├── chat.py
│   ├── faq.py
│   ├── key_findings.py
│   ├── profile.py
│   └── settings.py
├── rag/
│   └── rag_pipeline.py
├── database/
│   └── users.db
├── uploads/
├── requirements.txt
└── .env
```

## Prerequisites

- Python 3.10+
- OpenAI API key
- macOS / Linux / Windows (commands below use macOS/Linux style)

## Setup

1. Go to the project folder:

```bash
cd "/Users/toshal/smart_file_assistant copy"
```

2. Create and activate virtual environment (if not already created):

```bash
python3 -m venv venv
source venv/bin/activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

## Environment Variables

Create or edit `.env` in project root:

```env
OPENAI_API_KEY=your_openai_api_key_here
```

## Run the App

```bash
cd "/Users/toshal/smart_file_assistant copy"
source venv/bin/activate
python -m streamlit run app.py
```

Open the URL shown in terminal (usually `http://localhost:8501`).

## How to Use

1. Open home page and sign up / log in.
2. Go to **chat** page from Streamlit sidebar.
3. Upload one or more PDFs in **Document Library**.
4. Select the active PDF.
5. Ask questions in the chat input.
6. Use **+ New Chat** to start a fresh conversation.

## Troubleshooting

### 1) `api_key client option must be set...`
Cause: `OPENAI_API_KEY` is missing/not loaded.

Fix:
- Ensure `.env` contains `OPENAI_API_KEY=...`
- Restart Streamlit after updating `.env`

### 2) `No module named 'langchain.chains'`
Cause: Using LangChain v1 where classic chains moved.

Fix:
- Keep current code in `rag/rag_pipeline.py` (already updated for v1 compatibility)
- Reinstall dependencies from `requirements.txt`

### 3) `pypdf package not found`
Cause: Missing PDF dependency.

Fix:
```bash
pip install pypdf
```

### 4) Old UI/errors still appear after fixes
Fix:
```bash
pkill -f "streamlit.*app.py" || true
find . -name "__pycache__" -type d -prune -exec rm -rf {} +
python -m streamlit run app.py
```
Then hard refresh browser (`Cmd + Shift + R` on macOS).

## Security Note

Current auth is a simple local SQLite username/password implementation for demo/prototype usage. Do not use as-is for production. Add password hashing, validation, and proper auth/session security before deployment.

## Future Improvements

- Secure auth (hashed passwords + token/session management)
- Persistent document metadata store
- Source citation display in answers
- Streaming token responses
- Docker + cloud deployment setup

## License

This project is for learning/prototyping. Add your preferred license before public distribution.
