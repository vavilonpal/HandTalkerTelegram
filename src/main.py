import asyncio
import os
import sys
import logging
from aiogram import Bot, Dispatcher
from dotenv import load_dotenv

# add src to path if needed, to allow absolute imports like `from bot.handlers ...`
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from bot.handlers import router

async def main():
    load_dotenv()
    logging.basicConfig(level=logging.INFO)
    
    bot_token = os.getenv("BOT_TOKEN")
    if not bot_token:
        logging.error("BOT_TOKEN environment variable is not set!")
        sys.exit(1)
        
    bot = Bot(token=bot_token)
    dp = Dispatcher()
    
    # Register the bot instance to middleware/router if needed, 
    # but in aiogram 3 it is automatically passed to handlers if declared in args.
    dp.include_router(router)
    
    logging.info("Starting bot...")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
