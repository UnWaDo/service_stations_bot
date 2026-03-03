from aiogram.types import User as TgUser
from service_stations_bot.database.models import User as DbUser


def get_user_mention(user: TgUser | DbUser) -> str:
    """
    Format user information as a Telegram HTML link.
    Works with both aiogram.types.User and database.models.User.
    """
    if isinstance(user, TgUser):
        user_id = user.id
        first_name = user.first_name
        last_name = user.last_name
        username = user.username
    else:
        user_id = user.telegram_id
        first_name = user.first_name
        last_name = user.last_name
        username = user.username

    full_name = f"{first_name} {last_name or ''}".strip()

    if not full_name:
        full_name = f"@{username}" if username else f"User {user_id}"

    return f'<a href="tg://user?id={user_id}">{full_name}</a>'
