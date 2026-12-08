"""Сравнить HTTP API с независимой моделью на словарях."""

from contextlib import ExitStack
from http import HTTPStatus

import pytest
from hypothesis import settings, strategies as st
from hypothesis.stateful import (
    RuleBasedStateMachine, initialize, invariant, rule,
)

from practice24.client import ApiError

from .support import live_server, parameter

KEYS = st.integers(-2, 3)
TAGS = st.text(alphabet="aб<&🙂", max_size=5)
PARAMETERS = st.sampled_from([parameter(k) for k in ("a", "b", "c")])


class ApiMachine(RuleBasedStateMachine):
    """Применять одни и те же сценарии к HTTP API и эталону."""

    def __init__(self):
        super().__init__()
        self.resources = ExitStack()
        self.api, self.clock, app = self.resources.enter_context(live_server())
        self.worker = app.extensions["practice24_worker"]
        self.entities = {}
        self.assignments = {}
        self.results = {}

    def teardown(self):
        self.resources.close()

    @staticmethod
    def expect_error(status, method, *args):
        """Сравнить полученный HTTP-статус с моделью."""
        with pytest.raises(ApiError) as error:
            method(*args)
        assert error.value.status == status

    @initialize(key=KEYS, tags=TAGS, parameter=PARAMETERS)
    def lifecycle(self, key, tags, parameter):
        """Провести запись через все маршруты хотя бы раз за сценарий."""
        self.add_entity(key, tags)
        self.add_assignment(key, key, tags, parameter)
        self.check_assignments(key, key, tags)
        self.process_next()
        self.check_assignments(key, key, tags)
        self.remove_entity(key)
        self.clock.value += 300
        self.compare_report()
        self.clock.value -= 1
        self.compare_report()
        self.remove_assignment(key)
        self.remove_entity(key)

    @rule(key=KEYS, locale=TAGS)
    def add_entity(self, key, locale):
        """Предсказать создание или конфликт идентификатора."""
        data = {"locale": locale}
        if key in self.entities:
            self.expect_error(HTTPStatus.CONFLICT, self.api.create_entity,
                              key, data)
            return
        expected = dict(identifier=key, created=self.clock(), locale=locale,
                        ip=None, platform=None)
        assert self.api.create_entity(key, data) == expected
        self.entities[key] = expected

    @rule(key=KEYS)
    def remove_entity(self, key):
        """Проверить ссылочную целостность при удалении Entity."""
        if key not in self.entities:
            status = HTTPStatus.NOT_FOUND
        elif any(a["entity"] == key for a in self.assignments.values()):
            status = HTTPStatus.CONFLICT
        else:
            assert self.api.delete_entity(key) == {"identifier": key}
            del self.entities[key]
            return
        self.expect_error(status, self.api.delete_entity, key)

    @rule(key=KEYS, parent=KEYS, tags=TAGS, parameter=PARAMETERS)
    def add_assignment(self, key, parent, tags, parameter):
        """Сравнить создание Assignment и появление Feedback."""
        data = dict(entity=parent, tags=tags, parameter=parameter)
        if parent not in self.entities:
            status = HTTPStatus.NOT_FOUND
        elif key in self.assignments:
            status = HTTPStatus.CONFLICT
        else:
            now = self.clock()
            row = dict(data, identifier=key, stage="queued",
                       created=now, triggered=None)
            assert self.api.create_assignment(key, data) == row
            self.assignments[key] = row
            return
        self.expect_error(status, self.api.create_assignment, key, data)

    @rule()
    def process_next(self):
        """Сравнить обработку одного задания из очереди с моделью."""
        queued = [r for r in self.assignments.values()
                  if r["stage"] == "queued"]
        assert self.worker.run_once() == bool(queued)
        if queued:
            row = min(queued, key=lambda r: (r["created"], r["identifier"]))
            key = row["identifier"]
            now = self.clock()
            row.update(stage="done", triggered=now)
            self.results[key] = dict(
                identifier=key, assignment=key, created=now, output="test-mode",
                stage="done", exception="", cache_hit=0, duration=0,
            )
            assert self.api.get_assignment(key) == row
            assert self.api.get_feedback(key) == self.results[key]

    @rule(key=KEYS)
    def remove_assignment(self, key):
        """Проверить удаление задачи вместе с её результатом."""
        if key not in self.assignments:
            self.expect_error(HTTPStatus.NOT_FOUND,
                              self.api.delete_assignment, key)
            return
        assert self.api.delete_assignment(key) == {"identifier": key}
        del self.assignments[key]
        self.results.pop(key, None)
        self.expect_error(HTTPStatus.NOT_FOUND, self.api.get_feedback, key)

    @rule(key=KEYS, locale=TAGS)
    def check_entities(self, key, locale):
        """Сравнить выборку по локали и чтение по идентификатору."""
        expected = [r for _, r in sorted(self.entities.items())
                    if r["locale"] == locale]
        assert self.api.list_entity({"locale": locale}) == expected
        self.compare_fetch(self.api.get_entity, self.entities, key)

    @rule(key=KEYS, parent=KEYS, tags=TAGS)
    def check_assignments(self, key, parent, tags):
        """Сравнить поиск и чтение задач и результатов."""
        expected = [r for _, r in sorted(self.assignments.items())
                    if r["entity"] == parent and r["tags"] == tags]
        assert self.api.list_assignment(parent, {"tags": tags}) == expected
        expected = [self.results[key]] if key in self.results else []
        assert self.api.list_feedback(key, {"stage": "done"}) == expected
        self.compare_fetch(self.api.get_assignment, self.assignments, key)
        self.compare_fetch(self.api.get_feedback, self.results, key)

    def compare_fetch(self, method, items, key):
        """Сравнить чтение записи в обоих состояниях."""
        if key in items:
            assert method(key) == items[key]
        else:
            self.expect_error(HTTPStatus.NOT_FOUND, method, key)

    @rule(seconds=st.sampled_from([1, 299, 300, 301]))
    def advance(self, seconds):
        """Перевести часы вперёд без реального ожидания."""
        self.clock.value += seconds

    @invariant()
    def compare_report(self):
        """Сравнить множество троек и проверить отсутствие дублей."""
        expected = set()
        for key, row in self.assignments.items():
            result = self.results.get(key)
            if result and self.clock() - result["created"] < 300:
                expected.add((row["parameter"], 0, result["output"]))
            else:
                expected.add((row["parameter"], None, None))
        rows = self.api.recent_feedback()
        actual = {(r["parameter"], r["cache_hit"], r["output"]) for r in rows}
        assert actual == expected
        assert len(rows) == len(actual)

    @invariant()
    def compare_entities(self):
        """Сравнить полный список Entity."""
        expected = [row for _, row in sorted(self.entities.items())]
        assert self.api.list_entity({}) == expected


TestApi = ApiMachine.TestCase
TestApi.settings = settings(max_examples=30, stateful_step_count=18,
                            deadline=None)
