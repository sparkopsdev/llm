from __future__ import annotations

from typing import Any, Dict, List, Optional

from google.genai import types

from .gemini_client import get_gemini_client, get_models


def _safe_text(resp: Any) -> str:
    text = getattr(resp, "text", None)
    if isinstance(text, str):
        return text.strip()
    return ""


def create_response(
    system_instruction: str,
    contents: List[types.ContentUnion] | str,
    tools: Optional[list[types.Tool]] = None,
    temperature: float = 0.2,
    max_output_tokens: int = 1536,
) -> Any:
    model, _ = get_models()
    client = get_gemini_client()

    config = types.GenerateContentConfig(
        temperature=temperature,
        max_output_tokens=max_output_tokens,
        system_instruction=system_instruction,
        tools=tools or None,
    )

    return client.models.generate_content(
        model=model,
        contents=contents,
        config=config,
    )


def run_tool_loop(
    system_instruction: str,
    contents: List[types.ContentUnion],
    tools: list[types.Tool],
    tool_executor,
    max_rounds: int = 3,
    temperature: float = 0.2,
    max_output_tokens: int = 1536,
) -> Dict[str, Any]:
    """Se ejecuta un bucle de function calling con un número máximo de rondas."""

    messages: List[types.ContentUnion] = list(contents)
    tool_calls_debug: List[Dict[str, Any]] = []

    resp = create_response(
        system_instruction=system_instruction,
        contents=messages,
        tools=tools,
        temperature=temperature,
        max_output_tokens=max_output_tokens,
    )

    for _ in range(max_rounds):
        function_calls = getattr(resp, "function_calls", None) or []
        if not function_calls:
            return {
                "text": _safe_text(resp),
                "raw": resp,
                "tool_calls": tool_calls_debug,
            }

        for call in function_calls:
            name = getattr(call, "name", "")
            args = getattr(call, "args", {}) or {}

            try:
                output_obj = tool_executor(name, args)
                status = "ok"
                error_msg = ""
            except Exception as e:
                output_obj = {"error": str(e)}
                status = "error"
                error_msg = str(e)

            tool_calls_debug.append(
                {
                    "name": name,
                    "args": args,
                    "status": status,
                    "error": error_msg,
                }
            )

            messages.append(
                types.Content(
                    role="model",
                    parts=[types.Part(function_call=call)],
                )
            )

            messages.append(
                types.Content(
                    role="user",
                    parts=[
                        types.Part(
                            function_response=types.FunctionResponse(
                                name=name,
                                response=output_obj,
                            )
                        )
                    ],
                )
            )

        resp = create_response(
            system_instruction=system_instruction,
            contents=messages,
            tools=tools,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )

    return {
        "text": _safe_text(resp),
        "raw": resp,
        "tool_calls": tool_calls_debug,
    }