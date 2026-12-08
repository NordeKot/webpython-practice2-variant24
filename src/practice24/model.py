"""Публичные функции слоя данных, соответствующие методам клиента."""

from .schema import FIELDS, REPORT, WINDOW_SECONDS


class Model:
    """Объединить хранилище, часы и исполнителя вычислительных задач."""

    def __init__(self, store, clock, execute):
        self.store = store
        self.clock = clock
        self.execute = execute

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
        """Выполнить задачу и сохранить Assignment вместе с Feedback."""
        self.store.get("entity", data["entity"])
        started = int(self.clock())
        output, error, duration = self.execute(data["parameter"])
        stage = "failed" if error else "done"
        row = dict(tags=None, created=started)
        row.update(data, identifier=identifier, triggered=started, stage=stage)
        feedback = dict(identifier=identifier, assignment=identifier,
                        created=int(self.clock()), cache_hit=0, stage=stage,
                        output=output, exception=error, duration=duration)
        self.store.insert("assignment", row, feedback)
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

