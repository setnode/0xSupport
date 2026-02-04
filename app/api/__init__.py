"""
API modülü
"""
from .telegram import telegram_bot
from .whatsapp import router as whatsapp_router
from .instagram import router as instagram_router
from .email import router as email_router, email_handler

__all__ = [
    "telegram_bot",
    "whatsapp_router",
    "instagram_router", 
    "email_router",
    "email_handler"
]
