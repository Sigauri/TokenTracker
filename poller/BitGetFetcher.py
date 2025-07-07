import httpx
import asyncio

from poller.logger import logger
from poller.BaseFetcher import BaseSymbolFetcher
from poller.constants import MAX_RETRIES, BITGET_SPOT_URL, BITGET_FUTURES_URL

class BitGetSymbolFetcher(BaseSymbolFetcher):

    def __init__(self):
        super().__init__(name="BitGet")

    async def fetch(self) -> list[dict]:
        responses = await self.fetch_with_retry([BITGET_SPOT_URL, BITGET_FUTURES_URL])

        if len(responses) < 2:
            return [], []

        spot_data = responses[0].json()
        futures_data = responses[1].json()

        def is_valid_spot(symbol):
            return (
                symbol.get('quoteCoin') == "USDT"
                and symbol.get('status') == 'online'
            )   

        def is_valid_futures(symbol):
            return (
                symbol.get('quoteCoin') == "USDT"
            )

        filtered_spot = [s for s in spot_data['data'] if is_valid_spot(s)]
        sorted_spot = sorted(filtered_spot, key=lambda s: s.get('openTime', 0))
        spot_symbols = [s['symbol'] for s in sorted_spot]

        filtered_futures = [f for f in futures_data['data'] if is_valid_futures(f)]
        sorted_futures = sorted(filtered_futures, key=lambda f: f.get('openTime', 0))
        futures_symbols = [f['symbol'] for f in sorted_futures]

        return spot_symbols, futures_symbols