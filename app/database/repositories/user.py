from datetime import datetime
from typing import Optional, List, Tuple
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import User, Order, OrderStatus


class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def get_by_id(self, user_id: int) -> Optional[User]:
        result = await self.session.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()
    
    async def create(self, user_id: int, username: str = None, first_name: str = None, last_name: str = None) -> User:
        user = User(id=user_id, username=username, first_name=first_name, last_name=last_name)
        self.session.add(user)
        await self.session.flush()
        return user
    
    async def get_or_create(self, user_id: int, username: str = None, first_name: str = None, last_name: str = None) -> Tuple[User, bool]:
        user = await self.get_by_id(user_id)
        if user:
            user.username = username
            user.first_name = first_name
            user.last_name = last_name
            user.last_activity = datetime.utcnow()
            await self.session.flush()
            return user, False
        user = await self.create(user_id, username, first_name, last_name)
        return user, True
    
    async def update_balance(self, user_id: int, amount: int, operation: str = "add") -> Optional[int]:
        user = await self.get_by_id(user_id)
        if not user:
            return None
        if operation == "add":
            user.balance += amount
        elif operation == "subtract":
            if user.balance < amount:
                return None
            user.balance -= amount
        await self.session.flush()
        return user.balance
    
    async def ban(self, user_id: int, reason: str = None) -> bool:
        user = await self.get_by_id(user_id)
        if not user:
            return False
        user.is_banned = True
        user.ban_reason = reason
        await self.session.flush()
        return True
    
    async def unban(self, user_id: int) -> bool:
        user = await self.get_by_id(user_id)
        if not user:
            return False
        user.is_banned = False
        user.ban_reason = None
        await self.session.flush()
        return True
    
    async def get_all(self, limit: int = 100) -> List[User]:
        result = await self.session.execute(select(User).order_by(User.created_at.desc()).limit(limit))
        return list(result.scalars().all())
    
    async def get_count(self) -> int:
        result = await self.session.execute(select(func.count(User.id)))
        return result.scalar_one()
    
    async def get_today_count(self) -> int:
        today = datetime.utcnow().date()
        result = await self.session.execute(
            select(func.count(User.id)).where(func.date(User.created_at) == today)
        )
        return result.scalar_one()
    
    async def search(self, query: str) -> List[User]:
        if query.isdigit():
            user = await self.get_by_id(int(query))
            return [user] if user else []
        result = await self.session.execute(
            select(User).where(User.username.ilike(f"%{query}%")).limit(20)
        )
        return list(result.scalars().all())
    
    async def update_stats(self, user_id: int, spent: int = 0, orders: int = 0):
        user = await self.get_by_id(user_id)
        if user:
            user.total_spent += spent
            user.total_orders += orders
            await self.session.flush()
    
    async def get_user_stats(self, user_id: int) -> dict:
        user = await self.get_by_id(user_id)
        if not user:
            return {}
        return {
            "balance": user.balance,
            "total_spent": user.total_spent,
            "total_orders": user.total_orders,
        }
