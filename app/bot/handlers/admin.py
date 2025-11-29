from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from datetime import datetime

from app.core.config import settings
from app.bot.keyboards.admin_kb import AdminKeyboards
from app.bot.keyboards.user_kb import UserKeyboards
from app.bot.filters.admin import IsAdmin
from app.bot.states.user_states import AdminStates
from app.database.base import db
from app.database.models import User
from app.database.repositories.user import UserRepository
from app.database.repositories.order import OrderRepository
from app.services.sms_api import sms_api
from app.core.logger import log

router = Router(name="admin")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.message(Command("admin"))
async def admin_panel(message: Message):
    async with db.session() as session:
        user_repo = UserRepository(session)
        order_repo = OrderRepository(session)
        users_count = await user_repo.get_count()
        stats = await order_repo.get_statistics()
    
    text = f"""
👑 <b>پنل ادمین</b>

🤖 وضعیت: <code>فعال ✅</code>

📊 <b>آمار:</b>
├ 👥 کاربران: <code>{users_count:,}</code>
├ 📦 سفارشات: <code>{stats['total']:,}</code>
├ ✅ موفق: <code>{stats['completed']:,}</code>
└ 💰 درآمد: <code>{stats['total_income']:,}</code> تومان
"""
    await message.answer(text, reply_markup=AdminKeyboards.main_menu())


@router.message(F.text == "🔙 پنل کاربری")
async def back_to_user(message: Message):
    from app.core.config import MESSAGES
    await message.answer(MESSAGES["start"], reply_markup=UserKeyboards.main_menu())


@router.message(F.text == "📊 آمار")
async def show_stats(message: Message):
    async with db.session() as session:
        user_repo = UserRepository(session)
        order_repo = OrderRepository(session)
        
        users_count = await user_repo.get_count()
        today_users = await user_repo.get_today_count()
        stats = await order_repo.get_statistics()
        today_stats = await order_repo.get_today_statistics()
    
    text = f"""
📊 <b>آمار ربات</b>

👥 <b>کاربران:</b>
├ 📊 کل: <code>{users_count:,}</code>
└ 🆕 امروز: <code>{today_users:,}</code>

📦 <b>سفارشات:</b>
├ 📊 کل: <code>{stats['total']:,}</code>
├ ✅ موفق: <code>{stats['completed']:,}</code>
├ ❌ لغو: <code>{stats['cancelled']:,}</code>
├ ⏳ در انتظار: <code>{stats['pending']:,}</code>
└ 📈 نرخ موفقیت: <code>{stats['success_rate']:.1f}%</code>

💰 <b>مالی:</b>
├ 💵 درآمد: <code>{stats['total_income']:,}</code> تومان
├ 💸 هزینه: <code>{stats['total_cost']:,}</code> تومان
└ 📈 سود: <code>{stats['total_profit']:,}</code> تومان

📅 <b>امروز:</b>
├ 📦 سفارشات: <code>{today_stats['total']:,}</code>
├ ✅ موفق: <code>{today_stats['completed']:,}</code>
└ 💰 درآمد: <code>{today_stats['total_income']:,}</code> تومان
"""
    await message.answer(text, reply_markup=AdminKeyboards.statistics())


@router.message(F.text == "👥 کاربران")
async def users_menu(message: Message):
    async with db.session() as session:
        user_repo = UserRepository(session)
        count = await user_repo.get_count()
    
    await message.answer(f"👥 <b>مدیریت کاربران</b>\n\n📊 تعداد: <code>{count:,}</code>", reply_markup=AdminKeyboards.users_menu())


@router.callback_query(F.data == "admin:search_user")
async def search_user(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AdminStates.searching_user)
    await callback.message.edit_text("🔍 <b>جستجوی کاربر</b>\n\n👇 آیدی عددی کاربر را وارد کنید:")


@router.message(AdminStates.searching_user)
async def process_search(message: Message, state: FSMContext):
    query = message.text.strip()
    await state.clear()
    
    async with db.session() as session:
        user_repo = UserRepository(session)
        users = await user_repo.search(query)
    
    if not users:
        await message.answer("❌ کاربری یافت نشد!", reply_markup=AdminKeyboards.users_menu())
        return
    
    user = users[0]
    text = f"""
👤 <b>اطلاعات کاربر</b>

🆔 آیدی: <code>{user.id}</code>
👤 نام: {user.full_name}
🔗 یوزرنیم: @{user.username or 'ندارد'}
📊 وضعیت: {'🔴 بن' if user.is_banned else '🟢 فعال'}

💰 موجودی: <code>{user.balance:,}</code> تومان
💳 کل خرید: <code>{user.total_spent:,}</code> تومان
📦 سفارشات: <code>{user.total_orders}</code>
📅 عضویت: {user.created_at.strftime('%Y/%m/%d')}
"""
    await message.answer(text, reply_markup=AdminKeyboards.user_detail(user.id, user.is_banned))


@router.callback_query(F.data == "admin:list_users")
async def list_users(callback: CallbackQuery):
    async with db.session() as session:
        user_repo = UserRepository(session)
        users = await user_repo.get_all(limit=20)
    
    text = "👥 <b>آخرین کاربران:</b>\n\n"
    for user in users:
        status = "🔴" if user.is_banned else "🟢"
        text += f"{status} <code>{user.id}</code> - {user.full_name} - {user.balance:,}ت\n"
    
    await callback.message.edit_text(text, reply_markup=AdminKeyboards.users_menu())


@router.callback_query(F.data.startswith("admin:charge:"))
async def charge_user_start(callback: CallbackQuery, state: FSMContext):
    user_id = int(callback.data.split(":")[2])
    await state.set_state(AdminStates.entering_charge_amount)
    await state.update_data(target_user_id=user_id)
    await callback.message.edit_text(f"💰 <b>شارژ کاربر {user_id}</b>\n\n👇 مبلغ را وارد کنید:")


@router.message(AdminStates.entering_charge_amount)
async def process_charge(message: Message, state: FSMContext):
    try:
        amount = int(message.text.replace(",", ""))
        data = await state.get_data()
        user_id = data.get("target_user_id")
        await state.clear()
        
        async with db.session() as session:
            user_repo = UserRepository(session)
            new_balance = await user_repo.update_balance(user_id, amount, "add")
        
        if new_balance is not None:
            await message.answer(f"✅ شارژ شد!\n💰 مبلغ: {amount:,}\n💳 موجودی جدید: {new_balance:,}")
            
            try:
                await message.bot.send_message(user_id, f"🎉 حساب شما <b>{amount:,}</b> تومان شارژ شد!\n💳 موجودی: <b>{new_balance:,}</b> تومان")
            except:
                pass
            
            log.info(f"Admin charged user {user_id}: {amount}")
        else:
            await message.answer("❌ خطا!")
    except ValueError:
        await message.answer("⚠️ فقط عدد وارد کنید.")


@router.callback_query(F.data.startswith("admin:ban:"))
async def ban_user(callback: CallbackQuery):
    user_id = int(callback.data.split(":")[2])
    
    async with db.session() as session:
        user_repo = UserRepository(session)
        await user_repo.ban(user_id, "توسط ادمین")
    
    await callback.answer("✅ کاربر بن شد!")
    await callback.message.edit_reply_markup(reply_markup=AdminKeyboards.user_detail(user_id, True))
    log.info(f"User {user_id} banned")


@router.callback_query(F.data.startswith("admin:unban:"))
async def unban_user(callback: CallbackQuery):
    user_id = int(callback.data.split(":")[2])
    
    async with db.session() as session:
        user_repo = UserRepository(session)
        await user_repo.unban(user_id)
    
    await callback.answer("✅ آنبن شد!")
    await callback.message.edit_reply_markup(reply_markup=AdminKeyboards.user_detail(user_id, False))
    log.info(f"User {user_id} unbanned")


@router.callback_query(F.data == "admin:users_menu")
async def users_menu_callback(callback: CallbackQuery):
    await callback.message.edit_text("👥 <b>مدیریت کاربران</b>", reply_markup=AdminKeyboards.users_menu())


@router.message(F.text == "💰 مالی")
async def financial_menu(message: Message):
    async with db.session() as session:
        order_repo = OrderRepository(session)
        stats = await order_repo.get_statistics()
    
    balances = await sms_api.get_all_balances()
    api_text = ""
    for name, balance in balances.items():
        status = "🟢" if balance > 10000 else "🟡" if balance > 0 else "🔴"
        api_text += f"├ {status} {name}: {balance:,.0f}ت\n"
    
    text = f"""
💰 <b>گزارش مالی</b>

💵 درآمد کل: <code>{stats['total_income']:,}</code> تومان
💸 هزینه: <code>{stats['total_cost']:,}</code> تومان
📈 سود: <code>{stats['total_profit']:,}</code> تومان

🔌 <b>موجودی API:</b>
{api_text}
"""
    await message.answer(text, reply_markup=AdminKeyboards.financial())


@router.callback_query(F.data == "finance:api_balance")
async def api_balance(callback: CallbackQuery):
    await callback.answer("🔄 در حال دریافت...")
    balances = await sms_api.get_all_balances()
    
    text = "🔌 <b>موجودی API:</b>\n\n"
    for name, balance in balances.items():
        status = "🟢" if balance > 10000 else "🟡" if balance > 0 else "🔴"
        text += f"{status} <b>{name}:</b> {balance:,.0f} تومان\n"
    
    await callback.message.edit_text(text, reply_markup=AdminKeyboards.back("finance:menu"))


@router.message(F.text == "📦 سفارشات")
async def orders_menu(message: Message):
    async with db.session() as session:
        order_repo = OrderRepository(session)
        stats = await order_repo.get_statistics()
    
    text = f"""
📦 <b>سفارشات</b>

├ 📊 کل: <code>{stats['total']:,}</code>
├ ✅ موفق: <code>{stats['completed']:,}</code>
├ ❌ لغو: <code>{stats['cancelled']:,}</code>
└ ⏳ در انتظار: <code>{stats['pending']:,}</code>
"""
    await message.answer(text)


@router.message(F.text == "📢 ارسال همگانی")
async def broadcast_menu(message: Message):
    async with db.session() as session:
        user_repo = UserRepository(session)
        count = await user_repo.get_count()
    
    text = f"📢 <b>ارسال همگانی</b>\n\n👥 تعداد: <code>{count:,}</code>\n\n👇 نوع پیام:"
    await message.answer(text, reply_markup=AdminKeyboards.broadcast())


@router.callback_query(F.data == "broadcast:text")
async def broadcast_text_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AdminStates.broadcast_text)
    await callback.message.edit_text("📝 <b>ارسال همگانی</b>\n\n👇 متن پیام را بنویسید:")


@router.message(AdminStates.broadcast_text)
async def process_broadcast_text(message: Message, state: FSMContext):
    await state.update_data(broadcast_message=message.text)
    await state.set_state(AdminStates.broadcast_confirm)
    
    async with db.session() as session:
        user_repo = UserRepository(session)
        count = await user_repo.get_count()
    
    text = f"📢 <b>تایید ارسال</b>\n\n👥 به <code>{count:,}</code> نفر\n\n📝 پیام:\n{message.text[:200]}..."
    await message.answer(text, reply_markup=AdminKeyboards.broadcast_confirm(count))


@router.callback_query(F.data == "broadcast:confirm", AdminStates.broadcast_confirm)
async def confirm_broadcast(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    message_text = data.get("broadcast_message", "")
    await state.clear()
    
    await callback.message.edit_text("📤 در حال ارسال...")
    
    async with db.session() as session:
        user_repo = UserRepository(session)
        users = await user_repo.get_all(limit=10000)
    
    success = 0
    failed = 0
    
    for user in users:
        try:
            await callback.bot.send_message(user.id, message_text)
            success += 1
        except:
            failed += 1
    
    await callback.message.edit_text(f"✅ <b>ارسال تمام شد!</b>\n\n📤 موفق: <code>{success:,}</code>\n❌ ناموفق: <code>{failed:,}</code>")
    log.info(f"Broadcast: {success} success, {failed} failed")


@router.callback_query(F.data == "broadcast:cancel")
async def cancel_broadcast(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("❌ لغو شد.")


@router.message(F.text == "⚙️ تنظیمات")
async def settings_menu(message: Message):
    text = f"""
⚙️ <b>تنظیمات</b>

💹 درصد سود: <code>{settings.PROFIT_PERCENT}%</code>
💰 حداقل شارژ: <code>{settings.MIN_CHARGE_AMOUNT:,}</code> تومان
📢 کانال: <code>{settings.CHANNEL_ID}</code>
"""
    await message.answer(text)


# تایید/رد پرداخت کارتی
@router.callback_query(F.data.startswith("approve_payment:"))
async def approve_payment(callback: CallbackQuery):
    parts = callback.data.split(":")
    user_id = int(parts[1])
    amount = int(parts[2])
    
    async with db.session() as session:
        user_repo = UserRepository(session)
        new_balance = await user_repo.update_balance(user_id, amount, "add")
    
    await callback.message.edit_caption(f"✅ <b>تایید شد!</b>\n\n👤 کاربر: {user_id}\n💰 مبلغ: {amount:,}")
    
    try:
        await callback.bot.send_message(user_id, f"✅ پرداخت تایید شد!\n💰 مبلغ: {amount:,} تومان\n💳 موجودی: {new_balance:,} تومان")
    except:
        pass
    
    log.info(f"Payment approved: user {user_id}, amount {amount}")


@router.callback_query(F.data.startswith("reject_payment:"))
async def reject_payment(callback: CallbackQuery):
    user_id = int(callback.data.split(":")[1])
    
    await callback.message.edit_caption(f"❌ <b>رد شد!</b>\n\n👤 کاربر: {user_id}")
    
    try:
        await callback.bot.send_message(user_id, "❌ پرداخت شما تایید نشد. لطفاً با پشتیبانی تماس بگیرید.")
    except:
        pass
    
    log.info(f"Payment rejected: user {user_id}")