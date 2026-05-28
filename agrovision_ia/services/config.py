import os
from dataclasses import dataclass


def _get_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default


def _get_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default


@dataclass(frozen=True)
class Settings:
    db_path: str = os.getenv("AGROVISION_DB_PATH", "events.db")
    captures_dir: str = os.getenv("AGROVISION_CAPTURES_DIR", "static/captures")
    ollama_url: str = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434/api/chat")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "llama3.2:1b")
    ollama_keep_alive: str = os.getenv("OLLAMA_KEEP_ALIVE", "10m")
    ollama_temperature: float = _get_float("OLLAMA_TEMPERATURE", 0.2)
    ollama_num_predict: int = _get_int("OLLAMA_NUM_PREDICT", 256)
    ollama_timeout: int = _get_int("OLLAMA_TIMEOUT", 45)
    agent_event_limit: int = _get_int("AGENT_EVENT_LIMIT", 20)
    weather_location_name: str = os.getenv("WEATHER_LOCATION_NAME", "Sao Paulo, BR")
    weather_latitude: float = _get_float("WEATHER_LATITUDE", -23.55)
    weather_longitude: float = _get_float("WEATHER_LONGITUDE", -46.63)
    weather_timeout: int = _get_int("WEATHER_TIMEOUT", 6)
    weather_cache_ttl_seconds: int = _get_int("WEATHER_CACHE_TTL_SECONDS", 900)


settings = Settings()
