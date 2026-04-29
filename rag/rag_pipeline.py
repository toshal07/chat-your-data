import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_openai import ChatOpenAI
from langchain_community.document_loaders import PyMuPDFLoader

# Always load environment variables from project .env.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

# Prefer PyPDFLoader when available; fallback to PyMuPDFLoader to avoid runtime issues.
try:
    from langchain_community.document_loaders import PyPDFLoader
except Exception:
    PyPDFLoader = None

# LangChain v1 moved classic chains into langchain_classic.
try:
    from langchain_classic.chains import RetrievalQA
except ImportError:  # Backward compatibility for older LangChain layouts.
    from langchain.chains import RetrievalQA


def _load_pdf_documents(pdf_path):
    if PyPDFLoader is not None:
        try:
            return PyPDFLoader(pdf_path).load()
        except Exception:
            pass

    # Reliable fallback that uses PyMuPDF (already used in UI previews).
    return PyMuPDFLoader(pdf_path).load()


def _get_openai_api_key() -> str:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise ValueError(
            "OPENAI_API_KEY is missing. Add it to .env (OPENAI_API_KEY=...) and restart Streamlit."
        )
    return api_key


def create_rag(pdf_path):

    # 1️⃣ Load PDF
    documents = _load_pdf_documents(pdf_path)

    # 2️⃣ Split text into chunks
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )

    chunks = splitter.split_documents(documents)

    # 3️⃣ Create embeddings
    api_key = _get_openai_api_key()
    embeddings = OpenAIEmbeddings(api_key=api_key)

    # 4️⃣ Store vectors in FAISS
    vector_db = FAISS.from_documents(
        chunks,
        embeddings
    )

    # 5️⃣ Create retriever
    retriever = vector_db.as_retriever(
        search_kwargs={"k": 4}
    )

    # 6️⃣ Create QA chain
    qa_chain = RetrievalQA.from_chain_type(
        llm=ChatOpenAI(
            temperature=0,
            api_key=api_key
        ),
        retriever=retriever,
        return_source_documents=True
    )

    return qa_chain
