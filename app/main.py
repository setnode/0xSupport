"""
0xSupport - Main FastAPI Application
===============================================
AI-powered multi-channel customer support with Shelby Protocol storage.
"""

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import structlog
import json
from pathlib import Path

from app.core.config import settings, business_config
from app.api.whatsapp import router as whatsapp_router
from app.api.instagram import router as instagram_router
from app.api.email import router as email_router, email_handler
from app.api.telegram import telegram_bot
from app.api.shelby import router as shelby_router
from app.rag.retriever import retriever
from app.admin.routes import router as admin_router
from app.admin.stats import stats_collector

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifecycle.
    Handles startup and shutdown operations.
    """
    # Startup
    logger.info("🚀 AI Customer Support starting...")
    logger.info(f"📌 Business: {business_config.business_name}")
    
    # Initialize stats collector
    await stats_collector.initialize()
    logger.info("📊 Stats collector initialized")
    
    # Log knowledge base stats
    stats = retriever.get_stats()
    logger.info(f"📚 Knowledge Base: {stats['total_chunks']} chunks available")
    
    yield
    
    # Shutdown
    logger.info("👋 AI Customer Support shutting down...")


# FastAPI application
app = FastAPI(
    title=f"0xSupport - {business_config.business_name}",
    description="AI-powered multi-channel customer support with Shelby Protocol decentralized storage",
    version="2.0.0",
    lifespan=lifespan
)

# CORS settings
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(whatsapp_router, prefix="/api")
app.include_router(instagram_router, prefix="/api")
app.include_router(email_router, prefix="/api")
app.include_router(shelby_router, prefix="/api")
app.include_router(admin_router)  # Admin dashboard

# Static files (login, dashboard HTML)
static_path = Path(__file__).parent / "static"
if static_path.exists():
    app.mount("/static", StaticFiles(directory=str(static_path)), name="static")


# ==================== Main Endpoints ====================

@app.get("/")
async def root():
    """API root endpoint - returns system info"""
    return {
        "name": "0xSupport",
        "version": "2.0.0",
        "business": business_config.business_name,
        "status": "running",
        "endpoints": {
            "health": "/health",
            "chat": "/api/chat",
            "knowledge_base": "/api/knowledge-base",
            "telegram": "Webhook-based",
            "whatsapp": "/api/whatsapp/webhook",
            "instagram": "/api/instagram/webhook",
            "email": "/api/email/check",
            "shelby": "/api/shelby/status",
            "admin": "/admin"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "business": business_config.business_name,
        "services": {
            "ai_engine": "ready",
            "knowledge_base": retriever.get_stats(),
            "telegram": telegram_bot.app is not None,
            "whatsapp": "webhook_ready",
            "instagram": "webhook_ready",
            "email": email_handler.is_configured,
            "shelby": settings.shelby_enabled
        }
    }


@app.get("/api/business-info")
async def get_business_info():
    """Get business information for frontend use"""
    return {
        "name": business_config.business_name,
        "website": business_config.business_website,
        "description": business_config.business_description,
        "logo_emoji": business_config.logo_emoji,
        "contact": {
            "address": business_config.address,
            "phone": business_config.phone,
            "email": business_config.email,
            "social": business_config.social_links
        }
    }


# ==================== Chat API ====================

@app.post("/api/chat")
async def chat(request: Request):
    """
    General chat endpoint (for Web Chat).
    
    Request body:
        {
            "message": "Hello, do you have running shoes?",
            "session_id": "unique_session_id"  # optional
        }
    """
    try:
        body = await request.json()
        message = body.get("message", "")
        session_id = body.get("session_id", "web_anonymous")
        
        if not message:
            raise HTTPException(status_code=400, detail="Message required")
        
        # Import AI Engine (to avoid circular import)
        from app.core.ai_engine import ai_engine
        
        # Get context from RAG
        context = await retriever.get_context(message)
        
        # Generate response
        response = await ai_engine.generate_response(
            user_message=message,
            session_id=session_id,
            context=context
        )
        
        return {
            "response": response,
            "session_id": session_id
        }
        
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON")
    except Exception as e:
        logger.error("Chat error", error=str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


# ==================== Knowledge Base API ====================

@app.get("/api/knowledge-base/stats")
async def knowledge_base_stats():
    """Get knowledge base statistics"""
    return retriever.get_stats()


@app.post("/api/knowledge-base/update")
async def update_knowledge_base(max_pages: int = 50):
    """
    Update knowledge base by scraping website.
    
    Args:
        max_pages: Maximum number of pages to scrape
    """
    try:
        chunk_count = await retriever.update_knowledge_base(max_pages)
        return {
            "status": "success",
            "chunks_added": chunk_count,
            "stats": retriever.get_stats()
        }
    except Exception as e:
        logger.error("Knowledge base update failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/knowledge-base/search")
async def search_knowledge_base(request: Request):
    """
    Search in knowledge base.
    
    Request body:
        {"query": "running shoes"}
    """
    body = await request.json()
    query = body.get("query", "")
    
    if not query:
        raise HTTPException(status_code=400, detail="Query required")
    
    context = await retriever.get_context(query)
    return {"query": query, "context": context}


# ==================== Telegram Webhook ====================

@app.post("/api/telegram/webhook")
async def telegram_webhook(request: Request):
    """
    Telegram webhook endpoint.
    Set as webhook URL for your Telegram bot.
    """
    try:
        from telegram import Update
        
        body = await request.json()
        update = Update.de_json(body, telegram_bot.app.bot)
        
        await telegram_bot.app.process_update(update)
        
        return {"status": "ok"}
        
    except Exception as e:
        logger.error("Telegram webhook error", error=str(e))
        return {"status": "error"}


# ==================== Entry Point ====================

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug
    )
