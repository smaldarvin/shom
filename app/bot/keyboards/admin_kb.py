from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder


class AdminKeyboards:
    @staticmethod
    def main_menu() -> ReplyKeyboardMarkup:
        builder = ReplyKeyboardBuilder()
        builder.row(KeyboardButton(text="📊 آمار"), KeyboardButton(text="👥 کاربران"))
        builder.row(KeyboardButton(text="💰 مالی"), KeyboardButton(text="📦 سفارشات"))
        builder.row(KeyboardButton(text="📢 ارسال همگانی"), KeyboardButton(text="⚙️ تنظیمات"))
        builder.row(KeyboardButton(text="🔙 پنل کاربری"))
        return builder.as_markup(resize_keyboard=True)
    
    @staticmethod
    def statistics() -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="🔄 بروزرسانی", callback_data="stats:refresh"))
        return builder.as_markup()
    
    @staticmethod
    def users_menu() -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="🔍 جستجو", callback_data="admin:search_user"))
        builder.row(InlineKeyboardButton(text="👥 لیست کاربران", callback_data="admin:list_users"))
        return builder.as_markup()
    
    @staticmethod
    def user_detail(user_id: int, is_banned: bool = False) -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        builder.row(
            InlineKeyboardButton(text="💰 شارژ", callback_data=f"admin:charge:{user_id}"),
            InlineKeyboardButton(text="💸 کسر", callback_data=f"admin:deduct:{user_id}")
        )
        if is_banned:
            builder.row(InlineKeyboardButton(text="✅ آنبن", callback_data=f"admin:unban:{user_id}"))
        else:
            builder.row(InlineKeyboardButton(text="🚫 بن", callback_data=f"admin:ban:{user_id}"))
        builder.row(InlineKeyboardButton(text="📩 ارسال پیام", callback_data=f"admin:dm:{user_id}"))
        builder.row(InlineKeyboardButton(text="🔙 بازگشت", callback_data="admin:users_menu"))
        return builder.as_markup()
    
    @staticmethod
    def financial() -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="🔌 موجودی API", callback_data="finance:api_balance"))
        return builder.as_markup()
    
    @staticmethod
    def broadcast() -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="📝 متن", callback_data="broadcast:text"))
        return builder.as_markup()
    
    @staticmethod
    def broadcast_confirm(count: int) -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text=f"✅ ارسال به {count:,} نفر", callback_data="broadcast:confirm"))
        builder.row(InlineKeyboardButton(text="❌ انصراف", callback_data="broadcast:cancel"))
        return builder.as_markup()
    
    @staticmethod
    def back(callback: str = "admin:main") -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="🔙 بازگشت", callback_data=callback))
        return builder.as_markup()
