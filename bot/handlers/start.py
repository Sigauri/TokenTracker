from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command
from bot.db import async_session

from bot.models import User
from sqlalchemy import select

router: Router = Router()


@router.message(Command("start"))
async def process_any_message(message: Message):
    async with async_session() as session:
        result = await session.execute(select(User).where(User.id == message.from_user.id))
        user = result.scalar_one_or_none()

        if not user :
            user = User(id=message.from_user.id)
            session.add(user)
            await session.commit()

    user_id = str(message.from_user.id)
    await message.answer("Добро пожаловать!")
