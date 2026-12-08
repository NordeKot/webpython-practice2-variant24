"""Слой доступа к файловой SQLite через SQLAlchemy ORM."""

from http import HTTPStatus

from sqlalchemy import (
    URL, and_, create_engine, delete, event, or_, select, update,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from .orm import Assignment, Base, Entity, Feedback
from .schema import FIELDS

TABLES = {"entity": Entity, "assignment": Assignment, "feedback": Feedback}
FOREIGN_KEY_ERROR = "SQLITE_CONSTRAINT_FOREIGNKEY"


class StoreError(Exception):
    """Ошибка операции с данными."""

    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def enable_foreign_keys(connection, _record):
    """Включить проверку ссылок для каждого подключения SQLite."""
    with connection:
        connection.execute("PRAGMA foreign_keys=ON")


def record(table, instance):
    """Преобразовать ORM-объект в словарь полей схемы."""
    return {field: getattr(instance, field) for field in FIELDS[table]}


def find(session, table, identifier):
    """Прочитать ORM-объект или сообщить об отсутствии записи."""
    instance = session.get(TABLES[table], identifier)
    if instance is None:
        raise StoreError(HTTPStatus.NOT_FOUND, "Запись не найдена")
    return instance


class SQLiteStore:
    """Обрабатывать запросы отдельными сессиями и транзакциями."""

    def __init__(self, path):
        url = URL.create("sqlite", database=str(path))
        self.engine = create_engine(url)
        event.listen(self.engine, "connect", enable_foreign_keys)
        Base.metadata.create_all(self.engine)
        self.session = sessionmaker(self.engine)

    def get(self, table, identifier):
        """Прочитать строку по идентификатору."""
        with self.session() as session:
            return record(table, find(session, table, identifier))

    def search(self, table, filters):
        """Прочитать строки, удовлетворяющие всем фильтрам."""
        entity_type = TABLES[table]
        query = select(entity_type).filter_by(**filters)
        query = query.order_by(entity_type.identifier)
        with self.session() as session:
            return [record(table, row) for row in session.scalars(query)]

    def insert(self, table, row):
        """Сохранить новую запись."""
        try:
            with self.session.begin() as session:
                session.add(TABLES[table](**row))
        except IntegrityError as error:
            if error.orig.sqlite_errorname == FOREIGN_KEY_ERROR:
                raise StoreError(HTTPStatus.NOT_FOUND,
                                 "Родитель не найден") from error
            raise StoreError(HTTPStatus.CONFLICT,
                             "Идентификатор уже существует") from error

    def delete(self, table, identifier):
        """Удалить запись с соблюдением ограничений внешних ключей."""
        entity_type = TABLES[table]
        query = delete(entity_type).where(entity_type.identifier == identifier)
        if table == "assignment":
            query = query.where(Assignment.stage.is_distinct_from("running"))
        try:
            with self.session.begin() as session:
                if session.execute(query).rowcount:
                    return
                find(session, table, identifier)
                raise StoreError(HTTPStatus.CONFLICT, "Задача выполняется")
        except IntegrityError as error:
            raise StoreError(HTTPStatus.CONFLICT,
                             "У записи есть задачи") from error

    def claim(self, now, lease_seconds):
        """Атомарно захватить ожидающую или оставленную после сбоя задачу."""
        ready = or_(
            Assignment.stage == "queued",
            and_(Assignment.stage == "running",
                 Assignment.triggered <= now - lease_seconds),
        )
        candidate = (
            select(Assignment.identifier).where(ready)
            .order_by(Assignment.created, Assignment.identifier)
            .limit(1).scalar_subquery()
        )
        query = (
            update(Assignment).where(Assignment.identifier == candidate)
            .values(stage="running", triggered=now).returning(Assignment)
        )
        with self.session.begin() as session:
            task = session.scalars(query).one_or_none()
            return None if task is None else record("assignment", task)

    def finish(self, identifier, started, feedback):
        """Записать конечный статус и результат текущего исполнителя."""
        query = (
            update(Assignment)
            .where(Assignment.identifier == identifier,
                   Assignment.stage == "running",
                   Assignment.triggered == started)
            .values(stage=feedback["stage"])
        )
        with self.session.begin() as session:
            if session.execute(query).rowcount:
                session.add(Feedback(**feedback))

    def report(self, cutoff):
        """Выполнить формулу (24) одним SQL-запросом."""
        query = (
            select(Assignment.parameter, Feedback.cache_hit, Feedback.output)
            .select_from(Assignment)
            .outerjoin(Feedback, and_(
                Feedback.assignment == Assignment.identifier,
                Feedback.created > cutoff,
            ))
            .distinct()
        )
        with self.session() as session:
            return {tuple(row) for row in session.execute(query)}
