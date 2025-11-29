from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command

from app.core.config import settings, COUNTRIES, SERVICES
from app.bot.keyboards.user_kb import UserKeyboards
from app.database.base import db
from app.database.models import User
from app.database.repositories.user import UserRepository
from app.database.repositories.order import OrderRepository

router = Router(name="user")


@router.message(F.text == "👤 پروفایل")
@router.message(Command("profile"))
async def show_profile(message: Message, db_user: User):
    async with db.session() as session:
        user_repo = UserRepository(session)
        stats = await user_repo.get_user_stats(db_user.id)
    
    text = f"""
👤 <b>پروفایل شما</b>

🆔 آیدی: <code>{db_user.id}</code>
👤 نام: {db_user.full_name}
💰 موجودی: <b>{db_user.balance:,}</b> تومان

📊 <b>آمار:</b>
├ 📦 سفارشات: {stats.get('total_orders', 0)}
└ 💰 کل خرید: {stats.get('total_spent', 0):,} تومان
"""
    await message.answer(text, reply_markup=UserKeyboards.profile())


@router.callback_query(F.data == "profile")
async def profile_callback(callback: CallbackQuery, db_user: User):
    async with db.session() as session:
        user_repo = UserRepository(session)
        stats = await user_repo.get_user_stats(db_user.id)
    
    text = f"""
👤 <b>پروفایل شما</b>

🆔 آیدی: <code>{db_user.id}</code>
👤 نام: {db_user.full_name}
💰 موجودی: <b>{db_user.balance:,}</b> تومان

📊 <b>آمار:</b>
├ 📦 سفارشات: {stats.get('total_orders', 0)}
└ 💰 کل خرید: {stats.get('total_spent', 0):,} تومان
"""
    await callback.message.edit_text(text, reply_markup=UserKeyboards.profile())


@router.message(F.text == "📦 سفارشات")
@router.message(Command("orders"))
async def show_orders(message: Message, db_user: User):
    async with db.session() as session:
        order_repo = OrderRepository(session)
        orders = await order_repo.get_user_orders(db_user.id, limit=10)
    
    if not orders:
        await message.answer("📭 شما هنوز سفارشی ندارید.", reply_markup=UserKeyboards.main_menu())
        return
    
    await message.answer("📦 <b>سفارشات شما:</b>", reply_markup=UserKeyboards.orders_list(orders))


@router.callback_query(F.data == "my_orders")
async def orders_callback(callback: CallbackQuery, db_user: User):
    async with db.session() as session:
        order_repo = OrderRepository(session)
        orders = await order_repo.get_user_orders(db_user.id, limit=10)
    
    if not orders:
        await callback.answer("📭 شما سفارشی ندارید!")
        return
    
    await callback.message.edit_text("📦 <b>سفارشات شما:</b>", reply_markup=UserKeyboards.orders_list(orders))


@router.message(F.text == "📢 کانال ما")
async def show_channel(message: Message):
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 عضویت", url=settings.CHANNEL_URL)]
    ])
    await message.answer(f"📢 کانال ما:\n{settings.CHANNEL_URL}", reply_markup=keyboard)


@router.message(F.text == "📞 پشتیبانی")
async def show_support(message: Message):
    await message.answer("📞 <b>پشتیبانی</b>\n\nیکی از گزینه‌ها را انتخاب کنید:", reply_markup=UserKeyboards.support())


@router.callback_query(F.data == "faq")
async def show_faq(callback: CallbackQuery):
    text = f"""
❓ <b>سوالات متداول</b>

🔸 شماره مجازی چیست؟
برای دریافت کد تایید استفاده می‌شود.

🔸 چقدر طول می‌کشد کد برسد؟
معمولاً ۱ تا ۵ دقیقه، حداکثر ۲۰ دقیقه.

🔸 اگر کد نرسید؟
سفارش را لغو کنید، وجه برمی‌گردد.

🔸 حداقل شارژ؟
{settings.MIN_CHARGE_AMOUNT:,} تومان
"""
    await callback.message.edit_text(text, reply_markup=UserKeyboards.support())
