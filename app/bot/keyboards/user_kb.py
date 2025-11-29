from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder

from app.core.config import settings, COUNTRIES, SERVICES


class UserKeyboards:
    @staticmethod
    def main_menu() -> ReplyKeyboardMarkup:
        builder = ReplyKeyboardBuilder()
        builder.row(KeyboardButton(text="🛒 خرید شماره"), KeyboardButton(text="👤 پروفایل"))
        builder.row(KeyboardButton(text="💰 شارژ حساب"), KeyboardButton(text="📦 سفارشات"))
        builder.row(KeyboardButton(text="📞 پشتیبانی"), KeyboardButton(text="📢 کانال ما"))
        return builder.as_markup(resize_keyboard=True)
    
    @staticmethod
    def join_channel() -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="📢 عضویت در کانال", url=settings.CHANNEL_URL))
        builder.row(InlineKeyboardButton(text="✅ عضو شدم", callback_data="check_membership"))
        return builder.as_markup()
    
    @staticmethod
    def countries(page: int = 0) -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        for code, info in COUNTRIES.items():
            builder.row(InlineKeyboardButton(text=info["name"], callback_data=f"country:{code}"))
        builder.row(InlineKeyboardButton(text="🔙 بازگشت", callback_data="back_to_main"))
        return builder.as_markup()
    
    @staticmethod
    def services(country_code: str) -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        for code, info in SERVICES.items():
            builder.row(InlineKeyboardButton(text=info["name"], callback_data=f"service:{country_code}:{code}"))
        builder.row(InlineKeyboardButton(text="🔙 بازگشت", callback_data="select_country"))
        return builder.as_markup()
    
    @staticmethod
    def confirm_purchase(country: str, service: str, price: int) -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text=f"✅ خرید ({price:,} تومان)", callback_data=f"buy:{country}:{service}"))
        builder.row(InlineKeyboardButton(text="❌ انصراف", callback_data="cancel_purchase"))
        return builder.as_markup()
    
    @staticmethod
    def waiting_sms(order_id: int, external_id: str) -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="🔄 بررسی کد", callback_data=f"check_sms:{order_id}"))
        builder.row(InlineKeyboardButton(text="🔁 شماره جدید", callback_data=f"new_number:{order_id}"))
        builder.row(InlineKeyboardButton(text="❌ لغو و بازگشت وجه", callback_data=f"cancel_order:{order_id}"))
        return builder.as_markup()
    
    @staticmethod
    def sms_received(order_id: int) -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="🛒 خرید مجدد", callback_data="select_country"))
        builder.row(InlineKeyboardButton(text="🏠 منوی اصلی", callback_data="back_to_main"))
        return builder.as_markup()
    
    @staticmethod
    def charge_amounts() -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        amounts = [10000, 20000, 50000, 100000, 200000, 500000]
        for i in range(0, len(amounts), 2):
            row = []
            for j in range(2):
                if i + j < len(amounts):
                    amount = amounts[i + j]
                    row.append(InlineKeyboardButton(text=f"💰 {amount:,}", callback_data=f"charge_amount:{amount}"))
            builder.row(*row)
        builder.row(InlineKeyboardButton(text="💎 مبلغ دلخواه", callback_data="charge_custom"))
        builder.row(InlineKeyboardButton(text="🔙 بازگشت", callback_data="back_to_main"))
        return builder.as_markup()
    
    @staticmethod
    def payment_methods(amount: int) -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        if settings.CARD_NUMBER:
            builder.row(InlineKeyboardButton(text="💵 کارت به کارت", callback_data=f"pay:card:{amount}"))
        builder.row(InlineKeyboardButton(text="🔙 بازگشت", callback_data="charge_menu"))
        return builder.as_markup()
    
    @staticmethod
    def profile() -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="💰 شارژ حساب", callback_data="charge_menu"))
        builder.row(InlineKeyboardButton(text="📦 سفارشات", callback_data="my_orders"))
        return builder.as_markup()
    
    @staticmethod
    def orders_list(orders: list) -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        status_emoji = {"pending": "⏳", "completed": "✅", "cancelled": "❌", "expired": "⌛"}
        for order in orders[:5]:
            emoji = status_emoji.get(order.status.value, "❓")
            builder.row(InlineKeyboardButton(text=f"{emoji} #{order.id} | {order.phone_number}", callback_data=f"order_detail:{order.id}"))
        builder.row(InlineKeyboardButton(text="🔙 بازگشت", callback_data="back_to_main"))
        return builder.as_markup()
    
    @staticmethod
    def cancel() -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="❌ انصراف", callback_data="cancel_action"))
        return builder.as_markup()
    
    @staticmethod
    def support() -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="📝 ارسال تیکت", callback_data="new_ticket"))
        builder.row(InlineKeyboardButton(text="❓ سوالات متداول", callback_data="faq"))
        builder.row(InlineKeyboardButton(text="🔙 بازگشت", callback_data="back_to_main"))
        return builder.as_markup()
