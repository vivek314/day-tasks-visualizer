from typing import Dict
from repositories.task import TaskRepository
from repositories.goal import GoalRepository


class ProgressService:
    """Service for calculating progress metrics."""
    
    def __init__(self):
        self.task_repository = TaskRepository()
        self.goal_repository = GoalRepository()
    
    def get_progress(self, period: str) -> Dict:
        """Get progress metrics for a period."""
        stats = self.task_repository.get_stats_by_period(period)
        goals = self.goal_repository.get_by_period(period)
        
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
