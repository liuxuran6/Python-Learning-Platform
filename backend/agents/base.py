from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from llm.spark_client import SparkClient


class BaseAgent:
    """智能体基类，所有后台智能体继承此类"""

    def __init__(self, client: SparkClient, db_session: Session):
        self.client = client
        self.db = db_session

    def _call_llm(self, messages: List[Dict[str, str]], temperature: float = 0.7) -> str:
        """调用大模型获取文本响应"""
        return self.client.chat(messages, temperature=temperature)

    def _call_llm_json(self, messages: List[Dict[str, str]], temperature: float = 0.3) -> Dict[str, Any]:
        """调用大模型获取JSON响应"""
        return self.client.chat_with_json(messages, temperature=temperature)

    def _system_msg(self, content: str) -> Dict[str, str]:
        return {"role": "system", "content": content}

    def _user_msg(self, content: str) -> Dict[str, str]:
        return {"role": "user", "content": content}

    def _assistant_msg(self, content: str) -> Dict[str, str]:
        return {"role": "assistant", "content": content}
