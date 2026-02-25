from __future__ import annotations

from typing import Any, Dict, List
import re
import concurrent.futures

from django.conf import settings
from google.genai import types

from .vectorstore_faiss import FaissVectorStore
from .rag import format_context
from .memory import trim_history
from .tools_weather import get_tools, get_weather
from .llm import run_tool_loop


_DATE_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")


class TravelAgent:
    def __init__(self):
        self.index_dir = str(getattr(settings, "INDEX_DIR", "indexes"))
        self.log_dir = str(getattr(settings, "LOG_DIR", "logs"))

        self.store = FaissVectorStore()
        self.store.load(self.index_dir)

        self.tools = get_tools()

        self.system_instructions = (
            "Se actúa como asistente turístico especializado en Tenerife.\n"
            "Se responde usando únicamente el CONTEXTO proporcionado por la guía y los resultados de herramientas.\n"
            "Si la información no está en el contexto, se indica claramente que no aparece en la guía.\n"
            "Se proponen planes concretos, estructurados por pasos.\n"
            "Se incluyen citas en formato [archivo p.X] cuando se use información de la guía.\n"
            "Se evita inventar direcciones, horarios o precios no presentes en el contexto.\n"
        )

    def _tool_executor(self, name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        if name != "get_weather":
            raise ValueError("Unknown tool")

        fecha = str((args or {}).get("fecha", "")).strip()
        if not fecha:
            raise ValueError("Missing fecha")

        return get_weather(fecha=fecha, log_dir=self.log_dir)

    def _should_allow_weather(self, user_message: str) -> bool:
        return bool(_DATE_RE.search(user_message))

    def _build_contents(self, trimmed_history: List[Dict[str, str]], user_input: str) -> List[types.ContentUnion]:
        contents: List[types.ContentUnion] = []

        for m in trimmed_history:
            role = (m.get("role") or "").strip()
            content = (m.get("content") or "").strip()
            if not content:
                continue

            if role == "user":
                contents.append(types.Content(role="user", parts=[types.Part(text=content)]))
            elif role == "assistant":
                contents.append(types.Content(role="model", parts=[types.Part(text=content)]))

        contents.append(types.Content(role="user", parts=[types.Part(text=user_input)]))
        return contents

    def respond(self, user_message: str, history: List[Dict[str, str]]) -> Dict[str, Any]:
        results = self.store.search(user_message, top_k=7)
        ctx = format_context(results)

        context_text = ctx.get("context_text", "")
        sources = ctx.get("sources", [])

        user_input = (
            "PREGUNTA DEL USUARIO:\n"
            f"{user_message}\n\n"
            "CONTEXTO (GUIA):\n"
            f"{context_text if context_text else 'No hay contexto recuperado.'}\n"
        )

        trimmed_history = trim_history(history, extra_text=user_input, max_input_tokens=6000)
        contents = self._build_contents(trimmed_history, user_input)

        tools = self.tools if self._should_allow_weather(user_message) else []

        max_output_tokens = int(getattr(settings, "LLM_MAX_OUTPUT_TOKENS", 1536))

        def _run_llm():
            return run_tool_loop(
                system_instruction=self.system_instructions,
                contents=contents,
                tools=tools,
                tool_executor=self._tool_executor,
                max_rounds=3,
                temperature=0.2,
                max_output_tokens=max_output_tokens,
            )

        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
                fut = ex.submit(_run_llm)
                out = fut.result(timeout=45)
        except concurrent.futures.TimeoutError:
            return {
                "answer": "La generación ha excedido el tiempo máximo. Se recomienda reintentar con una consulta más concreta.",
                "sources": [{"source": s["source"], "page": s["page"], "section": s["section"]} for s in sources[:8]],
                "debug": {"error": "timeout"},
            }
        except Exception as e:
            return {
                "answer": "Se ha producido un error al generar la respuesta. Se recomienda reintentar.",
                "sources": [{"source": s["source"], "page": s["page"], "section": s["section"]} for s in sources[:8]],
                "debug": {"error": str(e)},
            }

        return {
            "answer": out.get("text", ""),
            "sources": [{"source": s["source"], "page": s["page"], "section": s["section"]} for s in sources[:8]],
            "debug": {
                "tool_calls": out.get("tool_calls", []),
                "retrieved": [{"chunk_id": s.get("chunk_id", ""), "score": s.get("score", 0.0)} for s in sources[:8]],
            },
        }