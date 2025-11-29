#!/usr/bin/env python3
import asyncio
import sys
from datetime import datetime

from app.core.config import settings
from app.core.logger import log
from app.database.base import db
from app.services.cache import cache
from app.services.sms_api import sms_api
from app.services.notification import init_notification
from app.bot.loader import create_bot, create_dispatcher, setup_bot
from app.bot.handlers import setup_routers
from app.bot.middlewares.throttling import ThrottlingMiddleware
from app.bot.middlewares.auth import AuthMiddleware, ChannelMiddleware


async def main():
    """تابع اصلی"""
    
    print("""
╔═══════════════════════════════════════════════════════╗
║                                                       ║
║     🤖 Virtual Number Sell Bot                        ║
║     📱 Version 3.0                                    ║
║     ⚡ Aiogram 3.x + PostgreSQL + Redis               ║
║                                                       ║
╚═══════════════════════════════════════════════════════╝
    """)
    
    log.info("🚀 Starting bot...")
    
    # اتصال به دیتابیس
    try:
        await db.connect()
    except Exception as e:
        log.error(f"Database error: {e}")
    
    # اتصال به Redis
    try:
        await cache.connect()
    except Exception as e:
        log.warning(f"Redis error: {e}")
    
    # راه‌اندازی API
    try:
        await sms_api.initialize()
    except Exception as e:
        log.warning(f"SMS API error: {e}")
    
    # ساخت ربات
    bot = await create_bot()
    dp = await create_dispatcher()
    
    # نوتیفیکیشن
    init_notification(bot)
    
    # تنظیمات ربات
    await setup_bot(bot)
    
    # میدلورها
    dp.message.middleware(ThrottlingMiddleware())
    dp.callback_query.middleware(ThrottlingMiddleware())
    dp.message.middleware(AuthMiddleware())
    dp.callback_query.middleware(AuthMiddleware())
    dp.message.middleware(ChannelMiddleware(bot))
    dp.callback_query.middleware(ChannelMiddleware(bot))
    
    # هندلرها
    router = setup_routers()
    dp.include_router(router)
    
    # اطلاع به ادمین
    for admin_id in settings.ADMIN_IDS:
        try:
            await bot.send_message(
                admin_id,
                f"🟢 <b>ربات روشن شد!</b>\n\n⏰ {datetime.now().strftime('%Y/%m/%d %H:%M')}"
            )
        except Exception as e:
            log.warning(f"Could not notify admin {admin_id}: {e}")
    
    log.info("✅ Bot started successfully!")
    log.info("🤖 Starting polling...")
    
    # شروع polling
    try:
        await dp.start_polling(bot, drop_pending_updates=True)
    finally:
        log.info("🔴 Shutting down...")
        
        for admin_id in settings.ADMIN_IDS:
            try:
                await bot.send_message(admin_id, "🔴 ربات خاموش شد!")
            except:
                pass
        
        await bot.session.close()
        await sms_api.close()
        await cache.disconnect()
        await db.disconnect()
        
        log.info("👋 Bot stopped!")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("Stopped by user")
    except Exception as e:
        log.error(f"Fatal error: {e}")
        sys.exit(1)