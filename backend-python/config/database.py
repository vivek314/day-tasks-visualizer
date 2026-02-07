import os
import sqlite3
import uuid
from contextlib import contextmanager
from config.logging import logger
from config.settings import settings

# Ensure db directory exists
os.makedirs(settings.DB_DIR, exist_ok=True)
DB_PATH = settings.DB_PATH
logger.info(f"Database path: {DB_PATH}")


@contextmanager
def get_db():
    """Database connection context manager."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_database():
    """Initialize database tables and seed default data."""
    with get_db() as conn:
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS categories (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL UNIQUE,
                color TEXT DEFAULT '#6366f1',
                parent_bucket TEXT,
                keywords TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY,
                date TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                description TEXT NOT NULL,
                category_id TEXT,
                ai_suggested_category TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (category_id) REFERENCES categories(id)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS goals (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                category_id TEXT,
                target_minutes INTEGER NOT NULL,
                period TEXT NOT NULL CHECK(period IN ('daily', 'weekly', 'monthly')),
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (category_id) REFERENCES categories(id)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chat_history (
                id TEXT PRIMARY KEY,
                message TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                context TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Insert default categories if empty
        cursor.execute("SELECT COUNT(*) FROM categories")
        if cursor.fetchone()[0] == 0:
            default_categories = [
                ("Coding", "#6366f1", "Technical", "leetcode,gfg,hackerrank,codeforces,programming"),
                ("Low Level Design", "#8b5cf6", "Technical", "lld,design patterns,elevator,parking,splitwise"),
                ("High Level Design", "#a855f7", "Technical", "hld,system design,architecture,scalability"),
                ("Learning", "#ec4899", "Growth", "course,tutorial,reading,study"),
                ("Work", "#f97316", "Professional", "meeting,office,project,task"),
                ("Exercise", "#22c55e", "Health", "gym,workout,running,yoga"),
                ("Other", "#64748b", "Misc", ""),
            ]
            for name, color, parent, keywords in default_categories:
                cursor.execute(
                    "INSERT INTO categories (id, name, color, parent_bucket, keywords) VALUES (?, ?, ?, ?, ?)",
                    (str(uuid.uuid4()), name, color, parent, keywords)
                )
