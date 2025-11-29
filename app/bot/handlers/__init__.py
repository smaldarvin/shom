from aiogram import Router

from app.bot.handlers import start, user, purchase, payment, admin


def setup_routers() -> Router:
    router = Router()
    router.include_router(admin.router)
    router.include_router(start.router)
    router.include_router(user.router)
    router.include_router(purchase.router)
    router.include_router(payment.router)
    return router
