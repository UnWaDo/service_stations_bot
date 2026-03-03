from aiogram.filters import Filter
from aiogram.types import Message, CallbackQuery
from service_stations_bot.config import settings


class IsAdminFilter(Filter):
    async def __call__(self, event: Message | CallbackQuery) -> bool:
        return event.from_user.id in settings.bot.admin_ids
