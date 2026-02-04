#!/usr/bin/env python3
"""
Telegram Bot Polling Script
===========================
Telegram botunu polling modunda çalıştırır.
"""

import sys
import os

# Proje root'unu path'e ekle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from telegram.ext import Application
from app.core.config import settings
from app.api.telegram import TelegramBot

def main():
    print("🤖 Telegram Bot başlatılıyor (Polling modu)...")
    print("=" * 50)
    print("Mağaza: Kocamanlar Ayakkabı")
    print("=" * 50)
    
    if not settings.telegram_bot_token or settings.telegram_bot_token == "your_telegram_bot_token_here":
        print("❌ TELEGRAM_BOT_TOKEN yapılandırılmamış!")
        return
    
    # Bot instance oluştur
    bot = TelegramBot()
    
    if not bot.app:
        print("❌ Bot başlatılamadı!")
        return
    
    print("✅ Bot çalışıyor! Durdurmak için Ctrl+C")
    
    # run_polling senkron çalışır, kendi event loop'unu yönetir
    bot.app.run_polling()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n👋 Bot durduruldu.")
