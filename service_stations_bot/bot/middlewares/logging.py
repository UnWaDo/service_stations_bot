import logging
import time
from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        start_time = time.time()

        user = data.get("event_from_user")
        user_info = f"ID: {user.id}" if user else "Unknown"
        if user and user.username:
            user_info += f" (@{user.username})"

        event_type = event.__class__.__name__
        logger.debug(f"Received {event_type} from {user_info}")

        try:
            result = await handler(event, data)

            duration = (time.time() - start_time) * 1000
            logger.info(f"Processed {event_type} from {user_info} in {duration:.2f}ms")

            return result
        except Exception as e:
            duration = (time.time() - start_time) * 1000
            logger.error(
                f"Error processing {event_type} from {user_info} after {duration:.2f}ms: {e}"
            )
            raise e
