from typing import List, Dict, Optional
from repositories.goal import GoalRepository
from models.schemas import GoalCreate


class GoalService:
    """Service layer for goal operations."""
    
    def __init__(self):
        self.repository = GoalRepository()
    
    def get_all(self) -> List[Dict]:
        """Get all goals."""
        return self.repository.get_all()
    
    def create(self, goal: GoalCreate) -> Dict:
        """Create a new goal."""
        return self.repository.create(
            title=goal.title,
            target_minutes=goal.target_minutes,
            period=goal.period,
            category_id=goal.category_id
        )
    
    def delete(self, goal_id: str) -> bool:
        """Delete a goal."""
        return self.repository.delete(goal_id)
