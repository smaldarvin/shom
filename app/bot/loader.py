from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties

from app.core.config import settings
from app.core.logger import log


async def create_bot() -> Bot:
    bot = Bot(
        token=settings.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    return bot


async def create_dispatcher() -> Dispatcher:
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    return dp


async def setup_bot(bot: Bot):
    from aiogram.types import BotCommand
    
    commands = [
        BotCommand(command="start", description="🚀 شروع"),
        BotCommand(command="help", description="❓ راهنما"),
        BotCommand(command="profile", description="👤 پروفایل"),
        BotCommand(command="buy", description="🛒 خرید شماره"),
        BotCommand(command="charge", description="💰 شارژ"),
        BotCommand(command="admin", description="👑 پنل ادمین"),
    ]
    
    await bot.set_my_commands(commands)
    log.info("✅ Bot commands set")
