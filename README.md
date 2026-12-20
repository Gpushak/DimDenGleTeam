# Qwentory · Складской учёт с весами и QR

Администратор создаёт тип товара, получает вес с датчика и печатает этикетку. Кладовщик считывает QR телефоном, добавляет позицию в контейнер или меняет количество. Веб-клиент показывает те же данные после обновления.

[Быстрый запуск](#быстрый-запуск) · [Демонстрация](docs/demo.md) · [86 тестов и отчёт об испытаниях](docs/testing.md) · [Архитектура](docs/architecture.md) · [OpenAPI](docs/openapi.json) · [CI](.github/workflows/ci.yml)

<table>
<tr>
<td width="76%"><img src="docs/images/web.png" alt="Веб-клиент с деревом склада и восемью демонстрационными позициями"></td>
<td width="24%"><img src="docs/images/android.png" alt="Android Emulator с контейнерами, позициями без расположения и кнопкой весов"></td>
</tr>
<tr><td>Web · Восемь позиций на демонстрационном складе</td><td>Android · Список и весы</td></tr>
</table>

## Быстрый запуск

### Проверка без оборудования и Docker

Из корня репозитория в окружении Python 3.12–3.14 выполните две команды.

```bash
python -m pip install -r server/requirements-dev.txt
python scripts/verify.py
```

Сценарий запускает FastAPI через TestClient на временной SQLite. Он передаёт 125,50 г, создаёт позицию, находит её по QR, меняет количество с двух до трёх, проверяет **378 г** после перезапуска приложения и удаляет позицию. При успехе вы увидите пять строк `PASS`. Рабочая БД остаётся нетронутой.

### Интерактивный склад

```bash
docker compose --profile scale up --build -d --wait
python scripts/check_scale.py
```

Откройте [Swagger UI](http://127.0.0.1:8000/docs), [состояние весов](http://127.0.0.1:8000/scale) или [пример поиска по QR](http://127.0.0.1:8000/lookup?code=qwentory:item:1). Профиль `scale` включает симулятор. Для одного API используйте `docker compose up --build -d --wait` на чистом запуске.

Чтобы открыть интерфейс, запустите из корня следующие команды с Node.js 24 или 26.

```bash
cd web
npm ci
npm run dev
```

Перейдите на [страницу склада](http://127.0.0.1:5173). Для остановки Vite нажмите Ctrl+C. Из корня выполните `docker compose --profile scale down`. Данные останутся в томе. [Запуск без Docker и с телефона](docs/demo.md) · [Проблемы подключения](docs/troubleshooting.md).

## Что реализовано

| Задача | Реализация | Проверка |
|---|---|---|
| Весовой модуль Arduino и HX711 | [Прошивка и схема](firmware/weight_module/README.md), LCD, Serial, [симуляция](firmware/weight_module/emulator.py) | Компиляция для Uno, [проверка свежести данных](scripts/check_scale.py). Физическая калибровка ещё не подтверждена |
| Справочник и печать на ПК | [Desktop](desktop/README.md), PNG, PDF и CUPS, этикетки типа и позиции | [Декодирование через ZXing](desktop/test_equipment.py), [образец этикетки](docs/images/type-1.png) |
| API и хранение | [FastAPI](server/README.md), [SQLite](server/db/schema.sql), миграции и демоданные | [Тесты API](server/tests), [контракт](docs/openapi.json) |
| Мобильный учёт | [Android](android/README.md), CameraX, ML Kit, ручной ввод QR, создание, перенос, изменение и удаление | [Сценарий на эмуляторе](docs/testing.md), [тесты](android/app/src/test/java/com/example/warehouse) |
| Браузерный клиент | [Vue, TypeScript, Pinia](web/README.md), дерево, таблица, поиск, QR | [Браузерный тест](web/tests/browser/warehouse.spec.ts) |
| Документация и испытания | [Формат обмена](docs/protocol.md), [отчёт](docs/testing.md) | [Пять заданий CI](.github/workflows/ci.yml) |

Списки составляются по контейнерам. Отдельно доступны позиции без расположения. При изменении количества общая масса пересчитывается из массы единицы. Для обмена достаточно одного сервера, подключение к сети авторов не требуется.

## Сборка для демонстрации

После `npm run build` в `web` и `./gradlew assembleDebug` в `android` выполните из корня `python scripts/package_demo.py`. В `build/qwentory-demo.zip` попадут отладочный APK, веб-клиент, инструкции, OpenAPI и контрольные суммы. Сервер запускается отдельно из той же версии исходников. Для установки из GitHub Actions откройте успешный запуск [Warehouse CI](https://github.com/Gpushak/DimDenGleTeam/actions/workflows/ci.yml) и скачайте артефакт `warehouse-android`.

## Условия использования

Учебный прототип рассчитан на доверенную сеть. По умолчанию Compose публикует API только на текущем компьютере. В приложении нет аутентификации. Не публикуйте API в открытом интернете. В каждый момент используйте один источник показаний и один процесс API.

## Команда

Тема проекта — «АСУ складского учёта с весовым модулем и QR-идентификацией».

- Злыгостев Денис Николаевич — [ZligostevDenis](https://github.com/ZligostevDenis)
- Меновщиков Глеб Николаевич — [Gpushak](https://github.com/Gpushak)
- Муравьев Дмитрий Александрович — [Dmitriy-Mur](https://github.com/Dmitriy-Mur)

[Примеры вклада участников](docs/team.md)
