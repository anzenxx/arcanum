import sqlite3
import os
import sys
from datetime import datetime


def _base_dir() -> str:
    """Папка рядом с .exe (при сборке) или корень проекта (при разработке)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


DB_PATH = os.path.join(_base_dir(), "arcanum.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with get_connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS projects (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                title       TEXT NOT NULL,
                author      TEXT DEFAULT '',
                genre       TEXT DEFAULT 'fantasy',
                tone        TEXT DEFAULT 'neutral',
                style_prompt TEXT DEFAULT '',
                created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS chapters (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id       INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                title            TEXT NOT NULL,
                file_path        TEXT DEFAULT '',
                status           TEXT DEFAULT 'idle',
                batch_id         TEXT DEFAULT '',
                original_text    TEXT DEFAULT '',
                translation_text TEXT DEFAULT '',
                tokens_used      INTEGER DEFAULT 0,
                cost_usd         REAL DEFAULT 0.0,
                created_at       DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at       DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS glossary (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id   INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                original     TEXT NOT NULL,
                translation  TEXT NOT NULL,
                category     TEXT DEFAULT 'term',
                notes        TEXT DEFAULT ''
            );
        """)


# ── Projects ──────────────────────────────────────────────

def create_project(title, author="", genre="fantasy", tone="neutral", style_prompt=""):
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO projects (title, author, genre, tone, style_prompt) VALUES (?,?,?,?,?)",
            (title, author, genre, tone, style_prompt)
        )
        return cur.lastrowid


def get_all_projects():
    with get_connection() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM projects ORDER BY created_at DESC")]


def get_project(project_id):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
        return dict(row) if row else None


def update_project(project_id, **kwargs):
    allowed = {"title", "author", "genre", "tone", "style_prompt"}
    fields = {k: v for k, v in kwargs.items() if k in allowed}
    if not fields:
        return
    sets = ", ".join(f"{k}=?" for k in fields)
    with get_connection() as conn:
        conn.execute(f"UPDATE projects SET {sets} WHERE id=?", (*fields.values(), project_id))


def delete_project(project_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM projects WHERE id=?", (project_id,))


# ── Chapters ──────────────────────────────────────────────

def create_chapter(project_id, title, file_path="", original_text=""):
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO chapters (project_id, title, file_path, original_text) VALUES (?,?,?,?)",
            (project_id, title, file_path, original_text)
        )
        return cur.lastrowid


def get_chapters(project_id):
    with get_connection() as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM chapters WHERE project_id=? ORDER BY id", (project_id,)
        )]


def get_chapter(chapter_id):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM chapters WHERE id=?", (chapter_id,)).fetchone()
        return dict(row) if row else None


def update_chapter(chapter_id, **kwargs):
    allowed = {"title", "status", "batch_id", "original_text", "translation_text",
               "tokens_used", "cost_usd", "file_path"}
    fields = {k: v for k, v in kwargs.items() if k in allowed}
    if not fields:
        return
    fields["updated_at"] = datetime.now().isoformat()
    sets = ", ".join(f"{k}=?" for k in fields)
    with get_connection() as conn:
        conn.execute(f"UPDATE chapters SET {sets} WHERE id=?", (*fields.values(), chapter_id))


def delete_chapter(chapter_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM chapters WHERE id=?", (chapter_id,))


# ── Glossary ──────────────────────────────────────────────

def add_glossary_entry(project_id, original, translation, category="term", notes=""):
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO glossary (project_id, original, translation, category, notes) VALUES (?,?,?,?,?)",
            (project_id, original, translation, category, notes)
        )
        return cur.lastrowid


def get_glossary(project_id, category=None):
    with get_connection() as conn:
        if category:
            return [dict(r) for r in conn.execute(
                "SELECT * FROM glossary WHERE project_id=? AND category=? ORDER BY original",
                (project_id, category)
            )]
        return [dict(r) for r in conn.execute(
            "SELECT * FROM glossary WHERE project_id=? ORDER BY category, original",
            (project_id,)
        )]


def update_glossary_entry(entry_id, **kwargs):
    allowed = {"original", "translation", "category", "notes"}
    fields = {k: v for k, v in kwargs.items() if k in allowed}
    if not fields:
        return
    sets = ", ".join(f"{k}=?" for k in fields)
    with get_connection() as conn:
        conn.execute(f"UPDATE glossary SET {sets} WHERE id=?", (*fields.values(), entry_id))


def delete_glossary_entry(entry_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM glossary WHERE id=?", (entry_id,))
