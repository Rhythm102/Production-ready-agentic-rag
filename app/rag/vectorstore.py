import time 
from pinecone import pinecone , ServerlessSpec
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import vectorstores
from app.core.config import get_settings
import chromadb
from langchain_chroma import Chroma

settings = get_settings()

_embeddings = None
_vectorestore = None

Embeddings_dimension = {
    "text-embedding-3-small":1536,
    "text-embedding-3-large":3072,
    "text-embedding-ada-002":1536,
    "all-minilm-16-v2":384,
}

def get_embedding_dimension(model_name: str | None = None) -> int:
    name = (model_name or settings.embedding_model or "").strip()
    if not name:
        raise RuntimeError("Embedding model is not configured")

    normalized = name.lower()
    if normalized in Embeddings_dimension:
        return Embeddings_dimension[normalized]
    if "text-embedding-3-small" in normalized:
        return 1536
    if "text-embedding-3-large" in normalized:
        return 3072
    if "text-embedding-ada-002" in normalized:
        return 1536
    if "all-minilm" in normalized:
        return 384

    raise ValueError(
        f"Unsupported embedding model '{model_name or settings.embedding_model}' for Pinecone. "
        "Add the matching dimension to EMBEDDING_DIMENSIONS."
    )

def get_embeddings():
    global _embeddings
    if _embeddings is None:
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is not configured")
        _embeddings = OpenAIEmbeddings(
            model = settings.openai_model,
            api_key= settings.openai_api_key
        )
    return _embeddings

def ensure_collection():
    client = chromadb.PersistentClient(
        path = settings.chroma_db_path
    )

    collection = client.get_or_create_collection(
        name = settings.chroma_collection_name,
        metadata= {"hnsw:space":"cosine"}
    )
    return collection

def get_vectorstore():
    global _vectorestore
    if _vectorestore is None:
        index = ensure_collection()
        _vectorestore = Chroma(
            collection_name= settings.chroma_collection_name,
            embedding_function= get_embeddings(),
            persist_directory= settings.chroma_db_path,
            collection_metadata= {"hnsw:space":"cosine"}
        )
    return _vectorestore

def get_retriver():
    return get_vectorstore().as_retriever(search_kwargs={"k":settings.top_k})

def add_documents(chunks):
    store =get_vectorstore()
    return store.add_documents(chunks)