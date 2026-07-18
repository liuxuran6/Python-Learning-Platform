from typing import Any, Dict, List, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from agents.base import BaseAgent
from models import Student, Profile, LevelTemplate, LevelProgress, Record as StudyRecord
from knowledge.graph import get_next_kp, get_successors, get_prerequisites
from knowledge.profile_store import deserialize_list, deserialize_dict, serialize_list


class PlannerAgent(BaseAgent):
    """规划师智能体 - 学习路径生成、周路径调整、隐藏关插入"""

    def generate_initial_path(self, student_id: int, diagnostic_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        根据入学测评结果生成初始学习路径
        返回推荐起始关卡
        """
        student = self.db.query(Student).get(student_id)
        if not student:
            return {"success": False, "error": "学生不存在"}

        profile = self.db.query(Profile).filter(Profile.student_id == student_id).first()
        if not profile:
            return {"success": False, "error": "学生画像不存在"}

        skill_level = diagnostic_result.get("skill_level", "beginner")
        mastered_kps = diagnostic_result.get("mastered_kps", [])
        weak_kps = diagnostic_result.get("weak_kps", [])

        all_levels = self.db.query(LevelTemplate).order_by(LevelTemplate.order_num).all()

        if not all_levels:
            return {"success": False, "error": "暂无关卡数据"}

        start_level = all_levels[0]

        if skill_level == "beginner":
            start_level = all_levels[0]
        elif skill_level == "intermediate":
            skip_count = min(len(all_levels) // 2, 3)
            start_level = all_levels[skip_count] if skip_count < len(all_levels) else all_levels[0]
        elif skill_level == "advanced":
            skip_count = min(len(all_levels) * 2 // 3, 5)
            start_level = all_levels[skip_count] if skip_count < len(all_levels) else all_levels[0]

        for level in all_levels:
            if level.order_num < start_level.order_num:
                existing = self.db.query(LevelProgress).filter(
                    LevelProgress.student_id == student_id,
                    LevelProgress.level_id == level.id
                ).first()
                if not existing:
                    progress = LevelProgress(
                        student_id=student_id,
                        level_id=level.id,
                        phase="completed",
                        learn_completed=True,
                        practice_completed=True,
                        boss_completed=True,
                        started_at=datetime.utcnow(),
                        completed_at=datetime.utcnow()
                    )
                    self.db.add(progress)

        start_progress = self.db.query(LevelProgress).filter(
            LevelProgress.student_id == student_id,
            LevelProgress.level_id == start_level.id
        ).first()

        if not start_progress:
            start_progress = LevelProgress(
                student_id=student_id,
                level_id=start_level.id,
                phase="learn",
                started_at=datetime.utcnow()
            )
            self.db.add(start_progress)

        self.db.commit()

        path = []
        progresses = self.db.query(LevelProgress).filter(LevelProgress.student_id == student_id).all()
        progress_map = {lp.level_id: lp for lp in progresses}

        for level in all_levels:
            lp = progress_map.get(level.id)
            status = lp.phase if lp else "locked"
            path.append({
                "level_id": level.id,
                "name": level.name,
                "kp": level.knowledge_point,
                "order": level.order_num,
                "status": status,
                "is_current": level.id == start_level.id
            })

        return {
            "success": True,
            "start_level_id": start_level.id,
            "start_level_name": start_level.name,
            "skill_level": skill_level,
            "path": path,
            "message": f"根据你的测评结果，推荐从「{start_level.name}」开始学习！"
        }

    def generate_weekly_path(self, student_id: int) -> Dict[str, Any]:
        """
        周路径调整
        根据画像和做题记录，判断是否需要插入隐藏强化关
        返回调整后的路径建议
        """
        profile = self.db.query(Profile).filter(Profile.student_id == student_id).first()
        if not profile:
            return {"success": False, "error": "学生画像不存在"}

        weak_kps = deserialize_list(profile.weak_kps)
        recent_records = self.db.query(StudyRecord).filter(
            StudyRecord.student_id == student_id,
            StudyRecord.is_correct.isnot(None)
        ).order_by(StudyRecord.created_at.desc()).limit(50).all()

        error_kps = {}
        for record in recent_records:
            if record.is_correct == False and record.kp:
                error_kps[record.kp] = error_kps.get(record.kp, 0) + 1

        suggestions = []

        for kp, count in error_kps.items():
            if count >= 2 and kp not in weak_kps:
                weak_kps.append(kp)
                suggestions.append({
                    "type": "weak_kp_detected",
                    "kp": kp,
                    "reason": f"最近在{kp}知识点上错误次数较多，建议加强练习",
                    "error_count": count
                })

        next_level = self.get_next_level(student_id, None)
        if next_level:
            suggestions.append({
                "type": "next_level",
                "level": next_level
            })

        mastered_kps = deserialize_list(profile.mastered_kps)
        profile.mastered_kps = serialize_list(mastered_kps)
        profile.weak_kps = serialize_list(weak_kps)
        self.db.commit()

        current_map = []
        progresses = self.db.query(LevelProgress).filter(LevelProgress.student_id == student_id).all()
        progress_map = {lp.level_id: lp for lp in progresses}

        all_levels = self.db.query(LevelTemplate).order_by(LevelTemplate.order_num).all()
        for level in all_levels:
            lp = progress_map.get(level.id)
            status = lp.phase if lp else "locked"
            current_map.append({
                "id": level.id,
                "name": level.name,
                "kp": level.knowledge_point,
                "is_boss_level": level.is_boss_level,
                "status": status
            })

        return {
            "success": True,
            "week_adjustments": suggestions,
            "weak_kps": weak_kps,
            "current_path": current_map
        }

    def get_next_level(self, student_id: int, current_level_id: Optional[int]) -> Optional[Dict[str, Any]]:
        """
        获取下一个应该学习的关卡
        先查知识图谱找后序知识点，再查该知识点的关卡
        """
        current_progress = None

        if current_level_id:
            current_progress = self.db.query(LevelProgress).filter(
                LevelProgress.student_id == student_id,
                LevelProgress.level_id == current_level_id
            ).first()
        else:
            current_progress = self.db.query(LevelProgress).filter(
                LevelProgress.student_id == student_id,
                LevelProgress.phase.in_(["learn", "practice", "boss"])
            ).order_by(LevelProgress.started_at.desc()).first()

        if current_progress and current_progress.phase != "completed":
            current_level = self.db.query(LevelTemplate).get(current_progress.level_id)
            return {
                "level_id": current_level.id,
                "name": current_level.name,
                "kp": current_level.knowledge_point,
                "status": current_progress.phase
            }

        current_kp = None
        if current_progress:
            current_level = self.db.query(LevelTemplate).get(current_progress.level_id)
            current_kp = current_level.knowledge_point

        next_kp = get_next_kp(current_kp) if current_kp else None

        if next_kp:
            next_level = self.db.query(LevelTemplate).filter(
                LevelTemplate.knowledge_point == next_kp
            ).first()
            if next_level:
                return {
                    "level_id": next_level.id,
                    "name": next_level.name,
                    "kp": next_level.knowledge_point,
                    "status": "locked"
                }

        last_completed = self.db.query(LevelProgress).join(LevelTemplate).filter(
            LevelProgress.student_id == student_id,
            LevelProgress.phase == "completed"
        ).order_by(LevelTemplate.order_num.desc()).first()

        if last_completed:
            last_level = self.db.query(LevelTemplate).get(last_completed.level_id)
            next_by_order = self.db.query(LevelTemplate).filter(
                LevelTemplate.order_num > last_level.order_num
            ).order_by(LevelTemplate.order_num).first()

            if next_by_order:
                return {
                    "level_id": next_by_order.id,
                    "name": next_by_order.name,
                    "kp": next_by_order.knowledge_point,
                    "status": "available" if self._can_unlock(student_id, next_by_order) else "locked"
                }

        first_level = self.db.query(LevelTemplate).order_by(LevelTemplate.order_num).first()
        if first_level:
            return {
                "level_id": first_level.id,
                "name": first_level.name,
                "kp": first_level.knowledge_point,
                "status": "available"
            }

        return None

    def _can_unlock(self, student_id: int, level: LevelTemplate) -> bool:
        """检查关卡是否可解锁"""
        first_level = self.db.query(LevelTemplate).order_by(LevelTemplate.order_num).first()
        if first_level and level.id == first_level.id:
            return True

        prev_level = self.db.query(LevelTemplate).filter(
            LevelTemplate.order_num < level.order_num
        ).order_by(LevelTemplate.order_num.desc()).first()

        if prev_level:
            prev_progress = self.db.query(LevelProgress).filter(
                LevelProgress.student_id == student_id,
                LevelProgress.level_id == prev_level.id,
                LevelProgress.phase == "completed"
            ).first()
            return prev_progress is not None

        return False

    def insert_hidden_level(self, student_id: int, weak_kp: str) -> Optional[Dict[str, Any]]:
        """
        插入隐藏强化关卡
        为薄弱知识点创建一个 is_hidden=True 的 LevelTemplate，
        并创建对应的 LevelProgress（跳过正常关卡顺序）。
        """
        # 检查是否已经为该 KP 创建过隐藏关
        existing_hidden = self.db.query(LevelTemplate).filter(
            LevelTemplate.knowledge_point == weak_kp,
            LevelTemplate.is_hidden == True
        ).first()

        if not existing_hidden:
            # 找到该 KP 对应的正式关卡，基于它创建隐藏关
            base_level = self.db.query(LevelTemplate).filter(
                LevelTemplate.knowledge_point == weak_kp,
                LevelTemplate.is_hidden == False
            ).first()

            if not base_level:
                return {
                    "weak_kp": weak_kp,
                    "suggestions": [],
                    "note": f"未找到{weak_kp}对应的正式关卡"
                }

            max_order = self.db.query(LevelTemplate).order_by(LevelTemplate.order_num.desc()).first()
            next_order = (max_order.order_num + 1) if max_order else 100

            hidden_level = LevelTemplate(
                order_num=next_order,
                name=f"{base_level.name}·强化",
                subtitle=f"巩固{weak_kp}",
                emoji="🔮",
                knowledge_point=weak_kp,
                description=f"隐藏强化关：针对性练习「{weak_kp}」知识点，补齐薄弱环节。",
                is_boss_level=False,
                is_hidden=True,
                prerequisites=f"需要{weak_kp}掌握度 >= 0.3",
                unlock_xp=0,
            )
            self.db.add(hidden_level)
            self.db.commit()
            self.db.refresh(hidden_level)
            existing_hidden = hidden_level

        # 检查是否已有进度
        existing_progress = self.db.query(LevelProgress).filter(
            LevelProgress.student_id == student_id,
            LevelProgress.level_id == existing_hidden.id
        ).first()

        if not existing_progress:
            progress = LevelProgress(
                student_id=student_id,
                level_id=existing_hidden.id,
                phase="learn",
                started_at=datetime.utcnow()
            )
            self.db.add(progress)
            self.db.commit()

            return {
                "weak_kp": weak_kp,
                "suggestions": [{
                    "type": "hidden_level_created",
                    "level_id": existing_hidden.id,
                    "name": existing_hidden.name,
                    "kp": weak_kp,
                    "message": f"🔮 隐藏强化关「{existing_hidden.name}」已解锁！去地图里找到它，巩固{weak_kp}吧"
                }],
                "note": "隐藏关卡已创建"
            }

        return {
            "weak_kp": weak_kp,
            "suggestions": [{
                "type": "hidden_level_exists",
                "level_id": existing_hidden.id,
                "name": existing_hidden.name,
                "kp": weak_kp,
                "message": f"你有一个隐藏强化关「{existing_hidden.name}」还在进行中，继续加油！"
            }],
            "note": "隐藏关卡已存在"
        }
