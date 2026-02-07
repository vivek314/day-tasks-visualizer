import uuid
from typing import List, Dict, Optional
from config.database import get_db


class GoalRepository:
    """Repository for goal data access."""
    
    @staticmethod
    def get_all() -> List[Dict]:
        """Get all goals with category info."""
        with get_db() as conn:
            cursor = conn.execute("""
                SELECT g.*, c.name as category_name, c.color as category_color
                FROM goals g
                LEFT JOIN categories c ON g.category_id = c.id
            """)
            return [dict(row) for row in cursor.fetchall()]
    
    @staticmethod
    def get_by_period(period: str) -> List[Dict]:
        """Get goals for a specific period with category info."""
        with get_db() as conn:
            cursor = conn.execute("""
                SELECT g.*, c.name as category_name FROM goals g 
                LEFT JOIN categories c ON g.category_id = c.id WHERE g.period = ?
            """, (period,))
            return [dict(row) for row in cursor.fetchall()]
    
    @staticmethod
    def create(title: str, target_minutes: int, period: str, category_id: Optional[str] = None) -> Dict:
        """Create a new goal."""
        goal_id = str(uuid.uuid4())
        with get_db() as conn:
            conn.execute(
                "INSERT INTO goals (id, title, category_id, target_minutes, period) VALUES (?, ?, ?, ?, ?)",
                (goal_id, title, category_id, target_minutes, period)
            )
            cursor = conn.execute("SELECT * FROM goals WHERE id = ?", (goal_id,))
            return dict(cursor.fetchone())
    
    @staticmethod
    def delete(goal_id: str) -> bool:
        """Delete a goal. Returns True if deleted."""
        with get_db() as conn:
            cursor = conn.execute("DELETE FROM goals WHERE id = ?", (goal_id,))
            return cursor.rowcount > 0
