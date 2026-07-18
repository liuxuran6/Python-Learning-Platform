from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from models.database import get_db
from models import Student, LevelTemplate
from llm.spark_client import client
from agents.game_master import GameMasterAgent
from knowledge.profile_store import get_or_create_student

router = APIRouter()


@router.get("/map/{student_id}")
def get_map(student_id: int, db: Session = Depends(get_db)):
    get_or_create_student(db, student_id)
    gm = GameMasterAgent(client, db)
    map_state = gm.get_map_state(student_id)
    return {"success": True, "data": map_state}


@router.get("/level/{level_id}")
def get_level_detail(level_id: int, db: Session = Depends(get_db)):
    level = db.query(LevelTemplate).filter(LevelTemplate.id == level_id).first()
    if not level:
        raise HTTPException(status_code=404, detail="关卡不存在")

    from knowledge.lesson_content import get_lesson_content
    from knowledge.video_library import get_recommended_videos

    kp = level.knowledge_point
    lesson = get_lesson_content(kp, db)
    videos = get_recommended_videos(kp, db=db)

    return {
        "success": True,
        "data": {
            "level": {
                "id": level.id,
                "name": level.name,
                "subtitle": level.subtitle,
                "emoji": level.emoji,
                "kp": kp,
                "description": level.description,
                "is_boss_level": level.is_boss_level,
                "order": level.order_num
            },
            "lesson": lesson,
            "videos": videos
        }
    }


@router.post("/level/{level_id}/enter")
def enter_level(level_id: int, student_id: int = 1, db: Session = Depends(get_db)):
    get_or_create_student(db, student_id)
    gm = GameMasterAgent(client, db)
    result = gm.enter_level(student_id, level_id)
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "进入关卡失败"))
    return result


@router.post("/level/{level_id}/phase/{phase}/start")
def start_phase(level_id: int, phase: str, student_id: int = 1, db: Session = Depends(get_db)):
    get_or_create_student(db, student_id)
    gm = GameMasterAgent(client, db)
    result = gm.start_phase(student_id, level_id, phase)
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "开始阶段失败"))
    return result


@router.post("/level/{level_id}/phase/{phase}/complete")
def complete_phase(level_id: int, phase: str, student_id: int = 1, db: Session = Depends(get_db)):
    get_or_create_student(db, student_id)
    gm = GameMasterAgent(client, db)
    result = gm.complete_phase(student_id, level_id, phase)
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "完成阶段失败"))
    return result