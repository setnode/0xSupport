"""
Telegram Bot API Integration
============================
Receives, processes and responds to Telegram messages.
"""

from telegram import Update, Bot
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)
import structlog
from typing import Optional

from app.core.config import settings, business_config
from app.core.ai_engine import ai_engine
from app.rag.retriever import retriever
from app.admin.stats import stats_collector

logger = structlog.get_logger(__name__)


class TelegramBot:
    """
    Telegram Bot integration.
    Can run in webhook or polling mode.
    """
    
    def __init__(self):
        self.token = settings.telegram_bot_token
        self.app: Optional[Application] = None
        
        if self.token and self.token != "your_telegram_bot_token_here":
            self._setup_bot()
    
    def _setup_bot(self):
        """Configure bot application"""
        self.app = Application.builder().token(self.token).build()
        
        # Command handlers
        self.app.add_handler(CommandHandler("start", self.start_command))
        self.app.add_handler(CommandHandler("help", self.help_command))
        self.app.add_handler(CommandHandler("clear", self.clear_command))
        
        # Message handler
        self.app.add_handler(
            MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message)
        )
        
        logger.info("Telegram bot configured")
    
    def _get_welcome_message(self) -> str:
        """Generate dynamic welcome message from business config"""
        bc = business_config
        return f"""
👋 Hello! I'm the AI assistant for {bc.business_name}.

🛍️ How can I help you today?

• Ask about our products
• Get shipping and delivery information
• Find our store location
• Learn about current promotions
• Leave your contact information

📍 Our Store: {bc.address}
🌐 Website: {bc.business_website}

Please type your question and I'll be happy to help! {bc.logo_emoji}
        """.strip()
    
    def _get_help_message(self) -> str:
        """Generate dynamic help message from business config"""
        bc = business_config
        return f"""
📋 Available commands:

/start - Start the bot
/help - Show this help message
/clear - Clear conversation history

💬 You can ask me questions directly by typing a message!

🔗 Our website: {bc.business_website}
📍 Our store: {bc.address}
        """.strip()
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        /start command - Welcome message
        """
        await update.message.reply_text(self._get_welcome_message())
        
        logger.info(
            "Start command received",
            chat_id=update.effective_chat.id,
            user=update.effective_user.username
        )
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        /help command - Help message
        """
        await update.message.reply_text(self._get_help_message())
    
    async def clear_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        /clear command - Clear conversation history
        """
        chat_id = str(update.effective_chat.id)
        ai_engine.clear_conversation(chat_id)
        
        await update.message.reply_text(
            "🗑️ Conversation history cleared. You can start a new conversation!"
        )
        
        logger.info("Conversation cleared", chat_id=chat_id)
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handle incoming text messages
        """
        chat_id = str(update.effective_chat.id)
        user_message = update.message.text
        user_name = update.effective_user.first_name or "Customer"
        
        logger.info(
            "Message received",
            chat_id=chat_id,
            user=user_name,
            message=user_message[:50]
        )
        
        # Show typing indicator
        await update.message.chat.send_action("typing")
        
        try:
            # Record to stats
            await stats_collector.record_message(
                channel="telegram",
                session_id=chat_id,
                message=user_message,
                is_user=True
            )
            
            # Get context from RAG
            context_info = await retriever.get_context(user_message)
            
            # Generate AI response
            response = await ai_engine.generate_response(
                user_message=user_message,
                session_id=chat_id,
                context=context_info
            )
            
            # Send response
            await update.message.reply_text(response)
            
            # Record bot response
            await stats_collector.record_message(
                channel="telegram",
                session_id=chat_id,
                message=response,
                is_user=False
            )
            
            # Try to extract lead info
            lead_info = await ai_engine.extract_lead_info(user_message)
            if any(lead_info.values()):
                await stats_collector.record_lead(
                    name=lead_info.get("name"),
                    phone=lead_info.get("phone"),
                    email=lead_info.get("email"),
                    channel="telegram"
                )
                logger.info(
                    "Lead info extracted",
                    chat_id=chat_id,
                    lead=lead_info
                )
            
        except Exception as e:
            logger.error("Message handling failed", error=str(e), chat_id=chat_id)
            await update.message.reply_text(
                "I'm sorry, an error occurred. Please try again."
            )
    
    async def run_polling(self):
        """Run in polling mode (for development)"""
        if not self.app:
            logger.error("Telegram bot token not configured")
            return
        
        logger.info("Starting Telegram bot in polling mode...")
        await self.app.run_polling(allowed_updates=Update.ALL_TYPES)
    
    def get_webhook_handler(self):
        """Return webhook handler for FastAPI"""
        return self.app


# Singleton instance
telegram_bot = TelegramBot()
