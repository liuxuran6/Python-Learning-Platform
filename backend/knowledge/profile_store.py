from typing import List, Dict, Any, Optional
import json
from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session
from models.student import Student
from models.profile import Profile
from models.level_progress import LevelProgress
from models.level_template import LevelTemplate
from models.record import Record


def deserialize_list(data: str) -> List:
    return _deserialize_list(data)


def serialize_list(data: List) -> str:
    return _serialize_list(data)


def deserialize_dict(data: str) -> Dict:
    return _deserialize_dict(data)


def serialize_dict(data: Dict) -> str:
    return _serialize_dict(data)


def get_badges() -> List[Dict[str, Any]]:
    return [
        {"id": 1, "name": "初学者", "emoji": "🌱", "description": "完成第一关", "type": "achievement"},
        {"id": 2, "name": "勤学者", "emoji": "📚", "description": "连续学习7天", "type": "streak"},
        {"id": 3, "name": "Boss猎人", "emoji": "🐉", "description": "击败5个Boss", "type": "boss"},
        {"id": 4, "name": "完美主义者", "emoji": "💯", "description": "正确率达到90%以上（≥10题）", "type": "accuracy"},
        {"id": 5, "name": "代码大师", "emoji": "⌨️", "description": "完成10道Boss代码题", "type": "boss"},
        {"id": 6, "name": "全能王", "emoji": "👑", "description": "所有知识点掌握度≥50%", "type": "achievement"},
        {"id": 7, "name": "速度之星", "emoji": "⚡", "description": "单日完成20题以上", "type": "streak"},
        {"id": 8, "name": "探险家", "emoji": "🗺️", "description": "通关10个关卡", "type": "achievement"},
        {"id": 9, "name": "坚持不懈", "emoji": "🔥", "description": "连续学习30天", "type": "streak"},
        {"id": 10, "name": "学霸", "emoji": "🎓", "description": "累计做题200道", "type": "achievement"},
    ]


def _deserialize_list(data: str) -> List:
    try:
        return json.loads(data) if data else []
    except (json.JSONDecodeError, TypeError):
        return []


def _serialize_list(data: List) -> str:
    return json.dumps(data, ensure_ascii=False)


def _deserialize_dict(data: str) -> Dict:
    try:
        return json.loads(data) if data else {}
    except (json.JSONDecodeError, TypeError):
        return {}


def _serialize_dict(data: Dict) -> str:
    return json.dumps(data, ensure_ascii=False)


def _student_to_dict(s: Student) -> Dict[str, Any]:
    return {
        "id": s.id,
        "username": s.username,
        "nickname": s.nickname,
        "level": s.level,
        "xp": s.xp,
        "xp_to_next": s.xp_to_next,
        "gems": s.gems,
        "streak_days": s.streak_days,
        "total_days": s.total_days,
        "hearts": s.hearts,
        "max_hearts": s.max_hearts,
        "last_study_date": s.last_study_date,
        "created_at": s.created_at
    }


def _profile_to_dict(p: Profile) -> Dict[str, Any]:
    return {
        "id": p.id,
        "student_id": p.student_id,
        "skill_level": p.skill_level,
        "mastered_kps": _deserialize_list(p.mastered_kps),
        "weak_kps": _deserialize_list(p.weak_kps),
        "learning_style": p.learning_style,
        "total_questions": p.total_questions,
        "correct_questions": p.correct_questions,
        "accuracy_rate": p.accuracy_rate,
        "total_bosses": p.total_bosses,
        "total_xp": p.total_xp,
        "kp_mastery": _deserialize_dict(p.kp_mastery),
        "created_at": p.created_at,
        "updated_at": p.updated_at
    }


def _level_progress_to_dict(lp: LevelProgress) -> Dict[str, Any]:
    level_info = None
    if lp.level:
        level_info = {
            "id": lp.level.id,
            "name": lp.level.name,
            "subtitle": lp.level.subtitle,
            "emoji": lp.level.emoji,
            "knowledge_point": lp.level.knowledge_point,
            "is_boss_level": lp.level.is_boss_level
        }

    return {
        "id": lp.id,
        "student_id": lp.student_id,
        "level_id": lp.level_id,
        "phase": lp.phase,
        "learn_completed": lp.learn_completed,
        "practice_completed": lp.practice_completed,
        "boss_completed": lp.boss_completed,
        "stars": lp.stars,
        "started_at": lp.started_at,
        "completed_at": lp.completed_at,
        "level": level_info
    }


def _record_to_dict(r: Record) -> Dict[str, Any]:
    detail = {}
    try:
        detail = json.loads(r.detail) if r.detail else {}
    except (json.JSONDecodeError, TypeError):
        pass

    return {
        "id": r.id,
        "student_id": r.student_id,
        "level_id": r.level_id,
        "phase": r.phase,
        "action_type": r.action_type,
        "question_id": r.question_id,
        "is_correct": r.is_correct,
        "kp": r.kp,
        "detail": detail,
        "created_at": r.created_at
    }


def get_or_create_student(db: Session, student_id: int = 1) -> Student:
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        student = Student(
            id=student_id,
            username=f"student_{student_id}",
            nickname=f"同学{student_id}" if student_id != 1 else "学习者",
            level=1,
            xp=0,
            xp_to_next=100,
            gems=0,
            streak_days=0,
            total_days=0,
            hearts=5,
            max_hearts=5
        )
        db.add(student)
        db.commit()
        db.refresh(student)
    return student


def get_student(db: Session, student_id: int) -> Dict[str, Any]:
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        student = get_or_create_student(db, student_id)
    return _student_to_dict(student)


def get_or_create_profile(db: Session, student_id: int) -> Dict[str, Any]:
    profile = db.query(Profile).filter(Profile.student_id == student_id).first()
    if not profile:
        profile = Profile(
            student_id=student_id,
            skill_level="beginner",
            mastered_kps="[]",
            weak_kps="[]",
            learning_style="balanced",
            total_questions=0,
            correct_questions=0,
            accuracy_rate=0.0,
            total_bosses=0,
            total_xp=0,
            kp_mastery="{}"
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return _profile_to_dict(profile)


def update_profile(db: Session, student_id: int, updates: Dict[str, Any]) -> Dict[str, Any]:
    profile = db.query(Profile).filter(Profile.student_id == student_id).first()
    if not profile:
        get_or_create_profile(db, student_id)
        profile = db.query(Profile).filter(Profile.student_id == student_id).first()

    json_fields = ["mastered_kps", "weak_kps", "kp_mastery"]

    for key, value in updates.items():
        if hasattr(profile, key):
            if key in json_fields and isinstance(value, (list, dict)):
                setattr(profile, key, _serialize_list(value) if isinstance(value, list) else _serialize_dict(value))
            else:
                setattr(profile, key, value)

    profile.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(profile)
    return _profile_to_dict(profile)


def get_level_progress(db: Session, student_id: int, level_id: int) -> Optional[Dict[str, Any]]:
    lp = db.query(LevelProgress).filter(
        LevelProgress.student_id == student_id,
        LevelProgress.level_id == level_id
    ).first()
    return _level_progress_to_dict(lp) if lp else None


def update_level_progress(db: Session, student_id: int, level_id: int, updates: Dict[str, Any]) -> Dict[str, Any]:
    lp = db.query(LevelProgress).filter(
        LevelProgress.student_id == student_id,
        LevelProgress.level_id == level_id
    ).first()

    if not lp:
        lp = LevelProgress(
            student_id=student_id,
            level_id=level_id,
            phase="locked"
        )
        db.add(lp)

    for key, value in updates.items():
        if hasattr(lp, key):
            setattr(lp, key, value)

    if updates.get("boss_completed") and not lp.completed_at:
        lp.completed_at = datetime.utcnow()

    db.commit()
    db.refresh(lp)
    return _level_progress_to_dict(lp)


def init_level_progress(db: Session, student_id: int) -> Dict[str, Any]:
    first_level = db.query(LevelTemplate).order_by(LevelTemplate.order_num).first()
    if not first_level:
        return None

    return update_level_progress(db, student_id, first_level.id, {"phase": "learn"})


def get_student_records(db: Session, student_id: int, limit: int = 20) -> List[Dict[str, Any]]:
    records = db.query(Record).filter(
        Record.student_id == student_id
    ).order_by(Record.created_at.desc()).limit(limit).all()
    return [_record_to_dict(r) for r in records]


def add_record(
    db: Session,
    student_id: int,
    level_id: Optional[int],
    phase: str,
    action_type: str,
    kp: str,
    **kwargs
) -> Dict[str, Any]:
    detail = {}
    for key, value in kwargs.items():
        detail[key] = value

    record = Record(
        student_id=student_id,
        level_id=level_id,
        phase=phase,
        action_type=action_type,
        kp=kp,
        question_id=kwargs.get("question_id"),
        is_correct=kwargs.get("is_correct"),
        detail=_serialize_dict(detail) if detail else None
    )
    db.add(record)

    student = db.query(Student).filter(Student.id == student_id).first()
    if student:
        today = date.today()
        if student.last_study_date:
            last_date = student.last_study_date.date() if hasattr(student.last_study_date, 'date') else student.last_study_date
            if last_date == today - timedelta(days=1):
                student.streak_days += 1
            elif last_date < today - timedelta(days=1):
                student.streak_days = 1
        else:
            student.streak_days = 1

        if not student.last_study_date or (student.last_study_date.date() if hasattr(student.last_study_date, 'date') else student.last_study_date) < today:
            student.total_days += 1

        student.last_study_date = datetime.utcnow()

        xp_gain = kwargs.get("xp_gain", 0)
        if xp_gain:
            student.xp += xp_gain
            while student.xp >= student.xp_to_next:
                student.xp -= student.xp_to_next
                student.level += 1
                student.xp_to_next = int(student.xp_to_next * 1.5)

    if action_type == "answer_question" or action_type == "boss_question":
        profile = db.query(Profile).filter(Profile.student_id == student_id).first()
        if profile:
            profile.total_questions += 1
            if kwargs.get("is_correct"):
                profile.correct_questions += 1
            if profile.total_questions > 0:
                profile.accuracy_rate = profile.correct_questions / profile.total_questions

            if kwargs.get("is_boss") and kwargs.get("is_correct"):
                profile.total_bosses += 1

    db.commit()
    db.refresh(record)
    return _record_to_dict(record)


def calculate_stats(db: Session, student_id: int) -> Dict[str, Any]:
    student = db.query(Student).filter(Student.id == student_id).first()
    profile = db.query(Profile).filter(Profile.student_id == student_id).first()

    if not student:
        return {
            "total_days": 0,
            "streak_days": 0,
            "accuracy_rate": 0.0,
            "total_questions": 0,
            "correct_questions": 0,
            "total_bosses": 0,
            "total_xp": 0,
            "level": 1
        }

    correct_answers = db.query(Record).filter(
        Record.student_id == student_id,
        Record.is_correct == True
    ).count()

    total_answers = db.query(Record).filter(
        Record.student_id == student_id,
        Record.is_correct.isnot(None)
    ).count()

    boss_count = db.query(Record).filter(
        Record.student_id == student_id,
        Record.action_type == "boss_question",
        Record.is_correct == True
    ).count()

    return {
        "total_days": student.total_days,
        "streak_days": student.streak_days,
        "accuracy_rate": profile.accuracy_rate if profile else (correct_answers / total_answers if total_answers > 0 else 0.0),
        "total_questions": profile.total_questions if profile else total_answers,
        "correct_questions": profile.correct_questions if profile else correct_answers,
        "total_bosses": profile.total_bosses if profile else boss_count,
        "total_xp": student.xp + (profile.total_xp if profile else 0),
        "level": student.level,
        "gems": student.gems
    }