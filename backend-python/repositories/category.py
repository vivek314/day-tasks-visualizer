import uuid
from typing import List, Dict, Optional
from config.database import get_db


class CategoryRepository:
    """Repository for category data access."""
    
    @staticmethod
    def get_all() -> List[Dict]:
        """Get all categories ordered by name."""
        with get_db() as conn:
            cursor = conn.execute("SELECT * FROM categories ORDER BY name")
            return [dict(row) for row in cursor.fetchall()]
    
    @staticmethod
    def get_names_and_keywords() -> List[Dict]:
        """Get category names and keywords for AI categorization."""
        with get_db() as conn:
            cursor = conn.execute("SELECT name, keywords FROM categories")
            return [dict(row) for row in cursor.fetchall()]
    
    @staticmethod
    def create(name: str, color: str, parent_bucket: Optional[str], keywords: Optional[str]) -> Dict:
        """Create a new category."""
        cat_id = str(uuid.uuid4())
        with get_db() as conn:
            conn.execute(
                "INSERT INTO categories (id, name, color, parent_bucket, keywords) VALUES (?, ?, ?, ?, ?)",
                (cat_id, name, color, parent_bucket, keywords)
            )
            cursor = conn.execute("SELECT * FROM categories WHERE id = ?", (cat_id,))
            return dict(cursor.fetchone())
