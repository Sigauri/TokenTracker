from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command
from bot.db import async_session

from bot.models import User
from sqlalchemy import select

from common.redis_client import redis_client
from bot.logger import logger

from common.settings import settings

router: Router = Router()




@router.message(Command("last"))
async def process_any_message(message: Message):
    async with async_session():


        keys = await redis_client.keys("*:symbols")

        platform_ids = {
            "binance": settings.binance_group_id,
            "bingx": settings.bingx_group_id,
            "bitget": settings.bitget_group_id,
        }

        if not keys:
            msg = "Нету пар."
            await message.answer(msg)
            return


        if message.chat.type == "group":
            for key in keys:
                platform, market_type, _ = key.split(":")
                if platform_ids.get(platform) != message.chat.id:
                    continue

                symbols = await redis_client.lrange(key, -15, -1)
                if not symbols:
                    continue

                symbols = list(reversed(symbols))

                escaped_symbols = [s for s in symbols]
                msg = (
                    f"*Последние 15 пар на платформе* _{platform}_ *{market_type}:*\n"
                    + "\n".join(f"`{s}`" for s in escaped_symbols)
                )

                # Send the message to the group
                await message.answer(msg, parse_mode="MarkdownV2")
            return



        for key in keys:
            platform, market_type, _ = key.split(":")
            symbols = await redis_client.lrange(key, -15, -1)
            if not symbols:
                continue

            escaped_symbols = [s for s in symbols]
            msg = (
                f"*Последние 15 пар на платформе* _{platform}_ *{market_type}:*\n"
                + "\n".join(f"`{s}`" for s in escaped_symbols)
            )

            # Send the message to the user
            await message.answer(msg, parse_mode="MarkdownV2")