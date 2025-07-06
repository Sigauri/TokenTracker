import redis.asyncio as redis
from common.settings import settings

redis_client = redis.Redis(host=settings.redis_host, port=settings.redis_port, decode_responses=True)
