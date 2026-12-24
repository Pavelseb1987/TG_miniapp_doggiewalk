import sqlite3
import datetime
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager

def get_db():
    return sqlite3.connect("walks.db")

@asynccontextmanager
async def lifespan(app: FastAPI):
    db = get_db()
    # Добавили ID для удаления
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
    db = get_db()
    # Сохраняем ID и имя
    db.execute("INSERT INTO walks (user_id, user_name, walk_time) VALUES (?, ?, ?)", 
               (str(data["user_id"]), data["user_name"], datetime.datetime.now().isoformat()))
    db.commit()
    db.close()
    return {"status": "ok"}

@app.get("/walks")
async def get_walks():
    db = get_db()
    rows = db.execute("SELECT id, user_id, user_name, walk_time FROM walks").fetchall()
    db.close()
    # Возвращаем полные данные для календаря
    events = [{
        "id": r[0],
        "title": f"{r[2]} ({r[3][11:16]})", # Имя + Время (чч:мм)
        "start": r[3][:10],
        "extendedProps": {"user_id": r[1]} # Сохраняем ID автора
    } for r in rows]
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