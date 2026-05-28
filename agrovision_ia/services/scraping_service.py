import threading
import time
from datetime import datetime, timezone
from typing import Any

import requests

from services.config import settings


WEATHER_CODE_LABELS = {
    0: "ceu limpo",
    1: "predominantemente limpo",
    2: "parcialmente nublado",
    3: "nublado",
    45: "nevoeiro",
    48: "nevoeiro com geada",
    51: "garoa fraca",
    53: "garoa moderada",
    55: "garoa intensa",
    61: "chuva fraca",
    63: "chuva moderada",
    65: "chuva intensa",
    71: "neve fraca",
    73: "neve moderada",
    75: "neve intensa",
    80: "pancadas fracas",
    81: "pancadas moderadas",
    82: "pancadas intensas",
    95: "tempestade",
    96: "tempestade com granizo fraco",
    99: "tempestade com granizo forte",
}

_weather_cache: dict[str, Any] = {
    "payload": None,
    "fetched_at": 0.0,
}
_weather_cache_lock = threading.Lock()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _weather_code_label(code: int | None) -> str:
    return WEATHER_CODE_LABELS.get(code or -1, "condicao nao identificada")


def _build_operational_note(current: dict[str, Any], forecast: list[dict[str, Any]]) -> str:
    precipitation_probability = int(current.get("precipitation_probability", 0) or 0)
    wind_speed = float(current.get("wind_speed_kmh", 0.0) or 0.0)
    today = forecast[0] if forecast else {}

    if precipitation_probability >= 70:
        return "Alta chance de chuva: convem reforcar monitoramento de acesso e visibilidade da camera."
    if wind_speed >= 35:
        return "Vento forte previsto: revise estabilidade da camera e ocorrencias perto de estruturas leves."
    if float(today.get("temperature_max_c", 0.0) or 0.0) >= 32:
        return "Calor elevado previsto: movimentacoes de pessoas e maquinas tendem a concentrar-se em horarios mais amenos."
    return "Cenario climatico estavel: o contexto externo nao indica impacto operacional relevante no momento."


def _parse_weather_response(data: dict[str, Any]) -> dict[str, Any]:
    current = data.get("current", {})
    daily = data.get("daily", {})

    times = daily.get("time", [])
    max_temps = daily.get("temperature_2m_max", [])
    min_temps = daily.get("temperature_2m_min", [])
    precipitation_probabilities = daily.get("precipitation_probability_max", [])
    weather_codes = daily.get("weather_code", [])

    forecast = []
    for index, day in enumerate(times[:3]):
        code = weather_codes[index] if index < len(weather_codes) else None
        forecast.append(
            {
                "date": day,
                "temperature_max_c": max_temps[index] if index < len(max_temps) else None,
                "temperature_min_c": min_temps[index] if index < len(min_temps) else None,
                "precipitation_probability_max": (
                    precipitation_probabilities[index]
                    if index < len(precipitation_probabilities)
                    else None
                ),
                "condition": _weather_code_label(code),
            }
        )

    current_code = current.get("weather_code")
    current_summary = {
        "temperature_c": current.get("temperature_2m"),
        "relative_humidity": current.get("relative_humidity_2m"),
        "wind_speed_kmh": current.get("wind_speed_10m"),
        "precipitation_probability": forecast[0].get("precipitation_probability_max", 0) if forecast else 0,
        "condition": _weather_code_label(current_code),
    }

    return {
        "ok": True,
        "source": "Open-Meteo",
        "source_url": "https://api.open-meteo.com/v1/forecast",
        "location": {
            "name": settings.weather_location_name,
            "latitude": settings.weather_latitude,
            "longitude": settings.weather_longitude,
        },
        "current": current_summary,
        "forecast": forecast,
        "operational_note": _build_operational_note(current_summary, forecast),
        "fetched_at": _now_iso(),
        "cached": False,
    }


def _fetch_weather() -> dict[str, Any]:
    response = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": settings.weather_latitude,
            "longitude": settings.weather_longitude,
            "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
            "forecast_days": 3,
            "timezone": "auto",
        },
        timeout=settings.weather_timeout,
    )
    response.raise_for_status()
    return _parse_weather_response(response.json())


def get_weather_context() -> dict[str, Any]:
    now = time.time()

    with _weather_cache_lock:
        cached_payload = _weather_cache["payload"]
        cached_at = _weather_cache["fetched_at"]
        if cached_payload and (now - cached_at) < settings.weather_cache_ttl_seconds:
            return {**cached_payload, "cached": True}

    try:
        payload = _fetch_weather()
    except requests.RequestException as exc:
        with _weather_cache_lock:
            cached_payload = _weather_cache["payload"]
            if cached_payload:
                return {
                    **cached_payload,
                    "cached": True,
                    "warning": "Fonte externa indisponivel; exibindo ultimo contexto climatico em cache.",
                }

        return {
            "ok": False,
            "source": "Open-Meteo",
            "source_url": "https://api.open-meteo.com/v1/forecast",
            "location": {
                "name": settings.weather_location_name,
                "latitude": settings.weather_latitude,
                "longitude": settings.weather_longitude,
            },
            "error": "Nao foi possivel atualizar o contexto climatico externo.",
            "fetched_at": _now_iso(),
            "cached": False,
        }

    with _weather_cache_lock:
        _weather_cache["payload"] = payload
        _weather_cache["fetched_at"] = now

    return payload
