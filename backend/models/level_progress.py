from sqlalchemy import Column, Integer, String, Text, Boolean, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from models.database import Base


class LevelProgress(Base):
    __tablename__ = "level_progresses"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"))
    level_id = Column(Integer, ForeignKey("level_templates.id"))
    phase = Column(String(20), default="locked")
    learn_completed = Column(Boolean, default=False)
    practice_completed = Column(Boolean, default=False)
    boss_completed = Column(Boolean, default=False)
    stars = Column(Integer, default=0)
    started_at = Column(DateTime, default=datetime.now)
    completed_at = Column(DateTime, nullable=True)

    student = relationship("Student", back_populates="level_progresses")
    level = relationship("LevelTemplate", back_populates="progresses")
