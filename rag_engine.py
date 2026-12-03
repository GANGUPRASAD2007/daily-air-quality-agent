"""
rag_engine.py — Lightweight TF-IDF RAG over data/aqi_guidelines.md.

No external vector DB required; works fully offline.
If sentence-transformers is installed, it automatically upgrades to
dense-embedding retrieval.
"""

import os
import re
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Document loading & chunking
# ---------------------------------------------------------------------------
DATA_PATH = Path(__file__).parent / "data" / "aqi_guidelines.md"


def _load_and_chunk(path: Path, chunk_size: int = 400, overlap: int = 80) -> List[str]:
    """Split the markdown file into overlapping text chunks."""
    text = path.read_text(encoding="utf-8")
    # Remove markdown table pipes / excessive whitespace while keeping structure
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped:
            lines.append(stripped)
    flat = " ".join(lines)

    words = flat.split()
    chunks: List[str] = []
    start = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunks.append(" ".join(words[start:end]))
        start += chunk_size - overlap
    return chunks


# ---------------------------------------------------------------------------
# TF-IDF retriever (always available)
# ---------------------------------------------------------------------------
class TFIDFRetriever:
    def __init__(self, chunks: List[str]):
        from sklearn.feature_extraction.text import TfidfVectorizer
        import numpy as np
        self._np = np
        self._chunks = chunks
        self._vec = TfidfVectorizer(ngram_range=(1, 2), max_features=8000)
        self._matrix = self._vec.fit_transform(chunks)

    def retrieve(self, query: str, top_k: int = 5) -> List[str]:
        q_vec = self._vec.transform([query])
        scores = (self._matrix @ q_vec.T).toarray().flatten()
        top_idx = self._np.argsort(scores)[::-1][:top_k]
        return [self._chunks[i] for i in top_idx if scores[i] > 0]


# ---------------------------------------------------------------------------
# Optional dense retriever (sentence-transformers + cosine)
# ---------------------------------------------------------------------------
class DenseRetriever:
    def __init__(self, chunks: List[str]):
        from sentence_transformers import SentenceTransformer
        import numpy as np
        self._np = np
        self._chunks = chunks
        self._model = SentenceTransformer("all-MiniLM-L6-v2")
        self._embeddings = self._model.encode(chunks, convert_to_numpy=True, show_progress_bar=False)

    def retrieve(self, query: str, top_k: int = 5) -> List[str]:
        import numpy as np
        q_emb = self._model.encode([query], convert_to_numpy=True)
        # cosine similarity
        norm_q = q_emb / (np.linalg.norm(q_emb, axis=1, keepdims=True) + 1e-9)
        norm_c = self._embeddings / (np.linalg.norm(self._embeddings, axis=1, keepdims=True) + 1e-9)
        scores = (norm_c @ norm_q.T).flatten()
        top_idx = np.argsort(scores)[::-1][:top_k]
        return [self._chunks[i] for i in top_idx]


# ---------------------------------------------------------------------------
# Public singleton
# ---------------------------------------------------------------------------
_retriever = None


def _build_retriever():
    global _retriever
    if _retriever is not None:
        return _retriever
    chunks = _load_and_chunk(DATA_PATH)
    try:
        _retriever = DenseRetriever(chunks)
        print("[RAG] Using dense sentence-transformer retriever.")
    except ImportError:
        _retriever = TFIDFRetriever(chunks)
        print("[RAG] Using TF-IDF retriever (sentence-transformers not installed).")
    return _retriever


def retrieve_context(query: str, top_k: int = 5) -> str:
    """Return a concatenated string of the most relevant guideline chunks."""
    retriever = _build_retriever()
    passages = retriever.retrieve(query, top_k=top_k)
    if not passages:
        return "No specific guideline found for this query."
    return "\n\n---\n\n".join(passages)
