from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, field_serializer

# --- Member ---
class MemberResponse(BaseModel):
    id: int
    trip_id: int
    nickname: str
    created_at: datetime

    class Config:
        from_attributes = True

# --- Trip ---
class TripCreate(BaseModel):
    title: str               # 예: 2027 도쿄 겨울 여행
    currency: str = "JPY"    # 기본 통화 (JPY, KRW, USD 등)
    nickname: str            # 방장 닉네임

class TripJoin(BaseModel):
    invite_code: str         # 6자리 초대 코드
    nickname: str            # 참여자 닉네임

class TripResponse(BaseModel):
    id: int
    title: str
    currency: str
    invite_code: str
    created_at: datetime
    members: List[MemberResponse] = []

    class Config:
        from_attributes = True

# --- Record ---
class RecordResponse(BaseModel):
    id: int
    trip_id: int
    member_id: int
    place_name: str
    lat: Optional[float] = None
    lng: Optional[float] = None
    photo_url: Optional[str] = None
    memo: Optional[str] = None
    amount: float
    category: str = "기타"
    visited_at: datetime

    @field_serializer("visited_at")
    def as_utc(self, v: datetime):
        # DB에는 UTC가 시간대 없이 저장되어 있음
        return v.replace(tzinfo=timezone.utc).isoformat()

    class Config:
        from_attributes = True
        