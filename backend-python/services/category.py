from typing import List, Dict, Optional
from repositories.category import CategoryRepository
from models.schemas import CategoryCreate


class CategoryService:
    """Service layer for category operations."""
    
    def __init__(self):
        self.repository = CategoryRepository()
    
    def get_all(self) -> List[Dict]:
        """Get all categories."""
        return self.repository.get_all()
    
    def create(self, category: CategoryCreate) -> Dict:
        """Create a new category."""
        return self.repository.create(
            name=category.name,
            color=category.color,
            parent_bucket=category.parent_bucket,
            keywords=category.keywords
        )
