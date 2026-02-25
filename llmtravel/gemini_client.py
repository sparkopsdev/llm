import os
from google import genai


def get_gemini_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    return genai.Client(api_key=api_key)


def get_models():
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    embed_model = os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001").strip()
    return model, embed_model
