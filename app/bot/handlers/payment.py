from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

from app.core.config import settings
from app.bot.keyboards.user_kb import UserKeyboards
from app.bot.states.user_states import UserStates
from app.database.models import User

router = Router(name="payment")


@router.message(F.text == "💰 شارژ حساب")
@router.message(Command("charge"))
async def charge_menu(message: Message, db_user: User):
    text = f"""
💰 <b>شارژ حساب</b>

💳 موجودی: <b>{db_user.balance:,}</b> تومان

👇 مبلغ را انتخاب کنید:

💡 حداقل: {settings.MIN_CHARGE_AMOUNT:,} تومان
"""
    await message.answer(text, reply_markup=UserKeyboards.charge_amounts())


@router.callback_query(F.data == "charge_menu")
async def charge_menu_callback(callback: CallbackQuery, db_user: User):
    text = f"""
💰 <b>شارژ حساب</b>

💳 موجودی: <b>{db_user.balance:,}</b> تومان

👇 مبلغ را انتخاب کنید:
"""
    await callback.message.edit_text(text, reply_markup=UserKeyboards.charge_amounts())


@router.callback_query(F.data.startswith("charge_amount:"))
async def select_amount(callback: CallbackQuery, state: FSMContext):
    amount = int(callback.data.split(":")[1])
    await state.update_data(charge_amount=amount)
    
    await callback.message.edit_text(
        f"💰 مبلغ: <b>{amount:,}</b> تومان\n\n👇 روش پرداخت:",
        reply_markup=UserKeyboards.payment_methods(amount)
    )


@router.callback_query(F.data == "charge_custom")
async def custom_amount(callback: CallbackQuery, state: FSMContext):
    await state.set_state(UserStates.entering_custom_amount)
    await callback.message.edit_text(
        f"💎 <b>مبلغ دلخواه</b>\n\n💰 حداقل: {settings.MIN_CHARGE_AMOUNT:,} تومان\n\n👇 مبلغ را وارد کنید:",
        reply_markup=UserKeyboards.cancel()
    )


@router.message(UserStates.entering_custom_amount)
async def process_custom_amount(message: Message, state: FSMContext):
    try:
        amount = int(message.text.replace(",", "").replace("،", ""))
        if amount < settings.MIN_CHARGE_AMOUNT:
            await message.answer(f"⚠️ حداقل {settings.MIN_CHARGE_AMOUNT:,} تومان")
            return
        
        await state.update_data(charge_amount=amount)
        await state.clear()
        
        await message.answer(
            f"💰 مبلغ: <b>{amount:,}</b> تومان\n\n👇 روش پرداخت:",
            reply_markup=UserKeyboards.payment_methods(amount)
        )
    except ValueError:
        await message.answer("⚠️ فقط عدد وارد کنید.")


@router.callback_query(F.data.startswith("pay:card:"))
async def card_payment(callback: CallbackQuery, state: FSMContext):
    amount = int(callback.data.split(":")[2])
    await state.update_data(card_amount=amount)
    
    text = f"""
💳 <b>کارت به کارت</b>

💰 مبلغ: <code>{amount:,}</code> تومان

💳 شماره کارت:
<code>{settings.CARD_NUMBER}</code>

👤 به نام: <b>{settings.CARD_HOLDER}</b>

⚠️ دقیقاً همین مبلغ را واریز کنید.
پس از واریز، رسید را ارسال کنید.
"""
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📤 ارسال رسید", callback_data=f"send_receipt:{amount}")],
        [InlineKeyboardButton(text="🔙 انصراف", callback_data="charge_menu")]
    ])
    await callback.message.edit_text(text, reply_markup=keyboard)


@router.callback_query(F.data.startswith("send_receipt:"))
async def request_receipt(callback: CallbackQuery, state: FSMContext):
    amount = int(callback.data.split(":")[1])
    await state.set_state(UserStates.waiting_receipt)
    await state.update_data(receipt_amount=amount)
    
    await callback.message.edit_text(
        "📤 <b>ارسال رسید</b>\n\n👇 تصویر رسید را ارسال کنید:",
        reply_markup=UserKeyboards.cancel()
    )


@router.message(UserStates.waiting_receipt, F.photo)
async def process_receipt(message: Message, state: FSMContext, db_user: User):
    data = await state.get_data()
    amount = data.get("receipt_amount", 0)
    await state.clear()
    
    await message.answer(
        f"✅ <b>رسید دریافت شد!</b>\n\n💰 مبلغ: {amount:,} تومان\n\n⏳ پس از تایید ادمین، حساب شارژ می‌شود.",
        reply_markup=UserKeyboards.main_menu()
    )
    
    # ارسال به ادمین
    for admin_id in settings.ADMIN_IDS:
        try:
            from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [
                    InlineKeyboardButton(text="✅ تایید", callback_data=f"approve_payment:{db_user.id}:{amount}"),
                    InlineKeyboardButton(text="❌ رد", callback_data=f"reject_payment:{db_user.id}")
                ]
            ])
            await message.bot.send_photo(
                admin_id,
                message.photo[-1].file_id,
                caption=f"💳 <b>رسید جدید</b>\n\n👤 کاربر: <code>{db_user.id}</code>\n💰 مبلغ: {amount:,} تومان",
                reply_markup=keyboard
            )
        except:
            pass


@router.callback_query(F.data == "cancel_action")
async def cancel_action(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.delete()
    await callback.message.answer("❌ لغو شد.", reply_markup=UserKeyboards.main_menu())
