import json
from typing import List, Dict, Any, Optional

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

from config import settings


class SparkClient:
    def __init__(self):
        self.client: Optional[OpenAI] = None
        self._dev_mode = False
        self.base_url: str = settings.LLM_BASE_URL
        self.model: str = settings.LLM_MODEL

        if settings.LLM_API_KEY and OpenAI is not None:
            try:
                self.client = OpenAI(
                    base_url=settings.LLM_BASE_URL,
                    api_key=settings.LLM_API_KEY
                )
            except Exception as e:
                print(f"[SparkClient] 创建 OpenAI 客户端失败，进入开发模式: {e}")
                self._dev_mode = True
        else:
            self._dev_mode = True

    def _extract_content(self, response) -> str:
        """从 LLM 响应中拿最终输出。优先取 content（OpenAI 标准字段），
        如果为空，回退到 reasoning_content（DeepSeek/豆包 reasoning 模型字段）。
        两个都空就返回空串。"""
        try:
            message = response.choices[0].message
            content = (getattr(message, "content", None) or "").strip()
            if content:
                return content
            reasoning = (getattr(message, "reasoning_content", None) or "").strip()
            if reasoning:
                return reasoning
            return ""
        except (AttributeError, IndexError):
            return ""

    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        if self._dev_mode:
            return self.mock_chat(messages)

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )
            return self._extract_content(response)
        except Exception as e:
            print(f"[SparkClient.chat] 调用失败，回退到 mock: {e}")
            return self.mock_chat(messages)

    def chat_with_json(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.3
    ) -> Dict[str, Any]:
        json_messages = messages.copy()
        json_messages.append({
            "role": "system",
            "content": "请严格按照 JSON 格式返回结果，不要包含任何额外的解释文字或 Markdown 标记。"
        })

        if self._dev_mode:
            return self.mock_chat_json(json_messages)

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=json_messages,
                temperature=temperature,
            )
            content = self._extract_content(response)
            if not content:
                return self.mock_chat_json(json_messages)
            return self._safe_json_parse(content)
        except Exception as e:
            print(f"[SparkClient.chat_with_json] 调用失败，回退到 mock: {e}")
            return self.mock_chat_json(json_messages)

    def mock_chat(self, messages: List[Dict[str, str]]) -> str:
        user_msg = ""
        system_msg = ""
        for msg in messages:
            if msg.get("role") == "user":
                user_msg = msg.get("content", "")
            elif msg.get("role") == "system":
                system_msg = msg.get("content", "")

        combined = (system_msg + " " + user_msg).lower()

        if "辅导员" in system_msg or "讲解" in user_msg or "思维链" in user_msg:
            kp_hint = ""
            for marker in ["「", "『", '"', "'"]:
                if marker in user_msg:
                    start = user_msg.find(marker)
                    end = user_msg.find(marker, start + 1)
                    if end > start:
                        kp_hint = user_msg[start + 1:end]
                        break
            if kp_hint:
                return (
                    f"💡 好的，我们一起来看「{kp_hint}」这个知识点。\n\n"
                    f"1. 先理解核心概念：{kp_hint}是 Python 学习路径中的关键一步。\n"
                    f"2. 观察一个简单例子：先写最小可运行代码，再逐步加功能。\n"
                    f"3. 自己动手试一遍：把示例代码敲进去、改一改、跑一跑。\n\n"
                    f"（开发模式提示：未配置 LLM_API_KEY，所以这是本地兜底讲解。配置后可获得大模型个性化辅导。）"
                )
            return (
                "💡 没问题，我来帮你梳理思路：\n\n"
                "1. 先把概念拆成最小单位，理解每个单位的含义；\n"
                "2. 写一个最简例子，把每个单位串起来跑一遍；\n"
                "3. 修改例子里的参数，观察输出变化，加深理解。\n\n"
                "（开发模式：未配置 LLM_API_KEY，显示本地兜底内容）"
            )

        if "游戏化" in system_msg or "辅导员" in system_msg and "聊天" not in combined:
            return "✨ 加油！你今天的学习状态超棒～继续冲冲冲！🚀"

        return (
            f"🤖 收到你的消息：{user_msg[:80]}\n\n"
            f"（开发模式回复：未配置 LLM_API_KEY，请在 backend/.env 中配置后重启后端以获得智能对话体验。）"
        )

    def mock_chat_json(self, messages: List[Dict[str, str]]) -> Dict[str, Any]:
        user_msg = ""
        system_msg = ""
        for msg in messages:
            if msg.get("role") == "user":
                user_msg = msg.get("content", "")
            elif msg.get("role") == "system":
                system_msg = msg.get("content", "")

        combined = (system_msg + " " + user_msg).lower()

        if "prerequisites" in combined or "next_steps" in combined or "related" in combined:
            return {
                "prerequisites": [],
                "related": [],
                "next_steps": []
            }

        if "learning_tips" in combined or "study_plan" in combined or "common_pitfalls" in combined:
            return {
                "learning_tips": [
                    "动手写一遍示例代码，比只看更有效",
                    "把概念讲给别人听，能讲清楚才算真正理解"
                ],
                "study_plan": "先看讲解 → 跟做示例 → 独立完成练习题 → 复盘错题",
                "common_pitfalls": [
                    "只看不写，缺少实操",
                    "跳过基础直接做难题"
                ]
            }

        if "weak_points" in combined or "mastery_level" in combined:
            return {
                "weak_points": ["基础概念理解不够扎实", "缺少变式练习"],
                "suggestions": ["重新看一遍讲解视频", "做几道同类型的练习题巩固"],
                "mastery_level": 50
            }

        if "变体" in user_msg or "variant" in combined:
            return {
                "question": "（开发模式变体题占位）请基于原题的数字/场景，自己改一改再写一遍。",
                "options": ["A. 选项一", "B. 选项二", "C. 选项三", "D. 选项四"],
                "answer": "A",
                "explanation": "开发模式占位讲解"
            }

        if "is_correct" in combined and "score" in combined:
            return {
                "is_correct": False,
                "score": 0.0,
                "feedback": "（开发模式）需要配置 LLM_API_KEY 才能进行主观题智能评判。"
            }

        return {
            "mock": True,
            "message": "开发模式模拟响应",
            "result": "配置 LLM_API_KEY 后将获得真实 LLM 响应"
        }

    def _safe_json_parse(self, content: str) -> Dict[str, Any]:
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            start = content.find("{")
            end = content.rfind("}")
            if start != -1 and end != -1 and end > start:
                try:
                    return json.loads(content[start:end + 1])
                except json.JSONDecodeError:
                    pass
            return {"error": "JSON解析失败", "raw_content": content}


client = SparkClient()
