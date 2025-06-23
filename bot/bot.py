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
from constants import BINANCE_SPOT_URL, BINANCE_FUTURES_URL

from services import get_all_user_ids, broadcast_message
from sqlalchemy.ext.asyncio import AsyncSession

# Configure logging early
logging.basicConfig(
    level=logging.INFO,
    format="%(filename)s:%(lineno)d #%(levelname)-8s [%(asctime)s] - %(name)s - %(message)s",
)
logger = logging.getLogger(__name__)

previous_spot_symbols = set()
previous_futures_symbols = set()


async def init_db():
    """Initialize database schema."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def fetch_binance_symbols() -> tuple[list[str], list[str]]:
    """Fetch trading symbols from Binance Spot and Futures."""
    async with httpx.AsyncClient() as client:
        spot_response = await client.get(BINANCE_SPOT_URL)
        futures_response = await client.get(BINANCE_FUTURES_URL)

        spot_data = spot_response.json()
        futures_data = futures_response.json()

        spot_symbols = [s['symbol'] for s in spot_data['symbols']
                        if s['status'] == 'TRADING' and s['quoteAsset'] == 'USDT']
        futures_symbols = [s['symbol'] for s in futures_data['symbols']
                           if s['status'] == 'TRADING' and s['quoteAsset'] == 'USDT']

        return spot_symbols, futures_symbols


async def broadcast_new_symbols(bot: Bot, symbols: set[str], label: str):
    """Send broadcast message with newly listed symbols."""
    if not symbols:
        return
    async with AsyncSession(engine) as session:
        message = f"🆕 Новая пара ({label}):\n" + "\n".join(f"- {sym}" for sym in sorted(symbols))
        await broadcast_message(bot, session, message)


async def poll_tokens(bot: Bot):
    """Periodically fetch and compare token lists from Binance."""
    global previous_spot_symbols, previous_futures_symbols

    while True:
        spot_symbols, futures_symbols = await fetch_binance_symbols()
        spot_set, futures_set = set(spot_symbols), set(futures_symbols)

        # Track latest 15 + 15 symbols
        latest_symbols.clear()
        latest_symbols.extend(spot_symbols[-15:] + futures_symbols[-15:])

        # Detect new tokens
        new_spot = spot_set - previous_spot_symbols
        new_futures = futures_set - previous_futures_symbols

        await broadcast_new_symbols(bot, new_spot, "Спот")
        await broadcast_new_symbols(bot, new_futures, "Фьючерс")

        previous_spot_symbols = spot_set
        previous_futures_symbols = futures_set

        await asyncio.sleep(60)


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