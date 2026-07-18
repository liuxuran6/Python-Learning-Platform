from sqlalchemy import Column, Integer, String, Text, Boolean, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from models.database import Base


class Record(Base):
    __tablename__ = "records"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"))
    level_id = Column(Integer)
    phase = Column(String(20))
    action_type = Column(String(30))
    question_id = Column(Integer, nullable=True)
    is_correct = Column(Boolean, nullable=True)
    kp = Column(String(50))
    detail = Column(Text)
    created_at = Column(DateTime, default=datetime.now)

    student = relationship("Student", back_populates="records")
