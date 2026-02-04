"""
Google Sheets Entegrasyonu
==========================
Lead bilgilerini ve müşteri kayıtlarını Google Sheets'e yazar.
"""

import gspread
from google.oauth2.service_account import Credentials
from typing import Dict, List, Optional
import structlog
from datetime import datetime

from app.core.config import settings

logger = structlog.get_logger(__name__)


class GoogleSheetsManager:
    """
    Google Sheets yöneticisi.
    Lead toplama ve müşteri kayıtları için.
    """
    
    SCOPES = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
    
    def __init__(self):
        self.credentials_file = settings.google_sheets_credentials_file
        self.spreadsheet_id = settings.google_sheets_spreadsheet_id
        self.client: Optional[gspread.Client] = None
        self.spreadsheet = None
        
        if self.is_configured:
            self._connect()
    
    @property
    def is_configured(self) -> bool:
        """Google Sheets yapılandırılmış mı kontrol et"""
        return bool(
            self.credentials_file and 
            self.spreadsheet_id and
            self.credentials_file != "./credentials/google_sheets.json"
        )
    
    def _connect(self):
        """Google Sheets'e bağlan"""
        try:
            credentials = Credentials.from_service_account_file(
                self.credentials_file,
                scopes=self.SCOPES
            )
            self.client = gspread.authorize(credentials)
            self.spreadsheet = self.client.open_by_key(self.spreadsheet_id)
            
            logger.info("Google Sheets connected", spreadsheet=self.spreadsheet.title)
            
        except Exception as e:
            logger.error("Google Sheets connection failed", error=str(e))
    
    def _get_or_create_worksheet(self, name: str, headers: List[str]) -> gspread.Worksheet:
        """Worksheet al veya oluştur"""
        try:
            worksheet = self.spreadsheet.worksheet(name)
        except gspread.WorksheetNotFound:
            worksheet = self.spreadsheet.add_worksheet(
                title=name,
                rows=1000,
                cols=len(headers)
            )
            worksheet.update('A1', [headers])
            logger.info(f"Worksheet created: {name}")
        
        return worksheet
    
    async def add_lead(
        self,
        name: Optional[str] = None,
        phone: Optional[str] = None,
        email: Optional[str] = None,
        source: str = "unknown",
        message: str = "",
        session_id: str = ""
    ) -> bool:
        """
        Yeni lead ekle.
        
        Args:
            name: Müşteri adı
            phone: Telefon numarası
            email: Email adresi
            source: Kaynak (telegram, whatsapp, instagram, email)
            message: İlk mesaj
            session_id: Oturum kimliği
        
        Returns:
            Başarılı ise True
        """
        if not self.is_configured or not self.spreadsheet:
            logger.warning("Google Sheets not configured")
            return False
        
        try:
            headers = [
                "Tarih", "Ad", "Telefon", "Email", 
                "Kaynak", "İlk Mesaj", "Session ID"
            ]
            worksheet = self._get_or_create_worksheet("Leads", headers)
            
            row = [
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                name or "",
                phone or "",
                email or "",
                source,
                message[:200] if message else "",  # İlk 200 karakter
                session_id
            ]
            
            worksheet.append_row(row)
            
            logger.info(
                "Lead added to Google Sheets",
                name=name,
                source=source
            )
            
            return True
            
        except Exception as e:
            logger.error("Failed to add lead", error=str(e))
            return False
    
    async def add_conversation_log(
        self,
        session_id: str,
        source: str,
        user_message: str,
        ai_response: str
    ) -> bool:
        """
        Konuşma kaydı ekle.
        
        Args:
            session_id: Oturum kimliği
            source: Kaynak
            user_message: Kullanıcı mesajı
            ai_response: AI cevabı
        
        Returns:
            Başarılı ise True
        """
        if not self.is_configured or not self.spreadsheet:
            return False
        
        try:
            headers = [
                "Tarih", "Session ID", "Kaynak",
                "Müşteri Mesajı", "AI Cevabı"
            ]
            worksheet = self._get_or_create_worksheet("Konuşmalar", headers)
            
            row = [
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                session_id,
                source,
                user_message[:500],  # İlk 500 karakter
                ai_response[:500]
            ]
            
            worksheet.append_row(row)
            return True
            
        except Exception as e:
            logger.error("Failed to log conversation", error=str(e))
            return False
    
    async def get_analytics(self) -> Dict:
        """
        Basit analitik verileri döndür.
        
        Returns:
            {
                "total_leads": int,
                "leads_by_source": dict,
                "total_conversations": int
            }
        """
        if not self.is_configured or not self.spreadsheet:
            return {}
        
        try:
            analytics = {
                "total_leads": 0,
                "leads_by_source": {},
                "total_conversations": 0
            }
            
            # Leads worksheet
            try:
                leads_ws = self.spreadsheet.worksheet("Leads")
                leads_data = leads_ws.get_all_records()
                analytics["total_leads"] = len(leads_data)
                
                # Kaynak bazında grupla
                for lead in leads_data:
                    source = lead.get("Kaynak", "unknown")
                    analytics["leads_by_source"][source] = \
                        analytics["leads_by_source"].get(source, 0) + 1
                        
            except gspread.WorksheetNotFound:
                pass
            
            # Conversations worksheet
            try:
                conv_ws = self.spreadsheet.worksheet("Konuşmalar")
                analytics["total_conversations"] = conv_ws.row_count - 1  # Header hariç
            except gspread.WorksheetNotFound:
                pass
            
            return analytics
            
        except Exception as e:
            logger.error("Failed to get analytics", error=str(e))
            return {}


# Singleton instance
sheets_manager = GoogleSheetsManager()
