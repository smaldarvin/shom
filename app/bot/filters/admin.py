from aiogram.filters import BaseFilter
from aiogram.types import Message, CallbackQuery
from typing import Union

from app.core.config import settings


class IsAdmin(BaseFilter):
    async def __call__(self, event: Union[Message, CallbackQuery]) -> bool:
        user_id = event.from_user.id if event.from_user else None
        return user_id in settings.ADMIN_IDS if user_id else False
