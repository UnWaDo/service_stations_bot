from aiogram import Router
from . import base, stats, requests, stations, users
from .requests import create_admin_notification_keyboard
from .filters import IsAdminFilter

router = Router()

router.message.filter(IsAdminFilter())
router.callback_query.filter(IsAdminFilter())

router.include_router(base.router)
router.include_router(stats.router)
router.include_router(requests.router)
router.include_router(stations.router)
router.include_router(users.router)

__all__ = [
    "router",
    "create_admin_notification_keyboard",
]
