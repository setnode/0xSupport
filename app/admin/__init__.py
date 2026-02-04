"""
Admin Dashboard Module
======================
"""

from app.admin.stats import stats_collector
from app.admin.auth import authenticate, validate_session
from app.admin.routes import router as admin_router

__all__ = ["stats_collector", "authenticate", "validate_session", "admin_router"]
