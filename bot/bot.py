import os 
import sys 

import asyncio


from bot.logger import logger

from aiogram import Bot, Dispatcher
from bot.handlers import start, last
import httpx

from common.settings  import settings
from common.redis_client import redis_client

from bot.models import Base, User
from bot.db import engine


from bot.state import latest_symbols
from poller.constants import BINANCE_SPOT_URL, BINANCE_FUTURES_URL, MAX_RETRIES, RETRY_DELAY

from bot.services import get_all_user_ids, broadcast_message_users, broadcast_message_groups
from sqlalchemy.ext.asyncio import AsyncSession


previous_symbols_cache = {}

async def init_db():
    """Initialize database schema."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def preload_previous_symbols_cache():
    global previous_symbols_cache
    keys = await redis_client.keys("*:symbols")
    for key in keys:
        current_symbols = await redis_client.lrange(key, 0, -1)
        previous_symbols_cache[key] = current_symbols


async def poll_tokens(bot: Bot):
    global previous_symbols_cache
    
    
    # Preload existing symbols once so we don't treat them as new
    await preload_previous_symbols_cache()

    
    while True:
        keys = await redis_client.keys("*:symbols")  

        for key in keys:
            platform, market_type, _ = key.split(":")
            logger.info(f"Checking for new symbols on {platform} {market_type}...")
            current_symbols = await redis_client.lrange(key, 0, -1)  

            prev_symbols = previous_symbols_cache.get(key, [])
            new_symbols = set(current_symbols) - set(prev_symbols)

            if new_symbols:
                logger.info(f"New symbols on {platform} {market_type}: {new_symbols}")
                async with AsyncSession(engine) as session:
                    text = (
                        f"Новые пары на платформе *{platform}* _{market_type}_:\n"
                        + "\n".join(f"`{symbol}`" for symbol in new_symbols)
                    )

                    # Broadcast to all users
                    await broadcast_message_users(bot=bot, session=session, text=text)

                    # Broadcast to specific groups
                    await broadcast_message_groups(bot=bot, platform=platform, text=text)

               
            previous_symbols_cache[key] = current_symbols

        await asyncio.sleep(10)

        
async def main():
    await init_db()
    

    bot = Bot(settings.bot_token)
    dp = Dispatcher()

    dp.include_router(start.router)
    dp.include_router(last.router)

    asyncio.create_task(poll_tokens(bot))
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped")