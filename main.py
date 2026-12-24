from fastapi.responses import FileResponse
import os
import asyncio
from fastapi import FastAPI
from contextlib import asynccontextmanager
from aiogram import Bot, Dispatcher
from apscheduler.schedulers.asyncio import AsyncIOScheduler

# Загружаем токен из переменных окружения (в коде его быть не должно!)
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
bot = Bot(token=TOKEN)
dp = Dispatcher()

# Планировщик
scheduler = AsyncIOScheduler()

async def run_bot():
    await dp.start_polling(bot)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # При старте приложения:
    scheduler.start()
    asyncio.create_task(run_bot()) # Запуск бота в фоне
    yield
    # При завершении работы:
    scheduler.shutdown()

app = FastAPI(lifespan=lifespan)

@app.get("/")
async def root():
    # Эта команда скажет FastAPI отправлять файл index.html при открытии сайта
    return FileResponse("static/index.html")