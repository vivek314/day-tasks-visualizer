from typing import Optional
from fastapi import APIRouter, HTTPException
from services.task import TaskService
from models.schemas import TaskCreate, TaskUpdate

router = APIRouter(prefix="/api/tasks", tags=["Tasks"])
service = TaskService()


@router.get("")
def get_tasks(date: Optional[str] = None, startDate: Optional[str] = None, endDate: Optional[str] = None):
    """Get tasks with optional date filters."""
    return service.get_all(date=date, start_date=startDate, end_date=endDate)


@router.post("", status_code=201)
def create_task(task: TaskCreate):
    """Create a new task."""
    return service.create(task)


@router.put("/{task_id}")
def update_task(task_id: str, task: TaskUpdate):
    """Update an existing task."""
    result = service.update(task_id, task)
    if not result:
        raise HTTPException(status_code=404, detail="Task not found")
    return result


@router.delete("/{task_id}")
def delete_task(task_id: str):
    """Delete a task."""
    if not service.delete(task_id):
        raise HTTPException(status_code=404, detail="Task not found")
    return {"message": "Task deleted successfully"}


@router.get("/stats/aggregate")
def get_task_stats(date: Optional[str] = None, startDate: Optional[str] = None, endDate: Optional[str] = None):
    """Get aggregate task statistics by category."""
    return service.get_aggregate_stats(date=date, start_date=startDate, end_date=endDate)
