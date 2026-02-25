from __future__ import annotations
from typing import Dict, List
import tiktoken


_TOKENIZER = tiktoken.get_encoding("cl100k_base")


def _tokens_for_message(m: Dict[str, str]) -> int:
    role = m.get("role", "")
    content = m.get("content", "")
    return len(_TOKENIZER.encode(role)) + len(_TOKENIZER.encode(content)) + 6


def trim_history(
    history: List[Dict[str, str]],
    extra_text: str,
    max_input_tokens: int = 6000,
) -> List[Dict[str, str]]:
    """
    Se recorta el historial por el inicio hasta cumplir un presupuesto aproximado de tokens.
    """
    kept = list(history)
    extra = len(_TOKENIZER.encode(extra_text))

    while kept:
        total = extra + sum(_tokens_for_message(m) for m in kept)
        if total <= max_input_tokens:
            break
        kept.pop(0)

    return kept
