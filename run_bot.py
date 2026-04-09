"""
Run the Telegram bot standalone (without the FastAPI server).
Useful for testing the bot independently.

Usage: python run_bot.py
"""

import logging
from app.telegram.bot import start_polling

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    start_polling()
