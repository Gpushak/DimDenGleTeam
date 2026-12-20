"""Эмулятор весового модуля: Serial (Arduino/HX711) → POST /scale.

Нужен, чтобы тестировать весовой контур без физического железа.

Два режима работы (выбираются автоматически):

* **serial** — если задан `SERIAL_PORT` (и установлен pyserial), читаем строки
  от Arduino и публикуем распарсенный вес. Строка отправляется в формате WEIGHT,
  поэтому сервер помечает источник как `serial`.
* **simulation** — если порт не задан, генерируем правдоподобный
  вес: значения «ложатся на весы», стабилизируются с шумом, затем уходят в ноль.

Скрипт использует только стандартную библиотеку, чтобы образ Docker оставался
минимальным. `pyserial` — опциональная зависимость для работы с реальным портом.
"""
from __future__ import annotations

import json
import os
import random
import signal
import sys
import time
from typing import Iterator, Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

# --------------------------------------------------------------------------
# Настройки (переопределяются переменными окружения)
# --------------------------------------------------------------------------

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")

# --------------------------------------------------------------------------
# Вспомогательные функции
# --------------------------------------------------------------------------

def _is_running_in_docker() -> bool:
    """Определяет, запущен ли процесс внутри Docker-контейнера."""
    try:
        with open("/.dockerenv", "r") as f:
            return True
    except FileNotFoundError:
        return False

def _get_helpful_error_message(url: str) -> str:
    """Возвращает полезное сообщение об ошибке для неудачной попытки подключения к API."""
    if url == "http://api:8000":
        if _is_running_in_docker():
            return (
                f"API недоступен ({url}). "
                "Если вы запускаете эмулятор внутри Docker, убедитесь, что сервис 'api' запущен. "
                "Если вы запускаете эмулятор на хосте, установите переменную окружения API_BASE_URL, "
                "например, API_BASE_URL=http://127.0.0.1:8000"
            )
        else:
            return (
                f"API недоступен ({url}). "
                "Эмулятор ожидает API по адресу 'http://api:8000', который является Docker-internal hostname. "
                "Если вы запускаете эмулятор на хосте, установите переменную окружения API_BASE_URL, "
                "например, API_BASE_URL=http://127.0.0.1:8000. "
                "Если вы хотите использовать Docker, запустите эмулятор через docker compose."
            )
    return f"API недоступен ({url})"

# Физический порт. Пусто (по умолчанию) — работа в режиме симуляции.
SERIAL_PORT = os.getenv("SERIAL_PORT", "")

# Baud- rate Arduino/HX711-модуля. Должен совпадать с shared/protocol.py.
SERIAL_BAUD = int(os.getenv("SERIAL_BAUD", "9600"))

# Интервал публикации в секундах.
PUBLISH_INTERVAL = float(os.getenv("PUBLISH_INTERVAL", "1.0"))

# Границы «правдоподобного» веса для симуляции.
SIM_MIN_WEIGHT = float(os.getenv("SIM_MIN_WEIGHT", "0"))
SIM_MAX_WEIGHT = float(os.getenv("SIM_MAX_WEIGHT", "2500"))

# Вероятность «поставить груз» за один тик в режиме простоя.
# 0.25 → в среднем ~4 с нуля, потом взвешивание.
SIM_LOAD_PROBABILITY = float(os.getenv("SIM_LOAD_PROBABILITY", "0.25"))

# Вероятность «снять груз» за один тик в режиме взвешивания.
# 0.01 → в среднем ~100 с ненулевого веса подряд.
SIM_UNLOAD_PROBABILITY = float(os.getenv("SIM_UNLOAD_PROBABILITY", "0.01"))


def log(message: str) -> None:
    """Печать в stdout с временной меткой (важно для `docker compose logs`)."""
    stamp = time.strftime("%H:%M:%S")
    print(f"[{stamp}] {message}", flush=True)


# --------------------------------------------------------------------------
# Общий протокол используется и при запуске из репозитория, и в образе.
from pathlib import Path

if not Path(__file__).with_name("shared").is_dir():
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from shared.protocol import format_weight_line, parse_weight_line

# Источники данных о весе
# --------------------------------------------------------------------------


def simulate_weights() -> Iterator[float]:
    """Генерирует правдоподобную последовательность весов.

    Сценарий имитирует работу кладовщика: груз выставляется, стабилизируется
    с небольшим шумом, затем снимается (вес возвращается к нулю).

    По умолчанию большую часть времени вес ненулевой: груз «ставится» быстро
    (SIM_LOAD_PROBABILITY) и «снимается» редко (SIM_UNLOAD_PROBABILITY).
    """
    state = "idle"
    current = 0.0
    target = 0.0
    settle_left = 0

    while True:
        if state == "idle":
            if random.random() < SIM_LOAD_PROBABILITY:
                target = random.uniform(SIM_MIN_WEIGHT, SIM_MAX_WEIGHT)
                settle_left = random.randint(2, 5)
                state = "settling"
                log(f"груз выставлен: ~{target:.0f} г")
            current = 0.0

        elif state == "settling":
            settle_left -= 1
            if settle_left <= 0:
                state = "weighing"
                current = target
                log("груз стабилизирован")

        elif state == "weighing":
            # Небольшой дрейф вокруг целевого значения — как у реальных тензодатчиков.
            current = max(0.0, target + random.gauss(0, target * 0.005 + 0.5))

        # Плавный переход к новому состоянию, чтобы значение не прыгало.
        yield current

        if state == "weighing" and random.random() < SIM_UNLOAD_PROBABILITY:
            state = "idle"
            log("груз снят")

def read_serial(port: str, baud: int) -> Iterator[float]:
    """Читает веса с реального Serial-порта Arduino.

    При заданном SERIAL_PORT требуется pyserial.
    """
    import serial  # type: ignore  # noqa: PLC0415  (опциональная зависимость)

    log(f"открываю Serial {port} @ {baud}")
    while True:
        try:
            with serial.Serial(port, baud, timeout=1) as device:
                while True:
                    raw = device.readline()
                    if not raw:
                        continue
                    line = raw.decode("utf-8", errors="replace").strip()
                    weight = parse_weight_line(line)
                    if weight is not None:
                        yield weight
        except Exception as error:  # noqa: BLE001 — переподключаемся при обрыве
            log(f"Serial недоступен ({error}), переподключение через 2 с")
            time.sleep(2)


def publish(weight_g: float, *, simulation: bool, timeout: float = 5.0) -> bool:
    """Отличаем синтетические показания от данных физического порта."""
    data = ({"weight_g": round(weight_g, 2), "source": "simulation"}
            if simulation else {"line": format_weight_line(weight_g)})
    payload = json.dumps(data).encode("utf-8")
    request = Request(
        f"{API_BASE_URL}/scale",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            response.read()
        return True
    except HTTPError as error:
        log(f"API отклонил показание: {error.code} {error.reason}")
    except (URLError, TimeoutError, ConnectionError):
        log(_get_helpful_error_message(API_BASE_URL))
    return False


# --------------------------------------------------------------------------
# Точка входа
# --------------------------------------------------------------------------


_running = True


def _handle_signal(signum, _frame) -> None:
    """Корректное завершение по SIGTERM/SIGINT (важно для `docker stop`)."""
    global _running
    log(f"получен сигнал {signum}, завершаюсь")
    _running = False


def main() -> int:
    signal.signal(signal.SIGTERM, _handle_signal)
    signal.signal(signal.SIGINT, _handle_signal)

    log(f"API: {API_BASE_URL}")
    if API_BASE_URL == "http://api:8000":
        if not _is_running_in_docker():
            log("Внимание: эмулятор ожидает API по адресу 'http://api:8000', который является Docker-internal hostname.")
            log("Если вы запускаете эмулятор на хосте, установите переменную окружения API_BASE_URL,")
            log("например, API_BASE_URL=http://127.0.0.1:8000")
            log("Если вы хотите использовать Docker, запустите эмулятор через 'docker compose --profile scale up -d scale-emulator'")

    source = None
    if SERIAL_PORT:
        try:
            import serial  # noqa: F401  — проверяем доступность до старта

            source = read_serial(SERIAL_PORT, SERIAL_BAUD)
            log(f"режим: реальный Serial ({SERIAL_PORT})")
        except ImportError:
            log("Для SERIAL_PORT установите pyserial или сбросьте SERIAL_PORT для симуляции")
            return 1
    else:
        log("SERIAL_PORT не задан — режим симуляции (тестовые веса)")
        source = simulate_weights()

    published = 0
    while _running:
        started = time.monotonic()

        try:
            weight = next(source)
        except StopIteration:
            time.sleep(PUBLISH_INTERVAL)
            continue

        if publish(weight, simulation=not SERIAL_PORT):
            published += 1
            if published % 10 == 0:
                log(f"опубликовано показаний: {published} (последнее: {weight:.2f} г)")

        # Вычитаем время чтения/публикации из интервала, чтобы темп был стабилен.
        elapsed = time.monotonic() - started
        remaining = PUBLISH_INTERVAL - elapsed
        if remaining > 0:
            time.sleep(remaining)

    log(f"остановлено, всего опубликовано показаний: {published}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
