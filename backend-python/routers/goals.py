from fastapi import APIRouter, HTTPException
from services.goal import GoalService
from models.schemas import GoalCreate

router = APIRouter(prefix="/api/goals", tags=["Goals"])
service = GoalService()


@router.get("")
def get_goals():
    """Get all goals."""
    return service.get_all()


@router.post("", status_code=201)
def create_goal(goal: GoalCreate):
    """Create a new goal."""
    return service.create(goal)


@router.delete("/{goal_id}")
def delete_goal(goal_id: str):
    """Delete a goal."""
    if not service.delete(goal_id):
        raise HTTPException(status_code=404, detail="Goal not found")
    return {"message": "Goal deleted successfully"}
