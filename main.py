import asyncio
import logging

from service_stations_bot.config import settings
from service_stations_bot.database.connection import database
from service_stations_bot.bot.handlers import router as bot_router
from service_stations_bot.bot.utils.reminders import scheduler, init_scheduler

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.enums import ParseMode

from service_stations_bot.bot.middlewares import (
    DatabaseSessionMiddleware,
    UserRegistrationMiddleware,
    LoggingMiddleware,
    ThrottlingMiddleware,
)

logging.basicConfig(
    level=getattr(logging, settings.application.log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def on_startup():
    logger.info("Starting service stations bot...")
    scheduler.start()
    logger.info("Scheduler started.")


async def on_shutdown():
    logger.info("Shutting down bot...")
    scheduler.shutdown()
    await database.close()


async def main():
    bot = Bot(
        token=settings.bot.token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    storage = RedisStorage.from_url(settings.redis_url)
    dp = Dispatcher(storage=storage)

    init_scheduler(bot, dp)

    dp.update.outer_middleware(LoggingMiddleware())
    dp.message.middleware(ThrottlingMiddleware())
    dp.update.middleware(DatabaseSessionMiddleware(database.async_session))
    dp.update.middleware(UserRegistrationMiddleware())

    dp.include_router(bot_router)

    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    try:
        logger.info("Bot is starting...")
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    except Exception as e:
        logger.error(f"Bot failed to start: {e}")
        raise
    finally:
        await bot.session.close()
        await storage.close()


if __name__ == "__main__":
    asyncio.run(main())
