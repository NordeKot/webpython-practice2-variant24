"""Сгенерированные проверки файловой SQLite и SQL-отчёта."""

from hypothesis import given, settings, strategies as st

from practice24.model import Model
from practice24.orm import Assignment, Feedback
from practice24.storage import SQLiteStore

from .support import live_server, parameter


@given(key=st.integers(-10, 10), text=st.text(alphabet="б<&\r🙂", max_size=8))
@settings(max_examples=10, deadline=None)
def test_reopen_database(key, text):
    """Записать по HTTP, открыть файл заново и сравнить через API."""
    with live_server() as (api, clock, app):
        original = app.extensions["practice24_model"]
        path = original.store.engine.url.database
        entity = api.create_entity(key, {"platform": text})
        data = {"entity": key, "parameter": parameter("persist")}
        assignment = api.create_assignment(key, data)

        original.store.engine.dispose()
        second = SQLiteStore(path)
        app.extensions["practice24_model"] = Model(second, clock)
        try:
            assert api.get_entity(key) == entity
            assert api.get_assignment(key) == assignment
            worker = app.extensions["practice24_worker"]
            worker.store = second
            assert worker.run_once()
            assert api.get_assignment(key)["stage"] == "done"
            assert api.get_feedback(key)["output"] == "test-mode"
            assert entity["platform"] == text
        finally:
            second.engine.dispose()


@given(st.integers(-10, 10))
@settings(max_examples=5, deadline=None)
def test_report_distinct_and_optional_feedback(key):
    """Проверить несколько результатов, дубликаты и отсутствие результата."""
    with live_server() as (api, clock, app):
        api.create_entity(key, {})
        data = dict(entity=key, parameter=parameter("report"))
        api.create_assignment(key, data)
        api.create_assignment(key + 1, data)
        worker = app.extensions["practice24_worker"]
        assert worker.run_once() and worker.run_once()
        store = worker.store
        with store.session.begin() as session:
            session.add(Assignment(identifier=key + 2, **data))
            session.add(Feedback(identifier=key + 2, assignment=key,
                                 created=clock(), output="extra", cache_hit=1))
        rows = api.recent_feedback()
        assert len(rows) == 3
        assert {(r["cache_hit"], r["output"]) for r in rows} == {
            (0, "test-mode"), (1, "extra"), (None, None),
        }
