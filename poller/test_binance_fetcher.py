import unittest
from poller.BinanceFetcher import BaseSymbolFetcher

class TestBinanceFetcher(unittest.TestCase):
    
    def test_fetch(self):
        fetcher = BaseSymbolFetcher()
        spot_symbols, futures_symbols = fetcher.fetch()
        
        # Check if the returned symbols are lists
        self.assertIsInstance(spot_symbols, list)
        self.assertIsInstance(futures_symbols, list)
        
        # Check if the lists are not empty
        self.assertGreater(len(spot_symbols), 0)
        self.assertGreater(len(futures_symbols), 0)
        
        # Check if all symbols are strings
        for symbol in spot_symbols + futures_symbols:
            self.assertIsInstance(symbol, str)