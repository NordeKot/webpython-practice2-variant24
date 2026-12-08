"""Модель хранения для этапа 2."""

from threading import RLock

from .schema import FIELDS, PARENTS


class StoreError(Exception):
    """Ошибка операции с данными."""

    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


class MemoryStore:
    """Хранить записи и выполнять атомарные операции в памяти."""

    def __init__(self):
        self.rows = {table: {} for table in FIELDS}
        self.lock = RLock()

    def get(self, table, identifier):
        """Прочитать строку по ключу."""
        with self.lock:
            try:
                return self.rows[table][identifier].copy()
            except KeyError:
                raise StoreError(404, "Запись не найдена") from None

    def search(self, table, filters):
        """Выполнить поиск по точным совпадениям."""
        with self.lock:
            return [
                row.copy()
                for _, row in sorted(self.rows[table].items())
                if all(row[k] == v for k, v in filters.items())
            ]

    def insert(self, table, row, feedback=None):
        """Добавить запись и её результат как одну операцию."""
        with self.lock:
            key = row["identifier"]
            if key in self.rows[table]:
                raise StoreError(409, "Идентификатор уже существует")
            if table in PARENTS:
                parent, field = PARENTS[table]
                self.get(parent, row[field])
            self.rows[table][key] = row.copy()
            if feedback is not None:
                self.rows["feedback"][key] = feedback.copy()

    def delete(self, table, identifier):
        """Удалить посетителя без задач либо задачу вместе с результатом."""
        with self.lock:
            self.get(table, identifier)
            if table == "entity" and self.search(
                "assignment", {"entity": identifier}
            ):
                raise StoreError(409, "У записи есть задачи")
            if table == "assignment":
                self.rows["feedback"].pop(identifier, None)
            del self.rows[table][identifier]

    def report(self, cutoff):
        """Выполнить DISTINCT-проекцию левого соединения."""
        with self.lock:
            triples = set()
            feedback = self.rows["feedback"]
            for key, assignment in self.rows["assignment"].items():
                result = feedback.get(key)
                if result and result["created"] > cutoff:
                    triples.add((assignment["parameter"], result["cache_hit"],
                                 result["output"]))
                else:
                    triples.add((assignment["parameter"], None, None))
            return triples

