from __future__ import annotations

from typing import List
import numpy as np

from .gemini_client import get_gemini_client, get_models


def _to_vector(emb_obj) -> List[float]:
    if emb_obj is None:
        return []
    if isinstance(emb_obj, dict):
        if "values" in emb_obj:
            return emb_obj["values"]
        if "embedding" in emb_obj and isinstance(emb_obj["embedding"], dict) and "values" in emb_obj["embedding"]:
            return emb_obj["embedding"]["values"]
    if hasattr(emb_obj, "values"):
        return list(getattr(emb_obj, "values"))
    if hasattr(emb_obj, "embedding") and hasattr(getattr(emb_obj, "embedding"), "values"):
        return list(getattr(getattr(emb_obj, "embedding"), "values"))
    return list(emb_obj)


def embed_texts(texts: List[str]) -> np.ndarray:
    """Se generan embeddings para una lista de textos."""
    _, embed_model = get_models()
    client = get_gemini_client()

    result = client.models.embed_content(
        model=embed_model,
        contents=texts,
    )

    embeddings = getattr(result, "embeddings", None) or []
    vectors = [_to_vector(e) for e in embeddings]

    if not vectors or not vectors[0]:
        raise RuntimeError("Empty embeddings returned by Gemini API")

    return np.array(vectors, dtype=np.float32)
