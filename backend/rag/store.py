"""Semantic search over the internal knowledge base (real RAG).

Documents in rag/documents.json (plus any .md/.txt files in rag/docs/) are
split into chunks, embedded with OpenAI embeddings and stored in a persistent
Chroma vector database. A query is embedded the same way and the nearest
chunks (cosine similarity) are returned.

Indexing is incremental: a content hash is stored with every chunk, so only
new or changed documents are re-embedded on startup.
"""
import hashlib
import json
import os
import re
from pathlib import Path

import chromadb
from openai import OpenAI

HERE = Path(__file__).parent
CHROMA_PATH = os.getenv("CHROMA_PATH", str(HERE.parent / "chroma_db"))
EMBED_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
COLLECTION = "knowledge_base"
CHUNK_CHARS = 800
CHUNK_OVERLAP = 100

_client = None
_collection = None


def _openai() -> OpenAI:
    return OpenAI(api_key=os.getenv("OPENAI_API_KEY", ""))


def _get_collection():
    global _client, _collection
    if _collection is None:
        _client = chromadb.PersistentClient(
            path=CHROMA_PATH, settings=chromadb.Settings(anonymized_telemetry=False)
        )
        _collection = _client.get_or_create_collection(
            COLLECTION, metadata={"hnsw:space": "cosine", "embed_model": EMBED_MODEL}
        )
    return _collection


def embed(texts: list[str]) -> list[list[float]]:
    resp = _openai().embeddings.create(model=EMBED_MODEL, input=texts)
    return [d.embedding for d in resp.data]


def chunk_text(text: str, size: int = CHUNK_CHARS, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Split on sentence boundaries into ~size-char chunks with a small overlap."""
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    chunks, cur = [], ""
    for s in sentences:
        if cur and len(cur) + len(s) + 1 > size:
            chunks.append(cur)
            cur = cur[-overlap:] + " " + s if overlap else s
        else:
            cur = f"{cur} {s}".strip()
    if cur:
        chunks.append(cur)
    return chunks


def load_documents() -> list[dict]:
    docs = json.loads((HERE / "documents.json").read_text())
    extra = HERE / "docs"
    if extra.is_dir():
        for p in sorted(list(extra.glob("*.md")) + list(extra.glob("*.txt"))):
            docs.append({
                "id": p.stem, "title": p.stem.replace("-", " ").replace("_", " ").title(),
                "content": p.read_text(), "category": "document", "service": "all",
            })
    return docs


def index_documents() -> dict:
    """Embed new/changed documents and drop chunks of removed ones."""
    col = _get_collection()
    docs = load_documents()
    existing = col.get(include=["metadatas"])
    have = {i: m.get("hash") for i, m in zip(existing["ids"], existing["metadatas"])}

    want_ids, ids, texts, metas = set(), [], [], []
    for doc in docs:
        for n, chunk in enumerate(chunk_text(doc["content"])):
            cid = f'{doc["id"]}#{n}'
            want_ids.add(cid)
            # Prefix the title so the embedding knows what the chunk is about.
            text = f'{doc["title"]} ({doc["service"]}): {chunk}'
            h = hashlib.sha256((EMBED_MODEL + text).encode()).hexdigest()
            if have.get(cid) == h:
                continue
            ids.append(cid)
            texts.append(text)
            metas.append({
                "hash": h, "doc_id": doc["id"], "title": doc["title"],
                "category": doc["category"], "service": doc["service"], "chunk": chunk,
            })

    stale = [i for i in have if i not in want_ids]
    if stale:
        col.delete(ids=stale)
    if ids:
        col.upsert(ids=ids, embeddings=embed(texts), metadatas=metas, documents=texts)
    return {"indexed": len(ids), "removed": len(stale), "total_chunks": col.count()}


def search(query: str, k: int = 3, service: str | None = None) -> list[dict]:
    """Return the top-k documents for a query, best chunk per document."""
    col = _get_collection()
    if col.count() == 0:
        index_documents()
    kwargs = {"where": {"service": service}} if service else {}
    res = col.query(query_embeddings=embed([query]), n_results=min(k * 3, col.count()),
                    include=["metadatas", "distances"], **kwargs)
    best: dict[str, dict] = {}
    for meta, dist in zip(res["metadatas"][0], res["distances"][0]):
        score = round(1 - dist, 3)  # cosine similarity
        if meta["doc_id"] not in best:
            best[meta["doc_id"]] = {
                "id": meta["doc_id"], "title": meta["title"], "content": meta["chunk"],
                "category": meta["category"], "service": meta["service"],
                "relevance_score": score,
            }
    return sorted(best.values(), key=lambda d: d["relevance_score"], reverse=True)[:k]
