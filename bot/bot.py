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
from constants import BINANCE_SPOT_URL, BINANCE_FUTURES_URL, MAX_RETRIES, RETRY_DELAY

from services import get_all_user_ids, broadcast_message
from sqlalchemy.ext.asyncio import AsyncSession


log_format = "%(filename)s:%(lineno)d #%(levelname)-8s [%(asctime)s] - %(name)s - %(message)s"

# Create handlers
file_handler = logging.FileHandler("bot.log", mode="a", encoding="utf-8")
file_handler.setFormatter(logging.Formatter(log_format))
file_handler.setLevel(logging.INFO)

console_handler = logging.StreamHandler()
console_handler.setFormatter(logging.Formatter(log_format))
console_handler.setLevel(logging.INFO)

# Apply to root logger
logging.basicConfig(level=logging.INFO, handlers=[file_handler, console_handler])

logger = logging.getLogger(__name__)

previous_spot_symbols = set()
previous_futures_symbols = set()


async def init_db():
    """Initialize database schema."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def fetch_binance_symbols() -> tuple[list[str], list[str]]:
    """Fetch trading symbols from Binance Spot and Futures with timeout, retries, and logging."""
    timeout = httpx.Timeout(10.0)  # 10-second timeout for requests

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                logger.info(f"[Attempt {attempt}] Fetching symbols from Binance...")

                spot_response = await client.get(BINANCE_SPOT_URL)
                futures_response = await client.get(BINANCE_FUTURES_URL)

                # Raise if status is not 2xx
                spot_response.raise_for_status()
                futures_response.raise_for_status()

                # Log rate limit usage if available
                logger.info("Spot X-MBX-USED-WEIGHT-1M: %s", spot_response.headers.get("X-MBX-USED-WEIGHT-1M"))
                logger.info("Futures X-MBX-USED-WEIGHT-1M: %s", futures_response.headers.get("X-MBX-USED-WEIGHT-1M"))

                spot_data = spot_response.json()
                futures_data = futures_response.json()

                spot_symbols = [
                    s['symbol'] for s in spot_data['symbols']
                    if s['status'] == 'TRADING' and s['quoteAsset'] == 'USDT'
                ]
                futures_symbols = [
                    s['symbol'] for s in futures_data['symbols']
                    if s['status'] == 'TRADING' and s['quoteAsset'] == 'USDT'
                ]

                return spot_symbols, futures_symbols

        except (httpx.RequestError, httpx.HTTPStatusError) as e:
            logger.warning(f"Request error during Binance fetch (attempt {attempt}): {e}")
        except Exception as e:
            logger.exception(f"Unexpected error fetching Binance symbols (attempt {attempt}): {e}")

        if attempt < MAX_RETRIES:
            await asyncio.sleep(RETRY_DELAY * attempt)  # exponential backoff

    logger.error("Failed to fetch Binance symbols after multiple retries.")
    return [], []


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