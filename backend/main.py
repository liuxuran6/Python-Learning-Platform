from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from config import settings
from models.database import init_db, SessionLocal
from models import LevelTemplate, Student
import data_init.seed_data as seed_data

from api.chat import router as chat_router
from api.game import router as game_router
from api.practice import router as practice_router
from api.profile import router as profile_router
from api.settings import router as settings_router
from api.graph import router as graph_router
from api.review import router as review_router


_scheduler_started = False


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _scheduler_started
    init_db()
    db = SessionLocal()
    try:
        student_count = db.query(Student).count()
        if student_count == 0:
            default_student = Student(
                username="learner",
                nickname="学习者",
                level=1,
                xp=0,
                xp_to_next=100,
                gems=0,
                streak_days=0,
                total_days=0,
                hearts=5,
                max_hearts=5
            )
            db.add(default_student)
            db.commit()

        level_count = db.query(LevelTemplate).count()
        if level_count == 0:
            seed_data.seed_all(db)

        from knowledge.profile_store import init_level_progress
        student = db.query(Student).first()
        if student:
            from models.level_progress import LevelProgress
            lp = db.query(LevelProgress).filter(LevelProgress.student_id == student.id).first()
            if not lp:
                init_level_progress(db, student.id)

        # 初始化 RAG 教材索引（D1）
        try:
            from rag.retriever import initialize_textbook
            initialize_textbook()
        except Exception as e:
            print(f"[Startup] RAG 教材索引初始化失败 (非致命): {e}")
    except Exception as e:
        print(f"[Startup] ERROR: {e}")
        import traceback
        traceback.print_exc()
        raise
    finally:
        db.close()

    # 启动周测评调度器（C4）
    if not _scheduler_started:
        try:
            from llm.spark_client import client as llm_client
            from scheduler.weekly_review import start_scheduler
            start_scheduler(SessionLocal, llm_client, interval_hours=1)
            _scheduler_started = True
        except Exception as e:
            print(f"[Startup] 周测评调度器启动失败 (非致命): {e}")

    yield

    # 关闭调度器
    try:
        from scheduler.weekly_review import stop_scheduler
        stop_scheduler()
    except Exception:
        pass


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "app_name": settings.APP_NAME,
        "version": settings.APP_VERSION
    }


app.include_router(chat_router, prefix="/api", tags=["对话"])
app.include_router(game_router, prefix="/api", tags=["游戏/关卡"])
app.include_router(practice_router, prefix="/api", tags=["练习/代码"])
app.include_router(profile_router, prefix="/api", tags=["画像/报告"])
app.include_router(settings_router, prefix="/api", tags=["设置"])
app.include_router(graph_router, prefix="/api", tags=["知识图谱"])
app.include_router(review_router, prefix="/api", tags=["周测评"])


if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000
    )