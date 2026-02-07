from typing import Optional
from pydantic import BaseModel


class TaskCreate(BaseModel):
    """Schema for creating a new task."""
    date: str
    start_time: str
    end_time: str
    description: str
    category_id: Optional[str] = None
    ai_suggested_category: Optional[str] = None


class TaskUpdate(BaseModel):
    """Schema for updating an existing task."""
    date: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    description: Optional[str] = None
    category_id: Optional[str] = None


class CategoryCreate(BaseModel):
    """Schema for creating a new category."""
    name: str
    color: Optional[str] = "#6366f1"
    parent_bucket: Optional[str] = None
    keywords: Optional[str] = None


class GoalCreate(BaseModel):
    """Schema for creating a new goal."""
    title: str
    category_id: Optional[str] = None
    target_minutes: int
    period: str


class ChatMessage(BaseModel):
    """Schema for AI chat messages."""
    message: str


class CategorizeRequest(BaseModel):
    """Schema for AI categorization requests."""
    description: str
