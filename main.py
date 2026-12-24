import logging
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from aiogram import Bot, Dispatcher, types
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import sqlite3

# Настройки
TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
bot = Bot(token=TOKEN)
dp = Dispatcher()
scheduler = AsyncIOScheduler()

@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.start()
    yield
    scheduler.shutdown()

app = FastAPI(lifespan=lifespan)

# База данных: простая sqlite
def init_db():
    conn = sqlite3.connect('walks.db')
    conn.execute('CREATE TABLE IF NOT EXISTS walks (user TEXT, time TIMESTAMP)')
    conn.commit()
    conn.close()

init_db()

@app.get("/")
async def get_index():
    with open("static/index.html", "r") as f:
        return HTMLResponse(f.read())

@app.post("/checkin")
async def check_in(data: dict):
    # Логика сохранения прогулки
    return {"status": "ok"}

# Планировщик уведомлений
scheduler.add_job(lambda: print("Check walks..."), 'cron', hour='12,23') # Упрощенно

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)