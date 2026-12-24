import sqlite3
import datetime
import asyncio
import os
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
from aiogram import Bot, Dispatcher
from apscheduler.schedulers.asyncio import AsyncIOScheduler

# Настройки
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
bot = Bot(token=TOKEN)
dp = Dispatcher()
MSK = datetime.timezone(datetime.timedelta(hours=3))

def get_db():
    return sqlite3.connect("walks.db")

# --- Логика уведомлений ---
async def notify_users(message: str):
    db = get_db()
    users = db.execute("SELECT DISTINCT user_id FROM walks").fetchall()
    db.close()
    for u in users:
        try:
            await bot.send_message(chat_id=u[0], text=message)
        except: pass

async def check_walks_morning():
    db = get_db()
    today = datetime.datetime.now(MSK).strftime("%Y-%m-%d")
    count = db.execute("SELECT count(*) FROM walks WHERE date(walk_time) = ? AND strftime('%H', walk_time) < '13'", (today,)).fetchone()[0]
    db.close()
    if count == 0:
        await notify_users("⚠️ Внимание! Утренняя прогулка еще не отмечена. Кто-то забыл поставить отметку?")

async def check_walks_evening():
    db = get_db()
    today = datetime.datetime.now(MSK).strftime("%Y-%m-%d")
    count = db.execute("SELECT count(*) FROM walks WHERE date(walk_time) = ? AND strftime('%H', walk_time) >= '13'", (today,)).fetchone()[0]
    db.close()
    if count == 0:
        await notify_users("⚠️ Внимание! Вечерняя прогулка еще не отмечена. Нужно погулять!")

async def check_inactive():
    db = get_db()
    users = db.execute("SELECT DISTINCT user_id FROM walks").fetchall()
    limit = (datetime.datetime.now(MSK) - datetime.timedelta(days=3)).isoformat()
    for u in users:
        last = db.execute("SELECT max(walk_time) FROM walks WHERE user_id = ?", (u[0],)).fetchone()[0]
        if last < limit:
            try: await bot.send_message(chat_id=u[0], text="Вы не гуляли с собакой уже 3 дня! Собака грустит.")
            except: pass
    db.close()

@asynccontextmanager
async def lifespan(app: FastAPI):
    db = get_db()
    db.execute("""CREATE TABLE IF NOT EXISTS walks (
        id INTEGER PRIMARY KEY AUTOINCREMENT, 
        user_id TEXT, 
        user_name TEXT, 
        walk_time TIMESTAMP
    )""")
    db.commit()
    db.close()
    
    # Запуск планировщика
    scheduler = AsyncIOScheduler(timezone="Europe/Moscow")
    scheduler.add_job(check_walks_morning, 'cron', hour=12, minute=30)
    scheduler.add_job(check_walks_evening, 'cron', hour=23, minute=30)
    scheduler.add_job(check_inactive, 'cron', hour=0, minute=5)
    scheduler.start()
    yield

app = FastAPI(lifespan=lifespan)

@app.get("/")
async def root(): return FileResponse("static/index.html")

@app.post("/checkin")
async def check_in(request: Request):
    data = await request.json()
    user_id = str(data["user_id"])
    now = datetime.datetime.now(MSK)
    today_str = now.strftime("%Y-%m-%d")
    is_morning = now.hour < 14
    
    db = get_db()
    rows = db.execute("SELECT walk_time FROM walks WHERE user_id = ? AND date(walk_time) = ?", (user_id, today_str)).fetchall()
    for r in rows:
        t = datetime.datetime.fromisoformat(r[0])
        if (is_morning and t.hour < 14) or (not is_morning and t.hour >= 14):
            db.close()
            return {"status": "error", "message": "В этот период прогулка уже отмечена!"}

    db.execute("INSERT INTO walks (user_id, user_name, walk_time) VALUES (?, ?, ?)", (user_id, data["user_name"], now.isoformat()))
    db.commit()
    db.close()
    return {"status": "ok"}

@app.get("/walks")
async def get_walks():
    db = get_db()
    rows = db.execute("SELECT id, user_id, user_name, walk_time FROM walks").fetchall()
    db.close()
    events = [{"id": r[0], "title": f"{r[2]} {datetime.datetime.fromisoformat(r[3]).astimezone(MSK).strftime('%H:%M')}", 
               "start": r[3][:10], "extendedProps": {"user_id": r[1]}} for r in rows]
    return events

@app.post("/delete-walk")
async def delete_walk(request: Request):
    data = await request.json()
    db = get_db()
    db.execute("DELETE FROM walks WHERE id = ?", (data["id"],))
    db.commit()
    db.close()
    return {"status": "ok"}