from aiogram.fsm.state import State, StatesGroup


class UserStates(StatesGroup):
    entering_custom_amount = State()
    waiting_receipt = State()
    entering_discount_code = State()
    writing_ticket = State()


class PurchaseStates(StatesGroup):
    selecting_country = State()
    selecting_service = State()
    confirming_purchase = State()
    waiting_sms = State()


class AdminStates(StatesGroup):
    searching_user = State()
    entering_charge_amount = State()
    broadcast_text = State()
    broadcast_confirm = State()
