from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
import psycopg2
from psycopg2.extras import RealDictCursor

app = FastAPI()
templates = Jinja2Templates(directory="templates")

# --- НАСТРОЙКИ БАЗЫ ДАННЫХ ---
DB_HOST = "172.20.10.2"  # Укажи IP-адрес второй виртуалки
DB_NAME = "notes_db"
DB_USER = "vovapain"
DB_PASS = "vovapain" # Укажи пароль, который ты создал на VM2

def get_db_connection():
    # Подключаемся к удаленному серверу PostgreSQL
    conn = psycopg2.connect(
        host=DB_HOST,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASS,
        cursor_factory=RealDictCursor # Чтобы данные возвращались как словари
    )
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    # В Postgres используется тип SERIAL для автоинкремента ID
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id SERIAL PRIMARY KEY,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

# Создаем таблицу при запуске (если ее еще нет)
try:
    init_db()
except Exception as e:
    print(f"Ошибка при подключении к БД: {e}")

# --- API ЭНДПОИНТЫ ---

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM notes ORDER BY created_at DESC")
    notes = cursor.fetchall()
    conn.close()
    
    # Преобразуем каждую заметку, чтобы дата стала строкой без секунд
    formatted_notes = []
    for note in notes:
        # dict(note) нужен, чтобы мы могли изменить значение, так как RealDictRow защищен от записи
        note_dict = dict(note) 
        if note_dict['created_at']:
            # Превращаем объект datetime в строку формата YYYY-MM-DD HH:MM
            note_dict['created_at'] = note_dict['created_at'].strftime("%Y-%m-%d %H:%M")
        formatted_notes.append(note_dict)

    return templates.TemplateResponse(request=request, name="index.html", context={"notes": formatted_notes})

@app.post("/add")
async def add_note(title: str = Form(...), content: str = Form(...)):
    if title.strip() and content.strip():
        conn = get_db_connection()
        cursor = conn.cursor()
        # В Postgres параметры передаются через %s
        cursor.execute("INSERT INTO notes (title, content) VALUES (%s, %s)", (title, content))
        conn.commit()
        conn.close()
    return RedirectResponse(url="/", status_code=303)

@app.post("/delete/{note_id}")
async def delete_note(note_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM notes WHERE id = %s", (note_id,))
    conn.commit()
    conn.close()
    return RedirectResponse(url="/", status_code=303)