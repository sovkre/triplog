import os
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session
from PIL import Image, ImageOps, UnidentifiedImageError
from ..database import get_db
from .. import models, schemas

router = APIRouter(prefix="/api/records", tags=["records"])
UPLOAD_DIR = "app/static/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


class ReorderRequest(BaseModel):
    record_ids: List[int]


def save_and_resize_image(upload_file: UploadFile) -> str:
    ext = "jpg"
    filename = f"{uuid.uuid4().hex}.{ext}"
    filepath = os.path.join(UPLOAD_DIR, filename)

    try:
        image = Image.open(upload_file.file)
        image = ImageOps.exif_transpose(image).convert("RGB")
    except (UnidentifiedImageError, OSError):
        raise HTTPException(status_code=400, detail="이미지 파일만 올릴 수 있습니다.")
    image.thumbnail((1200, 1200))
    image.save(filepath, "JPEG", quality=80, optimize=True)
    return f"/static/uploads/{filename}"


@router.post("/{invite_code}", response_model=schemas.RecordResponse)
def create_record(
    invite_code: str,
    member_id: int = Form(...),
    place_name: str = Form(...),
    amount: float = Form(0.0, ge=0, allow_inf_nan=False),
    memo: Optional[str] = Form(None),
    category: str = Form("기타"),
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
        models.Member.trip_id == trip.id,
    ).first()
    if not member:
        raise HTTPException(status_code=404, detail="해당 방의 참여자가 아닙니다.")

    photo_url = None
    if photo and photo.filename:
        photo_url = save_and_resize_image(photo)

    last_order = db.query(func.max(models.Record.sort_order)).filter(
        models.Record.trip_id == trip.id
    ).scalar()

    record = models.Record(
        sort_order=0 if last_order is None else last_order + 1,
        trip_id=trip.id,
        member_id=member.id,
        place_name=place_name,
        amount=amount,
        memo=memo,
        category=category,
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
        .order_by(models.Record.sort_order.asc(), models.Record.visited_at.asc())
        .all()
    )


@router.patch("/{invite_code}/reorder")
def reorder_records(invite_code: str, req: ReorderRequest, db: Session = Depends(get_db)):
    trip = db.query(models.Trip).filter(
        models.Trip.invite_code == invite_code.upper()
    ).first()
    if not trip:
        raise HTTPException(status_code=404, detail="여행 방을 찾을 수 없습니다.")

    for idx, rec_id in enumerate(req.record_ids):
        rec = db.query(models.Record).filter(
            models.Record.id == rec_id,
            models.Record.trip_id == trip.id,
        ).first()
        if rec:
            rec.sort_order = idx
    db.commit()
    return {"ok": True}


@router.put("/{invite_code}/{record_id}")
def update_record(
    invite_code: str,
    record_id: int,
    place_name: str = Form(...),
    amount: float = Form(0.0, ge=0, allow_inf_nan=False),
    memo: Optional[str] = Form(""),
    category: str = Form("기타"),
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

    rec = db.query(models.Record).filter(
        models.Record.id == record_id,
        models.Record.trip_id == trip.id,
    ).first()
    if not rec:
        raise HTTPException(status_code=404, detail="기록을 찾을 수 없습니다.")

    rec.place_name = place_name
    rec.amount = amount
    rec.memo = memo
    rec.category = category
    if lat is not None:
        rec.lat = lat
    if lng is not None:
        rec.lng = lng
    if photo and photo.filename:
        rec.photo_url = save_and_resize_image(photo)

    db.commit()
    db.refresh(rec)
    return rec


@router.delete("/{invite_code}/{record_id}")
def delete_record(invite_code: str, record_id: int, db: Session = Depends(get_db)):
    trip = db.query(models.Trip).filter(
        models.Trip.invite_code == invite_code.upper()
    ).first()
    if not trip:
        raise HTTPException(status_code=404, detail="여행 방을 찾을 수 없습니다.")

    rec = db.query(models.Record).filter(
        models.Record.id == record_id,
        models.Record.trip_id == trip.id,
    ).first()
    if not rec:
        raise HTTPException(status_code=404, detail="기록을 찾을 수 없습니다.")

    db.delete(rec)
    db.commit()
    return {"ok": True}
