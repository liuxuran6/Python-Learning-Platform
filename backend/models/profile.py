from sqlalchemy import Column, Integer, String, Text, ForeignKey, Float, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from models.database import Base


class Profile(Base):
    __tablename__ = "profiles"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), unique=True, nullable=False)
    skill_level = Column(String(20), default="beginner")
    mastered_kps = Column(Text, default="[]")
    weak_kps = Column(Text, default="[]")
    learning_style = Column(String(20), default="balanced")
    total_questions = Column(Integer, default=0)
    correct_questions = Column(Integer, default=0)
    accuracy_rate = Column(Float, default=0.0)
    total_bosses = Column(Integer, default=0)
    total_xp = Column(Integer, default=0)
    kp_mastery = Column(Text, default="{}")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    student = relationship("Student", back_populates="profile")
