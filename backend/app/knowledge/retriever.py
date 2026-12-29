"""Local hybrid retriever combining BM25 lexical search and TF-IDF/SVD dense vector cosine similarity.

Zero external API keys required; deterministic, fast, and returns explicit document/section citations.
"""

from __future__ import annotations

import math
import re
from dataclasses import asdict
from typing import Any

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

from app.knowledge.corpus import CORPUS_CHUNKS, KnowledgeChunk

TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9\-_/.]*")


def _tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


class HybridRetriever:
    """BM25 + Local Latent Semantic Vector (TF-IDF + TruncatedSVD) hybrid retriever."""

    def __init__(self, chunks: list[KnowledgeChunk] | None = None):
        self.chunks = chunks or CORPUS_CHUNKS
        self.docs_text = [
            f"{c.policy_ref} {c.title} {c.category} {c.section} {c.text}" for c in self.chunks
        ]

        # 1. BM25 index
        self.tokenized_docs = [_tokenize(t) for t in self.docs_text]
        self.doc_lens = [len(toks) for toks in self.tokenized_docs]
        self.avg_dl = sum(self.doc_lens) / max(1, len(self.doc_lens))
        self.n_docs = len(self.tokenized_docs)
        self.df: dict[str, int] = {}
        self.tf: list[dict[str, int]] = []
        for toks in self.tokenized_docs:
            counts: dict[str, int] = {}
            for tok in toks:
                counts[tok] = counts.get(tok, 0) + 1
            self.tf.append(counts)
            for tok in counts:
                self.df[tok] = self.df.get(tok, 0) + 1

        # 2. Local Dense Vector Representation (TF-IDF + TruncatedSVD, deterministic seed)
        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            stop_words="english",
            sublinear_tf=True,
        )
        tfidf_matrix = self.vectorizer.fit_transform(self.docs_text)
        n_components = min(14, max(2, tfidf_matrix.shape[0] - 1), max(2, tfidf_matrix.shape[1] - 1))
        self.svd = TruncatedSVD(n_components=n_components, random_state=202604)
        dense = self.svd.fit_transform(tfidf_matrix)
        self.doc_vectors = normalize(dense, norm="l2")

    def _bm25_scores(self, query: str, k1: float = 1.5, b: float = 0.75) -> np.ndarray:
        q_tokens = _tokenize(query)
        scores = np.zeros(self.n_docs, dtype=float)
        if not q_tokens:
            return scores
        for tok in q_tokens:
            df = self.df.get(tok, 0)
            if df == 0:
                continue
            idf = math.log(1.0 + (self.n_docs - df + 0.5) / (df + 0.5))
            for idx in range(self.n_docs):
                tf = self.tf[idx].get(tok, 0)
                if tf == 0:
                    continue
                dl = self.doc_lens[idx]
                denom = tf + k1 * (1.0 - b + b * (dl / self.avg_dl))
                scores[idx] += idf * (tf * (k1 + 1.0)) / denom
        return scores

    def _vector_scores(self, query: str) -> np.ndarray:
        q_tfidf = self.vectorizer.transform([query])
        if q_tfidf.nnz == 0:
            return np.zeros(self.n_docs, dtype=float)
        q_dense = self.svd.transform(q_tfidf)
        q_norm = normalize(q_dense, norm="l2")
        sims = (self.doc_vectors @ q_norm.T).ravel()
        return np.clip(sims, 0.0, 1.0)

    def search(self, query: str, top_k: int = 4, min_score: float = 0.08) -> list[dict[str, Any]]:
        bm25 = self._bm25_scores(query)
        vec = self._vector_scores(query)

        bm25_max = float(bm25.max()) if bm25.size else 0.0
        bm25_norm = bm25 / bm25_max if bm25_max > 0 else np.zeros_like(bm25)

        # Require actual lexical or semantic match
        hybrid = 0.58 * bm25_norm + 0.42 * vec
        # If bm25 is zero across all docs, dampen hybrid so unrelated out-of-domain queries abstain cleanly
        if bm25_max == 0.0:
            hybrid = vec * 0.25

        ranked_indices = np.argsort(-hybrid)
        results: list[dict[str, Any]] = []
        for idx in ranked_indices[:top_k]:
            h_score = float(hybrid[idx])
            if h_score < min_score:
                continue
            c = self.chunks[int(idx)]
            results.append(
                {
                    "chunk_id": c.chunk_id,
                    "doc_id": c.doc_id,
                    "policy_ref": c.policy_ref,
                    "title": c.title,
                    "category": c.category,
                    "section": c.section,
                    "excerpt": c.text,
                    "bm25_score": round(float(bm25[idx]), 4),
                    "vector_score": round(float(vec[idx]), 4),
                    "hybrid_score": round(h_score, 4),
                }
            )
        return results

    def list_documents(self) -> list[dict[str, Any]]:
        seen: dict[str, dict[str, Any]] = {}
        for c in self.chunks:
            if c.doc_id not in seen:
                seen[c.doc_id] = {
                    "doc_id": c.doc_id,
                    "policy_ref": c.policy_ref,
                    "title": c.title,
                    "category": c.category,
                    "sections": [],
                }
            seen[c.doc_id]["sections"].append(c.section)
        return list(seen.values())


retriever = HybridRetriever()
