import os, sqlite3, json
from pathlib import Path

def connect():
    path = os.getenv("DATABASE_PATH", "./noxcode.sqlite3")
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            payload TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")

def save_project(project: dict) -> int:
    with connect() as db:
        cur = db.execute("INSERT INTO projects(title,payload) VALUES(?,?)",
                         (str(project.get("title","Sin título"))[:100], json.dumps(project, ensure_ascii=False)))
        return int(cur.lastrowid)

def list_projects():
    with connect() as db:
        rows = db.execute("SELECT id,title,created_at FROM projects ORDER BY id DESC LIMIT 100").fetchall()
        return [dict(r) for r in rows]

def get_project(project_id: int):
    with connect() as db:
        row = db.execute("SELECT payload FROM projects WHERE id=?", (project_id,)).fetchone()
        return json.loads(row["payload"]) if row else None
