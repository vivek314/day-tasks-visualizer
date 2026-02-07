import uuid
from typing import List, Dict, Optional
from config.database import get_db


class ChatHistoryRepository:
    """Repository for chat history data access."""
    
    @staticmethod
    def save_message(message: str, role: str, context: Optional[str] = None) -> str:
        """Save a chat message. Returns the message ID."""
        msg_id = str(uuid.uuid4())
        with get_db() as conn:
            conn.execute(
                "INSERT INTO chat_history (id, message, role, context) VALUES (?, ?, ?, ?)",
                (msg_id, message, role, context)
            )
        return msg_id
    
    @staticmethod
    def get_recent_history(limit: int = 10) -> List[Dict]:
        """Get recent chat history in chronological order."""
        with get_db() as conn:
            cursor = conn.execute(
                "SELECT message, role FROM chat_history ORDER BY created_at DESC LIMIT ?",
                (limit,)
            )
            return [dict(row) for row in cursor.fetchall()][::-1]  # Reverse for chronological order
