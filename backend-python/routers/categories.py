from fastapi import APIRouter
from services.category import CategoryService
from models.schemas import CategoryCreate

router = APIRouter(prefix="/api/categories", tags=["Categories"])
service = CategoryService()


@router.get("")
def get_categories():
    """Get all categories."""
    return service.get_all()


@router.post("", status_code=201)
def create_category(category: CategoryCreate):
    """Create a new category."""
    return service.create(category)
