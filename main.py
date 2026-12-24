import os
import sqlite3
import datetime
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager

# Подключение к БД
def get_db():
    conn = sqlite3.connect("walks.db")
    return conn

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Создаем таблицу при старте
    db = get_db()
    db.execute("CREATE TABLE IF NOT EXISTS walks (user_id TEXT, walk_time TIMESTAMP)")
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
    user_id = data.get("user")
    db = get_db()
    db.execute("INSERT INTO walks VALUES (?, ?)", (user_id, datetime.datetime.now()))
    db.commit()
    db.close()
    return {"status": "ok"}

@app.get("/walks")
async def get_walks():
    db = get_db()
    rows = db.execute("SELECT walk_time FROM walks").fetchall()
    db.close()
    # FullCalendar ждет формат [{'title': 'Прогулка', 'start': 'YYYY-MM-DD'}]
    events = [{"title": "🐕", "start": r[0][:10]} for r in rows]
    return events