from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from models.database import Base


class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    nickname = Column(String(50))
    level = Column(Integer, default=1)
    xp = Column(Integer, default=0)
    xp_to_next = Column(Integer, default=100)
    gems = Column(Integer, default=0)
    streak_days = Column(Integer, default=0)
    total_days = Column(Integer, default=0)
    hearts = Column(Integer, default=5)
    max_hearts = Column(Integer, default=5)
    last_study_date = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)

    profile = relationship("Profile", back_populates="student", uselist=False)
    level_progresses = relationship("LevelProgress", back_populates="student")
    records = relationship("Record", back_populates="student")
