import os
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from PIL import Image
from ..database import get_db
from .. import models, schemas

router = APIRouter(prefix="/api/records", tags=["records"])
UPLOAD_DIR = "app/static/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

def save_and_resize_image(upload_file: UploadFile) -> str:
    ext = "jpg"
    filename = f"{uuid.uuid4().hex}.{ext}"
    filepath = os.path.join(UPLOAD_DIR, filename)

    image = Image.open(upload_file.file)
    image = image.convert("RGB")
    image.thumbnail((1200, 1200))
    image.save(filepath, "JPEG", quality=80, optimize=True)
    return f"/static/uploads/{filename}"

@router.post("/{invite_code}", response_model=schemas.RecordResponse)
def create_record(
    invite_code: str,
    member_id: int = Form(...),
    place_name: str = Form(...),
    amount: float = Form(0.0),
    memo: Optional[str] = Form(None),
    lat: Optional[float] = Form(None),
    lng: Optional[float] = Form(None),
    photo: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
):
    trip = db.query(models.Trip).filter(
        models.Trip.invite_code == invite_code.upper()
    ).first()
    if not trip:
        raise HTTPException(status_code=404, detail="여행 방을 찾을 수 없습니다.")

    member = db.query(models.Member).filter(
        models.Member.id == member_id,
        models.Member.trip_id == trip.id
    ).first()
    if not member:
        raise HTTPException(status_code=404, detail="해당 방의 참여자가 아닙니다.")

    photo_url = None
    if photo and photo.filename:
        photo_url = save_and_resize_image(photo)

    record = models.Record(
        trip_id=trip.id,
        member_id=member.id,
        place_name=place_name,
        amount=amount,
        memo=memo,
        lat=lat,
        lng=lng,
        photo_url=photo_url,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record

@router.get("/{invite_code}", response_model=List[schemas.RecordResponse])
def list_records(invite_code: str, db: Session = Depends(get_db)):
    trip = db.query(models.Trip).filter(
        models.Trip.invite_code == invite_code.upper()
    ).first()
    if not trip:
        raise HTTPException(status_code=404, detail="여행 방을 찾을 수 없습니다.")

    return (
        db.query(models.Record)
        .filter(models.Record.trip_id == trip.id)
        .order_by(models.Record.visited_at.desc())
        .all()
    )
