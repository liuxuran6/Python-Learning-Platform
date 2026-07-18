from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class ChatRequest(BaseModel):
    student_id: int = Field(default=1, description="学生ID")
    message: str = Field(..., description="用户消息")


class ChatResponse(BaseModel):
    response: str
    intent: str
    context: Dict[str, Any]


class AnswerRequest(BaseModel):
    question_id: int = Field(..., description="题目ID")
    answer: int = Field(..., description="答案索引(0-3)")


class AnswerResponse(BaseModel):
    is_correct: bool
    correct_answer: int
    explanation: str
    xp_earned: int = 0


class CodeRunRequest(BaseModel):
    code: str = Field(..., description="Python代码")


class CodeRunResponse(BaseModel):
    success: bool
    output: str
    error: Optional[str] = None


class DiagnosticAnswerItem(BaseModel):
    question_id: int
    answer: int
    kp: Optional[str] = None


class DiagnosticSubmitRequest(BaseModel):
    student_id: int = Field(default=1, description="学生ID")
    answers: List[DiagnosticAnswerItem] = Field(..., description="答题结果")


class ApiResponse(BaseModel):
    success: bool = True
    data: Optional[Any] = None
    error: Optional[str] = None
