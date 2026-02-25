from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional
import re

import fitz


@dataclass
class PageDoc:
    page: int
    text: str
    section: str


_SECTION_RE = re.compile(r"^\s*(ZONA\s+[A-ZÁÉÍÓÚÑ]+|OTRAS\s+VAINAS|RUTAS?\s+SUGERIDAS?|LUGARES\s+DE\s+INTER[ÉE]S)\s*$", re.IGNORECASE)
_UPPER_HEADING_RE = re.compile(r"^[A-ZÁÉÍÓÚÑ0-9\s\-]{6,}$")


def _detect_section(lines: List[str], current_section: str) -> str:
    for ln in lines[:12]:
        s = ln.strip()
        if not s:
            continue
        if _SECTION_RE.match(s):
            return s.upper()
        if _UPPER_HEADING_RE.match(s) and len(s) <= 40:
            if "ZONA" in s.upper() or "OTRAS" in s.upper():
                return s.upper()
    return current_section


def extract_pages(pdf_path: str, default_section: str = "GENERAL") -> List[PageDoc]:
    """
    Se extrae texto página a página y se infiere una sección principal.
    """
    doc = fitz.open(pdf_path)
    pages: List[PageDoc] = []
    current_section = default_section

    for i in range(doc.page_count):
        page = doc.load_page(i)
        text = page.get_text("text") or ""
        text = text.replace("\u00a0", " ").strip()

        lines = [ln.rstrip() for ln in text.splitlines()]
        current_section = _detect_section(lines, current_section)

        pages.append(PageDoc(page=i + 1, text=text, section=current_section))

    doc.close()
    return pages
