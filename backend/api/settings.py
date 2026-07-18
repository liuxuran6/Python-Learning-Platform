from typing import Optional
import time
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from llm import config_manager
from config import settings as current_settings


router = APIRouter()


class LLMSettingsUpdate(BaseModel):
    base_url: Optional[str] = Field(default=None, description="LLM API base URL")
    api_key: Optional[str] = Field(default=None, description="LLM API key（空字符串表示清除）")
    model: Optional[str] = Field(default=None, description="LLM 模型名称")


class LLMTestRequest(BaseModel):
    base_url: Optional[str] = Field(default=None, description="要测试的 base URL；空则用当前")
    api_key: Optional[str] = Field(default=None, description="要测试的 API key；空字符串表示不用 key；缺省用当前")
    model: Optional[str] = Field(default=None, description="要测试的模型；空则用当前")


@router.get("/settings/llm")
def get_llm_settings():
    """获取当前 LLM 配置（API key 永远掩码）。"""
    return {"success": True, "data": config_manager.get_current()}


@router.put("/settings/llm")
def update_llm_settings(payload: LLMSettingsUpdate):
    """更新 LLM 配置，写入 .env 并重建 SparkClient 单例。三个字段都可省略，省略的不改。"""
    updates = {}
    if payload.base_url is not None:
        updates["LLM_BASE_URL"] = payload.base_url.strip()
    if payload.api_key is not None:
        updates["LLM_API_KEY"] = payload.api_key.strip()
    if payload.model is not None:
        updates["LLM_MODEL"] = payload.model.strip()

    if not updates:
        return {"success": True, "data": config_manager.get_current()}

    config_manager.write_env(updates)
    state = config_manager.reload_client()
    print(f"[settings] LLM 配置已更新: {sorted(updates.keys())}，dev_mode={state['is_dev_mode']}")

    return {
        "success": True,
        "data": {
            "base_url": state["base_url"],
            "model": state["model"],
            "api_key_masked": config_manager.mask_key(state["api_key"]),
            "is_dev_mode": state["is_dev_mode"],
            "updated_keys": list(updates.keys()),
        }
    }


@router.post("/settings/llm/test")
def test_llm_settings(payload: LLMTestRequest):
    """用给定（或当前）的 base_url/api_key/model 临时发一条最短请求，验证连通性。
    不写盘、不改单例。返回 {success, response, latency_ms, error}。"""
    env_values = config_manager.read_env()

    base_url = (payload.base_url or env_values.get("LLM_BASE_URL") or current_settings.LLM_BASE_URL).strip()
    model = (payload.model or env_values.get("LLM_MODEL") or current_settings.LLM_MODEL).strip()

    if payload.api_key is None:
        api_key = (env_values.get("LLM_API_KEY") or current_settings.LLM_API_KEY).strip()
    else:
        api_key = payload.api_key.strip()

    if not api_key:
        return {
            "success": False,
            "response": None,
            "latency_ms": 0,
            "error": "未配置 API Key，请先在 API Key 输入框里填一个值再测试"
        }

    try:
        from openai import OpenAI
    except ImportError:
        raise HTTPException(status_code=500, detail="openai 包未安装，请先 pip install openai")

    try:
        client = OpenAI(base_url=base_url, api_key=api_key, timeout=10.0)
    except Exception as e:
        return {
            "success": False,
            "response": None,
            "latency_ms": 0,
            "error": f"创建客户端失败：{type(e).__name__}: {e}"
        }

    messages = [{"role": "user", "content": "只回复一个字：好"}]
    start = time.time()
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0,
            max_tokens=10,
            timeout=10
        )
        latency_ms = int((time.time() - start) * 1000)
        content = (resp.choices[0].message.content or "").strip()
        return {
            "success": True,
            "response": content[:200],
            "latency_ms": latency_ms,
            "error": None
        }
    except Exception as e:
        latency_ms = int((time.time() - start) * 1000)
        err_type = type(e).__name__
        return {
            "success": False,
            "response": None,
            "latency_ms": latency_ms,
            "error": f"{err_type}: {str(e)[:300]}"
        }


# ── Embedding 配置端点 ─────────────────────────────

class EmbeddingSettingsUpdate(BaseModel):
    base_url: Optional[str] = Field(default=None, description="Embedding API base URL")
    api_key: Optional[str] = Field(default=None, description="Embedding API key（空字符串表示清除）")
    model: Optional[str] = Field(default=None, description="Embedding 模型名称")


class EmbeddingTestRequest(BaseModel):
    base_url: Optional[str] = Field(default=None)
    api_key: Optional[str] = Field(default=None)
    model: Optional[str] = Field(default=None)


@router.get("/settings/embedding")
def get_embedding_settings():
    """获取当前 Embedding 配置（API key 永远掩码）。"""
    return {"success": True, "data": config_manager.get_current_embedding()}


@router.put("/settings/embedding")
def update_embedding_settings(payload: EmbeddingSettingsUpdate):
    """更新 Embedding 配置，写入 .env 并让 RAG 下次检索时用新配置重建。"""
    updates = {}
    if payload.base_url is not None:
        updates["EMBEDDING_BASE_URL"] = payload.base_url.strip()
    if payload.api_key is not None:
        updates["EMBEDDING_API_KEY"] = payload.api_key.strip()
    if payload.model is not None:
        updates["EMBEDDING_MODEL"] = payload.model.strip()

    if not updates:
        return {"success": True, "data": config_manager.get_current_embedding()}

    config_manager.write_env(updates)
    state = config_manager.reload_embedding()
    print(f"[settings] Embedding 配置已更新: {sorted(updates.keys())}")

    return {
        "success": True,
        "data": {
            **state,
            "updated_keys": list(updates.keys()),
        }
    }


@router.post("/settings/embedding/test")
def test_embedding_settings(payload: EmbeddingTestRequest):
    """临时用给定（或当前）的 embedding 配置发一条 embeddings.create 请求，验证连通性和维度。"""
    env_values = config_manager.read_env()

    base_url = (payload.base_url or env_values.get("EMBEDDING_BASE_URL") or current_settings.EMBEDDING_BASE_URL).strip()
    model = (payload.model or env_values.get("EMBEDDING_MODEL") or current_settings.EMBEDDING_MODEL).strip()

    if payload.api_key is None:
        api_key = (env_values.get("EMBEDDING_API_KEY") or current_settings.EMBEDDING_API_KEY).strip()
    else:
        api_key = payload.api_key.strip()

    if not (base_url and api_key and model):
        return {
            "success": False,
            "dim": 0,
            "latency_ms": 0,
            "error": "Base URL / API Key / 模型名 三个都要填",
        }

    try:
        from openai import OpenAI
    except ImportError:
        raise HTTPException(status_code=500, detail="openai 包未安装，请先 pip install openai")

    try:
        client = OpenAI(base_url=base_url, api_key=api_key, timeout=15.0)
    except Exception as e:
        return {"success": False, "dim": 0, "latency_ms": 0, "error": f"创建客户端失败：{type(e).__name__}: {e}"}

    start = time.time()
    try:
        resp = client.embeddings.create(model=model, input="Python 是一门编程语言")
        latency_ms = int((time.time() - start) * 1000)
        vec = resp.data[0].embedding
        return {
            "success": True,
            "dim": len(vec),
            "latency_ms": latency_ms,
            "error": None,
        }
    except Exception as e:
        latency_ms = int((time.time() - start) * 1000)
        return {"success": False, "dim": 0, "latency_ms": latency_ms, "error": f"{type(e).__name__}: {str(e)[:300]}"}

