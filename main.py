import sqlite3
import datetime
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager

# Настройка часового пояса (Москва, UTC+3)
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
    yield

app = FastAPI(lifespan=lifespan)

@app.get("/")
async def root():
    return FileResponse("static/index.html")

@app.post("/checkin")
async def check_in(request: Request):
    data = await request.json()
    user_id = str(data["user_id"])
    now = datetime.datetime.now(MSK)
    today_str = now.strftime("%Y-%m-%d")
    is_morning = now.hour < 14
    
    db = get_db()
    # Получаем все отметки пользователя за сегодня
    rows = db.execute("SELECT walk_time FROM walks WHERE user_id = ? AND date(walk_time) = ?", 
                      (user_id, today_str)).fetchall()
    
    # Логика проверки
    for r in rows:
        t = datetime.datetime.fromisoformat(r[0])
        already_morning = t.hour < 14
        if is_morning and already_morning:
            return {"status": "error", "message": "Утренняя отметка уже есть!"}
        if not is_morning and not already_morning:
            return {"status": "error", "message": "Вечерняя отметка уже есть!"}

    db.execute("INSERT INTO walks (user_id, user_name, walk_time) VALUES (?, ?, ?)", 
               (user_id, data["user_name"], now.isoformat()))
    db.commit()
    db.close()
    return {"status": "ok"}

@app.get("/walks")
async def get_walks():
    db = get_db()
    rows = db.execute("SELECT id, user_id, user_name, walk_time FROM walks").fetchall()
    db.close()
    events = []
    for r in rows:
        # Парсим время и переводим в МСК
        dt = datetime.datetime.fromisoformat(r[3]).astimezone(MSK)
        events.append({
            "id": r[0],
            "title": f"{r[2]} {dt.strftime('%H:%M')}", 
            "start": dt.strftime("%Y-%m-%d"),
            "extendedProps": {"user_id": r[1]}
        })
    return events

@app.post("/delete-walk")
async def delete_walk(request: Request):
    data = await request.json()
    db = get_db()
    # Удаляем запись только если ID совпадает
    db.execute("DELETE FROM walks WHERE id = ?", (data["id"],))
    db.commit()
    db.close()
    return {"status": "ok"}