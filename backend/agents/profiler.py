from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func

from agents.base import BaseAgent
from models import Student, Profile, LevelProgress, Record as StudyRecord
from knowledge.question_bank import get_diagnostic_questions, get_weekly_quiz_questions
from knowledge.profile_store import (
    deserialize_list, deserialize_dict,
    serialize_list, serialize_dict, get_badges
)


class ProfilerAgent(BaseAgent):
    """画像官智能体 - 入学诊断、周测评、画像更新、学习报告生成"""

    def create_initial_profile(self, student_id: int, diagnostic_answers: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        创建初始画像
        根据答题情况判断水平等级
        返回画像数据
        """
        student = self.db.query(Student).get(student_id)
        if not student:
            return {"success": False, "error": "学生不存在"}

        existing_profile = self.db.query(Profile).filter(Profile.student_id == student_id).first()
        if existing_profile:
            return {"success": False, "error": "画像已存在"}

        total_questions = len(diagnostic_answers)
        correct_count = sum(1 for ans in diagnostic_answers if ans.get("is_correct", False))
        accuracy = correct_count / total_questions if total_questions > 0 else 0

        correct_kps = set()
        wrong_kps = set()
        kp_mastery = {}

        for ans in diagnostic_answers:
            kp = ans.get("kp", "")
            if not kp:
                continue
            if ans.get("is_correct", False):
                correct_kps.add(kp)
                kp_mastery[kp] = min(kp_mastery.get(kp, 0) + 0.4, 1.0)
            else:
                wrong_kps.add(kp)
                kp_mastery[kp] = max(kp_mastery.get(kp, 0) - 0.2, 0.0)

        if accuracy >= 0.8:
            skill_level = "advanced"
        elif accuracy >= 0.5:
            skill_level = "intermediate"
        else:
            skill_level = "beginner"

        mastered_kps = [kp for kp, mastery in kp_mastery.items() if mastery >= 0.7]
        weak_kps = [kp for kp, mastery in kp_mastery.items() if mastery < 0.4]

        profile = Profile(
            student_id=student_id,
            skill_level=skill_level,
            mastered_kps=serialize_list(mastered_kps),
            weak_kps=serialize_list(weak_kps),
            learning_style="balanced",
            total_questions=total_questions,
            correct_questions=correct_count,
            accuracy_rate=accuracy,
            total_bosses=0,
            kp_mastery=serialize_dict(kp_mastery)
        )
        self.db.add(profile)
        self.db.commit()
        self.db.refresh(profile)

        for ans in diagnostic_answers:
            record = StudyRecord(
                student_id=student_id,
                phase="diagnostic",
                action_type="diagnostic_answer",
                kp=ans.get("kp", ""),
                question_id=ans.get("question_id"),
                is_correct=ans.get("is_correct", False),
                detail=f"诊断题作答: {'正确' if ans.get('is_correct') else '错误'}",
                created_at=datetime.utcnow()
            )
            self.db.add(record)

        self.db.commit()

        return {
            "success": True,
            "profile": {
                "student_id": student_id,
                "skill_level": skill_level,
                "accuracy": accuracy,
                "correct_count": correct_count,
                "total_questions": total_questions,
                "mastered_kps": mastered_kps,
                "weak_kps": weak_kps,
                "kp_mastery": kp_mastery
            },
            "diagnostic_result": {
                "skill_level": skill_level,
                "mastered_kps": mastered_kps,
                "weak_kps": weak_kps
            }
        }

    def generate_diagnostic_quiz(self) -> List[Dict[str, Any]]:
        """
        生成5道入学诊断题（覆盖基础知识点）
        """
        return get_diagnostic_questions(self.db)

    def generate_weekly_quiz(self, student_id: int) -> Dict[str, Any]:
        """
        生成周测题（基于本周学习内容）
        """
        week_ago = datetime.utcnow() - timedelta(days=7)
        recent_records = self.db.query(StudyRecord).filter(
            StudyRecord.student_id == student_id,
            StudyRecord.created_at >= week_ago,
            StudyRecord.kp.isnot(None)
        ).all()

        studied_kps = list(set(r.kp for r in recent_records if r.kp))
        profile = self.db.query(Profile).filter(Profile.student_id == student_id).first()
        if profile:
            weak_kps = deserialize_list(profile.weak_kps)
            for kp in weak_kps:
                if kp not in studied_kps:
                    studied_kps.append(kp)

        if not studied_kps:
            from models import LevelTemplate
            all_kps = self.db.query(LevelTemplate.knowledge_point).distinct().all()
            studied_kps = [kp[0] for kp in all_kps[:5] if kp[0]]

        questions = get_weekly_quiz_questions(self.db, studied_kps, count=5)

        return {
            "success": True,
            "questions": questions,
            "based_on_kps": studied_kps[:5],
            "title": "周测 - 本周学习内容检测"
        }

    def update_profile(self, student_id: int, recent_records_data: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        根据学习记录更新画像
        更新掌握度、薄弱点、正确率、学习风格
        """
        profile = self.db.query(Profile).filter(Profile.student_id == student_id).first()
        if not profile:
            return {"success": False, "error": "画像不存在"}

        kp_mastery = deserialize_dict(profile.kp_mastery)
        mastered_kps = set(deserialize_list(profile.mastered_kps))
        weak_kps = set(deserialize_list(profile.weak_kps))

        if recent_records_data is None:
            recent_records = self.db.query(StudyRecord).filter(
                StudyRecord.student_id == student_id,
                StudyRecord.is_correct.isnot(None)
            ).order_by(StudyRecord.created_at.desc()).limit(100).all()

            record_list = []
            for r in recent_records:
                record_list.append({
                    "kp": r.kp,
                    "is_correct": r.is_correct,
                    "action_type": r.action_type,
                    "phase": r.phase
                })
            recent_records_data = record_list

        total_correct = 0
        total_questions = 0

        # 学习风格推断用计数器
        style_scores = {"visual": 0, "kinesthetic": 0, "reading": 0}

        for record in recent_records_data:
            kp = record.get("kp")
            is_correct = record.get("is_correct")
            phase = record.get("phase", "")
            action = str(record.get("action_type", ""))
            if not kp or is_correct is None:
                continue

            total_questions += 1
            if is_correct:
                total_correct += 1

            bonus = 0.15 if "boss" in action else 0.1
            if is_correct:
                kp_mastery[kp] = min(kp_mastery.get(kp, 0.5) + bonus, 1.0)
            else:
                kp_mastery[kp] = max(kp_mastery.get(kp, 0.5) - 0.1, 0.0)

            # 学习风格推断：boss/代码题 → kinesthetic；练习/看视频 → visual；查报告/help → reading
            if action in ("boss_question", "level_complete") or "boss" in phase:
                style_scores["kinesthetic"] += 1
            elif action in ("求助", "帮助") or phase in ("learn",):
                style_scores["visual"] += 1
            elif action in ("查看报告", "查看地图"):
                style_scores["reading"] += 1
            else:
                style_scores["kinesthetic"] += 0.5  # 默认偏向动手

        for kp, mastery in kp_mastery.items():
            if mastery >= 0.7:
                mastered_kps.add(kp)
                weak_kps.discard(kp)
            elif mastery < 0.4:
                weak_kps.add(kp)
                mastered_kps.discard(kp)
            else:
                mastered_kps.discard(kp)
                weak_kps.discard(kp)

        all_time_correct = profile.correct_questions + total_correct
        all_time_total = profile.total_questions + total_questions
        accuracy = all_time_correct / all_time_total if all_time_total > 0 else 0.0

        completed_bosses = self.db.query(LevelProgress).filter(
            LevelProgress.student_id == student_id,
            LevelProgress.boss_completed == True
        ).count()

        # 推断学习风格（取最高分，最低阈值 3 条记录）
        best_style = "balanced"
        if sum(style_scores.values()) >= 3:
            best_style = max(style_scores, key=style_scores.get)

        profile.total_questions = all_time_total
        profile.correct_questions = all_time_correct
        profile.accuracy_rate = accuracy
        profile.total_bosses = completed_bosses
        profile.learning_style = best_style
        profile.mastered_kps = serialize_list(list(mastered_kps))
        profile.weak_kps = serialize_list(list(weak_kps))
        profile.kp_mastery = serialize_dict(kp_mastery)
        profile.updated_at = datetime.utcnow()

        self.db.commit()
        self.db.refresh(profile)

        return {
            "success": True,
            "updated_profile": {
                "skill_level": profile.skill_level,
                "learning_style": best_style,
                "total_questions": profile.total_questions,
                "correct_questions": profile.correct_questions,
                "accuracy_rate": profile.accuracy_rate,
                "total_bosses": profile.total_bosses,
                "mastered_kps": list(mastered_kps),
                "weak_kps": list(weak_kps)
            }
        }

    def generate_learning_report(self, student_id: int) -> Dict[str, Any]:
        """
        生成学习报告数据
        返回总天数、连续天数、完成题数、正确率、击败Boss数等统计
        返回知识点掌握度列表，含本周 vs 上周对比
        返回徽章列表
        """
        student = self.db.query(Student).get(student_id)
        if not student:
            return {"success": False, "error": "学生不存在"}

        profile = self.db.query(Profile).filter(Profile.student_id == student_id).first()
        if not profile:
            return {"success": False, "error": "画像不存在"}

        completed_levels = self.db.query(LevelProgress).filter(
            LevelProgress.student_id == student_id,
            LevelProgress.phase == "completed"
        ).count()

        kp_mastery = deserialize_dict(profile.kp_mastery)
        mastery_list = [
            {"kp": kp, "mastery": round(mastery * 100, 1)}
            for kp, mastery in kp_mastery.items()
        ]
        mastery_list.sort(key=lambda x: x["mastery"], reverse=True)

        all_badges = get_badges()
        earned_badges = self._calculate_earned_badges(student, profile, completed_levels)
        earned_badge_ids = {b["id"] for b in earned_badges}
        locked_badges = [b for b in all_badges if b["id"] not in earned_badge_ids]

        now = datetime.utcnow()
        week_ago = now - timedelta(days=7)
        two_weeks_ago = now - timedelta(days=14)

        # 本周数据
        this_week_records = self.db.query(StudyRecord).filter(
            StudyRecord.student_id == student_id,
            StudyRecord.created_at >= week_ago
        ).all()

        weekly_activity = len(this_week_records)
        this_week_correct = sum(1 for r in this_week_records if r.is_correct)
        this_week_total = sum(1 for r in this_week_records if r.is_correct is not None)
        this_week_accuracy = round(this_week_correct / this_week_total * 100, 1) if this_week_total > 0 else 0

        # 上周数据
        last_week_records = self.db.query(StudyRecord).filter(
            StudyRecord.student_id == student_id,
            StudyRecord.created_at >= two_weeks_ago,
            StudyRecord.created_at < week_ago
        ).all()
        last_week_correct = sum(1 for r in last_week_records if r.is_correct)
        last_week_total = sum(1 for r in last_week_records if r.is_correct is not None)
        last_week_accuracy = round(last_week_correct / last_week_total * 100, 1) if last_week_total > 0 else 0

        # 本周新增掌握的 KP（mastery 跨过 0.7 阈值）
        new_mastered = []
        lost_mastered = []
        for record in this_week_records:
            kp = record.kp
            if not kp:
                continue
            current_m = kp_mastery.get(kp, 0.5)
            if current_m >= 0.7 and kp not in [m["kp"] for m in mastery_list[:5]]:
                new_mastered.append(kp)
            elif current_m < 0.4 and record.is_correct is False:
                lost_mastered.append(kp)

        # 本周击败的 Boss
        this_week_bosses = self.db.query(StudyRecord).filter(
            StudyRecord.student_id == student_id,
            StudyRecord.action_type == "boss_question",
            StudyRecord.is_correct == True,
            StudyRecord.created_at >= week_ago
        ).count()

        # 本周新增完成的关卡
        this_week_levels = self.db.query(LevelProgress).filter(
            LevelProgress.student_id == student_id,
            LevelProgress.boss_completed == True,
            LevelProgress.completed_at >= week_ago
        ).count()

        return {
            "success": True,
            "stats": {
                "total_days": student.total_days,
                "current_streak": student.streak_days,
                "total_problems": profile.total_questions,
                "total_bosses": profile.total_bosses,
                "accuracy": round(profile.accuracy_rate * 100, 1),
                "completed_levels": completed_levels,
                "student_level": student.level,
                "total_xp": student.xp + (student.level - 1) * 100,
                "gems": student.gems,
                "weekly_activity": weekly_activity,
            },
            "weekly_comparison": {
                "this_week_accuracy": this_week_accuracy,
                "last_week_accuracy": last_week_accuracy,
                "accuracy_change": round(this_week_accuracy - last_week_accuracy, 1),
                "this_week_total": this_week_total,
                "last_week_total": last_week_total,
                "activity_change": this_week_total - last_week_total,
                "this_week_bosses": this_week_bosses,
                "this_week_levels": this_week_levels,
                "new_mastered_kps": list(set(new_mastered))[:5],
                "lost_mastered_kps": list(set(lost_mastered))[:5],
            },
            "kp_mastery": mastery_list,
            "badges": {
                "earned": earned_badges,
                "locked": locked_badges,
                "total_earned": len(earned_badges)
            },
            "skill_level": profile.skill_level,
            "learning_style": profile.learning_style,
        }

    def _calculate_earned_badges(self, student: Student, profile: Profile, completed_levels: int) -> List[Dict[str, Any]]:
        """根据学生数据计算已获得的徽章"""
        all_badges = get_badges()
        earned = []

        def _badge(bid):
            return next((b for b in all_badges if b["id"] == bid), None)

        if completed_levels >= 1:
            b = _badge(1)
            if b: earned.append(b)
        if student.streak_days >= 7:
            b = _badge(2)
            if b: earned.append(b)
        if profile.total_bosses >= 5:
            b = _badge(3)
            if b: earned.append(b)
        if profile.accuracy_rate >= 0.9 and profile.total_questions >= 10:
            b = _badge(4)
            if b: earned.append(b)
        if profile.total_bosses >= 10:
            b = _badge(5)
            if b: earned.append(b)
        kp_mastery = deserialize_dict(profile.kp_mastery)
        if kp_mastery and all(m >= 0.5 for m in kp_mastery.values()):
            b = _badge(6)
            if b: earned.append(b)
        # 单日做题量检查
        today = datetime.utcnow().date()
        today_count = self.db.query(StudyRecord).filter(
            StudyRecord.student_id == student.id,
            StudyRecord.is_correct.isnot(None),
            StudyRecord.created_at >= datetime(today.year, today.month, today.day)
        ).count()
        if today_count >= 20:
            b = _badge(7)
            if b: earned.append(b)
        if completed_levels >= 10:
            b = _badge(8)
            if b: earned.append(b)
        if student.streak_days >= 30:
            b = _badge(9)
            if b: earned.append(b)
        if profile.total_questions >= 200:
            b = _badge(10)
            if b: earned.append(b)

        return earned
