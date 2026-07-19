"""
scheduler/weekly_review.py
每周定时任务：自动触发周测评 → 更新画像 → 调整学习路径

用法：
  - 作为 APScheduler 后台任务运行
  - 或通过 API 手动触发

启动时在 FastAPI lifespan 中调用 start_scheduler() 即可。
"""

from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional


def run_weekly_review_for_student(
    db_session,
    student_id: int,
    llm_client
) -> Dict[str, Any]:
    """
    对单个学生执行完整的周测评+路径调整流程:
    1. 画像官生成周测题
    2. （模拟完成 — 生产环境中学生在下次登录时完成）
    3. 规划师根据当前画像调整路径
    4. 返回调整结果
    """
    from agents.profiler import ProfilerAgent
    from agents.planner import PlannerAgent
    from models import Student, Profile

    student = db_session.query(Student).get(student_id)
    if not student:
        return {"success": False, "error": "学生不存在"}

    profile = db_session.query(Profile).filter(Profile.student_id == student_id).first()
    if not profile:
        return {"success": False, "error": "学生画像不存在，请先完成入学诊断"}

    profiler = ProfilerAgent(llm_client, db_session)
    planner = PlannerAgent(llm_client, db_session)

    # Step 1: 生成周测题
    quiz = profiler.generate_weekly_quiz(student_id)

    # Step 2: 更新画像（基于最近数据）
    profiler.update_profile(student_id)

    # Step 3: 生成周路径调整建议
    weekly_path = planner.generate_weekly_path(student_id)

    # Step 4: 检查是否有薄弱知识点需要插入隐藏关
    hidden_level_suggestions = []
    if weekly_path.get("weak_kps"):
        for weak_kp in weekly_path["weak_kps"][:3]:  # 最多处理3个
            suggestion = planner.insert_hidden_level(student_id, weak_kp)
            if suggestion and suggestion.get("suggestions"):
                hidden_level_suggestions.append(suggestion)

    profile.updated_at = datetime.utcnow()
    db_session.commit()

    return {
        "success": True,
        "student_id": student_id,
        "weekly_quiz": quiz,
        "path_adjustments": weekly_path.get("week_adjustments", []),
        "hidden_level_suggestions": hidden_level_suggestions,
        "current_weak_kps": weekly_path.get("weak_kps", []),
        "message": _build_notification_message(weekly_path, hidden_level_suggestions),
    }


def run_weekly_review_for_all(db_session, llm_client) -> Dict[str, Any]:
    """
    对所有已完成入学诊断的学生执行周测评
    """
    from models import Student, Profile

    profiles = db_session.query(Profile).all()
    results = []
    for profile in profiles:
        try:
            result = run_weekly_review_for_student(
                db_session, profile.student_id, llm_client
            )
            results.append(result)
        except Exception as e:
            results.append({"student_id": profile.student_id, "success": False, "error": str(e)})

    return {
        "success": True,
        "processed": len(results),
        "results": results,
    }


def _build_notification_message(weekly_path: Dict, hidden_suggestions: List) -> str:
    """生成下次登录时的通知消息"""
    adjustments = weekly_path.get("week_adjustments", [])
    weak_kps = weekly_path.get("weak_kps", [])
    parts = []

    parts.append("📊 **本周学习周报**\n")

    if adjustments:
        parts.append("📋 路径调整：")
        for adj in adjustments:
            if adj.get("type") == "weak_kp_detected":
                parts.append(f"  ⚠️ 「{adj['kp']}」最近错了{adj.get('error_count', 0)}次，需要加强")
            elif adj.get("type") == "next_level":
                lvl = adj.get("level", {})
                parts.append(f"  ➡️ 下一步建议：{lvl.get('name', '继续前进')}")

    if weak_kps:
        parts.append(f"\n🎯 薄弱知识点：{', '.join(weak_kps[:5])}")

    if hidden_suggestions:
        parts.append("\n🔒 隐藏强化关已解锁：")
        for hs in hidden_suggestions:
            for s in hs.get("suggestions", []):
                parts.append(f"  {s.get('message', '')}")

    parts.append("\n💪 继续加油！说「继续」查看下一关。")

    return "\n".join(parts)


# ── 简单的后台调度器（无需 APScheduler 依赖）─────────────────

_scheduler_running = False


def start_scheduler(db_session_factory, llm_client, interval_hours: int = 1):
    """
    启动一个轻量后台调度器（每 N 小时检查一次是否需要周测评）。
    用 threading.Timer 实现，无需额外依赖。

    周测评触发条件：学生画像的上次更新时间距今超过 7 天。
    """
    import threading
    global _scheduler_running

    if _scheduler_running:
        return

    _scheduler_running = True

    def _tick():
        global _scheduler_running
        if not _scheduler_running:
            return

        try:
            db = db_session_factory()
            from models import Student, Profile

            # 找画像 7 天以上未更新的学生
            week_ago = datetime.utcnow() - timedelta(days=7)
            stale_profiles = db.query(Profile).filter(
                Profile.updated_at < week_ago
            ).all()

            if stale_profiles:
                print(f"[scheduler] 发现 {len(stale_profiles)} 个学生需要周测评")
                for profile in stale_profiles:
                    try:
                        result = run_weekly_review_for_student(
                            db, profile.student_id, llm_client
                        )
                        if result.get("success"):
                            print(f"[scheduler]   ✅ student={profile.student_id}: {len(result.get('path_adjustments', []))} adjustments")
                    except Exception as e:
                        print(f"[scheduler]   ❌ student={profile.student_id}: {e}")

            db.close()
        except Exception as e:
            print(f"[scheduler] tick error: {e}")

        # 下一轮
        if _scheduler_running:
            t = threading.Timer(interval_hours * 3600, _tick)
            t.daemon = True
            t.start()

    # 首次延迟 30 秒启动（等服务完全就绪）
    t = threading.Timer(30, _tick)
    t.daemon = True
    t.start()
    print(f"[scheduler] 周测评调度器已启动 (每 {interval_hours}h 检查)")


def stop_scheduler():
    """停止调度器"""
    global _scheduler_running
    _scheduler_running = False
