import sqlite3
import datetime
import os
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
from aiogram import Bot, Dispatcher
from apscheduler.schedulers.asyncio import AsyncIOScheduler

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
bot = Bot(token=TOKEN)
dp = Dispatcher()
MSK = datetime.timezone(datetime.timedelta(hours=3))

def get_db():
    return sqlite3.connect("walks.db")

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
    # Планировщик остается прежним...
    yield

app = FastAPI(lifespan=lifespan)

@app.get("/")
async def root(): return FileResponse("static/index.html")

@app.post("/checkin")
async def check_in(request: Request):
    data = await request.json()
    user_id = str(data["user_id"])
    # Объединяем дату и время из запроса
    dt_str = f"{data['date']} {data['time']}"
    dt = datetime.datetime.fromisoformat(dt_str)
    is_morning = dt.hour < 14
    
    db = get_db()
    rows = db.execute("SELECT walk_time FROM walks WHERE user_id = ? AND date(walk_time) = ?", 
                      (user_id, data['date'])).fetchall()
    
    for r in rows:
        t = datetime.datetime.fromisoformat(r[0])
        if (is_morning and t.hour < 14) or (not is_morning and t.hour >= 14):
            db.close()
            return {"status": "error", "message": "В этот период (утро/вечер) отметка уже есть!"}

    db.execute("INSERT INTO walks (user_id, user_name, walk_time) VALUES (?, ?, ?)", 
               (user_id, data["user_name"], dt.isoformat()))
    db.commit()
    db.close()
    return {"status": "ok"}

@app.get("/walks")
async def get_walks():
    db = get_db()
    rows = db.execute("SELECT id, user_id, user_name, walk_time FROM walks").fetchall()
    db.close()
    return [{"id": r[0], "title": f"{r[2]} {datetime.datetime.fromisoformat(r[3]).strftime('%H:%M')}", 
             "start": r[3][:10], "extendedProps": {"user_id": r[1]}} for r in rows]

@app.post("/delete-walk")
async def delete_walk(request: Request):
    data = await request.json()
    db = get_db()
    db.execute("DELETE FROM walks WHERE id = ?", (data["id"],))
    db.commit()
    db.close()
    return {"status": "ok"}