from sqlalchemy import Column, Integer, String, Text, Boolean, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from models.database import Base


class Lesson(Base):
    __tablename__ = "lessons"

    id = Column(Integer, primary_key=True, index=True)
    knowledge_point = Column(String(50))
    title = Column(String(100))
    content = Column(Text)
    code_example = Column(Text)
    sections = Column(Text)
