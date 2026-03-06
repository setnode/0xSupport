"""
Shelby Protocol Client
======================
HTTP bridge client for communicating with the
Node.js Shelby storage microservice.
"""

import httpx
import base64
import json
import structlog
from typing import Optional, Dict, Any, List

from app.core.config import settings

logger = structlog.get_logger(__name__)


class ShelbyClient:
    """
    Shelby Storage Client
    ----------------------
    Communicates with the Node.js Shelby microservice
    for decentralized blob storage operations.
    """
    
    def __init__(self):
        self.base_url = settings.shelby_service_url.rstrip("/")
        self.timeout = 60.0  # seconds
        self._client: Optional[httpx.AsyncClient] = None
    
    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self.timeout
            )
        return self._client
    
    async def close(self):
        """Close HTTP client"""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
    
    # ==================== Health & Status ====================
    
    async def get_health(self) -> Dict[str, Any]:
        """Check Shelby service health"""
        try:
            response = await self.client.get("/health")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error("Shelby health check failed", error=str(e))
            return {
                "status": "unreachable",
                "shelby_configured": False,
                "error": str(e)
            }
    
    async def get_account_info(self) -> Dict[str, Any]:
        """Get Shelby account information"""
        try:
            response = await self.client.get("/account")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error("Shelby account info failed", error=str(e))
            return {"error": str(e)}
    
    # ==================== Blob Operations ====================
    
    async def upload_blob(
        self,
        data: bytes,
        blob_name: str,
        expiration_days: int = 30
    ) -> Dict[str, Any]:
        """
        Upload data to Shelby network.
        
        Args:
            data: Raw bytes to upload
            blob_name: Name/path for the blob
            expiration_days: Days until expiration
            
        Returns:
            Upload result with transaction hash
        """
        try:
            # Encode data as base64
            encoded_data = base64.b64encode(data).decode("utf-8")
            
            response = await self.client.post("/upload", json={
                "data": encoded_data,
                "blobName": blob_name,
                "expirationDays": expiration_days
            })
            response.raise_for_status()
            
            result = response.json()
            logger.info(
                "Blob uploaded to Shelby",
                blob_name=blob_name,
                size=len(data)
            )
            return result
            
        except Exception as e:
            logger.error("Shelby upload failed", error=str(e), blob_name=blob_name)
            return {"error": str(e), "success": False}
    
    async def download_blob(self, blob_name: str, owner: Optional[str] = None) -> Optional[bytes]:
        """
        Download blob from Shelby network.
        
        Args:
            blob_name: Name/path of the blob
            owner: Optional owner address (default: own account)
            
        Returns:
            Raw bytes or None if fails
        """
        try:
            params = {}
            if owner:
                params["owner"] = owner
                
            response = await self.client.get(f"/download/{blob_name}", params=params)
            response.raise_for_status()
            
            logger.info("Blob downloaded from Shelby", blob_name=blob_name)
            return response.content
            
        except Exception as e:
            logger.error("Shelby download failed", error=str(e), blob_name=blob_name)
            return None
    
    async def list_blobs(self, owner: Optional[str] = None) -> Dict[str, Any]:
        """
        List blobs stored on Shelby.
        
        Args:
            owner: Optional owner address
            
        Returns:
            List of blobs with metadata
        """
        try:
            params = {}
            if owner:
                params["owner"] = owner
                
            response = await self.client.get("/list", params=params)
            response.raise_for_status()
            return response.json()
            
        except Exception as e:
            logger.error("Shelby list failed", error=str(e))
            return {"blobs": [], "count": 0, "error": str(e)}
    
    # ==================== Backup Operations ====================
    
    async def backup_conversations(self, conversations: Dict[str, Any]) -> Dict[str, Any]:
        """
        Backup conversation history to Shelby.
        
        Args:
            conversations: Conversation data dict
            
        Returns:
            Backup result
        """
        try:
            response = await self.client.post("/backup/conversations", json={
                "conversations": conversations
            })
            response.raise_for_status()
            
            result = response.json()
            logger.info("Conversations backed up to Shelby", result=result)
            return result
            
        except Exception as e:
            logger.error("Conversation backup failed", error=str(e))
            return {"error": str(e), "success": False}
    
    async def backup_knowledge_base(self, chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Backup knowledge base chunks to Shelby.
        
        Args:
            chunks: List of KB chunk dicts
            
        Returns:
            Backup result
        """
        try:
            response = await self.client.post("/backup/knowledge-base", json={
                "chunks": chunks
            })
            response.raise_for_status()
            
            result = response.json()
            logger.info("Knowledge base backed up to Shelby", result=result)
            return result
            
        except Exception as e:
            logger.error("KB backup failed", error=str(e))
            return {"error": str(e), "success": False}
    
    async def backup_business_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Backup business configuration to Shelby.
        
        Args:
            config: Business config dict
            
        Returns:
            Backup result
        """
        try:
            response = await self.client.post("/backup/config", json={
                "config": config
            })
            response.raise_for_status()
            
            result = response.json()
            logger.info("Business config backed up to Shelby", result=result)
            return result
            
        except Exception as e:
            logger.error("Config backup failed", error=str(e))
            return {"error": str(e), "success": False}


# Singleton instance  
shelby_client = ShelbyClient()
