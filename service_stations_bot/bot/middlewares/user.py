from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User as TgUser
from service_stations_bot.database.repository import UserRepository


class UserRegistrationMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user: TgUser | None = data.get("event_from_user")

        if user and not user.is_bot:
            session = data.get("session")
            if session:
                db_user = await UserRepository.get_or_create(
                    session,
                    telegram_id=user.id,
                    username=user.username,
                    first_name=user.first_name,
                    last_name=user.last_name,
                )
                data["db_user"] = db_user

        return await handler(event, data)
