import asyncio

from poller.BinanceFetcher import BinanceSymbolFetcher
from poller.BingxFetcher import BingxSymbolFetcher
from poller.BitGetFetcher import BitGetSymbolFetcher
from poller.logger import logger

import redis.asyncio as redis
from common.settings import settings
from common.redis_client import redis_client

import random
import string

from poller.constants import POLLING_INTERVAL

fetchers = [BinanceSymbolFetcher(), BingxSymbolFetcher(), BitGetSymbolFetcher()]

async def init():
    global fetchers

    for fetcher in fetchers:
        spot_symbols, futures_symbols = await fetcher.fetch()
        platform = fetcher.name.lower()
        
        if await redis_client.exists(f"{platform}:spot:symbols"):
            await redis_client.delete(f"{platform}:spot:symbols")
        await redis_client.rpush(f"{platform}:spot:symbols", *spot_symbols)

        if await redis_client.exists(f"{platform}:futures:symbols"):
            await redis_client.delete(f"{platform}:futures:symbols")
        await redis_client.rpush(f"{platform}:futures:symbols", *futures_symbols)


    
async def symbols_diffing(fetcher, spot_symbols, futures_symbols):
    """Compare fetched symbols with existing ones in Redis and log new symbols."""

    platform = fetcher.name.lower()

    old_spot_symbols = await redis_client.lrange(f"{platform}:spot:symbols", 0, -1)
    old_futures_symbols = await redis_client.lrange(f"{platform}:futures:symbols", 0, -1)

    new_spot_symbols = set(spot_symbols) - set(old_spot_symbols)
    new_futures_symbols = set(futures_symbols) - set(old_futures_symbols)

    return new_spot_symbols, new_futures_symbols


async def update_redis(platform, new_spot_symbols, new_futures_symbols):
    """Update Redis with new symbols."""
    if new_spot_symbols:
        await redis_client.rpush(f"{platform}:spot:symbols", *new_spot_symbols)
    
    if new_futures_symbols:
        await redis_client.rpush(f"{platform}:futures:symbols", *new_futures_symbols)


def log_new_symbols(platform, new_spot_symbols, new_futures_symbols):
    """Log new symbols."""
    if new_spot_symbols:
        logger.info(f"New spot symbols on {platform}: {', '.join(new_spot_symbols)}")
    
    if new_futures_symbols:
        logger.info(f"New futures symbols on {platform}: {', '.join(new_futures_symbols)}")




async def poll_once(fetcher, transform_fn=None):
    platform = fetcher.name.lower()
    spot_symbols, futures_symbols = await fetcher.fetch()

    if transform_fn:
        spot_symbols = await transform_symbols(spot_symbols, platform, "spot")
        futures_symbols = await transform_symbols(futures_symbols, platform, "futures")

    new_spot_symbols, new_futures_symbols = await symbols_diffing(fetcher, spot_symbols, futures_symbols)

    await update_redis(platform, new_spot_symbols, new_futures_symbols)
    log_new_symbols(platform, new_spot_symbols, new_futures_symbols)



async def transform_symbols(symbols, platform, type):
    """Transform symbols if a transformation function is provided."""
    random_str = ''.join(random.choices(string.ascii_uppercase, k=4))
    symbols.append(random_str+'-USDT')
    return symbols

async def main():

    await init()

    while True:
        for fetcher in fetchers:
            try:
                await poll_once(fetcher)
            except Exception as e:
                logger.error(f"Error in polling loop for {fetcher.name}: {e}")

        await asyncio.sleep(POLLING_INTERVAL)

    

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped")