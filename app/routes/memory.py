from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.memento_service import memento_service

router = APIRouter(prefix="/api/memory", tags=["Memory"])

class MemoryCreate(BaseModel):
    category: str = Field("tech_stack", description="tech_stack, project_context, preference, reviewed_update")
    key: str = Field(..., description="Unique key for the context item")
    value: str = Field(..., description="Description or value")

@router.get("")
def get_memory_items(
    category: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Returns actual saved team memory and memory service status."""
    items = memento_service.get_memories(db, category=category)
    return {
        "status": memento_service.status,
        "items": [
            {
                "id": i.id,
                "category": i.category,
                "key": i.key,
                "value": i.value,
                "created_at": i.created_at.isoformat() if i.created_at else None,
                "updated_at": i.updated_at.isoformat() if i.updated_at else None,
            }
            for i in items
        ]
    }

@router.post("", status_code=status.HTTP_201_CREATED)
def create_memory_item(mem: MemoryCreate, db: Session = Depends(get_db)):
    created = memento_service.add_memory(
        db=db,
        category=mem.category,
        key=mem.key,
        value=mem.value
    )
    return {
        "id": created.id,
        "category": created.category,
        "key": created.key,
        "value": created.value,
        "updated_at": created.updated_at.isoformat() if created.updated_at else None
    }

@router.delete("/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_memory_item(memory_id: int, db: Session = Depends(get_db)):
    success = memento_service.delete_memory(db, memory_id)
    if not success:
        raise HTTPException(status_code=404, detail="Memory item not found")
    return None
