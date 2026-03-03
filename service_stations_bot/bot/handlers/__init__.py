from aiogram import Router

from service_stations_bot.bot.middlewares.reminders import ReminderMiddleware

from . import common
from . import working_hours
from . import call_request
from . import order_check
from . import booking
from . import admin
from . import errors


router = Router()
router.include_router(common.router)
router.include_router(working_hours.router)
router.include_router(admin.router)
router.include_router(errors.router)

requests_router = Router()
requests_router.include_router(call_request.router)
requests_router.include_router(order_check.router)
requests_router.include_router(booking.router)

requests_router.message.middleware(ReminderMiddleware())
requests_router.callback_query.middleware(ReminderMiddleware())

router.include_router(requests_router)
