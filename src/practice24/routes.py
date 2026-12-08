"""Обработчики таблицы 24."""

from http import HTTPStatus

from flask import Blueprint, Response, current_app, request

from .schema import CREATE_FIELDS, FIELDS, integer
from .xmlio import collection, element, fields, parse, serialize

api = Blueprint("api", __name__, url_prefix="/api")


def reply(root, status=HTTPStatus.OK):
    """Вернуть XML с явно указанной кодировкой."""
    return Response(serialize(root), status=status,
                    content_type="application/xml; charset=utf-8")


def model():
    """Получить модель текущего приложения."""
    return current_app.extensions["practice24_model"]


def read_body(root, types):
    """Проверить MIME запроса, формат XML и названия полей."""
    if request.mimetype not in {"application/xml", "text/xml"}:
        from .memory import StoreError

        raise StoreError(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, "Ожидается XML")
    return fields(parse(request.get_data()), root, types)


def query_identifier():
    """Прочитать единственный identifier из строки запроса."""
    if set(request.args) != {"identifier"}:
        raise ValueError("Ожидается параметр identifier")
    values = request.args.getlist("identifier")
    if len(values) != 1:
        raise ValueError("Ожидается один identifier")
    return integer(values[0])


def deletion(table):
    """Прочитать идентификатор при удалении."""
    data = read_body(table, {"identifier": int})
    if "identifier" not in data:
        raise ValueError("Отсутствует identifier")
    return data["identifier"]


def search(table, parent=None):
    """Прочитать XML фильтра поиска."""
    types = {k: v for k, v in FIELDS[table].items() if k != parent}
    return read_body("filter", types)


def creation(table):
    """Прочитать XML записи и проверить обязательные поля."""
    types = {key: FIELDS[table][key] for key in CREATE_FIELDS[table]}
    data = read_body(table, types)
    if table == "assignment" and not {"entity", "parameter"} <= data.keys():
        raise ValueError("Обязательны entity и parameter")
    return data


@api.put("/make-entity/<identifier>")
def create_entity(identifier):
    """Создать Entity."""
    row = model().create_entity(integer(identifier), creation("entity"))
    return reply(element("entity", row))


@api.post("/discard-entity")
def delete_entity():
    """Удалить Entity."""
    return reply(element("entity", model().delete_entity(deletion("entity"))))


@api.post("/list-entity")
def list_entity():
    """Найти Entity."""
    return reply(collection("entity", model().list_entity(search("entity"))))


@api.get("/fetch-entity")
def get_entity():
    """Прочитать Entity."""
    return reply(element("entity", model().get_entity(query_identifier())))


@api.put("/make-assignment/<identifier>")
def create_assignment(identifier):
    """Запустить и создать Assignment."""
    row = model().create_assignment(integer(identifier), creation("assignment"))
    return reply(element("assignment", row))


@api.post("/discard-assignment")
def delete_assignment():
    """Удалить Assignment."""
    row = model().delete_assignment(deletion("assignment"))
    return reply(element("assignment", row))


@api.post("/list-assignment/<entity>")
def list_assignment(entity):
    """Найти Assignment указанной Entity."""
    criteria = search("assignment", "entity")
    rows = model().list_assignment(integer(entity), criteria)
    return reply(collection("assignment", rows))


@api.get("/fetch-assignment")
def get_assignment():
    """Прочитать Assignment."""
    row = model().get_assignment(query_identifier())
    return reply(element("assignment", row))


@api.post("/list-feedback/<assignment>")
def list_feedback(assignment):
    """Найти Feedback указанной Assignment."""
    criteria = search("feedback", "assignment")
    rows = model().list_feedback(integer(assignment), criteria)
    return reply(collection("feedback", rows))


@api.get("/fetch-feedback")
def get_feedback():
    """Прочитать Feedback."""
    return reply(element("feedback", model().get_feedback(query_identifier())))


@api.post("/list-report")
def recent_feedback():
    """Построить отчёт без параметров."""
    return reply(collection("report", model().recent_feedback()))

