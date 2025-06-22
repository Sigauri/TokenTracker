import os 
import sys 

import asyncio
import logging

from aiogram import Bot, Dispatcher
from handlers import start, last
import httpx
from settings import settings

from models import Base, User
from db import engine


from bot.state import latest_symbols

from services import get_all_user_ids, broadcast_message
from sqlalchemy.ext.asyncio import AsyncSession


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

logger = logging.getLogger(__name__)

# Global variable
previous_symbols = set()


async def fetch_binance_symbols():
    url = "https://api.binance.com/api/v3/exchangeInfo"
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        data = response.json()
        symbols = [s['symbol'] for s in data['symbols'] if s['status'] == 'TRADING']
        logger.info(f"Found {len(symbols)} symbols.")
        
    # fetch_binance_symbols.call_count = getattr(fetch_binance_symbols, "call_count", 0) + 1
    # if fetch_binance_symbols.call_count > 3:
    #     symbols.append("FAKENEWCOINUSDT")
    return symbols


async def poll_tokens(bot: Bot):
    global previous_symbols
    global latest_symbols
    while True:
        symbols = await fetch_binance_symbols()
        symbols_set = set(symbols)
        
        for sym in symbols[-30:]:
            latest_symbols.append(sym)

        new_symbols = symbols_set - previous_symbols
        if new_symbols:
            async with AsyncSession(engine) as session:
                message = "🆕 Новая пара:\n" + "\n".join(f"- {sym}" for sym in new_symbols)
                await broadcast_message(bot, session, message)


        previous_symbols = symbols_set

        await asyncio.sleep(60)

async def main():

    await init_db()

    logging.basicConfig(
        level=logging.INFO,
        format="%(filename)s:%(lineno)d #%(levelname)-8s "
        "[%(asctime)s] - %(name)s - %(message)s",
    )

    bot: Bot = Bot(settings.bot_token)
    dp: Dispatcher = Dispatcher()

    dp.include_router(start.router)
    dp.include_router(last.router)

    asyncio.create_task(poll_tokens(bot=bot))
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped")