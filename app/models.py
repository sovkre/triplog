from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from .database import Base

class Trip(Base):
    __tablename__ = "trips"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    currency = Column(String, default="JPY")
    invite_code = Column(String, unique=True, index=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    members = relationship("Member", back_populates="trip", cascade="all, delete-orphan")
    records = relationship("Record", back_populates="trip", cascade="all, delete-orphan")

class Member(Base):
    __tablename__ = "members"

    id = Column(Integer, primary_key=True, index=True)
    trip_id = Column(Integer, ForeignKey("trips.id"), nullable=False)
    nickname = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    trip = relationship("Trip", back_populates="members")
    records = relationship("Record", back_populates="member")

class Record(Base):
    __tablename__ = "records"

    id = Column(Integer, primary_key=True, index=True)
    trip_id = Column(Integer, ForeignKey("trips.id"), nullable=False)
    member_id = Column(Integer, ForeignKey("members.id"), nullable=False)

    place_name = Column(String, nullable=False)
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)

    photo_url = Column(String, nullable=True)
    memo = Column(String, nullable=True)
    amount = Column(Float, default=0.0)
    visited_at = Column(DateTime, default=datetime.utcnow)

    trip = relationship("Trip", back_populates="records")
    member = relationship("Member", back_populates="records")
    