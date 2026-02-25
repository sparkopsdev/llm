from __future__ import annotations
from dataclasses import asdict
from typing import Any, Dict, List, Optional, Tuple
import json
import os

import numpy as np
import faiss

from .chunking import ChunkDoc
from .embeddings import embed_texts


def _normalize(v: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(v, axis=1, keepdims=True) + 1e-12
    return v / norms


class FaissVectorStore:
    def __init__(self):
        self.index = None
        self.chunks: List[ChunkDoc] = []
        self.dim: Optional[int] = None

    def build_and_persist(self, chunks: List[ChunkDoc], out_dir: str) -> None:
        texts = [c.text for c in chunks]
        vecs = embed_texts(texts)
        vecs = _normalize(vecs)

        self.dim = int(vecs.shape[1])
        self.index = faiss.IndexFlatIP(self.dim)
        self.index.add(vecs)

        self.chunks = chunks

        os.makedirs(out_dir, exist_ok=True)
        faiss.write_index(self.index, os.path.join(out_dir, "faiss.index"))

        meta_path = os.path.join(out_dir, "chunks.jsonl")
        with open(meta_path, "w", encoding="utf-8") as f:
            for c in chunks:
                f.write(json.dumps({
                    "chunk_id": c.chunk_id,
                    "text": c.text,
                    "meta": c.meta,
                }, ensure_ascii=False) + "\n")

    def load(self, index_dir: str) -> None:
        idx_path = os.path.join(index_dir, "faiss.index")
        meta_path = os.path.join(index_dir, "chunks.jsonl")

        if not os.path.exists(idx_path) or not os.path.exists(meta_path):
            raise FileNotFoundError("Index files not found. The build_index command must be executed first.")

        self.index = faiss.read_index(idx_path)

        chunks: List[ChunkDoc] = []
        with open(meta_path, "r", encoding="utf-8") as f:
            for line in f:
                obj = json.loads(line)
                chunks.append(ChunkDoc(
                    chunk_id=obj["chunk_id"],
                    text=obj["text"],
                    meta=obj["meta"],
                ))
        self.chunks = chunks
        self.dim = self.index.d

    def search(self, query: str, top_k: int = 6) -> List[Dict[str, Any]]:
        if self.index is None or self.dim is None:
            raise RuntimeError("Vector store not loaded")

        qv = embed_texts([query])
        qv = _normalize(qv)

        scores, ids = self.index.search(qv, top_k)
        results: List[Dict[str, Any]] = []

        for score, idx in zip(scores[0].tolist(), ids[0].tolist()):
            if idx < 0 or idx >= len(self.chunks):
                continue
            c = self.chunks[idx]
            results.append({
                "score": float(score),
                "chunk_id": c.chunk_id,
                "text": c.text,
                "meta": c.meta,
            })

        return results
