from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from models.database import get_db
from models import Student, Profile
from llm.spark_client import client
from agents.profiler import ProfilerAgent
from agents.planner import PlannerAgent
from knowledge.question_bank import judge_choice_answer, get_question_by_id
from knowledge.profile_store import add_record
from scheduler.weekly_review import _build_notification_message

router = APIRouter()


class WeeklyAnswerItem(BaseModel):
    question_id: int
    answer: int
    kp: Optional[str] = None


class WeeklySubmitRequest(BaseModel):
    student_id: int = Field(default=1, description="学生ID")
    answers: List[WeeklyAnswerItem] = Field(..., description="周测答题结果")


@router.get("/weekly/status")
def get_weekly_status(student_id: int = 1, db: Session = Depends(get_db)):
    """
    查询学生是否到了周测时间、有无待读通知。
    判定依据：画像 updated_at 距今是否超过 7 天。
    未完成入学诊断（无画像）时 due=False。
    """
    profile = db.query(Profile).filter(Profile.student_id == student_id).first()
    if not profile:
        return {
            "success": True,
            "data": {"due": False, "has_profile": False, "last_review": None, "message": ""}
        }

    now = datetime.utcnow()
    last_review = profile.updated_at
    due = last_review is None or (now - last_review) >= timedelta(days=7)

    return {
        "success": True,
        "data": {
            "due": due,
            "has_profile": True,
            "last_review": last_review.isoformat() if last_review else None,
            "message": "本周周测已就绪，来检验一下学习成果吧！" if due else "",
        }
    }


@router.get("/weekly/quiz")
def get_weekly_quiz(student_id: int = 1, db: Session = Depends(get_db)):
    """生成本周周测题（基于本周学习内容 + 薄弱知识点）。"""
    profile = db.query(Profile).filter(Profile.student_id == student_id).first()
    if not profile:
        raise HTTPException(status_code=400, detail="请先完成入学诊断")

    profiler = ProfilerAgent(client, db)
    quiz = profiler.generate_weekly_quiz(student_id)
    return {"success": True, "data": quiz}


@router.post("/weekly/submit")
def submit_weekly(request: WeeklySubmitRequest, db: Session = Depends(get_db)):
    """
    提交周测答案：逐题判分 → 写记录 → 刷新画像 → 生成路径调整 → 为薄弱点插入隐藏关。
    返回本周得分 + 路径调整 + 隐藏关 + 通知消息（周报）。
    """
    student_id = request.student_id
    profile = db.query(Profile).filter(Profile.student_id == student_id).first()
    if not profile:
        raise HTTPException(status_code=400, detail="请先完成入学诊断")

    # 1. 逐题判分并写记录
    correct_count = 0
    for ans in request.answers:
        question = get_question_by_id(db, ans.question_id)
        result = judge_choice_answer(db, ans.question_id, ans.answer)
        is_correct = result["is_correct"]
        if is_correct:
            correct_count += 1
        kp = (question.get("kp", "") if question else "") or (ans.kp or "")
        add_record(
            db,
            student_id=student_id,
            level_id=None,
            phase="weekly",
            action_type="answer_question",
            kp=kp,
            question_id=ans.question_id,
            is_correct=is_correct,
            xp_gain=5 if is_correct else 0,
        )

    total = len(request.answers)
    accuracy = round(correct_count / total * 100) if total > 0 else 0

    # 2. 刷新画像
    profiler = ProfilerAgent(client, db)
    profiler.update_profile(student_id)

    # 3. 生成周路径调整
    planner = PlannerAgent(client, db)
    weekly_path = planner.generate_weekly_path(student_id)

    # 4. 为薄弱知识点插入隐藏强化关（最多 3 个）
    hidden_level_suggestions = []
    for weak_kp in weekly_path.get("weak_kps", [])[:3]:
        suggestion = planner.insert_hidden_level(student_id, weak_kp)
        if suggestion and suggestion.get("suggestions"):
            hidden_level_suggestions.append(suggestion)

    # 5. 标记本次周测完成（更新画像时间戳，重置 7 天窗口）
    profile.updated_at = datetime.utcnow()
    db.commit()

    message = _build_notification_message(weekly_path, hidden_level_suggestions)

    return {
        "success": True,
        "data": {
            "correct_count": correct_count,
            "total": total,
            "accuracy": accuracy,
            "path_adjustments": weekly_path.get("week_adjustments", []),
            "weak_kps": weekly_path.get("weak_kps", []),
            "hidden_level_suggestions": hidden_level_suggestions,
            "message": message,
        }
    }
