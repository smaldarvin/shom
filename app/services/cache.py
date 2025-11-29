import json
from typing import Any, Optional
import redis.asyncio as redis

from app.core.config import settings
from app.core.logger import log


class CacheService:
    def __init__(self):
        self.redis = None
    
    async def connect(self):
        try:
            self.redis = redis.from_url(settings.REDIS_URL, decode_responses=True)
            await self.redis.ping()
            log.info("✅ Redis connected")
        except Exception as e:
            log.warning(f"⚠️ Redis not available: {e}")
            self.redis = None
    
    async def disconnect(self):
        if self.redis:
            await self.redis.close()
    
    async def get(self, key: str) -> Optional[Any]:
        if not self.redis:
            return None
        try:
            value = await self.redis.get(f"vn:{key}")
            return json.loads(value) if value else None
        except:
            return None
    
    async def set(self, key: str, value: Any, expire: int = 3600) -> bool:
        if not self.redis:
            return False
        try:
            await self.redis.setex(f"vn:{key}", expire, json.dumps(value, default=str))
            return True
        except:
            return False
    
    async def delete(self, key: str) -> bool:
        if not self.redis:
            return False
        try:
            await self.redis.delete(f"vn:{key}")
            return True
        except:
            return False
    
    async def rate_limit_check(self, user_id: int, limit: int = 1, window: int = 1) -> bool:
        if not self.redis:
            return True
        try:
            key = f"vn:rate:{user_id}"
            current = await self.redis.get(key)
            if current is None:
                await self.redis.setex(key, window, 1)
                return True
            if int(current) >= limit:
                return False
            await self.redis.incr(key)
            return True
        except:
            return True


cache = CacheService()
