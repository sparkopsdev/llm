import json
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt

from .models import ChatSession, ChatMessage
from llmtravel.agent import TravelAgent


_AGENT = None


def _get_agent() -> TravelAgent:
    global _AGENT
    if _AGENT is None:
        _AGENT = TravelAgent()
    return _AGENT


def chat_page(request):
    return render(request, "chat.html")


def chat_history(request):
    if request.method != "GET":
        return JsonResponse({"error": "GET only"}, status=405)

    session_id = (request.GET.get("session_id") or "").strip()
    if not session_id:
        return JsonResponse({"error": "missing session_id"}, status=400)

    session = ChatSession.objects.filter(session_id=session_id).first()
    if not session:
        return JsonResponse({"messages": []})

    rows = list(
        session.messages.order_by("created_at").values("role", "content")
    )
    messages = [{"role": r["role"], "content": r["content"]} for r in rows]
    return JsonResponse({"messages": messages})


@csrf_exempt
def chat_api(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST only"}, status=405)

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse({"error": "invalid json"}, status=400)

    message = (payload.get("message") or "").strip()
    session_id = (payload.get("session_id") or "").strip()

    if not message:
        return JsonResponse({"error": "missing message"}, status=400)
    if not session_id:
        return JsonResponse({"error": "missing session_id"}, status=400)

    session, _ = ChatSession.objects.get_or_create(session_id=session_id)

    rows = list(session.messages.order_by("created_at").values("role", "content"))
    history = [{"role": r["role"], "content": r["content"]} for r in rows]

    ChatMessage.objects.create(session=session, role="user", content=message)

    agent = _get_agent()
    result = agent.respond(user_message=message, history=history)

    ChatMessage.objects.create(session=session, role="assistant", content=result.get("answer", ""))

    return JsonResponse(result)

@csrf_exempt
def chat_reset(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST only"}, status=405)

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse({"error": "invalid json"}, status=400)

    session_id = (payload.get("session_id") or "").strip()
    if not session_id:
        return JsonResponse({"error": "missing session_id"}, status=400)

    session = ChatSession.objects.filter(session_id=session_id).first()
    if session:
        ChatMessage.objects.filter(session=session).delete()
        session.delete()

    return JsonResponse({"ok": True})