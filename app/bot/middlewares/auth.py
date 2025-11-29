from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery, TelegramObject

from app.core.config import settings
from app.database.base import db
from app.database.repositories.user import UserRepository
from app.bot.keyboards.user_kb import UserKeyboards


class AuthMiddleware(BaseMiddleware):
    async def __call__(self, handler: Callable, event: TelegramObject, data: Dict[str, Any]) -> Any:
        user = None
        if isinstance(event, (Message, CallbackQuery)) and event.from_user:
            user = event.from_user
        
        if not user:
            return await handler(event, data)
        
        async with db.session() as session:
            user_repo = UserRepository(session)
            db_user, is_new = await user_repo.get_or_create(
                user_id=user.id,
                username=user.username,
                first_name=user.first_name,
                last_name=user.last_name,
            )
            
            if db_user.is_banned:
                if isinstance(event, CallbackQuery):
                    await event.answer("⛔ شما بن شده‌اید!", show_alert=True)
                elif isinstance(event, Message):
                    await event.answer("⛔ شما از استفاده از ربات محروم شده‌اید!")
                return
            
            data["db_user"] = db_user
            data["is_new_user"] = is_new
        
        return await handler(event, data)


class ChannelMiddleware(BaseMiddleware):
    def __init__(self, bot):
        self.bot = bot
    
    async def __call__(self, handler: Callable, event: TelegramObject, data: Dict[str, Any]) -> Any:
        user_id = None
        if isinstance(event, (Message, CallbackQuery)) and event.from_user:
            user_id = event.from_user.id
        
        if not user_id or user_id in settings.ADMIN_IDS:
            data["is_member"] = True
            return await handler(event, data)
        
        # چک عضویت
        try:
            member = await self.bot.get_chat_member(settings.CHANNEL_ID, user_id)
            is_member = member.status in ["member", "administrator", "creator"]
        except:
            is_member = True
        
        data["is_member"] = is_member
        
        if not is_member:
            if isinstance(event, CallbackQuery) and event.data == "check_membership":
                return await handler(event, data)
            
            text = f"⚠️ برای استفاده از ربات ابتدا در کانال عضو شوید:\n\n{settings.CHANNEL_URL}"
            keyboard = UserKeyboards.join_channel()
            
            if isinstance(event, CallbackQuery):
                await event.answer("⚠️ ابتدا در کانال عضو شوید!", show_alert=True)
            elif isinstance(event, Message):
                await event.answer(text, reply_markup=keyboard)
            return
        
        return await handler(event, data)
