"""
Admin Dashboard - Statistics Collector
=======================================
Module for collecting message statistics and storing them in Redis.
"""

import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import structlog
import redis.asyncio as redis

from app.core.config import settings

logger = structlog.get_logger(__name__)


class StatsCollector:
    """Class for collecting dashboard statistics"""
    
    def __init__(self):
        self.redis_client: Optional[redis.Redis] = None
        self._initialized = False
    
    async def initialize(self):
        """Initialize Redis connection"""
        if self._initialized:
            return
        
        try:
            self.redis_client = redis.Redis(
                host=settings.redis_host,
                port=settings.redis_port,
                db=0,
                decode_responses=True
            )
            await self.redis_client.ping()
            self._initialized = True
            logger.info("StatsCollector initialized")
        except Exception as e:
            logger.error("Failed to initialize StatsCollector", error=str(e))
    
    async def record_message(self, channel: str, session_id: str, message: str, is_user: bool = True):
        """Record incoming/outgoing message"""
        if not self._initialized:
            await self.initialize()
        
        try:
            now = datetime.now()
            today = now.strftime("%Y-%m-%d")
            hour = now.strftime("%H")
            
            # Increment daily message count
            await self.redis_client.hincrby(f"stats:messages:{today}", channel, 1)
            
            # Hourly distribution
            await self.redis_client.hincrby(f"stats:hourly:{today}", hour, 1)
            
            # Total message count
            await self.redis_client.incr("stats:total_messages")
            
            # Store recent messages (max 100)
            message_data = {
                "channel": channel,
                "session_id": session_id,
                "message": message[:200],  # First 200 characters
                "is_user": is_user,
                "timestamp": now.isoformat()
            }
            await self.redis_client.lpush("stats:recent_messages", json.dumps(message_data))
            await self.redis_client.ltrim("stats:recent_messages", 0, 99)
            
            # Update active sessions
            await self.redis_client.sadd("stats:active_sessions", f"{channel}:{session_id}")
            await self.redis_client.expire(f"stats:session:{channel}:{session_id}", 1800)  # 30 min
            
            logger.debug("Message recorded", channel=channel, session_id=session_id)
            
        except Exception as e:
            logger.error("Failed to record message", error=str(e))
    
    async def record_lead(self, name: Optional[str], phone: Optional[str], email: Optional[str], channel: str):
        """Record customer lead information"""
        if not self._initialized:
            await self.initialize()
        
        if not any([name, phone, email]):
            return
        
        try:
            lead_data = {
                "name": name,
                "phone": phone,
                "email": email,
                "channel": channel,
                "timestamp": datetime.now().isoformat()
            }
            await self.redis_client.lpush("stats:leads", json.dumps(lead_data))
            await self.redis_client.incr("stats:total_leads")
            logger.info("Lead recorded", name=name, phone=phone)
        except Exception as e:
            logger.error("Failed to record lead", error=str(e))
    
    async def get_dashboard_stats(self) -> Dict[str, Any]:
        """Get all statistics for dashboard"""
        if not self._initialized:
            await self.initialize()
        
        try:
            now = datetime.now()
            today = now.strftime("%Y-%m-%d")
            
            # Total messages
            total_messages = await self.redis_client.get("stats:total_messages") or 0
            
            # Today's messages
            today_messages = await self.redis_client.hgetall(f"stats:messages:{today}")
            today_total = sum(int(v) for v in today_messages.values()) if today_messages else 0
            
            # Active session count
            active_sessions = await self.redis_client.scard("stats:active_sessions") or 0
            
            # Total lead count
            total_leads = await self.redis_client.get("stats:total_leads") or 0
            
            # Last 7 days trend
            daily_trend = []
            for i in range(7):
                date = (now - timedelta(days=6-i)).strftime("%Y-%m-%d")
                day_messages = await self.redis_client.hgetall(f"stats:messages:{date}")
                day_total = sum(int(v) for v in day_messages.values()) if day_messages else 0
                daily_trend.append({
                    "date": date,
                    "count": day_total
                })
            
            # Hourly distribution (today)
            hourly_data = await self.redis_client.hgetall(f"stats:hourly:{today}")
            hourly_dist = [int(hourly_data.get(str(h).zfill(2), 0)) for h in range(24)]
            
            # Channel distribution
            channel_data = today_messages if today_messages else {}
            
            return {
                "total_messages": int(total_messages),
                "today_messages": today_total,
                "active_sessions": active_sessions,
                "total_leads": int(total_leads),
                "daily_trend": daily_trend,
                "hourly_distribution": hourly_dist,
                "channel_distribution": channel_data,
                "last_updated": now.isoformat()
            }
        except Exception as e:
            logger.error("Failed to get dashboard stats", error=str(e))
            return {}
    
    async def get_recent_messages(self, limit: int = 50) -> List[Dict]:
        """Get recent messages"""
        if not self._initialized:
            await self.initialize()
        
        try:
            messages = await self.redis_client.lrange("stats:recent_messages", 0, limit - 1)
            return [json.loads(m) for m in messages]
        except Exception as e:
            logger.error("Failed to get recent messages", error=str(e))
            return []
    
    async def get_leads(self, limit: int = 100) -> List[Dict]:
        """Get customer leads"""
        if not self._initialized:
            await self.initialize()
        
        try:
            leads = await self.redis_client.lrange("stats:leads", 0, limit - 1)
            return [json.loads(l) for l in leads]
        except Exception as e:
            logger.error("Failed to get leads", error=str(e))
            return []


# Singleton instance
stats_collector = StatsCollector()
