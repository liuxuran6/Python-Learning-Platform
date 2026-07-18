import asyncio
import json
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from models.database import get_db, SessionLocal
from api.schemas import ChatRequest
from agents import tutor_graph
from agents.tutor_graph import set_trace_queue

router = APIRouter()


@router.post("/chat")
async def chat(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    """兼容端点：一次性返回 response，不推送 trace。"""
    result = await tutor_graph.process_message(
        student_id=request.student_id,
        message=request.message,
        db_session=db
    )
    return {
        "success": True,
        "response": result.get("response", ""),
        "interactive": result.get("interactive"),
    }


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """
    SSE 流式：每个 handler 通过 emit_trace 推送智能体协同事件，
    最后推送 final 事件包含完整 response 和 interactive 负载。
    """
    queue: asyncio.Queue = asyncio.Queue()

    async def event_generator():
        db = SessionLocal()
        try:
            async def run_graph():
                set_trace_queue(queue)
                try:
                    result = await tutor_graph.process_message(
                        student_id=request.student_id,
                        message=request.message,
                        db_session=db,
                    )
                    await queue.put({
                        "__final__": True,
                        "response": result.get("response", ""),
                        "interactive": result.get("interactive"),
                    })
                except Exception as e:
                    await queue.put({"__final__": True, "response": f"（后端出错：{e}）", "error": True})

            task = asyncio.create_task(run_graph())

            while True:
                try:
                    ev = await asyncio.wait_for(queue.get(), timeout=60.0)
                except asyncio.TimeoutError:
                    yield "event: error\ndata: {\"message\":\"timeout\"}\n\n"
                    task.cancel()
                    return

                if ev.get("__final__"):
                    payload = {
                        "response": ev.get("response", ""),
                        "interactive": ev.get("interactive"),
                        "error": ev.get("error", False),
                    }
                    yield f"event: final\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"
                    break
                else:
                    yield f"event: trace\ndata: {json.dumps(ev, ensure_ascii=False)}\n\n"

            await task
        finally:
            db.close()

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
