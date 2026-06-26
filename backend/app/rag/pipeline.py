"""
In-memory FAISS RAG pipeline using local HuggingFace embeddings (all-MiniLM-L6-v2).
No API key required — runs entirely on CPU.
"""
from typing import Any

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

from .chunker import chunk_text

_embeddings = None

def _get_embeddings():
    global _embeddings
    if _embeddings is None:
        _embeddings = HuggingFaceEmbeddings(
            model_name="all-MiniLM-L6-v2",
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
    return _embeddings


def build_index(text: str) -> Any:
    """Chunk text and build an in-memory FAISS index."""
    chunks = chunk_text(text)
    if not chunks:
        return None
    docs = [Document(page_content=chunk) for chunk in chunks]
    return FAISS.from_documents(docs, _get_embeddings())


def retrieve(index: Any, query: str, k: int = 5) -> list[str]:
    """Return top-k relevant chunks for the query."""
    if index is None:
        return []
    results = index.similarity_search(query, k=k)
    return [doc.page_content for doc in results]
