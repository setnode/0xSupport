"""
Shelby API Routes
=================
FastAPI endpoints for Shelby Protocol integration.
Provides blob storage, backup, and management capabilities.
"""

from fastapi import APIRouter, Request, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
import structlog
import base64
import io

from app.integrations.shelby_client import shelby_client
from app.core.config import settings, business_config

logger = structlog.get_logger(__name__)

router = APIRouter(
    prefix="/shelby",
    tags=["Shelby Storage"]
)


# ==================== Status ====================

@router.get("/status")
async def shelby_status():
    """Get Shelby service status and account info"""
    health = await shelby_client.get_health()
    
    return {
        "enabled": settings.shelby_enabled,
        "service": health,
        "service_url": settings.shelby_service_url
    }


# ==================== Blob Upload ====================

@router.post("/upload")
async def upload_to_shelby(request: Request):
    """
    Upload data to Shelby network.
    
    Request body:
        {
            "data": "base64_encoded_data",
            "blob_name": "path/to/file.txt",
            "expiration_days": 30
        }
    """
    if not settings.shelby_enabled:
        raise HTTPException(status_code=503, detail="Shelby storage is disabled")
    
    try:
        body = await request.json()
        data_b64 = body.get("data", "")
        blob_name = body.get("blob_name", "")
        expiration_days = body.get("expiration_days", 30)
        
        if not data_b64 or not blob_name:
            raise HTTPException(status_code=400, detail="Missing data or blob_name")
        
        # Decode base64 data
        data = base64.b64decode(data_b64)
        
        result = await shelby_client.upload_blob(data, blob_name, expiration_days)
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Shelby upload error", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload-file")
async def upload_file_to_shelby(
    file: UploadFile = File(...),
    blob_name: str = "",
    expiration_days: int = 30
):
    """Upload a file to Shelby network"""
    if not settings.shelby_enabled:
        raise HTTPException(status_code=503, detail="Shelby storage is disabled")
    
    try:
        # Use filename if no blob_name provided
        name = blob_name or f"uploads/{file.filename}"
        
        # Read file content
        content = await file.read()
        
        result = await shelby_client.upload_blob(content, name, expiration_days)
        return result
        
    except Exception as e:
        logger.error("Shelby file upload error", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Blob Download ====================

@router.get("/download/{blob_name:path}")
async def download_from_shelby(blob_name: str, owner: str = ""):
    """Download a blob from Shelby network"""
    if not settings.shelby_enabled:
        raise HTTPException(status_code=503, detail="Shelby storage is disabled")
    
    try:
        data = await shelby_client.download_blob(blob_name, owner or None)
        
        if data is None:
            raise HTTPException(status_code=404, detail="Blob not found")
        
        filename = blob_name.split("/")[-1]
        
        return StreamingResponse(
            io.BytesIO(data),
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"'
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Shelby download error", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


# ==================== List Blobs ====================

@router.get("/blobs")
async def list_shelby_blobs(owner: str = ""):
    """List all blobs stored on Shelby"""
    if not settings.shelby_enabled:
        raise HTTPException(status_code=503, detail="Shelby storage is disabled")
    
    try:
        result = await shelby_client.list_blobs(owner or None)
        return result
        
    except Exception as e:
        logger.error("Shelby list error", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Backup Operations ====================

@router.post("/backup/conversations")
async def backup_conversations():
    """Backup all conversation history to Shelby"""
    if not settings.shelby_enabled:
        raise HTTPException(status_code=503, detail="Shelby storage is disabled")
    
    try:
        # Import AI engine to get conversations
        from app.core.ai_engine import ai_engine
        
        conversations = ai_engine.conversations
        
        if not conversations:
            return {"message": "No conversations to backup", "success": True}
        
        result = await shelby_client.backup_conversations(conversations)
        return result
        
    except Exception as e:
        logger.error("Conversation backup error", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/backup/knowledge-base")
async def backup_knowledge_base():
    """Backup knowledge base to Shelby"""
    if not settings.shelby_enabled:
        raise HTTPException(status_code=503, detail="Shelby storage is disabled")
    
    try:
        from app.rag.vector_store import vector_store
        
        # Get all documents from ChromaDB
        collection_data = vector_store.collection.get()
        
        chunks = []
        if collection_data and collection_data.get("documents"):
            for i, doc in enumerate(collection_data["documents"]):
                chunks.append({
                    "content": doc,
                    "metadata": collection_data["metadatas"][i] if collection_data.get("metadatas") else {},
                    "id": collection_data["ids"][i] if collection_data.get("ids") else str(i)
                })
        
        if not chunks:
            return {"message": "No knowledge base data to backup", "success": True}
        
        result = await shelby_client.backup_knowledge_base(chunks)
        return result
        
    except Exception as e:
        logger.error("KB backup error", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/backup/config")
async def backup_business_config():
    """Backup business configuration to Shelby"""
    if not settings.shelby_enabled:
        raise HTTPException(status_code=503, detail="Shelby storage is disabled")
    
    try:
        config_data = business_config.raw
        
        result = await shelby_client.backup_business_config(config_data)
        return result
        
    except Exception as e:
        logger.error("Config backup error", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/backup/all")
async def backup_all():
    """Backup everything (conversations + KB + config) to Shelby"""
    if not settings.shelby_enabled:
        raise HTTPException(status_code=503, detail="Shelby storage is disabled")
    
    results = {}
    
    try:
        # 1. Conversations
        from app.core.ai_engine import ai_engine
        if ai_engine.conversations:
            results["conversations"] = await shelby_client.backup_conversations(
                ai_engine.conversations
            )
        else:
            results["conversations"] = {"message": "No conversations", "success": True}
    except Exception as e:
        results["conversations"] = {"error": str(e), "success": False}
    
    try:
        # 2. Knowledge Base
        from app.rag.vector_store import vector_store
        collection_data = vector_store.collection.get()
        chunks = []
        if collection_data and collection_data.get("documents"):
            for i, doc in enumerate(collection_data["documents"]):
                chunks.append({
                    "content": doc,
                    "metadata": collection_data["metadatas"][i] if collection_data.get("metadatas") else {},
                    "id": collection_data["ids"][i] if collection_data.get("ids") else str(i)
                })
        if chunks:
            results["knowledge_base"] = await shelby_client.backup_knowledge_base(chunks)
        else:
            results["knowledge_base"] = {"message": "No KB data", "success": True}
    except Exception as e:
        results["knowledge_base"] = {"error": str(e), "success": False}
    
    try:
        # 3. Business Config
        results["config"] = await shelby_client.backup_business_config(business_config.raw)
    except Exception as e:
        results["config"] = {"error": str(e), "success": False}
    
    return {
        "backup_results": results,
        "success": all(r.get("success", False) or "error" not in r for r in results.values())
    }
