from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

router = Router()


@router.message(Command("admin"))
async def cmd_admin(message: Message):
    admin_text = """
👨‍💼 <b>Панель администратора</b>

<b>Доступные команды:</b>
• /admin_stats — Статистика
• /admin_requests — Необработанные заявки
• /admin_stations — Управление станциями
• /admin_users — Пользователи

<b>Для обработки заявок</b> используйте кнопки под уведомлениями.
"""

    await message.answer(admin_text, parse_mode="HTML")


@router.message(Command("get_chat_id"))
async def cmd_get_chat_id(message: Message):
    chat_id = message.chat.id
    chat_type = message.chat.type
    chat_title = message.chat.title or message.chat.full_name

    await message.answer(
        f"🆔 <b>Информация о чате</b>\n\n"
        f"<b>Название:</b> {chat_title}\n"
        f"<b>Тип:</b> {chat_type}\n"
        f"<b>ID:</b> <code>{chat_id}</code>\n\n"
        f"<i>Используйте этот ID для настройки уведомлений.</i>",
        parse_mode="HTML",
    )
