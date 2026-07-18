from typing import List, Dict, Any
from sqlalchemy.orm import Session

from agents.base import BaseAgent
from llm.spark_client import SparkClient


class RecommenderAgent(BaseAgent):
    def __init__(self, client: SparkClient, db_session: Session):
        super().__init__(client, db_session)

    def recommend_videos(
        self,
        kp: str,
        video_type: str = "explanation",
        difficulty: str = "beginner",
        count: int = 3,
        student_id: int = None
    ) -> List[Dict[str, Any]]:
        """
        从视频库检索推荐视频，支持根据学生画像自适应。

        Args:
            kp: 知识点名称
            video_type: 视频类型（explanation/practice）
            difficulty: 难度等级（beginner/intermediate/advanced）
            count: 推荐数量
            student_id: 可选学生ID，传入时根据画像自适应

        Returns:
            视频推荐列表
        """
        # 如果有学生ID，读取画像自适应
        if student_id:
            from models.profile import Profile
            from knowledge.profile_store import deserialize_dict
            profile = self.db.query(Profile).filter(Profile.student_id == student_id).first()
            if profile:
                kp_mastery = deserialize_dict(profile.kp_mastery)
                mastery = kp_mastery.get(kp, 0.5)
                if mastery >= 0.7:
                    difficulty = "advanced"
                    video_type = "practice"  # 高水平→推荐实战视频
                elif mastery >= 0.4:
                    difficulty = "intermediate"
                else:
                    difficulty = "beginner"
                    video_type = "explanation"  # 低水平→推荐讲解视频

        from knowledge.video_library import get_recommended_videos
        return get_recommended_videos(kp, count=count, db=self.db)

    def recommend_lessons(self, kp: str) -> List[Dict[str, Any]]:
        """
        推荐相关知识点讲解课程
        """
        from knowledge.graph import get_related_kps, get_successors, get_prerequisites

        related_kps = get_related_kps(kp)
        lessons = []
        for r_kp in related_kps:
            lesson = {"kp": r_kp, "type": "lesson", "category": "相关拓展"}
            lessons.append(lesson)

        # 标注前置知识和后续知识
        prereqs = get_prerequisites(kp)
        for pkp in prereqs:
            if pkp not in [l["kp"] for l in lessons]:
                lessons.append({"kp": pkp, "type": "lesson", "category": "前置知识"})

        next_kps = get_successors(kp)
        for nkp in next_kps:
            if nkp not in [l["kp"] for l in lessons]:
                lessons.append({"kp": nkp, "type": "lesson", "category": "后续进阶"})

        return lessons

    def recommend_by_style(
        self,
        kp: str,
        learning_style: str
    ) -> Dict[str, Any]:
        """
        根据学习风格推荐学习资源
        
        Args:
            kp: 知识点名称
            learning_style: 学习风格（visual-视觉型/auditory-听觉型/kinesthetic-动觉型/reading-阅读型）
        
        Returns:
            个性化推荐结果
        """
        style_prompts = {
            "visual": "视觉型学习者偏好图片、视频、图表、思维导图等可视化内容，请多推荐视频和图解教程。",
            "auditory": "听觉型学习者偏好听讲、讨论、音频讲解等内容，请多推荐视频讲解和播客类资源。",
            "kinesthetic": "动觉型学习者偏好动手实践、编程练习、项目实战，请多推荐交互式练习和实战项目。",
            "reading": "阅读型学习者偏好文档、书籍、文字教程，请多推荐文字教程和官方文档。"
        }

        style_desc = style_prompts.get(learning_style, "请综合推荐各类学习资源。")

        videos = []
        videos_count = 3 if learning_style in ["visual", "auditory"] else 1
        videos = self.recommend_videos(kp, count=videos_count)

        practice_count = 3 if learning_style == "kinesthetic" else 1
        from knowledge.question_bank import get_questions as db_get_questions
        try:
            practice = db_get_questions(self.db, kp, count=practice_count)
            practice = [{"id": q["id"], "title": q["question_text"][:50], "type": "code" if learning_style == "kinesthetic" else "choice"} for q in practice]
        except Exception:
            practice = [{"id": f"practice_{i}", "title": f"{kp} 练习题 {i+1}", "type": "code" if learning_style == "kinesthetic" else "choice"} for i in range(practice_count)]

        reading_count = 3 if learning_style == "reading" else 1
        from knowledge.lesson_content import get_lesson_content
        try:
            lesson = get_lesson_content(kp, self.db)
            articles = [{"id": f"lesson_{kp}", "title": lesson.get("title", kp), "type": "tutorial"}] if lesson else []
        except Exception:
            articles = [{"id": f"article_{i}", "title": f"{kp} 教程文章 {i+1}", "type": "tutorial"} for i in range(reading_count)]

        messages = [
            {"role": "system", "content": "你是一位个性化学习顾问，能根据学生的学习风格定制学习建议。"},
            {"role": "user", "content": f"""学生正在学习知识点「{kp}」，其学习风格为{learning_style}。{style_desc}

请给出针对性的学习建议和方法指导，以JSON格式返回：
{{"learning_tips": ["学习建议1", "学习建议2"], "study_plan": "建议的学习步骤", "common_pitfalls": ["常见误区1", "常见误区2"]}}"""}
        ]
        style_advice = self.client.chat_with_json(messages, temperature=0.5)

        return {
            "kp": kp,
            "learning_style": learning_style,
            "videos": videos,
            "practice": practice,
            "articles": articles,
            "advice": style_advice
        }
