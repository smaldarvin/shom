from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

from app.core.config import settings, COUNTRIES, SERVICES
from app.core.logger import log
from app.bot.keyboards.user_kb import UserKeyboards
from app.bot.states.user_states import PurchaseStates
from app.database.base import db
from app.database.models import User, OrderStatus
from app.database.repositories.user import UserRepository
from app.database.repositories.order import OrderRepository
from app.services.sms_api import sms_api
from app.services.notification import notification

router = Router(name="purchase")


@router.message(F.text == "🛒 خرید شماره")
@router.message(Command("buy"))
async def start_purchase(message: Message, state: FSMContext):
    await state.set_state(PurchaseStates.selecting_country)
    await message.answer("🌍 <b>کشور را انتخاب کنید:</b>", reply_markup=UserKeyboards.countries())


@router.callback_query(F.data == "select_country")
async def select_country(callback: CallbackQuery, state: FSMContext):
    await state.set_state(PurchaseStates.selecting_country)
    await callback.message.edit_text("🌍 <b>کشور را انتخاب کنید:</b>", reply_markup=UserKeyboards.countries())


@router.callback_query(F.data.startswith("country:"))
async def country_selected(callback: CallbackQuery, state: FSMContext):
    country_code = callback.data.split(":")[1]
    country_info = COUNTRIES.get(country_code)
    
    if not country_info:
        await callback.answer("❌ کشور نامعتبر!")
        return
    
    await state.update_data(country_code=country_code)
    await state.set_state(PurchaseStates.selecting_service)
    
    await callback.message.edit_text(
        f"📱 <b>سرویس را انتخاب کنید</b>\n\n🌍 کشور: {country_info['name']}",
        reply_markup=UserKeyboards.services(country_code)
    )


@router.callback_query(F.data.startswith("service:"))
async def service_selected(callback: CallbackQuery, state: FSMContext, db_user: User):
    parts = callback.data.split(":")
    country_code = parts[1]
    service_code = parts[2]
    
    price_result = await sms_api.get_best_price(country_code, service_code)
    
    if not price_result:
        await callback.answer("❌ این سرویس موجود نیست!", show_alert=True)
        return
    
    price_info, provider = price_result
    
    if not price_info.available:
        await callback.answer("❌ شماره‌ای موجود نیست!", show_alert=True)
        return
    
    await state.update_data(country_code=country_code, service_code=service_code, price=price_info.price, cost=price_info.cost, provider=provider)
    await state.set_state(PurchaseStates.confirming_purchase)
    
    country_name = COUNTRIES.get(country_code, {}).get("name", country_code)
    service_name = SERVICES.get(service_code, {}).get("name", service_code)
    
    text = f"""
🛒 <b>تایید خرید</b>

🌍 کشور: {country_name}
📱 سرویس: {service_name}
💰 قیمت: <b>{price_info.price:,}</b> تومان
💳 موجودی: <b>{db_user.balance:,}</b> تومان

⚠️ حداکثر {settings.SMS_TIMEOUT_MINUTES} دقیقه برای دریافت کد

✅ تایید می‌کنید؟
"""
    await callback.message.edit_text(text, reply_markup=UserKeyboards.confirm_purchase(country_code, service_code, price_info.price))


@router.callback_query(F.data.startswith("buy:"))
async def process_purchase(callback: CallbackQuery, state: FSMContext, db_user: User):
    parts = callback.data.split(":")
    country_code = parts[1]
    service_code = parts[2]
    
    data = await state.get_data()
    price = data.get("price", 0)
    cost = data.get("cost", 0)
    provider = data.get("provider")
    
    if db_user.balance < price:
        await callback.message.edit_text(
            f"❌ <b>موجودی ناکافی!</b>\n\n💰 موجودی: {db_user.balance:,}\n💵 نیاز: {price:,}",
            reply_markup=UserKeyboards.charge_amounts()
        )
        return
    
    async with db.session() as session:
        order_repo = OrderRepository(session)
        pending_count = await order_repo.get_pending_count(db_user.id)
        if pending_count >= settings.MAX_PENDING_ORDERS:
            await callback.answer(f"❌ شما {pending_count} سفارش فعال دارید!", show_alert=True)
            return
    
    await callback.answer("⏳ در حال خرید...")
    
    result = await sms_api.get_number(country_code, service_code, provider)
    
    if not result.success:
        await callback.message.edit_text(f"❌ <b>خطا:</b> {result.error}", reply_markup=UserKeyboards.countries())
        return
    
    async with db.session() as session:
        user_repo = UserRepository(session)
        order_repo = OrderRepository(session)
        
        await user_repo.update_balance(db_user.id, price, "subtract")
        
        order = await order_repo.create(
            user_id=db_user.id,
            external_id=result.order_id,
            phone_number=result.phone_number,
            country_code=country_code,
            service_code=service_code,
            price=price,
            cost=result.cost or cost,
            api_source=result.api_source,
        )
    
    await state.set_state(PurchaseStates.waiting_sms)
    await state.update_data(order_id=order.id, external_id=result.order_id)
    
    text = f"""
✅ <b>شماره خریداری شد!</b>

📱 شماره:
<code>{result.phone_number}</code>

⏱ زمان: <b>{settings.SMS_TIMEOUT_MINUTES} دقیقه</b>

📝 شماره را کپی کنید و در اپلیکیشن وارد کنید.
"""
    await callback.message.edit_text(text, reply_markup=UserKeyboards.waiting_sms(order.id, result.order_id))
    log.info(f"User {db_user.id} purchased {result.phone_number}")


@router.callback_query(F.data.startswith("check_sms:"))
async def check_sms(callback: CallbackQuery, db_user: User):
    order_id = int(callback.data.split(":")[1])
    
    async with db.session() as session:
        order_repo = OrderRepository(session)
        order = await order_repo.get_by_id(order_id)
        
        if not order or order.user_id != db_user.id:
            await callback.answer("❌ سفارش یافت نشد!")
            return
        
        if order.status != OrderStatus.PENDING:
            await callback.answer("❌ این سفارش دیگر فعال نیست!")
            return
        
        result = await sms_api.get_sms(order.external_id, order.api_source)
        
        if result.success and result.code:
            await order_repo.complete_order(order_id, result.code)
            
            user_repo = UserRepository(session)
            await user_repo.update_stats(db_user.id, spent=order.price, orders=1)
            
            text = f"""
🎉 <b>کد دریافت شد!</b>

📱 شماره: <code>{order.phone_number}</code>
🔐 کد: <code>{result.code}</code>

✅ خرید با موفقیت تکمیل شد!
"""
            await callback.message.edit_text(text, reply_markup=UserKeyboards.sms_received(order_id))
            log.info(f"SMS received for order {order_id}: {result.code}")
        elif result.status == "waiting":
            await callback.answer("⏳ هنوز کدی نرسیده. صبر کنید...")
        else:
            await callback.answer(f"⚠️ {result.status}")


@router.callback_query(F.data.startswith("cancel_order:"))
async def cancel_order(callback: CallbackQuery, db_user: User):
    order_id = int(callback.data.split(":")[1])
    
    async with db.session() as session:
        order_repo = OrderRepository(session)
        user_repo = UserRepository(session)
        
        order = await order_repo.get_by_id(order_id)
        
        if not order or order.user_id != db_user.id:
            await callback.answer("❌ سفارش یافت نشد!")
            return
        
        if order.status != OrderStatus.PENDING:
            await callback.answer("❌ فقط سفارشات فعال قابل لغو هستند!")
            return
        
        cancelled = await sms_api.cancel_order(order.external_id, order.api_source)
        
        if not cancelled:
            await callback.answer("❌ خطا در لغو!", show_alert=True)
            return
        
        await order_repo.cancel_order(order_id)
        new_balance = await user_repo.update_balance(db_user.id, order.price, "add")
        
        await callback.message.edit_text(
            f"✅ سفارش لغو شد!\n💰 {order.price:,} تومان برگشت داده شد.\n💳 موجودی: {new_balance:,} تومان",
            reply_markup=UserKeyboards.sms_received(order_id)
        )
        log.info(f"Order {order_id} cancelled")


@router.callback_query(F.data.startswith("new_number:"))
async def new_number(callback: CallbackQuery, db_user: User, state: FSMContext):
    order_id = int(callback.data.split(":")[1])
    
    async with db.session() as session:
        order_repo = OrderRepository(session)
        order = await order_repo.get_by_id(order_id)
        
        if not order or order.user_id != db_user.id or order.status != OrderStatus.PENDING:
            await callback.answer("❌ خطا!")
            return
        
        await sms_api.cancel_order(order.external_id, order.api_source)
        await order_repo.cancel_order(order_id)
        
        result = await sms_api.get_number(order.country_code, order.service_code)
        
        if not result.success:
            user_repo = UserRepository(session)
            await user_repo.update_balance(db_user.id, order.price, "add")
            await callback.message.edit_text("❌ شماره موجود نیست. وجه برگشت داده شد.", reply_markup=UserKeyboards.countries())
            return
        
        new_order = await order_repo.create(
            user_id=db_user.id,
            external_id=result.order_id,
            phone_number=result.phone_number,
            country_code=order.country_code,
            service_code=order.service_code,
            price=order.price,
            cost=result.cost or order.cost,
            api_source=result.api_source,
        )
    
    await state.update_data(order_id=new_order.id, external_id=result.order_id)
    
    text = f"""
✅ <b>شماره جدید!</b>

📱 شماره:
<code>{result.phone_number}</code>

⏱ زمان: <b>{settings.SMS_TIMEOUT_MINUTES} دقیقه</b>
"""
    await callback.message.edit_text(text, reply_markup=UserKeyboards.waiting_sms(new_order.id, result.order_id))
    await callback.answer("✅ شماره جدید!")


@router.callback_query(F.data == "cancel_purchase")
async def cancel_purchase(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("❌ خرید لغو شد.", reply_markup=UserKeyboards.countries())
