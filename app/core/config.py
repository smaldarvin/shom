import os
from typing import List, Dict


class Settings:
    def __init__(self):
        # ربات
        self.BOT_TOKEN = os.getenv("BOT_TOKEN", "")
        self.ADMIN_IDS = self._parse_admin_ids(os.getenv("ADMIN_IDS", "247388420"))
        self.CHANNEL_ID = os.getenv("CHANNEL_ID", "@v_numbersell")
        self.CHANNEL_URL = os.getenv("CHANNEL_URL", "https://t.me/v_numbersell")
        
        # دیتابیس
        self.DATABASE_URL = os.getenv("DATABASE_URL", "")
        self.REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
        
        # پنل‌های SMS
        self.SMS_ACTIVATE_API_KEY = os.getenv("SMS_ACTIVATE_API_KEY", "")
        self.FIVE_SIM_API_KEY = os.getenv("FIVE_SIM_API_KEY", "")
        self.TIGER_API_KEY = os.getenv("TIGER_API_KEY", "")
        self.GETSMS_API_KEY = os.getenv("GETSMS_API_KEY", "")
        
        # نرخ ارز
        self.RUBLE_TO_TOMAN = int(os.getenv("RUBLE_TO_TOMAN", "1510"))
        self.DOLLAR_TO_TOMAN = int(os.getenv("DOLLAR_TO_TOMAN", "62000"))
        
        # تنظیمات قیمت
        self.PROFIT_PERCENT = int(os.getenv("PROFIT_PERCENT", "30"))
        self.MIN_CHARGE_AMOUNT = int(os.getenv("MIN_CHARGE_AMOUNT", "10000"))
        self.MAX_PENDING_ORDERS = int(os.getenv("MAX_PENDING_ORDERS", "5"))
        self.SMS_TIMEOUT_MINUTES = int(os.getenv("SMS_TIMEOUT_MINUTES", "20"))
        
        # درگاه پرداخت
        self.ZARINPAL_MERCHANT_ID = os.getenv("ZARINPAL_MERCHANT_ID", "")
        self.IDPAY_API_KEY = os.getenv("IDPAY_API_KEY", "")
        self.CARD_NUMBER = os.getenv("CARD_NUMBER", "")
        self.CARD_HOLDER = os.getenv("CARD_HOLDER", "")
        
        self.DEBUG = os.getenv("DEBUG", "false").lower() == "true"
    
    def _parse_admin_ids(self, value: str) -> List[int]:
        try:
            return [int(x.strip()) for x in value.split(",") if x.strip()]
        except:
            return [247388420]


settings = Settings()


# کشورها
COUNTRIES: Dict[str, dict] = {
    "0": {"name": "🇷🇺 روسیه", "code": "ru"},
    "6": {"name": "🇮🇩 اندونزی", "code": "id"},
    "60": {"name": "🇧🇩 بنگلادش", "code": "bd"},
    "10": {"name": "🇻🇳 ویتنام", "code": "vn"},
    "4": {"name": "🇵🇭 فیلیپین", "code": "ph"},
    "22": {"name": "🇮🇳 هند", "code": "in"},
    "1": {"name": "🇺🇦 اوکراین", "code": "ua"},
    "2": {"name": "🇰🇿 قزاقستان", "code": "kz"},
    "52": {"name": "🇹🇭 تایلند", "code": "th"},
    "62": {"name": "🇮🇷 ایران", "code": "ir"},
    "73": {"name": "🇹🇷 ترکیه", "code": "tr"},
    "86": {"name": "🇩🇪 آلمان", "code": "de"},
    "16": {"name": "🇬🇧 انگلیس", "code": "uk"},
    "78": {"name": "🇫🇷 فرانسه", "code": "fr"},
    "15": {"name": "🇵🇱 لهستان", "code": "pl"},
    "12": {"name": "🇺🇸 آمریکا", "code": "us"},
}


# سرویس‌ها
SERVICES: Dict[str, dict] = {
    "tg": {"name": "📱 تلگرام", "code": "tg"},
    "wa": {"name": "💬 واتساپ", "code": "wa"},
    "ig": {"name": "📷 اینستاگرام", "code": "ig"},
    "go": {"name": "🔍 گوگل/جیمیل", "code": "go"},
    "tw": {"name": "🐦 توییتر/X", "code": "tw"},
    "fb": {"name": "👥 فیسبوک", "code": "fb"},
    "ds": {"name": "🎮 دیسکورد", "code": "ds"},
    "tk": {"name": "🎵 تیک‌تاک", "code": "tk"},
    "vi": {"name": "📞 وایبر", "code": "vi"},
    "sp": {"name": "🎧 اسپاتیفای", "code": "sp"},
}


# پیام‌ها
MESSAGES = {
    "start": """
🌟 <b>به ربات شماره مجازی خوش آمدید!</b>

📱 ارائه شماره مجازی برای تمام پلتفرم‌ها
✅ تحویل آنی و دریافت خودکار کد
💰 قیمت مناسب و رقابتی
🔒 ضمانت دریافت کد

👇 از منوی زیر استفاده کنید:
""",
    "not_joined": """
⚠️ <b>برای استفاده از ربات ابتدا در کانال ما عضو شوید:</b>

📢 کانال: {channel}

✅ بعد از عضویت دکمه «عضو شدم» را بزنید.
""",
}