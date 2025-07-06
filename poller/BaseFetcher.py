import httpx
import asyncio
from poller.logger import logger
from poller.constants import MAX_RETRIES, RETRY_DELAY


class BaseSymbolFetcher:
    def __init__(self, name: str):
        self.name = name
        self.timeout = httpx.Timeout(10.0)

    async def fetch_with_retry(self, urls: list[str]) -> list[httpx.Response]:
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    logger.info(f"[{self.name}][Attempt {attempt}] Fetching URLs...")

                    responses = await asyncio.gather(*[client.get(url) for url in urls])
                    for resp in responses:
                        resp.raise_for_status()

                    return responses

            except (httpx.RequestError, httpx.HTTPStatusError) as e:
                logger.warning(f"[{self.name}] Request error (attempt {attempt}): {e}")
            except Exception as e:
                logger.exception(f"[{self.name}] Unexpected error (attempt {attempt}): {e}")

            if attempt < MAX_RETRIES:
                await asyncio.sleep(RETRY_DELAY * attempt)

        logger.error(f"[{self.name}] Failed after {MAX_RETRIES} retries.")
        return []