from typing import Dict, Optional
from pathlib import Path
from config import settings as current_settings


ENV_PATH: Path = Path(__file__).resolve().parent.parent / ".env"

MANAGED_KEYS = [
    "LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL",
    "EMBEDDING_BASE_URL", "EMBEDDING_API_KEY", "EMBEDDING_MODEL", "EMBEDDING_DIM",
]


def read_env() -> Dict[str, str]:
    """读取 .env 全部键值对，注释和空行跳过。文件不存在返回空字典。"""
    if not ENV_PATH.exists():
        return {}
    result: Dict[str, str] = {}
    with open(ENV_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if "=" not in stripped:
                continue
            key, _, value = stripped.partition("=")
            result[key.strip()] = value.strip()
    return result


def write_env(updates: Dict[str, str]) -> Dict[str, str]:
    """把 updates 合并进现有 .env，保留未涉及的行，写回磁盘。返回合并后的全部键值。"""
    existing = read_env()
    for key, value in updates.items():
        if value is None:
            continue
        existing[key] = value

    ordered: list[str] = []
    written: set = set()
    for key in MANAGED_KEYS:
        if key in existing:
            ordered.append(f"{key}={existing[key]}")
            written.add(key)
    for key, value in existing.items():
        if key not in written:
            ordered.append(f"{key}={value}")

    with open(ENV_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(ordered) + ("\n" if ordered else ""))

    return existing


def reload_client() -> Dict[str, object]:
    """让 SparkClient 重新读取 .env 重建连接。返回新状态供 API 回显。"""
    import llm.spark_client as spark_module

    new_base_url = current_settings.LLM_BASE_URL
    new_api_key = current_settings.LLM_API_KEY
    new_model = current_settings.LLM_MODEL

    env_values = read_env()
    if "LLM_BASE_URL" in env_values:
        new_base_url = env_values["LLM_BASE_URL"]
    if "LLM_API_KEY" in env_values:
        new_api_key = env_values["LLM_API_KEY"]
    if "LLM_MODEL" in env_values:
        new_model = env_values["LLM_MODEL"]

    spark_module.client.base_url = new_base_url
    spark_module.client.model = new_model
    spark_module.client._dev_mode = not bool(new_api_key)
    spark_module.client.client = None

    if new_api_key:
        try:
            from openai import OpenAI
            spark_module.client.client = OpenAI(
                base_url=new_base_url,
                api_key=new_api_key
            )
        except Exception as e:
            print(f"[config_manager] 重建 OpenAI 客户端失败，进入开发模式: {e}")
            spark_module.client._dev_mode = True
            spark_module.client.client = None

    return {
        "base_url": new_base_url,
        "model": new_model,
        "api_key": new_api_key,
        "is_dev_mode": spark_module.client._dev_mode,
    }


def mask_key(api_key: str) -> str:
    """API Key 永远掩码：empty 显示"未配置"；长度 <= 8 全 ****；否则保留后 4 位。"""
    if not api_key:
        return "未配置"
    if len(api_key) <= 8:
        return "****"
    return "****" + api_key[-4:]


def get_current() -> Dict[str, object]:
    """返回当前生效的 LLM 配置（key 永远掩码）。从 .env 读，保证 GET 永远反映文件真相。"""
    env_values = read_env()
    base_url = env_values.get("LLM_BASE_URL") or current_settings.LLM_BASE_URL
    model = env_values.get("LLM_MODEL") or current_settings.LLM_MODEL
    api_key = env_values.get("LLM_API_KEY", current_settings.LLM_API_KEY)
    return {
        "base_url": base_url,
        "model": model,
        "api_key_masked": mask_key(api_key),
        "is_dev_mode": not bool(api_key),
    }


# ── Embedding 配置管理 ─────────────────────────────

def get_current_embedding() -> Dict[str, object]:
    """返回当前生效的 Embedding 配置（key 永远掩码）。"""
    env_values = read_env()
    base_url = env_values.get("EMBEDDING_BASE_URL") or current_settings.EMBEDDING_BASE_URL
    model = env_values.get("EMBEDDING_MODEL") or current_settings.EMBEDDING_MODEL
    api_key = env_values.get("EMBEDDING_API_KEY", current_settings.EMBEDDING_API_KEY)
    dim_str = env_values.get("EMBEDDING_DIM", str(current_settings.EMBEDDING_DIM))
    try:
        dim = int(dim_str)
    except (ValueError, TypeError):
        dim = current_settings.EMBEDDING_DIM
    configured = bool(base_url and api_key and model)
    return {
        "base_url": base_url,
        "model": model,
        "api_key_masked": mask_key(api_key),
        "dim": dim,
        "is_configured": configured,
    }


def reload_embedding() -> Dict[str, object]:
    """让 RAG 的 embedding 函数重建。清空缓存的 _embed_fn，下次索引/检索时会用新配置重建。"""
    import rag.vector_store as vs
    vs._embed_fn = None
    vs._embed_is_semantic = False
    # 内存向量索引失效，需要重新建
    vs._mem_vectors = []
    vs._mem_chunks = []

    # 让 config.settings 拿到新值
    env_values = read_env()
    for key in ("EMBEDDING_BASE_URL", "EMBEDDING_API_KEY", "EMBEDDING_MODEL", "EMBEDDING_DIM"):
        if key in env_values:
            os_val = env_values[key]
            # 直接改运行时 settings（下次访问 settings.EMBEDDING_XXX 就是新的）
            attr = key
            if hasattr(current_settings, attr):
                if attr == "EMBEDDING_DIM":
                    try:
                        setattr(current_settings, attr, int(os_val))
                    except (ValueError, TypeError):
                        pass
                else:
                    setattr(current_settings, attr, os_val)

    return get_current_embedding()
