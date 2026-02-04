"""
WhatsApp Business API Integration
==================================
Processes WhatsApp messages using Meta Graph API.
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
router = APIRouter(prefix="/whatsapp", tags=["whatsapp"])


class WhatsAppAPI:
    """
    WhatsApp Business API integration.
    Uses Meta Graph API v18.0.
    """
    
    BASE_URL = "https://graph.facebook.com/v18.0"
    
    def __init__(self):
        self.access_token = settings.whatsapp_access_token
        self.phone_number_id = settings.whatsapp_phone_number_id
        self.verify_token = settings.whatsapp_verify_token
    
    @property
    def is_configured(self) -> bool:
        """Check if API is configured"""
        return bool(
            self.access_token and 
            self.phone_number_id and
            self.access_token != "your_whatsapp_token_here"
        )
    
    async def send_message(self, to: str, message: str) -> bool:
        """
        Send WhatsApp message.
        
        Args:
            to: Recipient phone number (international format)
            message: Message to send
        
        Returns:
            True if successful
        """
        if not self.is_configured:
            logger.warning("WhatsApp API not configured")
            return False
        
        url = f"{self.BASE_URL}/{self.phone_number_id}/messages"
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "text",
            "text": {"body": message}
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url, headers=headers, json=payload)
                
                if response.status_code == 200:
                    logger.info("WhatsApp message sent", to=to)
                    return True
                else:
                    logger.error(
                        "WhatsApp send failed",
                        status=response.status_code,
                        response=response.text
                    )
                    return False
                    
        except Exception as e:
            logger.error("WhatsApp send error", error=str(e))
            return False
    
    async def process_message(self, message_data: Dict) -> Optional[str]:
        """
        Process incoming WhatsApp message and generate response.
        
        Args:
            message_data: Message data from webhook
        
        Returns:
            AI response
        """
        try:
            # Extract message content
            message = message_data.get("text", {}).get("body", "")
            sender = message_data.get("from", "")
            
            if not message or not sender:
                return None
            
            session_id = f"whatsapp_{sender}"
            
            logger.info(
                "WhatsApp message received",
                from_=sender,
                message=message[:50]
            )
            
            # Record to stats
            await stats_collector.record_message(
                channel="whatsapp",
                session_id=session_id,
                message=message,
                is_user=True
            )
            
            # Get context from RAG
            context = await retriever.get_context(message)
            
            # Generate AI response
            response = await ai_engine.generate_response(
                user_message=message,
                session_id=session_id,
                context=context
            )
            
            # Send response
            await self.send_message(sender, response)
            
            # Record bot response
            await stats_collector.record_message(
                channel="whatsapp",
                session_id=session_id,
                message=response,
                is_user=False
            )
            
            # Try to extract lead info
            lead_info = await ai_engine.extract_lead_info(message)
            if any(lead_info.values()):
                await stats_collector.record_lead(
                    name=lead_info.get("name"),
                    phone=lead_info.get("phone") or sender,
                    email=lead_info.get("email"),
                    channel="whatsapp"
                )
            
            return response
            
        except Exception as e:
            logger.error("WhatsApp message processing failed", error=str(e))
            return None


# Singleton instance
whatsapp_api = WhatsAppAPI()


# FastAPI Routes
@router.get("/webhook")
async def verify_webhook(request: Request):
    """
    WhatsApp webhook verification (GET).
    Called by Meta for verification.
    """
    params = dict(request.query_params)
    
    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")
    
    if mode == "subscribe" and token == whatsapp_api.verify_token:
        logger.info("WhatsApp webhook verified")
        return int(challenge)
    
    raise HTTPException(status_code=403, detail="Verification failed")


@router.post("/webhook")
async def receive_message(request: Request):
    """
    Receive WhatsApp messages (POST).
    Called by Meta as webhook.
    """
    try:
        body = await request.json()
        
        # Entry check
        entry = body.get("entry", [])
        if not entry:
            return {"status": "ok"}
        
        # Process changes
        for e in entry:
            changes = e.get("changes", [])
            for change in changes:
                value = change.get("value", {})
                messages = value.get("messages", [])
                
                for message in messages:
                    await whatsapp_api.process_message(message)
        
        return {"status": "ok"}
        
    except Exception as e:
        logger.error("WhatsApp webhook error", error=str(e))
        return {"status": "error"}
