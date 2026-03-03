import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.jobstores.redis import RedisJobStore
from aiogram import Bot, Dispatcher
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.base import StorageKey

from service_stations_bot.bot.texts import Messages
from service_stations_bot.bot.keyboards.main_menu import get_main_menu_keyboard
from service_stations_bot.config import settings

logger = logging.getLogger(__name__)


class Registry:
    bot: Bot | None = None
    dispatcher: Dispatcher | None = None


_registry = Registry()

scheduler = AsyncIOScheduler()


def init_scheduler(bot: Bot, dispatcher: Dispatcher):
    _registry.bot = bot
    _registry.dispatcher = dispatcher

    job_stores = {
        "default": RedisJobStore(
            host=settings.redis.host,
            port=settings.redis.port,
            db=settings.redis.db,
            password=settings.redis.password or None,
            jobs_key="apscheduler.jobs",
            run_times_key="apscheduler.run_times",
        )
    }
    scheduler.configure(jobstores=job_stores)


async def send_reminder(user_id: int, chat_id: int, reminder_num: int):
    bot = _registry.bot
    dispatcher = _registry.dispatcher

    if bot is None or dispatcher is None:
        logger.error("Reminder failed: Bot or Dispatcher not found in registry.")
        return

    storage = dispatcher.storage
    key = StorageKey(bot_id=bot.id, chat_id=chat_id, user_id=user_id)
    context = FSMContext(storage=storage, key=key)

    current_state = await context.get_state()
    if current_state is None:
        return

    data = await context.get_data()
    reminder_count = data.get("reminder_count", 0)
    reminder_state = data.get("reminder_state")

    if reminder_state != current_state:
        logger.debug(
            f"Skipping reminder {reminder_num} for user {user_id}: "
            f"reminder was scheduled for {reminder_state}, "
            f"but current state is {current_state}"
        )
        return

    if reminder_count != reminder_num - 1:
        logger.debug(
            f"Skipping reminder {reminder_num} for user {user_id}: "
            f"count mismatch ({reminder_count})"
        )
        return

    try:
        if reminder_num <= len(Messages.REMINDERS):
            await bot.send_message(chat_id, Messages.REMINDERS[reminder_num - 1])
            await context.update_data(reminder_count=reminder_num)
            schedule_reminder(user_id, chat_id, reminder_num + 1)
        else:
            await context.clear()
            await bot.send_message(
                chat_id,
                Messages.REMINDER_TIMEOUT,
                reply_markup=get_main_menu_keyboard(),
            )
            logger.info(f"User {user_id} session timed out after reminders.")
    except Exception as e:
        logger.error(f"Failed to send reminder {reminder_num} to user {user_id}: {e}")


def schedule_reminder(user_id: int, chat_id: int, reminder_num: int):
    job_id = f"reminder_{user_id}"

    if scheduler.get_job(job_id):
        scheduler.remove_job(job_id)

    run_date = datetime.now() + timedelta(
        minutes=settings.application.reminder_period_minutes
    )

    scheduler.add_job(
        send_reminder,
        "date",
        run_date=run_date,
        args=[user_id, chat_id, reminder_num],
        id=job_id,
        replace_existing=True,
    )
    logger.debug(f"Scheduled reminder {reminder_num} for user {user_id} at {run_date}")


def cancel_reminder(user_id: int):
    job_id = f"reminder_{user_id}"
    if scheduler.get_job(job_id):
        scheduler.remove_job(job_id)
        logger.debug(f"Cancelled reminders for user {user_id}")
