from datetime import datetime, timedelta
from typing import Optional, List
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Order, OrderStatus
from app.core.config import settings


class OrderRepository:
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def create(self, user_id: int, external_id: str, phone_number: str, country_code: str, service_code: str, price: int, cost: int, api_source: str) -> Order:
        order = Order(
            user_id=user_id,
            external_id=external_id,
            phone_number=phone_number,
            country_code=country_code,
            service_code=service_code,
            price=price,
            cost=cost,
            api_source=api_source,
            expires_at=datetime.utcnow() + timedelta(minutes=settings.SMS_TIMEOUT_MINUTES),
        )
        self.session.add(order)
        await self.session.flush()
        return order
    
    async def get_by_id(self, order_id: int) -> Optional[Order]:
        result = await self.session.execute(select(Order).where(Order.id == order_id))
        return result.scalar_one_or_none()
    
    async def get_by_external_id(self, external_id: str) -> Optional[Order]:
        result = await self.session.execute(select(Order).where(Order.external_id == external_id))
        return result.scalar_one_or_none()
    
    async def update_status(self, order_id: int, status: OrderStatus, sms_code: str = None) -> bool:
        order = await self.get_by_id(order_id)
        if not order:
            return False
        order.status = status
        if sms_code:
            order.sms_code = sms_code
        await self.session.flush()
        return True
    
    async def complete_order(self, order_id: int, sms_code: str) -> bool:
        return await self.update_status(order_id, OrderStatus.COMPLETED, sms_code)
    
    async def cancel_order(self, order_id: int) -> bool:
        return await self.update_status(order_id, OrderStatus.CANCELLED)
    
    async def expire_order(self, order_id: int) -> bool:
        return await self.update_status(order_id, OrderStatus.EXPIRED)
    
    async def get_user_orders(self, user_id: int, limit: int = 10) -> List[Order]:
        result = await self.session.execute(
            select(Order).where(Order.user_id == user_id).order_by(Order.created_at.desc()).limit(limit)
        )
        return list(result.scalars().all())
    
    async def get_pending_count(self, user_id: int) -> int:
        result = await self.session.execute(
            select(func.count(Order.id)).where(
                and_(Order.user_id == user_id, Order.status == OrderStatus.PENDING)
            )
        )
        return result.scalar_one()
    
    async def get_all_pending(self) -> List[Order]:
        result = await self.session.execute(select(Order).where(Order.status == OrderStatus.PENDING))
        return list(result.scalars().all())
    
    async def get_expired_orders(self) -> List[Order]:
        result = await self.session.execute(
            select(Order).where(
                and_(Order.status == OrderStatus.PENDING, Order.expires_at < datetime.utcnow())
            )
        )
        return list(result.scalars().all())
    
    async def get_statistics(self) -> dict:
        total = await self.session.execute(select(func.count(Order.id)))
        completed = await self.session.execute(
            select(func.count(Order.id)).where(Order.status == OrderStatus.COMPLETED)
        )
        cancelled = await self.session.execute(
            select(func.count(Order.id)).where(Order.status == OrderStatus.CANCELLED)
        )
        pending = await self.session.execute(
            select(func.count(Order.id)).where(Order.status == OrderStatus.PENDING)
        )
        income = await self.session.execute(
            select(func.sum(Order.price)).where(Order.status == OrderStatus.COMPLETED)
        )
        cost = await self.session.execute(
            select(func.sum(Order.cost)).where(Order.status == OrderStatus.COMPLETED)
        )
        
        total_val = total.scalar_one()
        completed_val = completed.scalar_one()
        income_val = income.scalar_one() or 0
        cost_val = cost.scalar_one() or 0
        
        return {
            "total": total_val,
            "completed": completed_val,
            "cancelled": cancelled.scalar_one(),
            "pending": pending.scalar_one(),
            "success_rate": (completed_val / total_val * 100) if total_val > 0 else 0,
            "total_income": income_val,
            "total_cost": cost_val,
            "total_profit": income_val - cost_val,
        }
    
    async def get_today_statistics(self) -> dict:
        today = datetime.utcnow().date()
        total = await self.session.execute(
            select(func.count(Order.id)).where(func.date(Order.created_at) == today)
        )
        completed = await self.session.execute(
            select(func.count(Order.id)).where(
                and_(func.date(Order.created_at) == today, Order.status == OrderStatus.COMPLETED)
            )
        )
        income = await self.session.execute(
            select(func.sum(Order.price)).where(
                and_(func.date(Order.created_at) == today, Order.status == OrderStatus.COMPLETED)
            )
        )
        return {
            "total": total.scalar_one(),
            "completed": completed.scalar_one(),
            "total_income": income.scalar_one() or 0,
        }
