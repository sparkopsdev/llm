from __future__ import annotations

from datetime import datetime
from typing import Any, Dict
import hashlib
import json
import os
import time

from google.genai import types


def get_tools() -> list[types.Tool]:
    """Se declara la herramienta get_weather para function calling."""
    get_weather_decl = types.FunctionDeclaration(
        name="get_weather",
        description="Obtiene una predicción meteorológica para una fecha concreta (simulada).",
        parameters={
            "type": "object",
            "properties": {
                "fecha": {
                    "type": "string",
                    "description": "Fecha en formato YYYY-MM-DD.",
                }
            },
            "required": ["fecha"],
            "additionalProperties": False,
        },
    )

    return [types.Tool(function_declarations=[get_weather_decl])]


def _log_tool_call(payload: Dict[str, Any], log_dir: str) -> None:
    os.makedirs(log_dir, exist_ok=True)
    path = os.path.join(log_dir, "tool_calls.jsonl")
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(payload, ensure_ascii=False) + "\n")


def _parse_date(date_str: str) -> datetime:
    return datetime.strptime(date_str, "%Y-%m-%d")


def get_weather(fecha: str, log_dir: str) -> Dict[str, Any]:
    """Se genera una predicción determinista a partir de la fecha."""
    t0 = time.time()
    status = "ok"
    error_msg = ""

    try:
        dt = _parse_date(fecha)
        key = hashlib.sha256(fecha.encode("utf-8")).hexdigest()
        seed = int(key[:8], 16)

        temp_min = 12 + (seed % 6)
        temp_max = temp_min + 6 + (seed % 5)

        states = ["soleado", "parcialmente_nublado", "nublado", "lluvia_debil"]
        state = states[seed % len(states)]

        out = {
            "date": dt.strftime("%Y-%m-%d"),
            "forecast": {
                "state": state,
                "temp_min_c": temp_min,
                "temp_max_c": temp_max,
            },
            "confidence": 0.6,
            "note": "Predicción simulada para fines académicos.",
        }
        return out

    except Exception as e:
        status = "error"
        error_msg = str(e)
        raise

    finally:
        _log_tool_call(
            {
                "ts": datetime.utcnow().isoformat() + "Z",
                "tool": "get_weather",
                "input": {"fecha": fecha},
                "status": status,
                "error": error_msg,
                "latency_ms": int((time.time() - t0) * 1000),
            },
            log_dir=log_dir,
        )
