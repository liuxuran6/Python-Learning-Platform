from typing import Any, Dict, List, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from agents.base import BaseAgent
from models import Student, LevelTemplate, LevelProgress, Record as StudyRecord
from knowledge.question_bank import get_practice_questions, get_boss_questions
from knowledge.video_library import get_recommended_videos
from knowledge.lesson_content import get_lesson_content


class GameMasterAgent(BaseAgent):
    """游戏主持人智能体 - 管理闯关进度、关卡状态、阶段切换、通关判断、解锁下一关"""

    def get_map_state(self, student_id: int) -> List[Dict[str, Any]]:
        """
        获取学生的关卡地图状态
        返回所有关卡列表，每个关卡包含：id, name, subtitle, emoji, kp, status(locked/learn/practice/boss/completed), phase
        """
        levels = self.db.query(LevelTemplate).order_by(LevelTemplate.order_num).all()
        progress_map = {
            lp.level_id: lp
            for lp in self.db.query(LevelProgress).filter(LevelProgress.student_id == student_id).all()
        }

        map_state = []
        completed_order = -1

        for level in levels:
            progress = progress_map.get(level.id)

            if progress is None:
                status = self._determine_initial_status(student_id, level, completed_order, progress_map)
                phase = status
            else:
                status = progress.phase
                phase = progress.phase
                if status == "completed":
                    completed_order = level.order_num

            map_state.append({
                "id": level.id,
                "name": level.name,
                "subtitle": level.subtitle,
                "emoji": level.emoji,
                "kp": level.knowledge_point,
                "status": status,
                "phase": phase,
                "is_boss_level": level.is_boss_level,
                "is_hidden": level.is_hidden,
                "order": level.order_num
            })

        return map_state

    def _determine_initial_status(self, student_id: int, level: LevelTemplate, completed_order: int, progress_map: Dict) -> str:
        """判断未创建进度的关卡初始状态"""
        first_level = self.db.query(LevelTemplate).order_by(LevelTemplate.order_num).first()
        if first_level and level.id == first_level.id:
            any_progress = self.db.query(LevelProgress).filter(LevelProgress.student_id == student_id).first()
            if not any_progress:
                return "learn"
            return "locked"

        prev_level = self.db.query(LevelTemplate).filter(
            LevelTemplate.order_num < level.order_num
        ).order_by(LevelTemplate.order_num.desc()).first()

        if prev_level:
            prev_progress = progress_map.get(prev_level.id)
            if prev_progress and prev_progress.phase == "completed":
                return "learn"

        return "locked"

    def enter_level(self, student_id: int, level_id: int) -> Dict[str, Any]:
        """
        进入某关卡
        检查是否已解锁，返回关卡信息：知识点、当前阶段、文字讲解内容、推荐视频列表
        """
        level = self.db.query(LevelTemplate).get(level_id)
        if not level:
            return {"success": False, "error": "关卡不存在"}

        if not self.check_unlock(student_id, level_id):
            return {"success": False, "error": "关卡未解锁"}

        progress = self.db.query(LevelProgress).filter(
            LevelProgress.student_id == student_id,
            LevelProgress.level_id == level_id
        ).first()

        if progress is None:
            progress = LevelProgress(
                student_id=student_id,
                level_id=level_id,
                phase="learn",
                started_at=datetime.utcnow()
            )
            self.db.add(progress)
            self.db.commit()
            self.db.refresh(progress)

        kp = level.knowledge_point
        lesson_content = get_lesson_content(kp, self.db)
        videos = get_recommended_videos(kp, db=self.db)

        return {
            "success": True,
            "level": {
                "id": level.id,
                "name": level.name,
                "subtitle": level.subtitle,
                "emoji": level.emoji,
                "kp": kp,
                "description": level.description,
                "is_boss_level": level.is_boss_level
            },
            "current_phase": progress.phase,
            "lesson_content": lesson_content,
            "recommended_videos": videos
        }

    def start_phase(self, student_id: int, level_id: int, phase: str) -> Dict[str, Any]:
        """
        切换阶段(learn/practice/boss)
        更新level_progress的phase字段，返回对应阶段的内容
        """
        valid_phases = ["learn", "practice", "boss"]
        if phase not in valid_phases:
            return {"success": False, "error": "无效的阶段"}

        progress = self.db.query(LevelProgress).filter(
            LevelProgress.student_id == student_id,
            LevelProgress.level_id == level_id
        ).first()

        if not progress:
            return {"success": False, "error": "未找到关卡进度"}

        level = self.db.query(LevelTemplate).get(level_id)
        kp = level.knowledge_point

        if phase == "practice" and not progress.learn_completed:
            return {"success": False, "error": "请先完成学习阶段"}
        if phase == "boss" and not progress.practice_completed:
            return {"success": False, "error": "请先完成练习阶段"}

        progress.phase = phase
        self.db.commit()
        self.db.refresh(progress)

        result = {
            "success": True,
            "phase": phase,
            "level_id": level_id
        }

        if phase == "learn":
            result["lesson_content"] = get_lesson_content(kp, self.db)
            result["videos"] = get_recommended_videos(kp, db=self.db)
        elif phase == "practice":
            result["questions"] = get_practice_questions(self.db, kp, count=3)
        elif phase == "boss":
            result["questions"] = get_boss_questions(self.db, kp, count=3)

        return result

    def complete_phase(self, student_id: int, level_id: int, phase: str, performance: Optional[Dict] = None) -> Dict[str, Any]:
        """
        完成阶段
        更新进度，learn完成进入practice，practice完成进入boss
        boss完成标记关卡completed，解锁下一关
        """
        progress = self.db.query(LevelProgress).filter(
            LevelProgress.student_id == student_id,
            LevelProgress.level_id == level_id
        ).first()

        if not progress:
            return {"success": False, "error": "未找到关卡进度"}

        level = self.db.query(LevelTemplate).get(level_id)
        kp = level.knowledge_point
        xp_earned = 0
        gems_earned = 0
        level_completed = False
        already_completed = False  # 该 phase 是否已经完成过（幂等保护）

        if phase == "learn":
            if progress.learn_completed:
                already_completed = True
            else:
                progress.learn_completed = True
                progress.phase = "practice"
                xp_earned = 10
        elif phase == "practice":
            if progress.practice_completed:
                already_completed = True
            else:
                progress.practice_completed = True
                progress.phase = "boss"
                xp_earned = 20
        elif phase == "boss":
            if progress.boss_completed:
                # 重复完成 Boss：不重复奖励，不重复解锁，但返回 level_completed=True 供前端展示
                already_completed = True
                level_completed = True
            else:
                progress.boss_completed = True
                progress.phase = "completed"
                progress.completed_at = datetime.utcnow()
                level_completed = True
                xp_earned = 50
                gems_earned = 10
                self._unlock_next_level(student_id, level)

                record = StudyRecord(
                    student_id=student_id,
                    level_id=level_id,
                    phase="boss",
                    action_type="level_complete",
                    kp=kp,
                    detail=f"完成关卡: {level.name}",
                    created_at=datetime.utcnow()
                )
                self.db.add(record)

        self.db.commit()
        self.db.refresh(progress)

        if xp_earned > 0 or gems_earned > 0:
            self.award_xp(student_id, xp_earned, gems_earned)

        return {
            "success": True,
            "phase_completed": phase,
            "next_phase": progress.phase,
            "xp_earned": xp_earned,
            "gems_earned": gems_earned,
            "level_completed": level_completed,
            "already_completed": already_completed
        }

    def check_unlock(self, student_id: int, level_id: int) -> bool:
        """检查关卡是否可解锁"""
        level = self.db.query(LevelTemplate).get(level_id)
        if not level:
            return False

        progress = self.db.query(LevelProgress).filter(
            LevelProgress.student_id == student_id,
            LevelProgress.level_id == level_id
        ).first()

        if progress:
            return True

        first_level = self.db.query(LevelTemplate).order_by(LevelTemplate.order_num).first()
        if first_level and level.id == first_level.id:
            any_progress = self.db.query(LevelProgress).filter(LevelProgress.student_id == student_id).first()
            if not any_progress:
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
            if prev_progress:
                return True

        return False

    def award_xp(self, student_id: int, xp: int, gems: int = 0) -> Dict[str, Any]:
        """奖励经验和宝石"""
        student = self.db.query(Student).get(student_id)
        if not student:
            return {"success": False, "error": "学生不存在"}

        student.xp += xp
        student.gems += gems

        leveled_up = False
        while student.xp >= student.xp_to_next:
            student.xp -= student.xp_to_next
            student.level += 1
            student.xp_to_next = int(student.xp_to_next * 1.5)
            leveled_up = True

        self.db.commit()
        self.db.refresh(student)

        return {
            "success": True,
            "xp_added": xp,
            "gems_added": gems,
            "new_xp": student.xp,
            "new_gems": student.gems,
            "new_level": student.level,
            "leveled_up": leveled_up
        }

    def _unlock_next_level(self, student_id: int, current_level: LevelTemplate):
        """解锁下一关"""
        next_level = self.db.query(LevelTemplate).filter(
            LevelTemplate.order_num > current_level.order_num
        ).order_by(LevelTemplate.order_num).first()

        if next_level:
            existing_progress = self.db.query(LevelProgress).filter(
                LevelProgress.student_id == student_id,
                LevelProgress.level_id == next_level.id
            ).first()

            if not existing_progress:
                new_progress = LevelProgress(
                    student_id=student_id,
                    level_id=next_level.id,
                    phase="learn"
                )
                self.db.add(new_progress)

    def get_current_level(self, student_id: int) -> Optional[Dict[str, Any]]:
        """获取学生当前正在进行的关卡"""
        progress = self.db.query(LevelProgress).filter(
            LevelProgress.student_id == student_id,
            LevelProgress.phase.in_(["learn", "practice", "boss"])
        ).order_by(LevelProgress.started_at.desc()).first()

        if not progress:
            progress = self.db.query(LevelProgress).filter(
                LevelProgress.student_id == student_id
            ).order_by(LevelProgress.started_at.desc()).first()

        if not progress:
            return None

        level = self.db.query(LevelTemplate).get(progress.level_id)
        return {
            "level_id": level.id,
            "name": level.name,
            "kp": level.knowledge_point,
            "phase": progress.phase
        }
