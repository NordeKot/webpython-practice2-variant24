# Практическая работа №2 · вариант 24

РТУ МИРЭА, ИКБО-71-24. Методичка, стр. 87–89, рисунок 24 и таблица 24.
Проект принимает вычислительные задачи через HTTP, запускает отдельную CLI-утилиту и сохраняет задачи и результаты в SQLite.

Вычислительная утилита этого этапа формирует сводку целых чисел.

- [ER-диаграмма и формула отчёта](docs/SCHEMA.md)
- [Проверки этапа 2](docs/STAGE2.md) · [Проверки этапа 3](docs/STAGE3.md)

## Запуск на macOS

1. Создание виртуального окружения и установка зависимостей.

   ```sh
   python3 --version
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install -e . -r requirements-dev.txt
   ```

2. Запуск утилиты на пяти примерах.

   ```sh
   for file in examples/input-*.json; do
     echo "$file"
     ./run.sh compute "$file"
   done
   ```

3. Запуск сервера.

   ```sh
   ./run.sh serve
   ```

4. Пример создания записи и задачи через HTTP.

   ```sh
   curl -i -u student:practice24 -X PUT \
     -H 'Content-Type: application/xml' \
     --data '<entity><locale>ru</locale><platform>macOS</platform></entity>' \
     http://127.0.0.1:5000/api/make-entity/1

   curl -i -u student:practice24 -X PUT \
     -H 'Content-Type: application/xml' \
     --data '<assignment><entity>1</entity><parameter>[2,3,7]</parameter></assignment>' \
     http://127.0.0.1:5000/api/make-assignment/2

   curl -i -u student:practice24 \
     'http://127.0.0.1:5000/api/fetch-feedback?identifier=2'

   curl -i -u student:practice24 -X POST http://127.0.0.1:5000/api/list-report
   ```

   В `Feedback.output` ожидается JSON `{"count": 3, "max": 7, "min": 2, "total": 12}` внутри XML. При повторном запросе используются свободные идентификаторы.

## Контракт HTTP и методы клиента

Все пути ниже начинаются с `/api/`. Фигурные скобки обозначают сегмент пути,
например `make-entity/1`. Методы класса `ApiClient` совпадают по именам
с публичными методами `Model`. В методах поиска передавай `{}` для пустого фильтра.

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

- Заголовок запроса `Authorization: Basic …` содержит Base64 от `логин:пароль`, RFC 7617. `curl -u` и `ApiClient` формируют его сами. Без верных данных сервер возвращает `401` и `WWW-Authenticate: Basic realm="practice24", charset="UTF-8"`.
- При XML-теле укажи `Content-Type: application/xml`. Допускается `text/xml`. Ответы имеют `Content-Type: application/xml; charset=utf-8`. Клиент отправляет `Accept: application/xml`.
- Успешные операции возвращают `200 OK`, включая создание и удаление. Для ошибочных запросов с верной авторизацией введены XML-ошибки с HTTP-статусами `400` (входные данные), `404` (отсутствие записи/маршрута), `405` (метод), `409` (повтор ID или зависимые записи), `413` (тело больше 64 КиБ), `415` (MIME). Сбой расчёта сохраняется в `Feedback` с `stage=failed`; HTTP-операция создания при этом успешна.
- У `entity` при создании допустимы `created`, `ip`, `locale`, `platform`. У `assignment` обязательны `entity` и `parameter`, дополнительно допустимы `created` и `tags`. Сервер заполняет `triggered` и `stage` и создаёт одну запись `feedback` с идентификатором задачи. Форматы имён XML-элементов, фильтров и прикладных ошибок конкретизированы в проекте.
- Поиск принимает `<filter/>` или, например, `<filter><locale>ru</locale></filter>`. Все переданные условия объединяются через AND. Поле родителя при поиске задач и результатов задаётся путём. Выборки возвращают `<records>` со строками по возрастанию идентификатора. Удаление возвращает элемент записи только с `identifier`.
- Время хранится в Unix-секундах, `duration` в миллисекундах, `cache_hit=0` при создании результата. SQLite запрещает удалять `Entity` с задачами и каскадно удаляет `Feedback` при удалении `Assignment`. Во внешних XML-ответах отсутствующее значение записывается как `<поле null="true" />`.

Пример клиента в отдельном терминале с активной средой:

```sh
python -c 'from practice24.client import ApiClient; print(ApiClient("http://127.0.0.1:5000", "student", "practice24").list_entity({}))'
```

## Настройки

Путь к файлу настроек задаёт `./run.sh serve --config config.toml`.
Путь к базе разрешается относительно папки этого файла.

| Поле TOML | Значение по умолчанию | Назначение |
|---|---|---|
| `auth.username` | `student` | локальный демонстрационный логин |
| `auth.password` | `practice24` | локальный демонстрационный пароль |
| `server.host` | `127.0.0.1` | адрес Flask |
| `server.port` | `5000` | порт Flask |
| `server.test_mode` | `false` | `true` сохраняет результат `test-mode` без запуска процесса |
| `server.timeout_seconds` | `10` | предел времени вычисления |
| `storage.path` | `practice24.sqlite3` | файл SQLite, таблицы создаются при запуске |

## Сборка и тестирование

```sh
python -m pip wheel . --no-deps --wheel-dir dist
python -m coverage run --branch --source=practice24 -m pytest -q
python -m coverage report -m
python -m coverage html
```

Открой `htmlcov/index.html` для детализации. Для сравнения двух реализаций
возьми этап 2 из истории (`git log --oneline`) и запусти те же команды
в отдельном checkout. Сгенерированные артефакты перечислены в `.gitignore`.
