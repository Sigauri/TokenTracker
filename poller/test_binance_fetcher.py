import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from poller.BinanceFetcher import BinanceSymbolFetcher


def make_response(payload: dict) -> MagicMock:
    response = MagicMock()
    response.json.return_value = payload
    return response


SPOT_PAYLOAD = {
    "symbols": [
        {"symbol": "BTCUSDT", "status": "TRADING", "quoteAsset": "USDT"},
        {"symbol": "ETHBTC", "status": "TRADING", "quoteAsset": "BTC"},
        {"symbol": "OLDUSDT", "status": "BREAK", "quoteAsset": "USDT"},
    ]
}

FUTURES_PAYLOAD = {
    "symbols": [
        {"symbol": "ETHUSDT", "status": "TRADING", "quoteAsset": "USDT"},
        {"symbol": "BTCUSDC", "status": "TRADING", "quoteAsset": "USDC"},
    ]
}


class TestBinanceFetcher(unittest.IsolatedAsyncioTestCase):

    async def test_fetch_keeps_only_trading_usdt_pairs(self):
        fetcher = BinanceSymbolFetcher()
        responses = [make_response(SPOT_PAYLOAD), make_response(FUTURES_PAYLOAD)]

        with patch.object(fetcher, "fetch_with_retry", AsyncMock(return_value=responses)):
            spot_symbols, futures_symbols = await fetcher.fetch()

        self.assertEqual(spot_symbols, ["BTCUSDT"])
        self.assertEqual(futures_symbols, ["ETHUSDT"])

    async def test_fetch_returns_empty_lists_on_failure(self):
        fetcher = BinanceSymbolFetcher()

        with patch.object(fetcher, "fetch_with_retry", AsyncMock(return_value=[])):
            spot_symbols, futures_symbols = await fetcher.fetch()

        self.assertEqual(spot_symbols, [])
        self.assertEqual(futures_symbols, [])


if __name__ == "__main__":
    unittest.main()
