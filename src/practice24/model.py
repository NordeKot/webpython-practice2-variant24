"""Публичные функции слоя данных, соответствующие методам клиента."""

from .coursework import decode_parameter
from .schema import FIELDS, REPORT, WINDOW_SECONDS


class Model:
    """Предоставить операции HTTP API с данными и очередью."""

    def __init__(self, store, clock):
        self.store = store
        self.clock = clock

    def create_entity(self, identifier, data):
        """Создать Entity."""
        row = dict.fromkeys(FIELDS["entity"])
        row.update(created=int(self.clock()))
        row.update(data, identifier=identifier)
        self.store.insert("entity", row)
        return row

    def delete_entity(self, identifier):
        """Удалить Entity, если у неё нет задач."""
        self.store.delete("entity", identifier)
        return {"identifier": identifier}

    def list_entity(self, filters):
        """Найти Entity по заданным полям."""
        return self.store.search("entity", filters)

    def get_entity(self, identifier):
        """Прочитать одну Entity."""
        return self.store.get("entity", identifier)

    def create_assignment(self, identifier, data):
        """Сохранить задачу в очереди и вернуть её начальное состояние."""
        decode_parameter(data["parameter"])
        self.store.get("entity", data["entity"])
        row = dict(tags=None, created=int(self.clock()))
        row.update(data, identifier=identifier, triggered=None, stage="queued")
        self.store.insert("assignment", row)
        return row

    def delete_assignment(self, identifier):
        """Удалить задачу и принадлежащий ей результат."""
        self.store.delete("assignment", identifier)
        return {"identifier": identifier}

    def list_assignment(self, entity, filters):
        """Найти задачи одного родителя."""
        return self.store.search("assignment", {**filters, "entity": entity})

    def get_assignment(self, identifier):
        """Прочитать одну задачу."""
        return self.store.get("assignment", identifier)

    def list_feedback(self, assignment, filters):
        """Найти результаты одной задачи."""
        return self.store.search("feedback",
                                 {**filters, "assignment": assignment})

    def get_feedback(self, identifier):
        """Прочитать один результат."""
        return self.store.get("feedback", identifier)

    def recent_feedback(self):
        """Построить отчёт по формуле (24)."""
        triples = self.store.report(int(self.clock()) - WINDOW_SECONDS)
        ordered = sorted(triples, key=repr)
        return [dict(zip(REPORT, triple)) for triple in ordered]

