from django.db import models

class ChatSession(models.Model):
    session_id = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

class ChatMessage(models.Model):
    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=16)  # "user" | "assistant" | "tool"
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
