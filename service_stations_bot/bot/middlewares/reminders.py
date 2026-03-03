import logging
from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, TelegramObject, Message, Update
from aiogram.fsm.context import FSMContext

from service_stations_bot.bot.utils.reminders import schedule_reminder, cancel_reminder

logger = logging.getLogger(__name__)


class ReminderMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if not user or user.is_bot:
            return await handler(event, data)

        context: FSMContext | None = data.get("state")
        if not context:
            return await handler(event, data)

        result = await handler(event, data)

        current_state = await context.get_state()

        if not current_state:
            cancel_reminder(user.id)
            return result

        await context.update_data(reminder_count=0)
        await context.update_data(reminder_state=current_state)

        chat_id = None
        if isinstance(event, Message):
            chat_id = event.chat.id
        elif isinstance(event, (Update, CallbackQuery)):
            chat_id = event.message.chat.id if event.message else user.id
        else:
            logger.warning(f"Unknown event type: {event.__class__.__name__}")

        if chat_id:
            schedule_reminder(user.id, chat_id, 1)
        return result
