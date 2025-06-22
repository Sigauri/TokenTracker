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
    async with async_session() as session:
        latest_symbols.reverse()
        msg = "Последние пары\n" + "\n".join(f"- {sym}" for sym in latest_symbols)
        await broadcast_message(message.bot, session=session, text=msg)