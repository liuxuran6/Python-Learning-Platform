from typing import List, Dict, Any, Optional
import json
from sqlalchemy.orm import Session
from sqlalchemy import func
from models.question import Question


def _question_to_dict(q: Question) -> Dict[str, Any]:
    options = []
    hints = []
    try:
        options = json.loads(q.options) if q.options else []
    except (json.JSONDecodeError, TypeError):
        pass
    try:
        hints = json.loads(q.hints) if q.hints else []
    except (json.JSONDecodeError, TypeError):
        pass

    code_meta = None
    raw_code_meta = getattr(q, "code_meta", None)
    if raw_code_meta:
        try:
            code_meta = json.loads(raw_code_meta)
        except (json.JSONDecodeError, TypeError):
            code_meta = None

    return {
        "id": q.id,
        "kp": q.knowledge_point,
        "difficulty": q.difficulty,
        "question_type": q.question_type,
        "question": q.question_text,
        "question_text": q.question_text,
        "options": options,
        "answer": q.answer,
        "explanation": q.explanation,
        "hints": hints,
        "code_meta": code_meta
    }


def get_questions(
    db: Session,
    kp: str,
    difficulty: Optional[str] = None,
    q_type: Optional[str] = None,
    count: int = 3
) -> List[Dict[str, Any]]:
    query = db.query(Question).filter(Question.knowledge_point == kp)
    if difficulty:
        query = query.filter(Question.difficulty == difficulty)
    if q_type:
        query = query.filter(Question.question_type == q_type)
    questions = query.order_by(func.random()).limit(count).all()
    return [_question_to_dict(q) for q in questions]


def get_question_by_id(db: Session, qid: int) -> Optional[Dict[str, Any]]:
    q = db.query(Question).filter(Question.id == qid).first()
    return _question_to_dict(q) if q else None


def get_practice_questions(db: Session, kp: str, count: int = 3) -> List[Dict[str, Any]]:
    return get_questions(db, kp, q_type="practice", count=count)


def get_boss_questions(db: Session, kp: str, count: int = 2) -> List[Dict[str, Any]]:
    # 最优先取 code 代码题（Boss 战的代码挑战）
    qs = get_questions(db, kp, q_type="code", count=count)
    if qs:
        return qs
    # 其次取 boss 类型题目
    qs = get_questions(db, kp, q_type="boss", count=count)
    if qs:
        return qs
    # 降级：取进阶难度的 practice 题
    qs = get_questions(db, kp, difficulty="advanced", count=count)
    if qs:
        return qs
    # 再降级：取任意该知识点的题
    return get_questions(db, kp, count=count)


def get_diagnostic_questions(db: Session) -> List[Dict[str, Any]]:
    beginner_questions = db.query(Question).filter(
        Question.difficulty == "beginner"
    ).all()
    
    kp_to_question = {}
    for q in beginner_questions:
        if q.knowledge_point not in kp_to_question:
            kp_to_question[q.knowledge_point] = q
        if len(kp_to_question) >= 5:
            break
    
    return [_question_to_dict(q) for q in list(kp_to_question.values())[:5]]


def get_weekly_quiz_questions(db: Session, kps: List[str], count: int = 5) -> List[Dict[str, Any]]:
    questions = []
    per_kp = max(1, count // len(kps)) if kps else count
    for kp in kps:
        kp_questions = get_questions(db, kp, count=per_kp)
        questions.extend(kp_questions)
    return questions[:count]


def judge_choice_answer(db: Session, qid: int, answer_index: int) -> Dict[str, Any]:
    q = db.query(Question).filter(Question.id == qid).first()
    if not q:
        return {"is_correct": False, "correct_answer": -1, "explanation": "题目不存在"}
    
    try:
        correct_index = int(q.answer) if q.answer else -1
    except (ValueError, TypeError):
        correct_index = -1
    
    is_correct = answer_index == correct_index
    
    return {
        "is_correct": is_correct,
        "correct_answer": correct_index,
        "explanation": q.explanation or ""
    }
