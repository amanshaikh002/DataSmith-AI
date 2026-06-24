"""
In-memory FAISS RAG pipeline using Gemini embeddings.
One index per agent run — no persistence needed.
"""
from typing import Any

from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

from ..config import settings
from .chunker import chunk_text

_embeddings = GoogleGenerativeAIEmbeddings(
    model="models/embedding-001",
    google_api_key=settings.gemini_api_key,
)


def build_index(text: str) -> Any:
    """Chunk text and build an in-memory FAISS index."""
    chunks = chunk_text(text)
    if not chunks:
        return None
    docs = [Document(page_content=chunk) for chunk in chunks]
    return FAISS.from_documents(docs, _embeddings)


def retrieve(index: Any, query: str, k: int = 5) -> list[str]:
    """Return top-k relevant chunks for the query."""
    if index is None:
        return []
    results = index.similarity_search(query, k=k)
    return [doc.page_content for doc in results]
