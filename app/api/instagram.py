"""
Instagram Messaging API Integration
====================================
Processes Instagram DMs using Meta Graph API.
"""

from fastapi import APIRouter, Request, HTTPException
from typing import Dict, Any, Optional
import httpx
import structlog

from app.core.config import settings
from app.core.ai_engine import ai_engine
from app.rag.retriever import retriever
from app.admin.stats import stats_collector

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/instagram", tags=["instagram"])


class InstagramAPI:
    """
    Instagram Messaging API integration.
    Uses Meta Graph API v18.0.
    """
    
    BASE_URL = "https://graph.facebook.com/v18.0"
    
    def __init__(self):
        self.access_token = settings.instagram_access_token
        self.page_id = settings.instagram_page_id
    
    @property
    def is_configured(self) -> bool:
        """Check if API is configured"""
        return bool(
            self.access_token and 
            self.page_id and
            self.access_token != "your_instagram_token_here"
        )
    
    async def send_message(self, recipient_id: str, message: str) -> bool:
        """
        Send Instagram DM.
        
        Args:
            recipient_id: Recipient Instagram User ID
            message: Message to send
        
        Returns:
            True if successful
        """
        if not self.is_configured:
            logger.warning("Instagram API not configured")
            return False
        
        url = f"{self.BASE_URL}/{self.page_id}/messages"
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }
        payload = {
            "recipient": {"id": recipient_id},
            "message": {"text": message}
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url, headers=headers, json=payload)
                
                if response.status_code == 200:
                    logger.info("Instagram message sent", to=recipient_id)
                    return True
                else:
                    logger.error(
                        "Instagram send failed",
                        status=response.status_code,
                        response=response.text
                    )
                    return False
                    
        except Exception as e:
            logger.error("Instagram send error", error=str(e))
            return False
    
    async def process_message(self, sender_id: str, message_text: str) -> Optional[str]:
        """
        Process incoming Instagram message.
        
        Args:
            sender_id: Sender user ID
            message_text: Message text
        
        Returns:
            AI response
        """
        try:
            session_id = f"instagram_{sender_id}"
            
            logger.info(
                "Instagram message received",
                from_=sender_id,
                message=message_text[:50]
            )
            
            # Record to stats
            await stats_collector.record_message(
                channel="instagram",
                session_id=session_id,
                message=message_text,
                is_user=True
            )
            
            # Get context from RAG
            context = await retriever.get_context(message_text)
            
            # Generate AI response
            response = await ai_engine.generate_response(
                user_message=message_text,
                session_id=session_id,
                context=context
            )
            
            # Send response
            await self.send_message(sender_id, response)
            
            # Record bot response
            await stats_collector.record_message(
                channel="instagram",
                session_id=session_id,
                message=response,
                is_user=False
            )
            
            return response
            
        except Exception as e:
            logger.error("Instagram message processing failed", error=str(e))
            return None


# Singleton instance
instagram_api = InstagramAPI()


# FastAPI Routes
@router.get("/webhook")
async def verify_webhook(request: Request):
    """
    Instagram webhook verification.
    """
    params = dict(request.query_params)
    
    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")
    
    # Can use same verify token as WhatsApp
    if mode == "subscribe" and token == settings.whatsapp_verify_token:
        logger.info("Instagram webhook verified")
        return int(challenge)
    
    raise HTTPException(status_code=403, detail="Verification failed")


@router.post("/webhook")
async def receive_message(request: Request):
    """
    Receive Instagram messages.
    """
    try:
        body = await request.json()
        
        # Entry check
        entry = body.get("entry", [])
        if not entry:
            return {"status": "ok"}
        
        # Process messages
        for e in entry:
            messaging = e.get("messaging", [])
            for msg in messaging:
                sender_id = msg.get("sender", {}).get("id")
                message = msg.get("message", {})
                text = message.get("text", "")
                
                if sender_id and text:
                    await instagram_api.process_message(sender_id, text)
        
        return {"status": "ok"}
        
    except Exception as e:
        logger.error("Instagram webhook error", error=str(e))
        return {"status": "error"}
