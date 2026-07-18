from sqlalchemy import Column, Integer, String, Text, Boolean, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from models.database import Base


class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    knowledge_point = Column(String(50))
    difficulty = Column(String(10))
    question_type = Column(String(20))
    question_text = Column(Text)
    options = Column(Text)
    answer = Column(Text)
    explanation = Column(Text)
    hints = Column(Text)
    code_meta = Column(Text)  # JSON 字符串，仅 code 类型题使用；选择题为 NULL
