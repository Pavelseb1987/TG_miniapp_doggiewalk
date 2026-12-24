import logging
from fastapi import FastAPI, Request
from aiogram import Bot, Dispatcher, types
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import sqlite3

# Настройки
TOKEN = "8996814763:AAGkBLMpIdmYPfXc81Vnz1Y3gv_mI2_2V8U"
bot = Bot(token=TOKEN)
dp = Dispatcher()
app = FastAPI()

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
        return types.HTMLResponse(f.read())

@app.post("/checkin")
async def check_in(data: dict):
    # Логика сохранения прогулки
    return {"status": "ok"}

# Планировщик уведомлений
scheduler = AsyncIOScheduler()
scheduler.add_job(lambda: print("Check walks..."), 'cron', hour='12,23') # Упрощенно
scheduler.start()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)