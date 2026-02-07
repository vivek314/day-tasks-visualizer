from typing import List, Dict, Optional
from repositories.task import TaskRepository
from models.schemas import TaskCreate, TaskUpdate


class TaskService:
    """Service layer for task operations."""
    
    def __init__(self):
        self.repository = TaskRepository()
    
    def get_all(self, date: Optional[str] = None, start_date: Optional[str] = None, 
                end_date: Optional[str] = None) -> List[Dict]:
        """Get tasks with optional filtering."""
        return self.repository.get_all(date, start_date, end_date)
    
    def create(self, task: TaskCreate) -> Dict:
        """Create a new task."""
        return self.repository.create(
            date=task.date,
            start_time=task.start_time,
            end_time=task.end_time,
            description=task.description,
            category_id=task.category_id,
            ai_suggested_category=task.ai_suggested_category
        )
    
    def update(self, task_id: str, task: TaskUpdate) -> Optional[Dict]:
        """Update an existing task."""
        return self.repository.update(
            task_id=task_id,
            date=task.date,
            start_time=task.start_time,
            end_time=task.end_time,
            description=task.description,
            category_id=task.category_id
        )
    
    def delete(self, task_id: str) -> bool:
        """Delete a task."""
        return self.repository.delete(task_id)
    
    def get_aggregate_stats(self, date: Optional[str] = None, start_date: Optional[str] = None,
                            end_date: Optional[str] = None) -> List[Dict]:
        """Get aggregate statistics."""
        return self.repository.get_aggregate_stats(date, start_date, end_date)
