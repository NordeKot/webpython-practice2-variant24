# Практическая работа №2 · вариант 24

HTTP API для асинхронной генерации миниатюр WebP из видео WebM.

Flask принимает WebM по HTTP, сохраняет задание в файловой SQLite и сразу отвечает, что задача поставлена в очередь. Фоновый поток запускает Python-утилиту через `subprocess`. Утилита берёт первый видеокадр, уменьшает его до размера не больше 320×180 с сохранением пропорций и записывает WebP в стандартный вывод. Маленькие кадры сохраняют исходный размер.

- [ER-диаграмма и формула отчёта](docs/SCHEMA.md)
- [Актуальные тесты и покрытие](docs/WEBP.md)
- [История этапа 2](docs/STAGE2.md) · [история этапа 3](docs/STAGE3.md)

## Запуск на macOS

Системные зависимости: Python 3.11+, SQLite 3.35+ и FFmpeg с кодеками
`libwebp` и `libvpx`. Установка FFmpeg через
[Homebrew](https://formulae.brew.sh/formula/ffmpeg-full):

```sh
brew install ffmpeg-full
export PATH="$(brew --prefix ffmpeg-full)/bin:$PATH"
```

Установка проекта:

```sh
git clone https://github.com/NordeKot/webpython-practice2-variant24.git
cd webpython-practice2-variant24
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e . -r requirements-dev.txt
```

### Генерация WebP из файла

Скрипт ниже создаёт пять входных файлов и запускает утилиту для каждого видео.
Утилита пишет WebP в стандартный вывод, ошибки выводятся в stderr.

```sh
python examples/make_videos.py
mkdir -p examples/out
for video in examples/media/*.webm; do
  name="$(basename "$video" .webm)"
  ./run.sh compute "$video" > "examples/out/$name.webp"
done
```

### Запуск HTTP API

```sh
./run.sh serve
```

Пример HTTP-клиента из второго терминала в папке проекта:

```sh
source .venv/bin/activate
python examples/api_demo.py examples/media/01-wide.webm examples/out/from-api.webp
```

Клиент создаёт задачу, опрашивает её состояние и сохраняет полученную миниатюру.

## Контракт HTTP и методы клиента

Все пути начинаются с `/api/`. Фигурные скобки обозначают сегмент пути, например `make-entity/1`. Методы `ApiClient` совпадают по именам с публичными методами `Model`. В методах поиска используется `{}` для пустого фильтра.

| № | HTTP | Путь после `/api/` | Вход | `ApiClient` / `Model` |
|---|---|---|---|---|
| 1.1 | PUT | `make-entity/{identifier}` | путь, XML `entity` | `create_entity(identifier, data)` |
| 1.2 | POST | `discard-entity` | XML `entity` с `identifier` | `delete_entity(identifier)` |
| 1.3 | POST | `list-entity` | XML `filter` | `list_entity(filters)` |
| 1.4 | GET | `fetch-entity` | query `identifier` | `get_entity(identifier)` |
| 2.1 | PUT | `make-assignment/{identifier}` | путь, XML `assignment` | `create_assignment(identifier, data)` |
| 2.2 | POST | `discard-assignment` | XML `assignment` с `identifier` | `delete_assignment(identifier)` |
| 2.3 | POST | `list-assignment/{entity}` | путь, XML `filter` | `list_assignment(entity, filters)` |
| 2.4 | GET | `fetch-assignment` | query `identifier` | `get_assignment(identifier)` |
| 3.1 | POST | `list-feedback/{assignment}` | путь, XML `filter` | `list_feedback(assignment, filters)` |
| 3.2 | GET | `fetch-feedback` | query `identifier` | `get_feedback(identifier)` |
| 4.1 | POST | `list-report` | без параметров | `recent_feedback()` |

- Заголовок `Authorization: Basic …` содержит Base64 пары `логин:пароль` (RFC 7617). Без верных данных сервер возвращает `401` и `WWW-Authenticate: Basic realm="practice24", charset="UTF-8"`.
- При XML-теле используется `Content-Type: application/xml`. Допускается `text/xml`. Ответы имеют `Content-Type: application/xml; charset=utf-8`. Клиент отправляет `Accept: application/xml`.
- У `entity` при создании допустимы `created`, `ip`, `locale`, `platform`. У `assignment` обязательны `entity` и `parameter`, дополнительно допустимы `created` и `tags`. В `parameter` передаются байты WebM в стандартном Base64 без пробелов. Максимум 8 МиБ на исходный WebM. Сервер проверяет заголовок контейнера до постановки в очередь, а FFmpeg разбирает видео уже в фоне.
- Создание задачи возвращает `200 OK` и `stage=queued`. Это начальное состояние, даже если на момент получения ответа фоновый поток уже забрал задачу. Дальше `fetch-assignment` показывает `running`, `done` или `failed`. До завершения `fetch-feedback` возвращает `404`. Идентификатор Feedback совпадает с идентификатором задачи.
- Для `done` поле `Feedback.output` содержит Base64 WebP. Для `failed` оно пустое, а причина записана в `Feedback.exception`. Тестовый режим сохраняет строку `test-mode` вместо изображения.
- Успешные операции возвращают `200 OK`. С корректной авторизацией возможны XML-ошибки `400` (неверные данные), `404` (запись или маршрут отсутствует), `405` (метод), `409` (повтор ID, зависимые записи или выполняемая задача), `413` (размер HTTP-тела), `415` (MIME).
- Поиск принимает `<filter/>` или, например, `<filter><stage>done</stage></filter>`. Все условия объединяются через AND. Родитель при поиске задач и результатов задаётся путём. Выборки возвращают `<records>` в порядке идентификаторов. Удаление возвращает элемент только с `identifier`.
- `created` и `triggered` хранят Unix-секунды, `duration` хранит миллисекунды, `cache_hit=0`. У ожидающей задачи `triggered` отсутствует. Пустое значение в XML имеет вид `<поле null="true" />`.
- SQLite запрещает удаление Entity с задачами и каскадно удаляет Feedback при удалении Assignment. Вычисляющаяся задача защищена от удаления. Готовые и ожидающие задачи удаляются через `discard-assignment`.

Пример XML задания до отправки:

```xml
<assignment>
    <entity>1</entity>
    <parameter>ЗДЕСЬ_BASE64_ОТ_ФАЙЛА_WEBM</parameter>
</assignment>
```

`GET /api/fetch-assignment?identifier=2` читает статус задачи, а `GET /api/fetch-feedback?identifier=2` читает результат. `POST /api/list-report` строит XML по формуле (24). Поля отчёта `parameter` и `output` содержат те же текстовые Base64, что и в исходных записях.

## Как обрабатывается очередь

HTTP-сервер и исполнитель работают в отдельных потоках. Исполнитель атомарно захватывает задачу в SQLite, освобождает транзакцию и запускает утилиту. По завершении он одной транзакцией меняет состояние и добавляет Feedback. Ожидающие задачи переживают перезапуск. Если процесс остановлен посреди расчёта, другой запуск может захватить задачу после истечения срока захвата. Запоздалый результат предыдущего запуска отбрасывается.

## Настройки

Путь к файлу настроек задаёт `./run.sh serve --config config.toml`. Путь к базе разрешается относительно папки этого файла.

| Поле TOML | Значение по умолчанию | Назначение |
|---|---|---|
| `auth.username` | `student` | логин HTTP Basic Auth |
| `auth.password` | `practice24` | пароль HTTP Basic Auth |
| `server.host` | `127.0.0.1` | адрес Flask |
| `server.port` | `5000` | порт Flask |
| `server.test_mode` | `false` | `true` сохраняет `test-mode` без CLI и FFmpeg |
| `server.timeout_seconds` | `20` | тайм-аут запуска FFmpeg |
| `server.ffmpeg_path` | `ffmpeg` | имя из PATH или абсолютный путь к FFmpeg |
| `storage.path` | `thumbnails.sqlite3` | файл SQLite для задач WebM |

Для CLI есть отдельные параметры `./run.sh compute input.webm --ffmpeg ffmpeg --timeout 20`.

## Сборка и тестирование

```sh
python -m pip wheel . --no-deps --wheel-dir dist
python -m coverage run --branch --source=practice24 -m pytest -q
python -m coverage report -m
python -m coverage html
```

В отчёте `htmlcov/index.html` видны проверенные строки и ветви.
