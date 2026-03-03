import logging
from sqlalchemy import select
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from service_stations_bot.database.models import User
from service_stations_bot.utils.user import get_user_mention

logger = logging.getLogger(__name__)
router = Router()


@router.message(Command("admin_users"))
async def cmd_admin_users(message: Message, session):
    stmt = select(User).order_by(User.created_at.desc()).limit(20)
    result = await session.execute(stmt)
    users = result.scalars().all()

    if not users:
        await message.answer("❌ Нет пользователей в базе данных.")
        return

    users_text = "👥 <b>Последние 20 пользователей</b>\n\n"
    for user in users:
        users_text += (
            f"<b>ID:</b> {user.id}\n"
            f"<b>Пользователь:</b> {get_user_mention(user)}\n"
            f"<b>Telegram ID:</b> {user.telegram_id}\n"
            f"<b>Зарегистрирован:</b> {user.created_at.strftime('%d.%m.%Y %H:%M')}\n"
            f"────────────────\n"
        )

    await message.answer(users_text, parse_mode="HTML")
