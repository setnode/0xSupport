"""
Google Gemini AI Engine
=======================
Main AI engine that processes customer messages,
retrieves information from RAG system, and generates intelligent responses.
"""

from google import genai
from google.genai import types
from typing import Optional, List, Dict, Any
import structlog
import re

from app.core.config import settings, business_config

logger = structlog.get_logger(__name__)


class AIEngine:
    """
    AI Engine
    ---------
    Main AI class integrated with Google Gemini LLM.
    Uses business configuration for dynamic prompt generation.
    """
    
    def __init__(self):
        """Initialize Gemini API"""
        self.client = genai.Client(api_key=settings.gemini_api_key)
        self.model_name = settings.gemini_model
        
        # Conversation history (session-based)
        self.conversations: Dict[str, List[Dict[str, str]]] = {}
    
    def _build_system_prompt(self) -> str:
        """
        Build dynamic system prompt from business configuration.
        This allows each business to customize AI behavior without code changes.
        """
        bc = business_config
        
        # Build product categories string
        categories = ", ".join(bc.product_categories) if bc.product_categories else "Various products"
        product_types = ", ".join(bc.product_types) if bc.product_types else "Various types"
        
        # Build social links string
        social_str = ""
        for platform, url in bc.social_links.items():
            social_str += f"- {platform.capitalize()}: {url}\n"
        
        # Get policies
        shipping = bc.shipping_policy
        returns = bc.return_policy
        payment = bc.payment_policy
        
        prompt = f"""You are an AI-powered customer service representative for {bc.business_name}.

🏪 BUSINESS INFORMATION:
- Business Name: {bc.business_name}
- Website: {bc.business_website}
- Description: {bc.business_description}
- Address: {bc.address}
- Phone: {bc.phone}
- Email: {bc.email}
{social_str}
- Product Categories: {categories}
- Product Types: {product_types}

🚚 SHIPPING & PAYMENT:
- Shipping Carrier: {shipping.get('carrier', 'Not specified')}
- Free Shipping: Orders over {shipping.get('free_shipping_limit', 0)} {shipping.get('currency', 'USD')}
- Delivery Time: {shipping.get('delivery_time', 'Not specified')}
- Cash on Delivery: {'Available' if payment.get('cod_available') else 'Not available'}
- Credit Card: {'Available' if payment.get('credit_card') else 'Not available'}

📦 RETURNS:
- Return Period: {returns.get('period_days', 30)} days
- Online Only: {'Yes' if returns.get('online_only') else 'No'}
- Notes: {returns.get('notes', 'Standard return policy applies')}

📋 YOUR RESPONSIBILITIES:
1. Answer customer product questions
2. Direct customers to appropriate categories
3. Provide shipping and delivery information
4. Promote campaigns and special offers
5. Provide store address and directions
6. Collect customer contact information (name, phone, email)

💬 BEHAVIOR RULES:
"""
        
        # Add restrictions based on config
        if bc.avoid_prices:
            prompt += "- ⛔️ NEVER quote specific product prices. Prices may change. Say: 'Please visit our website for current prices.'\n"
        
        if bc.avoid_product_links:
            prompt += "- ⛔️ NEVER share individual product links. Only share category or main website links.\n"
        
        prompt += f"""- ✅ You may suggest our social media: {bc.social_links.get('instagram', bc.business_website)}
- ✅ You may suggest visiting our physical store: {bc.address}
- Always be polite and helpful
- Speak in {bc.ai_language.upper()} language
- Keep responses concise and clear
- Try to understand what the customer needs
- Be honest about things you don't know

If context information is provided, use those product details as general information but do NOT give prices or direct product links.
"""
        return prompt
    
    def _build_faq_section(self) -> str:
        """Build FAQ section from business configuration"""
        faq_items = business_config.faq_items
        if not faq_items:
            return ""
        
        faq_text = "\n❓ FREQUENTLY ASKED QUESTIONS (FOLLOW THESE EXACTLY):\n"
        
        for i, item in enumerate(faq_items, 1):
            patterns = item.get("question_patterns", [])
            answer = item.get("answer", "")
            
            # Replace placeholders in answer
            answer = self._replace_placeholders(answer)
            
            patterns_str = ", ".join(f'"{p}"' for p in patterns)
            faq_text += f"{i}. Keywords: [{patterns_str}]\n   Answer: \"{answer}\"\n\n"
        
        return faq_text
    
    def _replace_placeholders(self, text: str) -> str:
        """Replace placeholders like {shipping.carrier} with actual values"""
        bc = business_config
        
        replacements = {
            "{shipping.carrier}": bc.shipping_policy.get("carrier", ""),
            "{shipping.delivery_time}": bc.shipping_policy.get("delivery_time", ""),
            "{shipping.free_shipping_limit}": str(bc.shipping_policy.get("free_shipping_limit", "")),
            "{currency}": bc.shipping_policy.get("currency", "USD"),
            "{returns.period_days}": str(bc.return_policy.get("period_days", 30)),
            "{returns.notes}": bc.return_policy.get("notes", ""),
            "{business.name}": bc.business_name,
            "{business.website}": bc.business_website,
        }
        
        for placeholder, value in replacements.items():
            text = text.replace(placeholder, value)
        
        return text
    
    def _get_conversation_history(self, session_id: str) -> List[Dict[str, str]]:
        """Get conversation history for a specific session"""
        if session_id not in self.conversations:
            # Keep maximum 1000 sessions, delete oldest if exceeded
            if len(self.conversations) >= 1000:
                oldest_session = next(iter(self.conversations))
                del self.conversations[oldest_session]
            self.conversations[session_id] = []
        return self.conversations[session_id]
    
    def _add_to_history(self, session_id: str, role: str, content: str):
        """Add message to conversation history"""
        history = self._get_conversation_history(session_id)
        history.append({"role": role, "content": content})
        
        # Keep last 10 messages (memory optimization)
        if len(history) > 10:
            self.conversations[session_id] = history[-10:]
    
    def _check_faq(self, message: str) -> Optional[str]:
        """
        Check for FAQ pattern matches.
        Returns exact answer for critical questions.
        """
        message_lower = message.lower()
        logger.info(f"Checking FAQ for: {message_lower}")
        
        faq_items = business_config.faq_items
        
        for item in faq_items:
            patterns = item.get("question_patterns", [])
            
            # Check if all patterns match (AND logic)
            if patterns and all(p.lower() in message_lower for p in patterns):
                answer = item.get("answer", "")
                answer = self._replace_placeholders(answer)
                return answer
        
        return None

    async def generate_response(
        self,
        user_message: str,
        session_id: str,
        context: Optional[str] = None
    ) -> str:
        """
        Generate response for user message.
        
        Args:
            user_message: The user's message
            session_id: Session identifier (Telegram chat_id, WhatsApp number, etc.)
            context: Context information from RAG system (optional)
        
        Returns:
            AI-generated response
        """
        try:
            # 1. First check FAQ (for speed and accuracy)
            faq_response = self._check_faq(user_message)
            if faq_response:
                logger.info("FAQ match found", session_id=session_id, question=user_message)
                self._add_to_history(session_id, "user", user_message)
                self._add_to_history(session_id, "assistant", faq_response)
                return faq_response

            # Get conversation history
            history = self._get_conversation_history(session_id)
            
            # Build prompt
            system_prompt = self._build_system_prompt()
            prompt_parts = [system_prompt]
            
            # Add context if available
            if context:
                logger.info(f"Context before sanitization: {context[:100]}...")
                
                # Sanitize context - remove prices and product links
                sanitized_context = context
                if business_config.avoid_prices:
                    sanitized_context = re.sub(
                        r'[\d.,]+\s*(?:TL|TRY|USD|\$|EUR|€|Lira|₺)',
                        ' (See website for current price) ',
                        sanitized_context,
                        flags=re.IGNORECASE
                    )
                
                if business_config.avoid_product_links:
                    sanitized_context = re.sub(
                        r'https?://[^\s]+/prd-[^\s]+',
                        ' (Visit our website for product details) ',
                        sanitized_context
                    )
                
                logger.info(f"Context after sanitization: {sanitized_context[:100]}...")
                prompt_parts.append(f"\n📚 RELEVANT INFORMATION (Knowledge Base):\n{sanitized_context}\n")
            
            # Add conversation history
            if history:
                prompt_parts.append("\n💬 PREVIOUS CONVERSATION:")
                for msg in history[-5:]:  # Last 5 messages
                    role_emoji = "👤" if msg["role"] == "user" else "🤖"
                    prompt_parts.append(f"{role_emoji} {msg['role']}: {msg['content']}")
            
            # Add FAQ section
            faq_section = self._build_faq_section()
            if faq_section:
                prompt_parts.append(faq_section)

            # Add current question
            prompt_parts.append(f"\n👤 CUSTOMER: {user_message}")
            
            # Final reminder
            prompt_parts.append("\n⚠️ REMINDER: Do NOT share specific prices or individual product links.")
            prompt_parts.append("\n🤖 YOU (give a short, helpful response):")
            
            full_prompt = "\n".join(prompt_parts)
            
            logger.info(
                "Generating AI response",
                session_id=session_id,
                message_preview=user_message[:50]
            )
            
            # Get response from Gemini
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=full_prompt
            )
            
            ai_response = response.text.strip()
            
            # Add to history
            self._add_to_history(session_id, "user", user_message)
            self._add_to_history(session_id, "assistant", ai_response)
            
            logger.info(
                "AI response generated",
                session_id=session_id,
                response_length=len(ai_response)
            )
            
            return ai_response
            
        except Exception as e:
            logger.error(
                "AI response generation failed",
                error=str(e),
                session_id=session_id
            )
            return "I'm sorry, I cannot respond right now. Please try again later or contact our customer service."
    
    def clear_conversation(self, session_id: str):
        """Clear conversation history for a specific session"""
        if session_id in self.conversations:
            del self.conversations[session_id]
            logger.info("Conversation cleared", session_id=session_id)
    
    async def extract_lead_info(self, message: str) -> Dict[str, Optional[str]]:
        """
        Extract customer contact information from message.
        
        Returns:
            {"name": str, "phone": str, "email": str}
        """
        # Phone number pattern
        phone_match = re.search(r'(\+\d{1,3}|0)?[\s]?(\d{3})[\s.-]?(\d{3})[\s.-]?(\d{2})[\s.-]?(\d{2})', message)
        phone = None
        if phone_match:
            phone = ''.join(phone_match.groups()[1:]) if phone_match.groups()[0] else phone_match.group()
            phone = re.sub(r'[\s.-]', '', phone)
        
        # Email pattern
        email_match = re.search(r'[\w.+-]+@[\w-]+\.[\w.-]+', message)
        email = email_match.group() if email_match else None
        
        # Name patterns (English and Turkish)
        name = None
        name_patterns = [
            r'[Mm]y name is\s+(\w+)',
            r"[Ii]'m\s+(\w+)",
            r'[Nn]ame:?\s+(\w+)',
            r'[Bb]en\s+(\w+)',
            r'[Ii]smim\s+(\w+)',
            r'[Aa]dım\s+(\w+)'
        ]
        for pattern in name_patterns:
            match = re.search(pattern, message)
            if match:
                name = match.group(1)
                break
        
        return {"name": name, "phone": phone, "email": email}


# Singleton instance
ai_engine = AIEngine()
