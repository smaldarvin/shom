from typing import Optional
from aiogram import Bot

from app.core.config import settings
from app.core.logger import log


class NotificationService:
    def __init__(self, bot: Bot):
        self.bot = bot
    
    async def send_to_user(self, user_id: int, text: str) -> bool:
        try:
            await self.bot.send_message(user_id, text)
            return True
        except:
            return False
    
    async def send_to_admins(self, text: str) -> int:
        success = 0
        for admin_id in settings.ADMIN_IDS:
            if await self.send_to_user(admin_id, text):
                success += 1
        return success
    
    async def notify_order_completed(self, user_id: int, phone: str, code: str):
        text = f"🎉 <b>کد دریافت شد!</b>\n\n📱 شماره: <code>{phone}</code>\n🔐 کد: <code>{code}</code>"
        await self.send_to_user(user_id, text)
    
    async def notify_new_order(self, user_id: int, order_id: int, phone: str, service: str, price: int):
        text = f"🆕 <b>سفارش جدید</b>\n\n👤 کاربر: <code>{user_id}</code>\n📦 #{order_id}\n📱 {phone}\n📲 {service}\n💰 {price:,} تومان"
        await self.send_to_admins(text)


notification: Optional[NotificationService] = None


def init_notification(bot: Bot) -> NotificationService:
    global notification
    notification = NotificationService(bot)
    return notification
