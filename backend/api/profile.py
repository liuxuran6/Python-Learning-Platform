from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from models.database import get_db
from models import Student, Profile, Record
from api.schemas import DiagnosticSubmitRequest
from llm.spark_client import client
from agents.profiler import ProfilerAgent
from agents.planner import PlannerAgent
from knowledge.profile_store import deserialize_list, deserialize_dict, get_or_create_student
from knowledge.question_bank import get_question_by_id

router = APIRouter()


@router.get("/student/{student_id}")
def get_student_info(student_id: int, db: Session = Depends(get_db)):
    student = get_or_create_student(db, student_id)
    return {
        "success": True,
        "data": {
            "id": student.id,
            "username": student.username,
            "nickname": student.nickname,
            "name": student.nickname,
            "level": student.level,
            "xp": student.xp,
            "exp": student.xp,
            "xp_to_next": student.xp_to_next,
            "gems": student.gems,
            "streak_days": student.streak_days,
            "streak": student.streak_days,
            "total_days": student.total_days,
            "hearts": student.hearts,
            "max_hearts": student.max_hearts
        }
    }


@router.get("/profile/{student_id}")
def get_profile(student_id: int, db: Session = Depends(get_db)):
    get_or_create_student(db, student_id)
    profile = db.query(Profile).filter(Profile.student_id == student_id).first()

    if not profile:
        return {
            "success": True,
            "data": {
                "student_id": student_id,
                "has_profile": False,
                "message": "请先完成入学诊断"
            }
        }

    kp_mastery = deserialize_dict(profile.kp_mastery)
    mastered_kps = deserialize_list(profile.mastered_kps)
    weak_kps = deserialize_list(profile.weak_kps)

    return {
        "success": True,
        "data": {
            "student_id": student_id,
            "has_profile": True,
            "skill_level": profile.skill_level,
            "learning_style": profile.learning_style,
            "total_questions": profile.total_questions,
            "correct_questions": profile.correct_questions,
            "accuracy_rate": profile.accuracy_rate,
            "total_bosses": profile.total_bosses,
            "total_xp": profile.total_xp,
            "mastered_kps": mastered_kps,
            "weak_kps": weak_kps,
            "kp_mastery": kp_mastery
        }
    }


@router.get("/report/{student_id}")
def get_report(student_id: int, db: Session = Depends(get_db)):
    get_or_create_student(db, student_id)
    profiler = ProfilerAgent(client, db)
    result = profiler.generate_learning_report(student_id)
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "生成报告失败"))
    return result


@router.get("/diagnostic")
def get_diagnostic(db: Session = Depends(get_db)):
    profiler = ProfilerAgent(client, db)
    questions = profiler.generate_diagnostic_quiz()
    return {
        "success": True,
        "data": {
            "title": "入学诊断测试",
            "description": "通过5道题目了解你的Python基础，为你定制专属学习路径",
            "questions": questions
        }
    }


@router.post("/diagnostic/submit")
def submit_diagnostic(
    request: DiagnosticSubmitRequest,
    db: Session = Depends(get_db)
):
    student_id = request.student_id
    get_or_create_student(db, student_id)

    from knowledge.question_bank import judge_choice_answer, get_question_by_id

    answers_with_result = []
    for ans in request.answers:
        result = judge_choice_answer(db, ans.question_id, ans.answer)
        question = get_question_by_id(db, ans.question_id)
        kp = question.get("kp", "") if question else (ans.kp or "")
        answers_with_result.append({
            "question_id": ans.question_id,
            "answer": ans.answer,
            "is_correct": result["is_correct"],
            "kp": kp
        })

    profiler = ProfilerAgent(client, db)
    profile_result = profiler.create_initial_profile(student_id, answers_with_result)

    if not profile_result.get("success"):
        raise HTTPException(status_code=400, detail=profile_result.get("error", "创建画像失败"))

    planner = PlannerAgent(client, db)
    path_result = planner.generate_initial_path(
        student_id,
        profile_result["diagnostic_result"]
    )

    return {
        "success": True,
        "data": {
            "profile": profile_result["profile"],
            "learning_path": path_result,
            "message": "诊断完成！已为你定制专属学习路径 🎉"
        }
    }


@router.get("/wrong-questions/{student_id}")
def get_wrong_questions(student_id: int, kp: str = None, db: Session = Depends(get_db)):
    """
    错题本：返回该学生答错过的题目（按题目去重，保留最近一次），关联题目详情。
    可选 kp 参数按知识点筛选。
    """
    get_or_create_student(db, student_id)

    query = db.query(Record).filter(
        Record.student_id == student_id,
        Record.is_correct == False,
        Record.question_id.isnot(None),
    )
    if kp:
        query = query.filter(Record.kp == kp)

    # 按时间倒序，同一题只保留最近一次错误
    records = query.order_by(Record.created_at.desc()).all()

    seen_qids = set()
    wrong_items = []
    kp_counter = {}
    for r in records:
        kp_counter[r.kp] = kp_counter.get(r.kp, 0) + 1
        if r.question_id in seen_qids:
            continue
        seen_qids.add(r.question_id)

        question = get_question_by_id(db, r.question_id)
        if not question:
            continue

        wrong_items.append({
            "record_id": r.id,
            "question_id": r.question_id,
            "kp": r.kp or question.get("kp", ""),
            "phase": r.phase,
            "wrong_at": r.created_at.isoformat() if r.created_at else None,
            "question": question.get("question", ""),
            "options": question.get("options", []),
            "answer": question.get("answer", ""),
            "explanation": question.get("explanation", ""),
            "difficulty": question.get("difficulty", ""),
            "question_type": question.get("question_type", ""),
        })

    # 按知识点统计错题数（含重复错误次数），供前端展示薄弱分布
    kp_stats = [{"kp": k, "wrong_count": v} for k, v in sorted(kp_counter.items(), key=lambda x: -x[1])]

    return {
        "success": True,
        "data": {
            "total": len(wrong_items),
            "questions": wrong_items,
            "kp_stats": kp_stats,
        }
    }


@router.get("/profile/insight/{student_id}")
def get_profile_insight(student_id: int, db: Session = Depends(get_db)):
    """
    AI 画像洞察：用 LLM 基于学生画像 + 近期做题记录，生成个性化学习建议。
    无 LLM key 时返回一份基于规则的默认洞察，保证前端能显示。
    """
    profile = db.query(Profile).filter(Profile.student_id == student_id).first()
    if not profile:
        raise HTTPException(status_code=400, detail="请先完成入学诊断")

    mastered_kps = deserialize_list(profile.mastered_kps)
    weak_kps = deserialize_list(profile.weak_kps)
    kp_mastery = deserialize_dict(profile.kp_mastery)

    # 组织给 LLM 的画像摘要
    from config import settings as _s
    if _s.LLM_API_KEY:
        top_mastered = sorted(kp_mastery.items(), key=lambda x: -x[1])[:3]
        top_weak = sorted(kp_mastery.items(), key=lambda x: x[1])[:3]
        style_labels = {"visual": "视觉型", "kinesthetic": "动手型", "reading": "阅读型", "balanced": "均衡型"}
        prompt = f"""你是一位学习顾问，请根据以下学生画像给出简短的个性化学习建议（3-4 句话，共 100 字内）：

学习水平：{profile.skill_level}
学习风格：{style_labels.get(profile.learning_style, profile.learning_style)}
累计做题：{profile.total_questions} 题，正确率：{profile.accuracy_rate * 100:.0f}%
已击败 Boss：{profile.total_bosses} 个
掌握较好：{', '.join([k for k, _ in top_mastered]) or '暂无'}
需要加强：{', '.join([k for k, _ in top_weak]) or '暂无'}

请从"学习方法"和"下一步重点"两个角度给建议，语气亲切鼓励，不要说"根据你的画像"这种官方话。"""

        try:
            messages = [
                {"role": "system", "content": "你是一位懂教育心理学的学习顾问。"},
                {"role": "user", "content": prompt},
            ]
            insight = client.chat(messages, temperature=0.7)
        except Exception as e:
            insight = f"（AI 洞察生成失败，回退到默认建议）"
            print(f"[profile insight] LLM 调用失败: {e}")
    else:
        insight = ""

    # 兜底：规则化建议
    if not insight or "回退" in insight:
        parts = []
        if profile.accuracy_rate >= 0.8:
            parts.append("正确率很高，可以挑战更难的关卡了。")
        elif profile.accuracy_rate < 0.5:
            parts.append("正确率还有提升空间，建议先巩固基础题。")

        if weak_kps:
            parts.append(f"重点复习：{', '.join(weak_kps[:3])}。")
        if len(mastered_kps) >= 5:
            parts.append(f"你已经掌握了 {len(mastered_kps)} 个知识点，继续保持！")

        style_hint = {
            "visual": "多看 B 站视频演示会更有效果。",
            "kinesthetic": "多动手写代码练习。",
            "reading": "配合教材原文阅读效果更好。",
            "balanced": "视频、练习和阅读交替进行。",
        }.get(profile.learning_style, "")
        if style_hint:
            parts.append(style_hint)

        insight = " ".join(parts) if parts else "继续加油，多做题多总结！"

    return {
        "success": True,
        "data": {
            "insight": insight,
            "skill_level": profile.skill_level,
            "learning_style": profile.learning_style,
            "mastered_count": len(mastered_kps),
            "weak_count": len(weak_kps),
            "top_mastered": [
                {"kp": k, "mastery": round(v * 100)}
                for k, v in sorted(kp_mastery.items(), key=lambda x: -x[1])[:5]
            ],
            "top_weak": [
                {"kp": k, "mastery": round(v * 100)}
                for k, v in sorted(kp_mastery.items(), key=lambda x: x[1])[:5]
            ],
        }
    }