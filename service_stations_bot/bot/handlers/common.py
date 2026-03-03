import logging
from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from service_stations_bot.bot.keyboards.main_menu import get_main_menu_keyboard
from service_stations_bot.utils.telegram import safe_delete
from service_stations_bot.bot.texts import Messages

logger = logging.getLogger(__name__)
router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(Messages.WELCOME, reply_markup=get_main_menu_keyboard())


@router.message(Command("help"))
@router.message(F.text == "❓ Помощь")
async def cmd_help(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(Messages.HELP, parse_mode="HTML")


@router.message(Command("menu"))
async def cmd_menu(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        Messages.MENU_MAIN,
        parse_mode="HTML",
        reply_markup=get_main_menu_keyboard(),
    )


@router.message(Command("cancel"))
@router.message(F.text.casefold().in_(["отмена", "❌ отмена"]))
@router.callback_query(F.data.in_(["cancel", "main_menu"]))
async def global_cancel(event: Message | CallbackQuery, state: FSMContext):
    current_state = await state.get_state()

    if current_state is not None:
        await state.clear()

    message = event if isinstance(event, Message) else event.message

    if isinstance(event, CallbackQuery):
        await event.answer()
        await safe_delete(message)

    await message.answer(
        Messages.CANCEL_RETURN,
        reply_markup=get_main_menu_keyboard(),
    )
