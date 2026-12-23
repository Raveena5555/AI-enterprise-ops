import json
import logging
from pathlib import Path

from rag import store

log = logging.getLogger(__name__)

MIN_SIMILARITY = 0.2  # drop chunks that are barely related to the query


def _keyword_search(query: str, k: int) -> list[dict]:
    """Fallback used only when embeddings/vector DB are unavailable."""
    docs = json.loads((Path(store.HERE) / "documents.json").read_text())
    words = query.lower().split()
    scored = []
    for d in docs:
        text = f'{d["title"]} {d["content"]} {d["service"]}'.lower()
        score = sum(w in text for w in words)
        if score:
            scored.append({**d, "relevance_score": score})
    scored.sort(key=lambda d: d["relevance_score"], reverse=True)
    return scored[:k] or docs[:2]


def run(db=None, instruction: str = None, query_context: str = "") -> dict:
    """Retrieve the most relevant runbooks / post-mortems for the query (RAG)."""
    search_query = instruction or query_context or "production incidents best practices"

    method = "semantic"
    try:
        docs = [d for d in store.search(search_query, k=3) if d["relevance_score"] >= MIN_SIMILARITY]
    except Exception as e:  # no API key, network error, Chroma problem...
        log.warning("Vector search failed, using keyword fallback: %s", e)
        docs, method = _keyword_search(search_query, 3), "keyword_fallback"

    return {
        "agent": "knowledge_agent",
        "status": "success",
        "data": {
            "documents_found": len(docs),
            "documents": docs,
            "search_query": search_query,
            "retrieval_method": method,
        },
    }
