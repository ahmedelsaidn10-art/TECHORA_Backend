from flask import Blueprint

from app.features.ai_chat.controller import chat_request


ai_chat_bp = Blueprint("ai_chat", __name__, url_prefix="/api/ai")


@ai_chat_bp.post("/chat")
def chat_route():
    return chat_request()
