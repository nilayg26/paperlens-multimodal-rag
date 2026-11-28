"""
ChromaDB Vector Store Service.
Handles embedding and retrieving multimodal summaries/chunks per paper_id
using Google Gemini embeddings (`models/text-embedding-004`).
"""

import json
import chromadb.config
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from app.config import settings

COLLECTION_NAME = "research_papers"


def get_embeddings() -> GoogleGenerativeAIEmbeddings:
    """Return the configured Gemini embedding model."""
    return GoogleGenerativeAIEmbeddings(
        model=settings.gemini_embedding_model,
        google_api_key=settings.gemini_api_key,
    )


def get_vector_store() -> Chroma:
    """Open (or create) the persistent local ChromaDB collection."""
    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=get_embeddings(),
        persist_directory=str(settings.chroma_dir),
        client_settings=chromadb.config.Settings(anonymized_telemetry=False),
    )


def add_documents_to_vector_store(documents: list[Document]) -> None:
    """Embed and store a batch of LangChain Documents in ChromaDB."""
    if not documents:
        return
    store = get_vector_store()
    store.add_documents(documents)


def query_paper_chunks(paper_id: int, query: str, k: int = 5) -> list[Document]:
    """
    Retrieve the top-k most relevant chunks for a specific `paper_id`.
    Metadata inside each Document preserves linked table HTML and image paths.
    """
    store = get_vector_store()
    return store.similarity_search(
        query=query,
        k=k,
        filter={"paper_id": paper_id},
    )


def delete_paper_vectors(paper_id: int) -> None:
    """Remove all vector embeddings belonging to a deleted paper."""
    store = get_vector_store()
    store.delete(where={"paper_id": paper_id})


def serialize_list_metadata(items: list[str]) -> str:
    """Chroma metadata only accepts primitives; store lists as JSON strings."""
    return json.dumps(items)


def deserialize_list_metadata(raw: str | None) -> list[str]:
    """Parse a JSON-encoded metadata list back into Python strings."""
    if not raw:
        return []
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return []
