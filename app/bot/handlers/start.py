from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext

from app.core.config import settings, MESSAGES
from app.bot.keyboards.user_kb import UserKeyboards
from app.database.models import User

router = Router(name="start")


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, db_user: User, is_member: bool):
    await state.clear()
    
    if not is_member:
        await message.answer(
            MESSAGES["not_joined"].format(channel=settings.CHANNEL_URL),
            reply_markup=UserKeyboards.join_channel()
        )
        return
    
    await message.answer(MESSAGES["start"], reply_markup=UserKeyboards.main_menu())


@router.callback_query(F.data == "check_membership")
async def check_membership(callback: CallbackQuery, is_member: bool):
    if is_member:
        await callback.answer("✅ عضویت تایید شد!")
        await callback.message.delete()
        await callback.message.answer(MESSAGES["start"], reply_markup=UserKeyboards.main_menu())
    else:
        await callback.answer("❌ هنوز عضو نشدید!", show_alert=True)


@router.callback_query(F.data == "back_to_main")
async def back_to_main(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.delete()
    await callback.message.answer(MESSAGES["start"], reply_markup=UserKeyboards.main_menu())


@router.message(Command("help"))
async def cmd_help(message: Message):
    text = """
❓ <b>راهنما</b>

🛒 <b>خرید شماره:</b>
۱. روی «خرید شماره» کلیک کنید
۲. کشور را انتخاب کنید
۳. سرویس را انتخاب کنید
۴. خرید را تایید کنید
۵. منتظر کد بمانید

💰 <b>شارژ حساب:</b>
از بخش «شارژ حساب» استفاده کنید

⚠️ حداکثر ۲۰ دقیقه برای دریافت کد
"""
    await message.answer(text, reply_markup=UserKeyboards.main_menu())
