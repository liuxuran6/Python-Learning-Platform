from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from agents.base import BaseAgent
from llm.spark_client import SparkClient


class QuizMasterAgent(BaseAgent):
    def __init__(self, client: SparkClient, db_session: Session):
        super().__init__(client, db_session)

    def get_questions(
        self,
        kp: str,
        difficulty: str = "beginner",
        count: int = 3,
        q_type: str = "practice",
        student_id: int = None
    ) -> List[Dict[str, Any]]:
        """
        从题库查询题目，支持根据学生画像自适应难度。

        Args:
            kp: 知识点名称
            difficulty: 难度等级（beginner/intermediate/advanced）
            count: 题目数量
            q_type: 题目类型（practice/boss/code）
            student_id: 可选学生ID，传入时根据画像自适应难度

        Returns:
            题目列表
        """
        # 如果有学生ID，读取画像自适应难度
        if student_id:
            from models.profile import Profile
            from knowledge.profile_store import deserialize_dict
            profile = self.db.query(Profile).filter(Profile.student_id == student_id).first()
            if profile:
                kp_mastery = deserialize_dict(profile.kp_mastery)
                mastery = kp_mastery.get(kp, 0.5)
                if mastery >= 0.7:
                    difficulty = "advanced"
                elif mastery >= 0.4:
                    difficulty = "intermediate"
                else:
                    difficulty = "beginner"

        from knowledge.question_bank import get_questions as db_get_questions
        return db_get_questions(self.db, kp, difficulty=difficulty, q_type=q_type, count=count)

    def _convert_answer_to_index(self, answer: Any) -> int:
        if isinstance(answer, int):
            return answer
        answer_str = str(answer).strip().upper()
        if len(answer_str) == 1 and answer_str in "ABCD":
            return ord(answer_str) - ord('A')
        try:
            return int(answer_str)
        except (ValueError, TypeError):
            return -1

    def judge_answer(
        self,
        question: Dict[str, Any],
        user_answer: Any
    ) -> Dict[str, Any]:
        """
        判断答案是否正确
        
        Args:
            question: 题目对象
            user_answer: 用户答案（可以是字母A/B/C/D或索引0/1/2/3）
        
        Returns:
            判断结果：{is_correct: bool, score: float, feedback: str}
        """
        q_type = question.get("question_type", question.get("type", "choice"))
        correct_answer = question.get("answer", "")

        if q_type == "choice" or q_type == "practice" or q_type == "boss":
            user_idx = self._convert_answer_to_index(user_answer)
            correct_idx = self._convert_answer_to_index(correct_answer)
            is_correct = user_idx == correct_idx and user_idx != -1
            options = question.get("options", [])
            correct_text = options[correct_idx] if correct_idx >= 0 and correct_idx < len(options) else str(correct_answer)
            return {
                "is_correct": is_correct,
                "score": 1.0 if is_correct else 0.0,
                "feedback": "回答正确！" if is_correct else f"回答错误，正确答案是：{correct_text}"
            }
        else:
            messages = [
                {"role": "system", "content": "你是一位严谨的Python编程教师，需要判断学生的答案是否正确。"},
                {"role": "user", "content": f"""
题目：{question.get('question', '')}
参考答案：{correct_answer}
学生答案：{user_answer}

请判断学生答案是否正确，并给出评分（0-1分）和反馈。请以JSON格式返回：
{{"is_correct": true/false, "score": 0.0-1.0, "feedback": "详细反馈"}}
"""}
            ]
            result = self.client.chat_with_json(messages, temperature=0.1)
            return {
                "is_correct": result.get("is_correct", False),
                "score": result.get("score", 0.0),
                "feedback": result.get("feedback", "")
            }

    def get_explanation(
        self,
        question: Dict[str, Any],
        user_answer: Optional[str] = None
    ) -> str:
        """
        用LLM生成题目解析和思维链讲解
        
        Args:
            question: 题目对象
            user_answer: 用户答案（可选，用于针对性讲解）
        
        Returns:
            解析内容
        """
        prompt = f"""请对以下题目进行详细解析，包含解题思路、知识点讲解和易错点分析：

题目：{question.get('question', '')}
"""
        if question.get("type") == "choice" and question.get("options"):
            prompt += f"选项：{' '.join(question['options'])}\n"
        prompt += f"正确答案：{question.get('answer', '')}\n"

        if user_answer:
            prompt += f"学生答案：{user_answer}\n请针对学生的回答进行针对性讲解。"

        messages = [
            {"role": "system", "content": "你是一位擅长讲解的Python编程老师，善于用通俗易懂的方式讲解知识点，引导学生思考。"},
            {"role": "user", "content": prompt}
        ]
        return self.client.chat(messages, temperature=0.5)

    def analyze_weakness(self, student_id: int, kp: str) -> Dict[str, Any]:
        """
        分析学生在特定知识点上的薄弱点

        Args:
            student_id: 学生ID
            kp: 知识点名称

        Returns:
            薄弱点分析结果
        """
        from models.record import Record
        records = self.db.query(Record).filter(
            Record.student_id == student_id,
            Record.kp == kp,
            Record.is_correct.isnot(None)
        ).order_by(Record.created_at.desc()).limit(30).all()

        if not records:
            return {"weak_points": ["暂无答题记录"], "suggestions": ["继续做题积累数据"], "mastery_level": 50}

        wrong_count = sum(1 for r in records if not r.is_correct)
        total = len(records)
        accuracy = (total - wrong_count) / total if total > 0 else 0.5

        # 提取错误题目的 patterns
        wrong_details = [r.detail for r in records if not r.is_correct][:5]

        messages = [
            {"role": "system", "content": "你是一位学习分析专家，擅长根据学生答题数据诊断学习问题。"},
            {"role": "user", "content": f"""学生在{kp}知识点共答了{total}题，正确率{accuracy:.0%}。
错误的答题记录：{wrong_details}

请分析该学生在{kp}知识点上可能存在的薄弱环节，以JSON格式返回：
{{"weak_points": ["薄弱点1", "薄弱点2"], "suggestions": ["建议1", "建议2"], "mastery_level": "0-100的估计掌握度"}}
"""}
        ]
        return self.client.chat_with_json(messages, temperature=0.3)

    def generate_variant(self, question: Dict[str, Any]) -> Dict[str, Any]:
        """
        生成题目变体（替换数字/场景）用于举一反三练习
        
        Args:
            question: 原始题目
        
        Returns:
            变体题目
        """
        messages = [
            {"role": "system", "content": "你是一位出题专家，善于根据原题生成考察相同知识点但数字/场景不同的变体题目。"},
            {"role": "user", "content": f"""请根据以下题目生成一道变体题，保持考察的知识点和难度不变，但可以改变数字、场景或问法：

原题：{question.get('question', '')}
{"选项：" + str(question.get('options', [])) if question.get('options') else ""}
正确答案：{question.get('answer', '')}

请以JSON格式返回变体题：
{{"question": "新题目", "options": ["选项A", "选项B", "选项C", "选项D"], "answer": "正确答案", "explanation": "考察的知识点说明"}}"""}
        ]
        variant = self.client.chat_with_json(messages, temperature=0.7)
        
        return {
            "id": f"variant_{question.get('id', 'unknown')}",
            "kp": question.get("kp", ""),
            "type": question.get("type", "choice"),
            "difficulty": question.get("difficulty", ""),
            "question": variant.get("question", ""),
            "options": variant.get("options"),
            "answer": variant.get("answer", ""),
            "explanation": variant.get("explanation", ""),
            "is_variant": True,
            "original_id": question.get("id")
        }
