import os
from pydantic_settings import BaseSettings
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"


class Settings(BaseSettings):
    APP_NAME: str = "Python学习平台后端"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    DATABASE_URL: str = f"sqlite:///{DATA_DIR / 'app.db'}"

    LLM_BASE_URL: str = os.getenv("LLM_BASE_URL", "https://spark-api-open.xf-yun.com/v1")
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", "")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "generalv3.5")

    VECTOR_DB_PATH: str = str(DATA_DIR / "chroma")

    # RAG embedding 配置（OpenAI 兼容协议，如火山引擎 Ark）
    EMBEDDING_BASE_URL: str = os.getenv("EMBEDDING_BASE_URL", "")
    EMBEDDING_API_KEY: str = os.getenv("EMBEDDING_API_KEY", "")
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "")
    EMBEDDING_DIM: int = int(os.getenv("EMBEDDING_DIM", "2048"))

    # Neo4j 知识图谱配置
    NEO4J_URI: str = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    NEO4J_USER: str = os.getenv("NEO4J_USER", "neo4j")
    NEO4J_PASSWORD: str = os.getenv("NEO4J_PASSWORD", "password")
    GRAPH_BACKEND: str = os.getenv("GRAPH_BACKEND", "dict")  # "dict" | "neo4j"

    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:3001", "http://localhost:3002"]

    class Config:
        env_file = str(BASE_DIR / ".env")
        env_file_encoding = "utf-8"


settings = Settings()
DATA_DIR.mkdir(parents=True, exist_ok=True)
