from django.urls import path
from . import views

urlpatterns = [
    path("", views.chat_page, name="chat_page"),
    path("api/chat/", views.chat_api, name="chat_api"),
    path("api/history/", views.chat_history, name="chat_history"),
    path("api/reset/", views.chat_reset, name="chat_reset"),
]