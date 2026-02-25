from __future__ import annotations
from typing import Any, Dict, List


def format_context(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Se construye un bloque de contexto y una lista de fuentes para devolverlas a la UI.
    """
    context_parts = []
    sources = []

    for r in results:
        meta = r.get("meta", {}) or {}
        src = meta.get("source", "source")
        page = meta.get("page", None)
        section = meta.get("section", None)

        cite = f"[{src} p.{page}]"
        header = f"{cite} {section}".strip() if section else cite

        context_parts.append(f"{header}\n{r.get('text','')}".strip())

        sources.append({
            "source": src,
            "page": page,
            "section": section,
            "chunk_id": r.get("chunk_id", ""),
            "score": r.get("score", 0.0),
        })

    return {
        "context_text": "\n\n---\n\n".join(context_parts).strip(),
        "sources": sources,
    }
