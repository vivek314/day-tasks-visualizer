import os
import sqlite3
import uuid
from datetime import datetime, timedelta
from typing import Optional, List
from contextlib import contextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from groq import Groq

# Load environment variables
load_dotenv()

app = FastAPI(title="Day Tasks Visualizer API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database setup
DB_PATH = os.path.join(os.path.dirname(__file__), "db", "database.sqlite")
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

# AI Models configuration
AI_MODELS = {
    "primary": "llama-3.3-70b-versatile",
    "fallback": "qwen-2.5-7b-instruct"
}

# Groq client - lazy initialization
_groq_client = None

def get_groq_client():
    global _groq_client
    if _groq_client is None and os.getenv("GROQ_API_KEY"):
        try:
            _groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        except Exception as e:
            print(f"Warning: Could not initialize Groq client: {e}")
            return None
    return _groq_client


# ===== Database Helpers =====
@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_database():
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


# ===== Pydantic Models =====
class TaskCreate(BaseModel):
    date: str
    start_time: str
    end_time: str
    description: str
    category_id: Optional[str] = None
    ai_suggested_category: Optional[str] = None


class TaskUpdate(BaseModel):
    date: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    description: Optional[str] = None
    category_id: Optional[str] = None


class CategoryCreate(BaseModel):
    name: str
    color: Optional[str] = "#6366f1"
    parent_bucket: Optional[str] = None
    keywords: Optional[str] = None


class GoalCreate(BaseModel):
    title: str
    category_id: Optional[str] = None
    target_minutes: int
    period: str


class ChatMessage(BaseModel):
    message: str


class CategorizeRequest(BaseModel):
    description: str


# ===== AI Helper with Fallback =====
async def ai_completion_with_fallback(messages: list, temperature: float = 0.7, max_tokens: int = 500):
    client = get_groq_client()
    if not client:
        raise HTTPException(status_code=503, detail="Set GROQ_API_KEY environment variable")
    
    # Try primary model
    try:
        print(f"🤖 Trying primary model: {AI_MODELS['primary']}")
        completion = client.chat.completions.create(
            messages=messages,
            model=AI_MODELS["primary"],
            temperature=temperature,
            max_tokens=max_tokens
        )
        return {
            "result": completion.choices[0].message.content,
            "model": AI_MODELS["primary"],
            "fallback": False
        }
    except Exception as e:
        print(f"⚠️ Primary model failed: {e}")
        print(f"🔄 Falling back to: {AI_MODELS['fallback']}")
        
        # Try fallback model
        try:
            completion = client.chat.completions.create(
                messages=messages,
                model=AI_MODELS["fallback"],
                temperature=temperature,
                max_tokens=max_tokens
            )
            return {
                "result": completion.choices[0].message.content,
                "model": AI_MODELS["fallback"],
                "fallback": True
            }
        except Exception as fallback_error:
            print(f"❌ Fallback model also failed: {fallback_error}")
            raise HTTPException(status_code=500, detail="Both AI models failed")


# ===== Routes =====

@app.get("/api/health")
def health_check():
    return {"status": "ok", "timestamp": datetime.now().isoformat()}


# Categories
@app.get("/api/categories")
def get_categories():
    with get_db() as conn:
        cursor = conn.execute("SELECT * FROM categories ORDER BY name")
        return [dict(row) for row in cursor.fetchall()]


@app.post("/api/categories", status_code=201)
def create_category(category: CategoryCreate):
    cat_id = str(uuid.uuid4())
    with get_db() as conn:
        conn.execute(
            "INSERT INTO categories (id, name, color, parent_bucket, keywords) VALUES (?, ?, ?, ?, ?)",
            (cat_id, category.name, category.color, category.parent_bucket, category.keywords)
        )
        cursor = conn.execute("SELECT * FROM categories WHERE id = ?", (cat_id,))
        return dict(cursor.fetchone())


# Tasks
@app.get("/api/tasks")
def get_tasks(date: Optional[str] = None, startDate: Optional[str] = None, endDate: Optional[str] = None):
    with get_db() as conn:
        sql = """
            SELECT t.*, c.name as category_name, c.color as category_color
            FROM tasks t
            LEFT JOIN categories c ON t.category_id = c.id
        """
        params = []
        if date:
            sql += " WHERE t.date = ?"
            params.append(date)
        elif startDate and endDate:
            sql += " WHERE t.date BETWEEN ? AND ?"
            params.extend([startDate, endDate])
        sql += " ORDER BY t.date DESC, t.start_time ASC"
        
        cursor = conn.execute(sql, params)
        return [dict(row) for row in cursor.fetchall()]


@app.post("/api/tasks", status_code=201)
def create_task(task: TaskCreate):
    task_id = str(uuid.uuid4())
    with get_db() as conn:
        conn.execute(
            """INSERT INTO tasks (id, date, start_time, end_time, description, category_id, ai_suggested_category) 
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (task_id, task.date, task.start_time, task.end_time, task.description, task.category_id, task.ai_suggested_category)
        )
        cursor = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
        return dict(cursor.fetchone())


@app.put("/api/tasks/{task_id}")
def update_task(task_id: str, task: TaskUpdate):
    with get_db() as conn:
        conn.execute(
            """UPDATE tasks SET 
                date = COALESCE(?, date),
                start_time = COALESCE(?, start_time),
                end_time = COALESCE(?, end_time),
                description = COALESCE(?, description),
                category_id = COALESCE(?, category_id),
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?""",
            (task.date, task.start_time, task.end_time, task.description, task.category_id, task_id)
        )
        cursor = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Task not found")
        return dict(row)


@app.delete("/api/tasks/{task_id}")
def delete_task(task_id: str):
    with get_db() as conn:
        cursor = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Task not found")
        return {"message": "Task deleted successfully"}


# Stats
@app.get("/api/tasks/stats/aggregate")
def get_task_stats(date: Optional[str] = None, startDate: Optional[str] = None, endDate: Optional[str] = None):
    with get_db() as conn:
        date_filter = ""
        params = []
        if date:
            date_filter = "WHERE t.date = ?"
            params.append(date)
        elif startDate and endDate:
            date_filter = "WHERE t.date BETWEEN ? AND ?"
            params.extend([startDate, endDate])
        
        sql = f"""
            SELECT 
                c.name as category,
                c.color,
                SUM(
                    (CAST(substr(t.end_time, 1, 2) AS INTEGER) * 60 + CAST(substr(t.end_time, 4, 2) AS INTEGER)) -
                    (CAST(substr(t.start_time, 1, 2) AS INTEGER) * 60 + CAST(substr(t.start_time, 4, 2) AS INTEGER))
                ) as total_minutes
            FROM tasks t
            LEFT JOIN categories c ON t.category_id = c.id
            {date_filter}
            GROUP BY c.id
            ORDER BY total_minutes DESC
        """
        cursor = conn.execute(sql, params)
        return [dict(row) for row in cursor.fetchall()]


# Goals
@app.get("/api/goals")
def get_goals():
    with get_db() as conn:
        cursor = conn.execute("""
            SELECT g.*, c.name as category_name, c.color as category_color
            FROM goals g
            LEFT JOIN categories c ON g.category_id = c.id
        """)
        return [dict(row) for row in cursor.fetchall()]


@app.post("/api/goals", status_code=201)
def create_goal(goal: GoalCreate):
    goal_id = str(uuid.uuid4())
    with get_db() as conn:
        conn.execute(
            "INSERT INTO goals (id, title, category_id, target_minutes, period) VALUES (?, ?, ?, ?, ?)",
            (goal_id, goal.title, goal.category_id, goal.target_minutes, goal.period)
        )
        cursor = conn.execute("SELECT * FROM goals WHERE id = ?", (goal_id,))
        return dict(cursor.fetchone())


@app.delete("/api/goals/{goal_id}")
def delete_goal(goal_id: str):
    with get_db() as conn:
        cursor = conn.execute("DELETE FROM goals WHERE id = ?", (goal_id,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Goal not found")
        return {"message": "Goal deleted successfully"}


# AI Endpoints
@app.post("/api/ai/categorize")
async def categorize_task(request: CategorizeRequest):
    description = request.description
    
    with get_db() as conn:
        cursor = conn.execute("SELECT name, keywords FROM categories")
        categories = [dict(row) for row in cursor.fetchall()]
    
    # Keyword matching first (fastest)
    desc_lower = description.lower()
    for cat in categories:
        if cat["keywords"]:
            keywords = [k.strip().lower() for k in cat["keywords"].split(",")]
            if any(k in desc_lower for k in keywords if k):
                return {"category": cat["name"], "method": "keyword"}
    
    # AI with hybrid fallback
    if not get_groq_client():
        return {"category": "Other", "method": "fallback"}
    
    category_names = ", ".join(c["name"] for c in categories)
    messages = [
        {"role": "system", "content": f"Categorize tasks. Reply with ONLY the category name. Categories: {category_names}"},
        {"role": "user", "content": description}
    ]
    
    try:
        result = await ai_completion_with_fallback(messages, temperature=0.1, max_tokens=50)
        return {
            "category": result["result"].strip() if result["result"] else "Other",
            "method": "ai-fallback" if result["fallback"] else "ai",
            "model": result["model"]
        }
    except:
        return {"category": "Other", "method": "fallback"}


@app.post("/api/ai/chat")
async def chat_with_ai(request: ChatMessage):
    message = request.message
    
    if not get_groq_client():
        raise HTTPException(status_code=503, detail="Set GROQ_API_KEY environment variable")
    
    with get_db() as conn:
        # Get recent tasks
        cursor = conn.execute("""
            SELECT t.*, c.name as category_name FROM tasks t 
            LEFT JOIN categories c ON t.category_id = c.id 
            ORDER BY t.date DESC, t.start_time DESC LIMIT 20
        """)
        recent_tasks = [dict(row) for row in cursor.fetchall()]
        
        # Get weekly stats
        cursor = conn.execute("""
            SELECT c.name as category, SUM(
                (CAST(substr(t.end_time, 1, 2) AS INTEGER) * 60 + CAST(substr(t.end_time, 4, 2) AS INTEGER)) -
                (CAST(substr(t.start_time, 1, 2) AS INTEGER) * 60 + CAST(substr(t.start_time, 4, 2) AS INTEGER))
            ) as minutes
            FROM tasks t LEFT JOIN categories c ON t.category_id = c.id
            WHERE t.date >= date('now', '-7 days') GROUP BY c.id
        """)
        weekly_stats = [dict(row) for row in cursor.fetchall()]
        
        # Get goals
        cursor = conn.execute("SELECT * FROM goals")
        goals = [dict(row) for row in cursor.fetchall()]
        
        # Build context
        tasks_str = "; ".join(f"{t['date']} {t['start_time']}-{t['end_time']}: {t['description']} ({t['category_name']})" for t in recent_tasks)
        weekly_str = ", ".join(f"{s['category']}: {round((s['minutes'] or 0) / 60)}h" for s in weekly_stats)
        goals_str = ", ".join(f"{g['title']}: {g['target_minutes']}min/{g['period']}" for g in goals) if goals else "None set"
        
        context = f"Tasks (last 20): {tasks_str}\n\nWeekly: {weekly_str}\n\nGoals: {goals_str}"
        
        # Save user message
        msg_id = str(uuid.uuid4())
        conn.execute(
            "INSERT INTO chat_history (id, message, role, context) VALUES (?, ?, ?, ?)",
            (msg_id, message, "user", context)
        )
        
        # Get chat history
        cursor = conn.execute("SELECT message, role FROM chat_history ORDER BY created_at DESC LIMIT 10")
        chat_history = [dict(row) for row in cursor.fetchall()][::-1]
    
    messages = [
        {"role": "system", "content": f"You are a productivity coach. User context:\n{context}\n\nBe encouraging and specific."},
        *[{"role": h["role"], "content": h["message"]} for h in chat_history],
        {"role": "user", "content": message}
    ]
    
    result = await ai_completion_with_fallback(messages, temperature=0.7, max_tokens=500)
    reply = result["result"] or "Sorry, I could not process that."
    
    # Save assistant reply
    with get_db() as conn:
        conn.execute(
            "INSERT INTO chat_history (id, message, role) VALUES (?, ?, ?)",
            (str(uuid.uuid4()), reply, "assistant")
        )
    
    return {"reply": reply, "model": result["model"], "fallback": result["fallback"]}


@app.get("/api/ai/progress/{period}")
def get_progress(period: str):
    if period not in ["daily", "weekly", "monthly"]:
        raise HTTPException(status_code=400, detail="Use daily, weekly, or monthly")
    
    date_filters = {
        "daily": "WHERE t.date = date('now')",
        "weekly": "WHERE t.date >= date('now', '-7 days')",
        "monthly": "WHERE t.date >= date('now', '-30 days')"
    }
    
    with get_db() as conn:
        cursor = conn.execute(f"""
            SELECT c.name as category, c.color, COUNT(t.id) as task_count,
                SUM((CAST(substr(t.end_time, 1, 2) AS INTEGER) * 60 + CAST(substr(t.end_time, 4, 2) AS INTEGER)) -
                    (CAST(substr(t.start_time, 1, 2) AS INTEGER) * 60 + CAST(substr(t.start_time, 4, 2) AS INTEGER))) as total_minutes
            FROM tasks t LEFT JOIN categories c ON t.category_id = c.id
            {date_filters[period]} GROUP BY c.id ORDER BY total_minutes DESC
        """)
        stats = [dict(row) for row in cursor.fetchall()]
        
        cursor = conn.execute("""
            SELECT g.*, c.name as category_name FROM goals g 
            LEFT JOIN categories c ON g.category_id = c.id WHERE g.period = ?
        """, (period,))
        goals = [dict(row) for row in cursor.fetchall()]
        
        goals_with_progress = []
        for goal in goals:
            stat = next((s for s in stats if s["category"] == goal["category_name"]), None)
            actual = stat["total_minutes"] if stat and stat["total_minutes"] else 0
            goals_with_progress.append({
                **goal,
                "actual_minutes": actual,
                "progress_percent": round((actual / goal["target_minutes"]) * 100) if goal["target_minutes"] else 0
            })
        
        total_minutes = sum(s["total_minutes"] or 0 for s in stats)
        
        return {
            "period": period,
            "total_hours": round(total_minutes / 60 * 10) / 10,
            "categories": stats,
            "goals": goals_with_progress
        }


# Initialize database on startup
@app.on_event("startup")
def startup():
    init_database()
    print("🚀 Day Tasks Visualizer API (Python/FastAPI) running!")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=3000)
