from sqlalchemy import Column, Integer, String, Text, Boolean, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from models.database import Base


class LevelTemplate(Base):
    __tablename__ = "level_templates"

    id = Column(Integer, primary_key=True, index=True)
    order_num = Column(Integer)
    name = Column(String(100))
    subtitle = Column(String(100))
    emoji = Column(String(20))
    knowledge_point = Column(String(50))
    description = Column(Text)
    is_boss_level = Column(Boolean, default=False)
    is_hidden = Column(Boolean, default=False)
    prerequisites = Column(Text, default="")
    unlock_xp = Column(Integer, default=0)

    progresses = relationship("LevelProgress", back_populates="level")
