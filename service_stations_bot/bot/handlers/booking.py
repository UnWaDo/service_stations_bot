import logging
from datetime import datetime
from aiogram import Bot, F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from service_stations_bot.bot.handlers.admin import (
    create_admin_notification_keyboard,
)
from service_stations_bot.bot.keyboards.callback_data import (
    StationCallback,
    PaginationCallback,
)
from service_stations_bot.bot.keyboards.main_menu import (
    get_cancel_keyboard,
    get_main_menu_keyboard,
    get_skip_keyboard,
    get_confirmation_keyboard,
)
from service_stations_bot.bot.keyboards.stations import (
    get_stations_keyboard,
)
from service_stations_bot.bot.states.booking import BookingStates
from service_stations_bot.config import settings
from service_stations_bot.database.repository import (
    BookingRequestRepository,
    ServiceStationRepository,
)
from service_stations_bot.utils.user import get_user_mention
from service_stations_bot.utils.telegram import safe_edit, send_admin_notifications

logger = logging.getLogger(__name__)
router = Router()


@router.callback_query(PaginationCallback.filter(), StateFilter(BookingStates))
@router.callback_query(PaginationCallback.filter(), StateFilter(None))
async def handle_booking_stations_page(
    callback: CallbackQuery, callback_data: PaginationCallback
):
    await safe_edit(
        callback.message,
        "Выберите станцию техобслуживания:",
        reply_markup=await get_stations_keyboard(callback_data.page),
    )
    await callback.answer()


@router.message(F.text == "🔧 Записаться на ремонт")
async def start_booking(message: Message, state: FSMContext):
    await state.set_state(BookingStates.select_station)
    await message.answer(
        "🔧 <b>Запись на ремонт</b>\n\n" "Выберите станцию техобслуживания:",
        parse_mode="HTML",
        reply_markup=await get_stations_keyboard(),
    )


@router.callback_query(StationCallback.filter(), StateFilter(BookingStates))
@router.callback_query(StationCallback.filter(), StateFilter(None))
async def handle_booking_station_selection(
    callback: CallbackQuery, callback_data: StationCallback, state: FSMContext, session
):
    station = await ServiceStationRepository.get_by_id(session, callback_data.id)

    if station:
        await state.update_data(station_id=callback_data.id, station_name=station.name)
        await state.set_state(BookingStates.enter_car_brand)

        await callback.message.delete()
        await callback.message.answer(
            f"Выбрана станция: <b>{station.name}</b>\n\n"
            f"Теперь введите марку Вашего автомобиля:\n"
            f"(например: Toyota, BMW, Lada)\n\n"
            f"Или нажмите ❌ Отмена для возврата в меню.",
            parse_mode="HTML",
            reply_markup=get_cancel_keyboard(),
        )
    else:
        await safe_edit(
            callback.message,
            "Станция не найдена. Пожалуйста, выберите другую станцию.",
            reply_markup=await get_stations_keyboard(),
        )

    await callback.answer()


@router.message(StateFilter(BookingStates.enter_car_brand))
async def process_car_brand(message: Message, state: FSMContext):
    car_brand = message.text.strip()

    if not car_brand:
        await message.answer(
            "❌ Марка автомобиля не может быть пустой.\n"
            "Пожалуйста, введите марку автомобиля:\n"
            "(например: Toyota, BMW, Lada)\n\n"
            "Или нажмите ❌ Отмена для возврата в меню.",
            reply_markup=get_cancel_keyboard(),
        )
        return

    if len(car_brand) > 100:
        await message.answer(
            "❌ Слишком длинное название марки (максимум 100 символов).\n"
            "Пожалуйста, введите корректную марку автомобиля:",
            reply_markup=get_cancel_keyboard(),
        )
        return

    await state.update_data(car_brand=car_brand)
    await state.set_state(BookingStates.enter_car_model)

    await message.answer(
        f"✅ Марка автомобиля: <b>{car_brand}</b>\n\n"
        f"Теперь введите модель автомобиля:\n"
        f"(например: Camry, X5, Vesta)\n\n"
        f"Или нажмите ❌ Отмена для возврата в меню.",
        parse_mode="HTML",
        reply_markup=get_cancel_keyboard(),
    )


@router.message(StateFilter(BookingStates.enter_car_model))
async def process_car_model(message: Message, state: FSMContext):
    car_model = message.text.strip()

    if not car_model:
        await message.answer(
            "❌ Модель автомобиля не может быть пустой.\n"
            "Пожалуйста, введите модель автомобиля:\n"
            "(например: Camry, X5, Vesta)\n\n"
            "Или нажмите ❌ Отмена для возврата в меню.",
            reply_markup=get_cancel_keyboard(),
        )
        return

    if len(car_model) > 100:
        await message.answer(
            "❌ Слишком длинное название модели (максимум 100 символов).\n"
            "Пожалуйста, введите корректную модель автомобиля:",
            reply_markup=get_cancel_keyboard(),
        )
        return

    await state.update_data(car_model=car_model)
    await state.set_state(BookingStates.enter_vin)

    await message.answer(
        f"✅ Модель автомобиля: <b>{car_model}</b>\n\n"
        "Теперь введите VIN-номер автомобиля (это не обязательно, "
        "но поможет заранее уточнить информацию об автомобиле и запчастях):\n\n"
        "Или нажмите «Пропустить», чтобы не указывать VIN.\n\n"
        "Или нажмите ❌ Отмена для возврата в меню.",
        parse_mode="HTML",
        reply_markup=get_skip_keyboard(),
    )


@router.callback_query(StateFilter(BookingStates.enter_vin), F.data == "skip")
async def process_skip_vin(callback: CallbackQuery, state: FSMContext):
    await state.update_data(vin=None)
    await state.set_state(BookingStates.enter_description)

    await callback.message.delete()
    await callback.message.answer(
        "✅ VIN номер пропущен\n\n"
        "Теперь опишите проблему или что нужно починить:\n"
        "(чем подробнее, тем лучше)\n\n"
        "Или нажмите ❌ Отмена для возврата в меню.",
        reply_markup=get_cancel_keyboard(),
    )
    await callback.answer()


@router.message(StateFilter(BookingStates.enter_vin))
async def process_vin(message: Message, state: FSMContext):
    vin = message.text.strip().upper()

    if vin.lower() == "пропустить":
        vin = None
    elif len(vin) > 17:
        await message.answer(
            "❌ Слишком длинный VIN-номер (максимум 17 символов).\n"
            "Пожалуйста, введите корректный VIN или нажмите «Пропустить»:",
            reply_markup=get_skip_keyboard(),
        )
        return

    await state.update_data(vin=vin)
    await state.set_state(BookingStates.enter_description)

    await message.answer(
        "✅ VIN номер " + (f"принят: <b>{vin}</b>") + "\n\n"
        "Теперь опишите проблему или что нужно починить:\n"
        "(чем подробнее, тем лучше)\n\n"
        "Или нажмите ❌ Отмена для возврата в меню.",
        parse_mode="HTML",
        reply_markup=get_cancel_keyboard(),
    )


@router.message(StateFilter(BookingStates.enter_description))
async def process_description(message: Message, state: FSMContext):
    description = message.text.strip()

    if not description:
        await message.answer(
            "❌ Описание проблемы не может быть пустым.\n"
            "Пожалуйста, опишите проблему или что нужно починить:\n"
            "(чем подробнее, тем лучше)\n\n"
            "Или нажмите ❌ Отмена для возврата в меню.",
            reply_markup=get_cancel_keyboard(),
        )
        return

    await state.update_data(description=description)
    await state.set_state(BookingStates.confirm_booking)

    data = await state.get_data()

    response_text = (
        "📋 <b>Подтвердите данные заявки</b>\n\n"
        f"📍 Станция: {data['station_name']}\n"
        f"🚗 Марка: {data['car_brand']}\n"
        f"🚙 Модель: {data['car_model']}\n"
    )

    if data.get("vin"):
        response_text += f"🔢 VIN: {data['vin']}\n"

    response_text += f"📝 Описание: {description}\n\n" f"Всё верно?"

    await message.answer(
        response_text, parse_mode="HTML", reply_markup=get_confirmation_keyboard()
    )


@router.callback_query(
    StateFilter(BookingStates.confirm_booking), F.data == "confirm_yes"
)
async def confirm_booking(callback: CallbackQuery, state: FSMContext, session, db_user):
    data = await state.get_data()

    booking = await BookingRequestRepository.create(
        session,
        user_id=db_user.id,
        station_id=data["station_id"],
        car_brand=data["car_brand"],
        car_model=data["car_model"],
        vin=data.get("vin"),
        description=data["description"],
    )

    booking_id = booking.id

    await state.set_state(None)

    response_text = (
        "✅ <b>Заявка на ремонт принята!</b>\n\n"
        f"📍 Станция: {data['station_name']}\n"
        f"🚗 Автомобиль: {data['car_brand']} {data['car_model']}\n"
    )

    if data.get("vin"):
        response_text += f"🔢 VIN: {data['vin']}\n"

    response_text += (
        f"📝 Описание: {data['description']}\n\n"
        f"Администратор свяжется с Вами для уточнения деталей и согласования времени."
    )

    await safe_edit(callback.message, response_text, parse_mode="HTML")
    await callback.message.answer(
        "🏠 Возвращаемся в главное меню.", reply_markup=get_main_menu_keyboard()
    )

    await notify_admin_about_booking(
        callback.bot, data, callback.from_user, booking_id, session
    )
    await callback.answer()


@router.callback_query(
    StateFilter(BookingStates.confirm_booking), F.data == "confirm_no"
)
async def decline_booking(callback: CallbackQuery, state: FSMContext):
    await state.set_state(BookingStates.select_station)
    await callback.message.delete()
    await callback.message.answer(
        "Хорошо, давайте начнём заново.\n\n" "Выберите станцию техобслуживания:",
        reply_markup=await get_stations_keyboard(),
    )
    await callback.answer()


async def notify_admin_about_booking(
    bot: Bot, data: dict, user, booking_id: int, session
):
    try:
        station = await ServiceStationRepository.get_by_id(session, data["station_id"])

        notification_text = (
            f"🔧 <b>Новая заявка на ремонт</b>\n\n"
            f"📍 <b>Станция:</b> {data['station_name']}\n"
            f"🚗 <b>Марка:</b> {data['car_brand']}\n"
            f"🚙 <b>Модель:</b> {data['car_model']}\n"
        )

        if data.get("vin"):
            notification_text += f"🔢 <b>VIN:</b> {data['vin']}\n"

        notification_text += (
            f"📝 <b>Описание:</b> {data['description']}\n"
            f"👤 <b>Пользователь:</b> {get_user_mention(user)} (ID: {user.id})\n"
            f"🕐 <b>Время:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            f"<i>Пользователь ожидает обратной связи по заявке.</i>"
        )

        keyboard = await create_admin_notification_keyboard(
            "booking", booking_id, status="PD"
        )

        await send_admin_notifications(
            bot,
            notification_text,
            reply_markup=keyboard,
            station_chat_id=station.notification_chat_id if station else None,
        )
    except Exception as e:
        logger.error(f"Failed to send admin notification: {e}")
