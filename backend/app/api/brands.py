"""Manual brand registry. Only administrators can create or edit records."""
import json
import time
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from backend.app.core.database import db
from backend.app.core.security import admin, current_user
from backend.app.models import Brand, BrandChange, User

router = APIRouter(prefix='/brands', tags=['brands'])

class BrandInput(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    description: str = Field(default='', max_length=2000)
    @field_validator('name')
    @classmethod
    def clean_name(cls, value):
        value = value.strip()
        if not value:
            raise ValueError('Name cannot be blank')
        return value

class BrandUpdate(BrandInput):
    version: int = Field(ge=1)

class BrandOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    description: str
    version: int
    created_at: int
    updated_at: int
    created_by: int
    updated_by: int

class BrandPage(BaseModel):
    items: list[BrandOut]
    total: int
    limit: int
    offset: int

def snapshot(brand):
    return {'name': brand.name, 'description': brand.description, 'version': brand.version}

def encode(value):
    return json.dumps(value, ensure_ascii=False)

def get_brand(db_session, brand_id):
    brand = db_session.get(Brand, brand_id)
    if not brand:
        raise HTTPException(404, 'Brand not found')
    return brand

@router.get('', response_model=BrandPage)
def list_brands(q: str = Query(default='', max_length=160), limit: int = Query(default=50, ge=1, le=100), offset: int = Query(default=0, ge=0), session: Session = Depends(db), _: User = Depends(current_user)):
    condition = Brand.name.contains(q.strip(), autoescape=True)
    total = session.scalar(select(func.count()).select_from(Brand).where(condition))
    items = session.scalars(select(Brand).where(condition).order_by(Brand.name, Brand.id).limit(limit).offset(offset)).all()
    return {'items': items, 'total': total, 'limit': limit, 'offset': offset}

@router.get('/{brand_id}', response_model=BrandOut)
def read_brand(brand_id: int, session: Session = Depends(db), _: User = Depends(current_user)):
    return get_brand(session, brand_id)

@router.post('', response_model=BrandOut, status_code=status.HTTP_201_CREATED)
def create_brand(body: BrandInput, session: Session = Depends(db), actor: User = Depends(admin)):
    now = int(time.time())
    brand = Brand(name=body.name, description=body.description, version=1, created_at=now, updated_at=now, created_by=actor.id, updated_by=actor.id)
    session.add(brand)
    try:
        session.flush()
        session.add(BrandChange(brand_id=brand.id, actor_id=actor.id, operation='create', before_json='{}', after_json=encode(snapshot(brand)), occurred_at=now))
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, 'Brand name already exists')
    return brand

@router.put('/{brand_id}', response_model=BrandOut)
def update_brand(brand_id: int, body: BrandUpdate, session: Session = Depends(db), actor: User = Depends(admin)):
    brand = get_brand(session, brand_id)
    before = snapshot(brand)
    now = int(time.time())
    try:
        # Conditional update prevents overwriting edits made by another user.
        result = session.execute(update(Brand).where(Brand.id == brand_id, Brand.version == body.version).values(name=body.name, description=body.description, version=body.version + 1, updated_at=now, updated_by=actor.id), execution_options={'synchronize_session': False})
        if result.rowcount != 1:
            session.rollback()
            raise HTTPException(409, 'Brand has changed; reload before saving')
        session.add(BrandChange(brand_id=brand_id, actor_id=actor.id, operation='update', before_json=encode(before), after_json=encode({'name': body.name, 'description': body.description, 'version': body.version + 1}), occurred_at=now))
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, 'Brand name already exists')
    session.refresh(brand)
    return brand

@router.get('/{brand_id}/history')
def brand_history(brand_id: int, limit: int = Query(default=50, ge=1, le=100), offset: int = Query(default=0, ge=0), session: Session = Depends(db), _: User = Depends(current_user)):
    get_brand(session, brand_id)
    changes = session.scalars(select(BrandChange).where(BrandChange.brand_id == brand_id).order_by(BrandChange.id.desc()).limit(limit).offset(offset)).all()
    return [{'id': c.id, 'actor_id': c.actor_id, 'operation': c.operation, 'before': json.loads(c.before_json), 'after': json.loads(c.after_json), 'occurred_at': c.occurred_at} for c in changes]
