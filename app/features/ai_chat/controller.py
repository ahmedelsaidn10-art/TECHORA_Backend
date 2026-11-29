from flask import request

from app.features.ai_chat.service import chat


def chat_request():
    return chat(request.get_json(silent=True) or {})
