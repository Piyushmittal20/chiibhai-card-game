"""Factory and helper manager for CHII BHAI AI bots."""

from __future__ import annotations

from app.bots.base_bot import BaseBot, BotDifficulty
from app.bots.easy_bot import EasyBot
from app.bots.hard_bot import HardBot
from app.bots.medium_bot import MediumBot

BOT_NAMES = [
    "Kabir (Bot)",
    "Riya (Bot)",
    "Arjun (Bot)",
    "Meera (Bot)",
]


def create_bot(difficulty: str | BotDifficulty | None = None) -> BaseBot:
    diff = (
        difficulty
        if isinstance(difficulty, BotDifficulty)
        else BotDifficulty.parse(difficulty)
    )
    if diff == BotDifficulty.EASY:
        return EasyBot()
    if diff == BotDifficulty.HARD:
        return HardBot()
    return MediumBot()


def default_bot_name(seat: int, difficulty: str) -> str:
    base = BOT_NAMES[seat % len(BOT_NAMES)].replace(" (Bot)", "")
    label = difficulty.capitalize()
    return f"{base} [{label} Bot]"
