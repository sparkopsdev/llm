import os
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings

from llmtravel.pdf_ingest import extract_pages
from llmtravel.chunking import chunk_pages
from llmtravel.vectorstore_faiss import FaissVectorStore


class Command(BaseCommand):
    help = "Builds a FAISS index from a PDF file and stores it under indexes/."

    def add_arguments(self, parser):
        parser.add_argument("--pdf", type=str, default=str(settings.DATA_DIR / "TENERIFE.pdf"))
        parser.add_argument("--out", type=str, default=str(settings.INDEX_DIR))
        parser.add_argument("--chunk_tokens", type=int, default=450)
        parser.add_argument("--overlap_tokens", type=int, default=70)

    def handle(self, *args, **options):
        pdf_path = Path(options["pdf"]).resolve()
        out_dir = Path(options["out"]).resolve()

        if not pdf_path.exists():
            raise CommandError(f"PDF not found: {pdf_path}")

        out_dir.mkdir(parents=True, exist_ok=True)

        pages = extract_pages(str(pdf_path))
        chunks = chunk_pages(
            pages=pages,
            source_name=pdf_path.name,
            chunk_tokens=int(options["chunk_tokens"]),
            overlap_tokens=int(options["overlap_tokens"]),
        )

        if not chunks:
            raise CommandError("No chunks generated from PDF")

        store = FaissVectorStore()
        store.build_and_persist(chunks=chunks, out_dir=str(out_dir))

        self.stdout.write(self.style.SUCCESS(f"Index created in: {out_dir}"))
        self.stdout.write(self.style.SUCCESS(f"Chunks: {len(chunks)}"))
