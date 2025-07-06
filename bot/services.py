
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from bot.models import Base, User
from aiogram import Bot, Dispatcher
from bot.logger import logger

from common.settings import settings

async def get_all_user_ids(session: AsyncSession) -> list[int]:
    result = await session.execute(select(User.id))
    user_ids = [row[0] for row in result.all()]
    return user_ids



async def broadcast_message_users(bot: Bot, session: AsyncSession, text: str, parse_mode: str = "MarkdownV2") -> None:
    logger.info(f"Broadcasting message {text}")
    user_ids = await get_all_user_ids(session)
    
    for user_id in user_ids:
        try:
            await bot.send_message(chat_id=user_id, text=text, parse_mode=parse_mode)
        except Exception as e:
            # Handle exceptions (blocked bot, invalid user, etc)
            print(f"Failed to send message to {user_id}: {e}")

async def broadcast_message_groups(bot: Bot, platform: str, text: str, parse_mode: str = "MarkdownV2") -> None:
    logger.info(f"Broadcasting message to the {platform} group: {text}")

    group_ids = {
        "binance": settings.binance_group_id,
        "bingx": settings.bingx_group_id,
        "bitget": settings.bitget_group_id,
    }

    try:
        await bot.send_message(chat_id=group_ids[platform], text=text, parse_mode=parse_mode)
    except Exception as e:
        # Handle exceptions (blocked bot, invalid group, etc)
        print(f"Failed to send message to group {platform}: {e}")


    # for group_id in group_ids:
    #     try:
    #         await bot.send_message(chat_id=group_id, text=text, parse_mode=parse_mode)
    #     except Exception as e:
    #         # Handle exceptions (blocked bot, invalid group, etc)
    #         print(f"Failed to send message to group {group_id}: {e}")