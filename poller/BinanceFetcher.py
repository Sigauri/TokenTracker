import httpx
import asyncio

from poller.logger import logger
from poller.BaseFetcher import BaseSymbolFetcher
from poller.constants import MAX_RETRIES, BINANCE_SPOT_URL, BINANCE_FUTURES_URL
from typing import Tuple, List

class BinanceSymbolFetcher(BaseSymbolFetcher):

    def __init__(self):
        super().__init__(name="Binance")

    async def fetch(self) -> Tuple[List[str], List[str]]:
        """Fetch trading symbols from Binance Spot and Futures with timeout, retries, and logging."""
        
        responses = await self.fetch_with_retry([BINANCE_SPOT_URL, BINANCE_FUTURES_URL])

        if len(responses) < 2:
            return [], []
        
        spot_data = responses[0].json()
        futures_data = responses[1].json()


        spot_symbols = [
            s['symbol'] for s in spot_data['symbols']
            if s['status'] == 'TRADING' and s['quoteAsset'] == 'USDT'
        ]
        futures_symbols = [
            s['symbol'] for s in futures_data['symbols']
            if s['status'] == 'TRADING' and s['quoteAsset'] == 'USDT'
        ]
        

        return spot_symbols, futures_symbols
