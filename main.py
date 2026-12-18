import asyncio
import logging
import os
from aiogram import Bot, Dispatcher, Router
from dotenv import load_dotenv
from user_commands import user_router


load_dotenv()
TOKEN=os.getenv("BOT_TOKEN")
router = Router()


async def main():
    logging.basicConfig(level=logging.INFO)

    bot = Bot(
        token=TOKEN
    )

    dp = Dispatcher()
    dp.include_router(router)
    dp.include_router(user_router)

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())