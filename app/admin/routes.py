"""
Admin Dashboard - API Routes
=============================
FastAPI endpoints for admin dashboard.
"""

from fastapi import APIRouter, Request, Response, HTTPException, Depends
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from pydantic import BaseModel
import structlog

from app.admin.auth import authenticate, validate_session, logout
from app.admin.stats import stats_collector
from app.core.config import business_config

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/admin", tags=["Admin Dashboard"])


class LoginRequest(BaseModel):
    username: str
    password: str


def get_current_user(request: Request) -> str:
    """Get user from session token"""
    token = request.cookies.get("admin_session")
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    username = validate_session(token)
    if not username:
        raise HTTPException(status_code=401, detail="Session expired")
    
    return username


# ============== Page Routes ==============

@router.get("", response_class=HTMLResponse)
@router.get("/", response_class=HTMLResponse)
async def admin_root(request: Request):
    """Admin root - redirect to login or dashboard"""
    token = request.cookies.get("admin_session")
    if token and validate_session(token):
        return RedirectResponse(url="/admin/dashboard", status_code=302)
    return RedirectResponse(url="/admin/login", status_code=302)


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    """Login page"""
    token = request.cookies.get("admin_session")
    if token and validate_session(token):
        return RedirectResponse(url="/admin/dashboard", status_code=302)
    
    from pathlib import Path
    login_html = Path(__file__).parent.parent / "static" / "admin" / "login.html"
    if login_html.exists():
        return HTMLResponse(content=login_html.read_text(encoding="utf-8"))
    return HTMLResponse(content="<h1>Login page not found</h1>", status_code=500)


@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(request: Request, username: str = Depends(get_current_user)):
    """Dashboard page"""
    from pathlib import Path
    dashboard_html = Path(__file__).parent.parent / "static" / "admin" / "dashboard.html"
    if dashboard_html.exists():
        return HTMLResponse(content=dashboard_html.read_text(encoding="utf-8"))
    return HTMLResponse(content="<h1>Dashboard page not found</h1>", status_code=500)


@router.get("/shelby", response_class=HTMLResponse)
async def shelby_page(request: Request, username: str = Depends(get_current_user)):
    """Shelby Storage management page"""
    from pathlib import Path
    shelby_html = Path(__file__).parent.parent / "static" / "admin" / "shelby.html"
    if shelby_html.exists():
        return HTMLResponse(content=shelby_html.read_text(encoding="utf-8"))
    return HTMLResponse(content="<h1>Shelby page not found</h1>", status_code=500)


# ============== API Routes ==============

@router.post("/api/login")
async def api_login(data: LoginRequest, response: Response):
    """Login API"""
    token = authenticate(data.username, data.password)
    if not token:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    response = JSONResponse(content={"success": True, "message": "Login successful"})
    response.set_cookie(
        key="admin_session",
        value=token,
        httponly=True,
        max_age=86400,  # 24 hours
        samesite="lax"
    )
    return response


@router.post("/api/logout")
async def api_logout(request: Request, response: Response):
    """Logout API"""
    token = request.cookies.get("admin_session")
    if token:
        logout(token)
    
    response = JSONResponse(content={"success": True})
    response.delete_cookie("admin_session")
    return response


@router.get("/api/stats")
async def api_stats(username: str = Depends(get_current_user)):
    """Dashboard statistics"""
    stats = await stats_collector.get_dashboard_stats()
    return stats


@router.get("/api/messages")
async def api_messages(limit: int = 50, username: str = Depends(get_current_user)):
    """Recent messages"""
    messages = await stats_collector.get_recent_messages(limit)
    return {"messages": messages}


@router.get("/api/leads")
async def api_leads(limit: int = 100, username: str = Depends(get_current_user)):
    """Customer leads"""
    leads = await stats_collector.get_leads(limit)
    return {"leads": leads}


@router.get("/api/business-info")
async def api_business_info(username: str = Depends(get_current_user)):
    """Get business info for dashboard"""
    return {
        "name": business_config.business_name,
        "logo_emoji": business_config.logo_emoji,
        "website": business_config.business_website
    }


@router.post("/api/scrape")
async def api_scrape(username: str = Depends(get_current_user)):
    """Trigger website scraping"""
    try:
        from app.rag.web_scraper import web_scraper
        from app.rag.vector_store import vector_store
        from app.core.config import settings
        
        # Start scraping
        pages = await web_scraper.scrape_website(settings.target_website_url, max_pages=50)
        
        # Add to vector store
        added = 0
        for page in pages:
            if page.get("content"):
                vector_store.add_document(
                    content=page["content"],
                    metadata={
                        "url": page["url"],
                        "title": page.get("title", ""),
                        "source": "web_scrape"
                    }
                )
                added += 1
        
        return {"success": True, "pages_scraped": len(pages), "documents_added": added}
    except Exception as e:
        logger.error("Scrape failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))
