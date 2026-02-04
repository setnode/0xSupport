"""
Admin Dashboard - Authentication
================================
Simple session-based authentication for admin dashboard.
"""

import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Dict
import structlog

from app.core.config import settings

logger = structlog.get_logger(__name__)

# Admin credentials from environment
ADMIN_USERNAME = "admin"  # Can be overridden in business_config.yaml
ADMIN_PASSWORD = settings.admin_password  # From .env file

# Session storage (memory-based, use Redis in production)
sessions: Dict[str, Dict] = {}


def verify_password(password: str) -> bool:
    """Verify password against configured admin password"""
    return password == ADMIN_PASSWORD


def create_session(username: str) -> str:
    """Create new session"""
    token = secrets.token_urlsafe(32)
    sessions[token] = {
        "username": username,
        "created_at": datetime.now(),
        "expires_at": datetime.now() + timedelta(hours=24)
    }
    logger.info("Session created", username=username)
    return token


def validate_session(token: str) -> Optional[str]:
    """Validate session and return username"""
    if not token or token not in sessions:
        return None
    
    session = sessions[token]
    if datetime.now() > session["expires_at"]:
        del sessions[token]
        return None
    
    return session["username"]


def logout(token: str):
    """Delete session"""
    if token in sessions:
        del sessions[token]
        logger.info("Session deleted")


def authenticate(username: str, password: str) -> Optional[str]:
    """
    Authenticate user.
    Returns session token if successful, None otherwise.
    """
    if username != ADMIN_USERNAME:
        logger.warning("Login failed - invalid username", username=username)
        return None
    
    if not verify_password(password):
        logger.warning("Login failed - invalid password", username=username)
        return None
    
    return create_session(username)
