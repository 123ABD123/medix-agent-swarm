import os


def _env_int(name, default):
    value = os.getenv(name)
    return int(value) if value else default


def _env_float(name, default):
    value = os.getenv(name)
    return float(value) if value else default


# LLM API config (OpenAI-compatible endpoint)
LLM_CONFIG = {
    "api_key": os.getenv("LLM_API_KEY", ""),
    "model_name": os.getenv("LLM_MODEL_NAME", "qwen-plus"),
    "base_url": os.getenv("LLM_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
    "temperature": _env_float("LLM_TEMPERATURE", 0.7),
    "max_tokens": _env_int("LLM_MAX_TOKENS", 8192),
}

# Mem0 API config (Long-term memory)
MEM0_CONFIG = {
    "api_key": os.getenv("MEM0_API_KEY", ""),
}

# Redis config (Short-term memory)
REDIS_CONFIG = {
    "host": os.getenv("REDIS_HOST", "localhost"),
    "port": _env_int("REDIS_PORT", 6379),
    "db": _env_int("REDIS_DB", 0),
    "password": os.getenv("REDIS_PASSWORD") or None,
}
