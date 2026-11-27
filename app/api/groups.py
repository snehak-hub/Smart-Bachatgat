from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.db.database import get_db
from app.models.models import Group
from app.schemas.schemas import GroupCreate, GroupOut
from app.core.deps import get_current_user, require_admin

router = APIRouter(prefix="/groups", tags=["groups"])

@router.get("", response_model=List[GroupOut])
def get_groups(db: Session = Depends(get_db)):
    return db.query(Group).all()

@router.post("", response_model=GroupOut)
def create_group(req: GroupCreate, db: Session = Depends(get_db), user=Depends(require_admin)):
    count = db.query(Group).count()
    group_id = f"GRP{str(count+1).zfill(3)}"
    g = Group(group_id=group_id, **req.dict())
    db.add(g); db.commit(); db.refresh(g)
    return g

@router.put("/{group_id}", response_model=GroupOut)
def update_group(group_id: int, req: GroupCreate, db: Session = Depends(get_db), user=Depends(require_admin)):
    g = db.query(Group).filter(Group.id == group_id).first()
    if not g: raise HTTPException(404, "Group not found")
    for k, v in req.dict(exclude_unset=True).items():
        setattr(g, k, v)
    db.commit(); db.refresh(g); return g

@router.delete("/{group_id}")
def delete_group(group_id: int, db: Session = Depends(get_db), user=Depends(require_admin)):
    g = db.query(Group).filter(Group.id == group_id).first()
    if not g: raise HTTPException(404, "Group not found")
    db.delete(g); db.commit()
    return {"message": "Deleted"}
