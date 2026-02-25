#!/usr/bin/env bash
set -eu

cd /app

# Migraciones Django
python manage.py makemigrations --noinput
python manage.py migrate --noinput

# Construcción del índice RAG si no existe
if [ ! -f "indexes/faiss.index" ] || [ ! -f "indexes/chunks.jsonl" ]; then
  python manage.py build_index --pdf data/TENERIFE.pdf --out indexes
fi

# Servidor
python manage.py runserver 0.0.0.0:8000
