from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command
from db import async_session

from models import User
from sqlalchemy import select
from bot.state import latest_symbols
from services import get_all_user_ids, broadcast_message
router: Router = Router()



@router.message(Command("last"))
async def process_any_message(message: Message):
    async with async_session():
        # Последние 30 символов — 15 спот и 15 фьючерсов
        if len(latest_symbols) < 30:
            await message.answer("Недостаточно данных для отображения последних пар.")
            return

        # Разделяем на спотовые и фьючерсные
        symbols = list(latest_symbols)[-30:]  # Последние 30, если вдруг больше
        spot = symbols[:15]
        futures = symbols[15:]

        spot.reverse()
        futures.reverse()

        msg = (
            "📊 Последние пары:\n\n"
            "🔹 Спот:\n" +
            "\n".join(f"- {sym}" for sym in spot) +
            "\n\n-----------\n\n"
            "🔸 Фьючерсы:\n" +
            "\n".join(f"- {sym}" for sym in futures)
        )

        await message.answer(msg)