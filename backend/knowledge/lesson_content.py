from typing import Dict, Any, List, Optional
import json
from sqlalchemy.orm import Session

from models.lesson import Lesson


def _lesson_to_dict(lesson: Lesson) -> Dict[str, Any]:
    sections = []
    try:
        sections = json.loads(lesson.sections) if lesson.sections else []
    except (json.JSONDecodeError, TypeError):
        pass

    return {
        "id": lesson.id,
        "kp": lesson.knowledge_point,
        "title": lesson.title,
        "content": lesson.content,
        "code_example": lesson.code_example,
        "sections": sections
    }


def get_lesson_content(kp: str, db: Optional[Session] = None) -> Dict[str, Any]:
    if db:
        lesson = db.query(Lesson).filter(Lesson.knowledge_point == kp).first()
        if lesson:
            return _lesson_to_dict(lesson)

    return {
        "kp": kp,
        "title": f"{kp} - 知识点讲解",
        "content": f"这里是{kp}的详细讲解内容，包含概念介绍和使用场景。",
        "code_example": f"# {kp}示例代码\nprint('Hello {kp}')",
        "sections": [
            {
                "title": f"什么是{kp}？",
                "content": f"这里是{kp}的详细讲解内容，包含概念介绍和使用场景。",
                "code_example": f"# {kp}示例代码\nprint('Hello {kp}')"
            },
            {
                "title": f"{kp}的用法",
                "content": f"这里介绍{kp}的具体使用方法和注意事项。",
                "code_example": None
            }
        ]
    }


def get_random_learning_tip() -> str:
    """返回一条随机学习建议"""
    tips = [
        "💡 动手写一遍示例代码，比只看更有效！",
        "💡 遇到不懂的概念，试试用中文解释给自己听。",
        "💡 学完一个知识点后，做一道题巩固一下。",
        "💡 每学习25分钟，休息5分钟效果更好哦。",
    ]
    import random
    return random.choice(tips)
