from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List
import re
import tiktoken

from .pdf_ingest import PageDoc


@dataclass
class ChunkDoc:
    chunk_id: str
    text: str
    meta: Dict


_TOKENIZER = tiktoken.get_encoding("cl100k_base")


def _token_len(s: str) -> int:
    return len(_TOKENIZER.encode(s))


def _chunk_by_tokens(text: str, chunk_tokens: int, overlap_tokens: int) -> List[str]:
    tokens = _TOKENIZER.encode(text)
    if not tokens:
        return []

    out = []
    start = 0
    step = max(1, chunk_tokens - overlap_tokens)

    while start < len(tokens):
        end = min(len(tokens), start + chunk_tokens)
        out.append(_TOKENIZER.decode(tokens[start:end]).strip())
        if end >= len(tokens):
            break
        start += step

    return [x for x in out if x]


def _split_paragraphs(text: str) -> List[str]:
    blocks = re.split(r"\n\s*\n+", text.strip())
    cleaned = []
    for b in blocks:
        s = " ".join([ln.strip() for ln in b.splitlines() if ln.strip()])
        if s:
            cleaned.append(s)
    return cleaned


def chunk_pages(
    pages: List[PageDoc],
    source_name: str,
    chunk_tokens: int = 450,
    overlap_tokens: int = 70,
) -> List[ChunkDoc]:
    """
    Se generan chunks con metadatos de página y sección.
    """
    chunks: List[ChunkDoc] = []
    n = 0

    for p in pages:
        paragraphs = _split_paragraphs(p.text)
        if not paragraphs:
            continue

        buffer = ""
        for para in paragraphs:
            candidate = (buffer + "\n\n" + para).strip() if buffer else para
            if _token_len(candidate) <= chunk_tokens:
                buffer = candidate
                continue

            if buffer:
                parts = _chunk_by_tokens(buffer, chunk_tokens, overlap_tokens)
                for part in parts:
                    n += 1
                    chunks.append(ChunkDoc(
                        chunk_id=f"{source_name}::p{p.page}::c{n}",
                        text=part,
                        meta={
                            "source": source_name,
                            "page": p.page,
                            "section": p.section,
                        },
                    ))
                buffer = ""

            if _token_len(para) <= chunk_tokens:
                buffer = para
            else:
                parts = _chunk_by_tokens(para, chunk_tokens, overlap_tokens)
                for part in parts:
                    n += 1
                    chunks.append(ChunkDoc(
                        chunk_id=f"{source_name}::p{p.page}::c{n}",
                        text=part,
                        meta={
                            "source": source_name,
                            "page": p.page,
                            "section": p.section,
                        },
                    ))

        if buffer:
            parts = _chunk_by_tokens(buffer, chunk_tokens, overlap_tokens)
            for part in parts:
                n += 1
                chunks.append(ChunkDoc(
                    chunk_id=f"{source_name}::p{p.page}::c{n}",
                    text=part,
                    meta={
                        "source": source_name,
                        "page": p.page,
                        "section": p.section,
                    },
                ))

    return chunks
