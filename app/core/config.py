"""
Configuration Management
========================
Centralized configuration for all application settings.
Reads environment variables and business configuration in a type-safe manner.
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List, Optional, Dict, Any
from functools import lru_cache
from pathlib import Path
import yaml


class Settings(BaseSettings):
    """Main application settings from environment variables"""
    
    # Application
    app_name: str = "0xSupport"
    app_env: str = "development"
    debug: bool = True
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    
    # Business Config Path
    business_config_path: str = "./config/business_config.yaml"
    
    # Google Gemini LLM
    gemini_api_key: str = Field(..., description="Google Gemini API key")
    gemini_model: str = "gemini-pro"
    
    # Database
    database_url: Optional[str] = None
    redis_url: str = "redis://localhost:6379/0"
    redis_host: str = "ai-redis"
    redis_port: int = 6379
    
    # ChromaDB (Vector Database)
    chroma_persist_dir: str = "./data/chroma_db"
    chroma_collection_name: str = "knowledge_base"
    
    # Telegram
    telegram_bot_token: Optional[str] = None
    telegram_webhook_url: Optional[str] = None
    
    # WhatsApp
    whatsapp_access_token: Optional[str] = None
    whatsapp_phone_number_id: Optional[str] = None
    whatsapp_verify_token: Optional[str] = None
    
    # Instagram
    instagram_access_token: Optional[str] = None
    instagram_page_id: Optional[str] = None
    
    # Email
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None
    imap_host: str = "imap.gmail.com"
    imap_port: int = 993
    
    # Google Sheets
    google_sheets_credentials_file: Optional[str] = None
    google_sheets_spreadsheet_id: Optional[str] = None
    
    # Shelby Protocol
    shelby_service_url: str = "http://localhost:3001"
    shelby_enabled: bool = True
    shelby_auto_backup: bool = False
    
    # Web Scraping
    target_website_url: str = "https://example.com"
    
    # Security
    secret_key: str = "change-this-in-production"
    allowed_origins: List[str] = ["http://localhost:3000"]
    admin_password: str = "admin123"  # Override in .env
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


class BusinessConfig:
    """
    Business-specific configuration loaded from YAML file.
    Contains all customizable business settings.
    """
    
    def __init__(self, config_path: str = "./config/business_config.yaml"):
        self.config_path = Path(config_path)
        self._config: Dict[str, Any] = {}
        self._load_config()
    
    def _load_config(self):
        """Load configuration from YAML file"""
        if self.config_path.exists():
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self._config = yaml.safe_load(f) or {}
        else:
            # Default configuration if file doesn't exist
            self._config = self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Return default configuration"""
        return {
            "business": {
                "name": "AI Customer Support",
                "website": "https://example.com",
                "description": "AI-powered customer support system",
                "logo_emoji": "🤖"
            },
            "contact": {
                "address": "Not configured",
                "phone": "Not configured",
                "email": "Not configured",
                "social": {}
            },
            "products": {
                "categories": [],
                "types": []
            },
            "policies": {
                "shipping": {
                    "carrier": "Not configured",
                    "free_shipping_limit": 0,
                    "currency": "USD"
                },
                "returns": {
                    "period_days": 30,
                    "online_only": False
                },
                "payment": {
                    "cod_available": False
                }
            },
            "faq": [],
            "ai_behavior": {
                "language": "en",
                "tone": "friendly_professional",
                "avoid_specific_prices": True,
                "avoid_product_links": True
            }
        }
    
    def reload(self):
        """Reload configuration from file"""
        self._load_config()
    
    # Business info
    @property
    def business_name(self) -> str:
        return self._config.get("business", {}).get("name", "AI Customer Support")
    
    @property
    def business_website(self) -> str:
        return self._config.get("business", {}).get("website", "")
    
    @property
    def business_description(self) -> str:
        return self._config.get("business", {}).get("description", "")
    
    @property
    def logo_emoji(self) -> str:
        return self._config.get("business", {}).get("logo_emoji", "🤖")
    
    # Contact info
    @property
    def contact(self) -> Dict[str, Any]:
        return self._config.get("contact", {})
    
    @property
    def address(self) -> str:
        return self.contact.get("address", "")
    
    @property
    def phone(self) -> str:
        return self.contact.get("phone", "")
    
    @property
    def email(self) -> str:
        return self.contact.get("email", "")
    
    @property
    def social_links(self) -> Dict[str, str]:
        return self.contact.get("social", {})
    
    # Products
    @property
    def product_categories(self) -> List[str]:
        return self._config.get("products", {}).get("categories", [])
    
    @property
    def product_types(self) -> List[str]:
        return self._config.get("products", {}).get("types", [])
    
    # Policies
    @property
    def policies(self) -> Dict[str, Any]:
        return self._config.get("policies", {})
    
    @property
    def shipping_policy(self) -> Dict[str, Any]:
        return self.policies.get("shipping", {})
    
    @property
    def return_policy(self) -> Dict[str, Any]:
        return self.policies.get("returns", {})
    
    @property
    def payment_policy(self) -> Dict[str, Any]:
        return self.policies.get("payment", {})
    
    # FAQ
    @property
    def faq_items(self) -> List[Dict[str, Any]]:
        return self._config.get("faq", [])
    
    # AI Behavior
    @property
    def ai_behavior(self) -> Dict[str, Any]:
        return self._config.get("ai_behavior", {})
    
    @property
    def ai_language(self) -> str:
        return self.ai_behavior.get("language", "en")
    
    @property
    def avoid_prices(self) -> bool:
        return self.ai_behavior.get("avoid_specific_prices", True)
    
    @property
    def avoid_product_links(self) -> bool:
        return self.ai_behavior.get("avoid_product_links", True)
    
    # Full config access
    @property
    def raw(self) -> Dict[str, Any]:
        return self._config


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.
    Doesn't re-read .env file on every call.
    """
    return Settings()


@lru_cache()
def get_business_config() -> BusinessConfig:
    """
    Get cached business configuration instance.
    """
    settings = get_settings()
    return BusinessConfig(settings.business_config_path)


# Convenience global instances
settings = get_settings()
business_config = get_business_config()
