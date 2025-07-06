import httpx
import asyncio

from poller.logger import logger
from poller.BaseFetcher import BaseSymbolFetcher
from poller.constants import MAX_RETRIES, BINGX_SPOT_URL, BINGX_FUTURES_URL

class BingxSymbolFetcher(BaseSymbolFetcher):

    def __init__(self):
        super().__init__(name="BingX")

    async def fetch(self) -> list[dict]:
        responses = await self.fetch_with_retry([BINGX_SPOT_URL, BINGX_FUTURES_URL])

        if len(responses) < 2:
            return [], []

        spot_data = responses[0].json()
        futures_data = responses[1].json()

        def is_valid(symbol):
            # logger.info(f"Symbol: {symbol.get('minQty')}")
            return (
                symbol.get('status') == 1 and
                float(symbol.get('minQty')) >= 0.1
            )
        
        def is_valid_future(symbol):
            return (
                symbol.get('status') == 1
            )

        filtered_spot = [s for s in spot_data['data']['symbols'] if is_valid(s)]
        sorted_spot = sorted(filtered_spot, key=lambda s: s.get('timeOnline', 0))
        spot_symbols = [s['symbol'] for s in sorted_spot]

        filtered_futures = [f for f in futures_data['data'] if is_valid_future(f)]
        sorted_futures = sorted(filtered_futures, key=lambda f: f.get('timeOnline', 0))
        futures_symbols = [f['symbol'] for f in sorted_futures]

        return spot_symbols, futures_symbols