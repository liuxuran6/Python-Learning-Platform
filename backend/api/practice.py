from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional

from models.database import get_db
from models.question import Question
from api.schemas import AnswerRequest, AnswerResponse, CodeRunRequest, CodeRunResponse
from knowledge.question_bank import (
    get_practice_questions,
    get_boss_questions,
    get_question_by_id,
    judge_choice_answer,
    _question_to_dict
)
from knowledge.profile_store import add_record, get_or_create_profile
from agents.profiler import ProfilerAgent
from llm.spark_client import client

router = APIRouter()


@router.get("/practice/questions")
def get_practice(
    kp: Optional[str] = Query(None, description="知识点"),
    count: int = Query(3, ge=1, le=10, description="题目数量"),
    db: Session = Depends(get_db)
):
    if not kp:
        questions = db.query(Question).limit(count).all()
        return {
            "success": True,
            "data": [_question_to_dict(q) for q in questions]
        }

    questions = get_practice_questions(db, kp, count=count)
    return {"success": True, "data": questions}


@router.get("/boss/questions")
def get_boss(
    kp: Optional[str] = Query(None, description="知识点"),
    count: int = Query(2, ge=1, le=5, description="题目数量"),
    db: Session = Depends(get_db)
):
    if not kp:
        raise HTTPException(status_code=400, detail="请指定知识点kp参数")

    questions = get_boss_questions(db, kp, count=count)
    return {"success": True, "data": questions}


@router.post("/practice/answer")
def submit_answer(
    request: AnswerRequest,
    student_id: int = 1,
    db: Session = Depends(get_db)
):
    question = get_question_by_id(db, request.question_id)
    if not question:
        raise HTTPException(status_code=404, detail="题目不存在")

    result = judge_choice_answer(db, request.question_id, request.answer)

    kp = question.get("kp", "")
    xp_earned = 5 if result["is_correct"] else 0

    add_record(
        db,
        student_id=student_id,
        level_id=None,
        phase="practice",
        action_type="answer_question",
        kp=kp,
        question_id=request.question_id,
        is_correct=result["is_correct"],
        xp_gain=xp_earned
    )

    get_or_create_profile(db, student_id)
    try:
        profiler = ProfilerAgent(client, db)
        profiler.update_profile(student_id)
    except Exception as e:
        print(f"[submit_answer] update_profile failed: {e}")
        import traceback
        traceback.print_exc()

    return {
        "success": True,
        "data": {
            "is_correct": result["is_correct"],
            "correct_answer": result["correct_answer"],
            "explanation": result["explanation"],
            "xp_earned": xp_earned
        }
    }



@router.post("/code/run", response_model=CodeRunResponse)
def run_code(request: CodeRunRequest):
    """
    代码运行接口（已废弃 — 安全迁移到 Pyodide）

    所有 Python 代码现在通过前端 Pyodide（浏览器端 WebAssembly）执行，
    而非服务端 exec()。此接口保留为兼容占位，将在后续版本中移除。

    前端请改用 Pyodide Web Worker 运行代码。
    """
    return CodeRunResponse(
        success=False,
        output="",
        error="服务端代码执行已停用。请使用浏览器端 Python 编辑器（Pyodide）运行代码。"
    )