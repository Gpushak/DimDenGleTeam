"""Адрес сервера и serial-порт весов.

Этот модуль не открывает SQLite и не хранит склад. Единственные данные
десктопа — на сервере Warehouse API. Файл `server_url.txt` рядом с этим
модулем запоминает адрес, выбранный в окне «Сервер».
"""
import os
from pathlib import Path
from urllib.parse import urlparse

DEFAULT_API_BASE_URL = "http://127.0.0.1:8000"
_SAVED_URL = Path(__file__).with_name("server_url.txt")


def normalize_base_url(url: str) -> str:
    text = (url or "").strip().rstrip("/")
    if not text:
        raise ValueError("Адрес сервера пустой")
    if "://" not in text:
        text = "http://" + text
    parsed = urlparse(text)
    if (parsed.scheme not in {"http", "https"} or not parsed.hostname
            or parsed.hostname in {"0.0.0.0", "::"} or parsed.port == 0
            or parsed.username is not None or parsed.query or parsed.fragment
            or any(c.isspace() for c in text)):
        raise ValueError("Укажите адрес HTTP(S) и корректный порт")
    return text


def _configured_url(raw: str) -> str | None:
    try:
        return normalize_base_url(raw)
    except ValueError:
        return None


def api_base_url() -> str:
    """Приоритет: сохранённый адрес, API_BASE_URL, локальный сервер."""
    if _SAVED_URL.is_file():
        saved = _configured_url(_SAVED_URL.read_text(encoding="utf-8"))
        if saved:
            return saved
    env = _configured_url(os.getenv("API_BASE_URL", ""))
    if env:
        return env
    return DEFAULT_API_BASE_URL


def set_api_base_url(url: str) -> str:
    """Запоминает адрес и возвращает нормализованный вариант."""
    normalized = normalize_base_url(url)
    _SAVED_URL.write_text(normalized + "\n", encoding="utf-8")
    return normalized


def serial_port() -> str:
    return os.getenv("SERIAL_PORT", os.getenv("SERIAL_DEVICE", ""))
