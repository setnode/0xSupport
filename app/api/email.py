"""
Email Entegrasyonu
==================
IMAP ile email okuma, SMTP ile email gönderme.
"""

from fastapi import APIRouter, BackgroundTasks
from typing import Optional, List
import asyncio
import structlog
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import aiosmtplib
from imapclient import IMAPClient
import email
from email.header import decode_header

from app.core.config import settings
from app.core.ai_engine import ai_engine
from app.rag.retriever import retriever

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/email", tags=["email"])


class EmailHandler:
    """
    Email işleyici.
    IMAP ile inbox dinler, SMTP ile cevap gönderir.
    """
    
    def __init__(self):
        self.smtp_host = settings.smtp_host
        self.smtp_port = settings.smtp_port
        self.smtp_user = settings.smtp_user
        self.smtp_password = settings.smtp_password
        self.imap_host = settings.imap_host
        self.imap_port = settings.imap_port
        
        self._running = False
    
    @property
    def is_configured(self) -> bool:
        """Email yapılandırılmış mı kontrol et"""
        return bool(
            self.smtp_user and 
            self.smtp_password and
            self.smtp_user != "your_email@gmail.com"
        )
    
    async def send_email(
        self,
        to: str,
        subject: str,
        body: str,
        html: bool = False
    ) -> bool:
        """
        Email gönder.
        
        Args:
            to: Alıcı email adresi
            subject: Konu
            body: İçerik
            html: HTML formatında mı?
        
        Returns:
            Başarılı ise True
        """
        if not self.is_configured:
            logger.warning("Email not configured")
            return False
        
        try:
            message = MIMEMultipart("alternative")
            message["From"] = self.smtp_user
            message["To"] = to
            message["Subject"] = subject
            
            # Mağaza imzası ekle
            signature = """

---
Erdal Koçyiğit Ayakkabı
🌐 https://erdalkocyigitayakkabi.com.tr/
📱 WhatsApp ve Telegram'dan da bize ulaşabilirsiniz!
"""
            full_body = body + signature
            
            if html:
                part = MIMEText(full_body, "html")
            else:
                part = MIMEText(full_body, "plain")
            
            message.attach(part)
            
            await aiosmtplib.send(
                message,
                hostname=self.smtp_host,
                port=self.smtp_port,
                username=self.smtp_user,
                password=self.smtp_password,
                start_tls=True
            )
            
            logger.info("Email sent", to=to, subject=subject)
            return True
            
        except Exception as e:
            logger.error("Email send failed", error=str(e))
            return False
    
    def _decode_email_header(self, header: str) -> str:
        """Email header decode et"""
        decoded_parts = decode_header(header)
        result = []
        for content, charset in decoded_parts:
            if isinstance(content, bytes):
                content = content.decode(charset or "utf-8", errors="ignore")
            result.append(content)
        return " ".join(result)
    
    def _get_email_body(self, msg) -> str:
        """Email body'yi çıkar"""
        body = ""
        
        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                if content_type == "text/plain":
                    payload = part.get_payload(decode=True)
                    if payload:
                        body = payload.decode("utf-8", errors="ignore")
                        break
        else:
            payload = msg.get_payload(decode=True)
            if payload:
                body = payload.decode("utf-8", errors="ignore")
        
        return body.strip()
    
    async def check_inbox(self) -> List[dict]:
        """
        Inbox'ı kontrol et ve yeni emailleri döndür.
        
        Returns:
            [{"from": str, "subject": str, "body": str, "uid": int}, ...]
        """
        if not self.is_configured:
            return []
        
        emails = []
        
        try:
            with IMAPClient(self.imap_host, port=self.imap_port, ssl=True) as client:
                client.login(self.smtp_user, self.smtp_password)
                client.select_folder("INBOX")
                
                # Okunmamış emailleri al
                messages = client.search(["UNSEEN"])
                
                for uid in messages[:10]:  # Son 10 email
                    raw_message = client.fetch([uid], ["RFC822"])[uid][b"RFC822"]
                    msg = email.message_from_bytes(raw_message)
                    
                    from_addr = self._decode_email_header(msg.get("From", ""))
                    subject = self._decode_email_header(msg.get("Subject", ""))
                    body = self._get_email_body(msg)
                    
                    emails.append({
                        "from": from_addr,
                        "subject": subject,
                        "body": body,
                        "uid": uid
                    })
                    
                    logger.info(
                        "New email found",
                        from_=from_addr,
                        subject=subject[:50]
                    )
        
        except Exception as e:
            logger.error("Inbox check failed", error=str(e))
        
        return emails
    
    async def process_email(self, email_data: dict) -> Optional[str]:
        """
        Email'i işle ve cevap gönder.
        
        Args:
            email_data: {"from": str, "subject": str, "body": str}
        
        Returns:
            AI cevabı
        """
        try:
            from_addr = email_data["from"]
            subject = email_data["subject"]
            body = email_data["body"]
            
            # Email adresini çıkar
            if "<" in from_addr:
                email_address = from_addr.split("<")[1].replace(">", "")
            else:
                email_address = from_addr
            
            # RAG'dan bağlam al
            context = await retriever.get_context(body)
            
            # AI cevabı üret
            response = await ai_engine.generate_response(
                user_message=f"Konu: {subject}\n\n{body}",
                session_id=f"email_{email_address}",
                context=context
            )
            
            # Cevap gönder
            reply_subject = f"Re: {subject}" if not subject.startswith("Re:") else subject
            await self.send_email(email_address, reply_subject, response)
            
            return response
            
        except Exception as e:
            logger.error("Email processing failed", error=str(e))
            return None
    
    async def start_inbox_watcher(self, interval: int = 60):
        """
        Inbox izleme döngüsünü başlat.
        
        Args:
            interval: Kontrol aralığı (saniye)
        """
        self._running = True
        logger.info("Email inbox watcher started", interval=interval)
        
        while self._running:
            try:
                emails = await self.check_inbox()
                for email_data in emails:
                    await self.process_email(email_data)
                
            except Exception as e:
                logger.error("Inbox watcher error", error=str(e))
            
            await asyncio.sleep(interval)
    
    def stop_inbox_watcher(self):
        """Inbox izlemeyi durdur"""
        self._running = False
        logger.info("Email inbox watcher stopped")


# Singleton instance
email_handler = EmailHandler()


# FastAPI Routes
@router.post("/check")
async def manual_check(background_tasks: BackgroundTasks):
    """Manuel inbox kontrolü başlat"""
    emails = await email_handler.check_inbox()
    
    for email_data in emails:
        background_tasks.add_task(email_handler.process_email, email_data)
    
    return {"status": "checking", "pending": len(emails)}


@router.post("/send")
async def send_test_email(to: str, subject: str, body: str):
    """Test email gönder"""
    success = await email_handler.send_email(to, subject, body)
    return {"success": success}
