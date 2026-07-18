from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from models.video import Video


def _video_to_dict(v: Video) -> Dict[str, Any]:
    return {
        "id": v.id,
        "title": v.title,
        "url": v.url,
        "duration": v.duration,
        "up": v.author,
        "type": v.video_type,
        "difficulty": v.difficulty
    }


def get_videos_by_kp(
    kp: str,
    video_type: str = "explanation",
    difficulty: str = "beginner",
    count: int = 3,
    db: Optional[Session] = None
) -> List[Dict[str, Any]]:
    if db:
        query = db.query(Video).filter(Video.knowledge_point == kp)
        if video_type:
            query = query.filter(Video.video_type == video_type)
        if difficulty:
            query = query.filter(Video.difficulty == difficulty)
        videos = query.limit(count).all()
        if videos:
            return [_video_to_dict(v) for v in videos]
        # 严格匹配没结果时，退回到只按 kp 匹配
        fallback = db.query(Video).filter(Video.knowledge_point == kp).limit(count).all()
        if fallback:
            return [_video_to_dict(v) for v in fallback]

    return [
        {
            "id": i,
            "title": f"{kp}相关教学视频{i}",
            "url": f"https://www.bilibili.com/video/example{i}",
            "duration": f"{5 + i * 3}分钟",
            "up": "Python教学UP主",
            "type": video_type,
            "difficulty": difficulty
        }
        for i in range(1, count + 1)
    ]


def get_recommended_videos(kp: str, count: int = 3, db: Optional[Session] = None) -> List[Dict[str, Any]]:
    return get_videos_by_kp(kp, count=count, db=db)
