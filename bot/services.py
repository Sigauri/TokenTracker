
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from models import Base, User
from aiogram import Bot, Dispatcher

async def get_all_user_ids(session: AsyncSession) -> list[int]:
    result = await session.execute(select(User.id))
    user_ids = [row[0] for row in result.all()]
    return user_ids



async def broadcast_message(bot: Bot, session: AsyncSession, text: str):
    user_ids = await get_all_user_ids(session)
    for user_id in user_ids:
        try:
            await bot.send_message(chat_id=user_id, text=text)
        except Exception as e:
            # Handle exceptions (blocked bot, invalid user, etc)
            print(f"Failed to send message to {user_id}: {e}")

