from sqlalchemy import Column, Integer, String, Text, Boolean, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from models.database import Base


class Video(Base):
    __tablename__ = "videos"

    id = Column(Integer, primary_key=True, index=True)
    knowledge_point = Column(String(50))
    video_type = Column(String(20))
    difficulty = Column(String(10))
    title = Column(String(200))
    url = Column(String(500))
    duration = Column(String(20))
    author = Column(String(100))
