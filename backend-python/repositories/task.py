import uuid
from typing import List, Dict, Optional
from config.database import get_db


class TaskRepository:
    """Repository for task data access."""
    
    @staticmethod
    def get_all(date: Optional[str] = None, start_date: Optional[str] = None, end_date: Optional[str] = None) -> List[Dict]:
        """Get tasks with optional filters, joined with category info."""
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
            elif start_date and end_date:
                sql += " WHERE t.date BETWEEN ? AND ?"
                params.extend([start_date, end_date])
            sql += " ORDER BY t.date DESC, t.start_time ASC"
            
            cursor = conn.execute(sql, params)
            return [dict(row) for row in cursor.fetchall()]
    
    @staticmethod
    def create(date: str, start_time: str, end_time: str, description: str, 
               category_id: Optional[str] = None, ai_suggested_category: Optional[str] = None) -> Dict:
        """Create a new task."""
        task_id = str(uuid.uuid4())
        with get_db() as conn:
            conn.execute(
                """INSERT INTO tasks (id, date, start_time, end_time, description, category_id, ai_suggested_category) 
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (task_id, date, start_time, end_time, description, category_id, ai_suggested_category)
            )
            cursor = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
            return dict(cursor.fetchone())
    
    @staticmethod
    def update(task_id: str, date: Optional[str] = None, start_time: Optional[str] = None,
               end_time: Optional[str] = None, description: Optional[str] = None,
               category_id: Optional[str] = None) -> Optional[Dict]:
        """Update an existing task."""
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
                (date, start_time, end_time, description, category_id, task_id)
            )
            cursor = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    @staticmethod
    def delete(task_id: str) -> bool:
        """Delete a task. Returns True if deleted."""
        with get_db() as conn:
            cursor = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            return cursor.rowcount > 0
    
    @staticmethod
    def get_aggregate_stats(date: Optional[str] = None, start_date: Optional[str] = None, 
                            end_date: Optional[str] = None) -> List[Dict]:
        """Get aggregate task statistics by category."""
        with get_db() as conn:
            date_filter = ""
            params = []
            if date:
                date_filter = "WHERE t.date = ?"
                params.append(date)
            elif start_date and end_date:
                date_filter = "WHERE t.date BETWEEN ? AND ?"
                params.extend([start_date, end_date])
            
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
    
    @staticmethod
    def get_recent_with_category(limit: int = 20) -> List[Dict]:
        """Get recent tasks with category name for AI context."""
        with get_db() as conn:
            cursor = conn.execute("""
                SELECT t.*, c.name as category_name FROM tasks t 
                LEFT JOIN categories c ON t.category_id = c.id 
                ORDER BY t.date DESC, t.start_time DESC LIMIT ?
            """, (limit,))
            return [dict(row) for row in cursor.fetchall()]
    
    @staticmethod
    def get_weekly_stats() -> List[Dict]:
        """Get weekly aggregate stats for AI context."""
        with get_db() as conn:
            cursor = conn.execute("""
                SELECT c.name as category, SUM(
                    (CAST(substr(t.end_time, 1, 2) AS INTEGER) * 60 + CAST(substr(t.end_time, 4, 2) AS INTEGER)) -
                    (CAST(substr(t.start_time, 1, 2) AS INTEGER) * 60 + CAST(substr(t.start_time, 4, 2) AS INTEGER))
                ) as minutes
                FROM tasks t LEFT JOIN categories c ON t.category_id = c.id
                WHERE t.date >= date('now', '-7 days') GROUP BY c.id
            """)
            return [dict(row) for row in cursor.fetchall()]
    
    @staticmethod
    def get_stats_by_period(period: str) -> List[Dict]:
        """Get task stats for a specific period (daily, weekly, monthly)."""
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
            return [dict(row) for row in cursor.fetchall()]
