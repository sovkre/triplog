import random
import string
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from .. import models, schemas

router = APIRouter(prefix="/api/trips", tags=["trips"])

def generate_invite_code(db: Session, length: int = 6) -> str:
    chars = string.ascii_uppercase + string.digits
    while True:
        code = "".join(random.choices(chars, k=length))
        exists = db.query(models.Trip).filter(models.Trip.invite_code == code).first()
        if not exists:
            return code

@router.post("/", response_model=schemas.TripResponse)
def create_trip(payload: schemas.TripCreate, db: Session = Depends(get_db)):
    invite_code = generate_invite_code(db)
    trip = models.Trip(
        title=payload.title,
        currency=payload.currency.upper(),
        invite_code=invite_code,
    )
    db.add(trip)
    db.commit()
    db.refresh(trip)

    # 방장도 멤버로 자동 추가
    owner = models.Member(trip_id=trip.id, nickname=payload.nickname)
    db.add(owner)
    db.commit()
    db.refresh(trip)
    return trip

@router.post("/join", response_model=schemas.TripResponse)
def join_trip(payload: schemas.TripJoin, db: Session = Depends(get_db)):
    trip = db.query(models.Trip).filter(
        models.Trip.invite_code == payload.invite_code.upper()
    ).first()
    if not trip:
        raise HTTPException(status_code=404, detail="존재하지 않는 초대 코드입니다.")

    # 같은 방에 동일 닉네임이 있으면 중복 생성 방지
    existing_member = db.query(models.Member).filter(
        models.Member.trip_id == trip.id,
        models.Member.nickname == payload.nickname
    ).first()

    if not existing_member:
        member = models.Member(trip_id=trip.id, nickname=payload.nickname)
        db.add(member)
        db.commit()
        db.refresh(trip)
    return trip

@router.get("/{invite_code}", response_model=schemas.TripResponse)
def get_trip(invite_code: str, db: Session = Depends(get_db)):
    trip = db.query(models.Trip).filter(
        models.Trip.invite_code == invite_code.upper()
    ).first()
    if not trip:
        raise HTTPException(status_code=404, detail="여행 방을 찾을 수 없습니다.")
    return trip
