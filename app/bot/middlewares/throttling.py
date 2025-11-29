from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery, TelegramObject
from datetime import datetime

from app.core.config import settings


class ThrottlingMiddleware(BaseMiddleware):
    def __init__(self, rate_limit: float = 0.5):
        self.rate_limit = rate_limit
        self.user_timestamps = {}
    
    async def __call__(self, handler: Callable, event: TelegramObject, data: Dict[str, Any]) -> Any:
        user_id = None
        if isinstance(event, (Message, CallbackQuery)) and event.from_user:
            user_id = event.from_user.id
        
        if not user_id or user_id in settings.ADMIN_IDS:
            return await handler(event, data)
        
        now = datetime.now()
        last = self.user_timestamps.get(user_id)
        
        if last and (now - last).total_seconds() < self.rate_limit:
            if isinstance(event, CallbackQuery):
                await event.answer("⏳ لطفاً کمی صبر کنید...")
            return
        
        self.user_timestamps[user_id] = now
        return await handler(event, data)
