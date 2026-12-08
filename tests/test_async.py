"""Сгенерированные проверки очереди через HTTP и SQLite."""

from http import HTTPStatus
from threading import Event

import pytest
from hypothesis import given, settings, strategies as st

from practice24.client import ApiError

from .support import live_server, parameter

KEYS = st.integers(-10, 10)


@given(KEYS)
@settings(max_examples=6, deadline=None)
def test_create_returns_before_runner_completes(key):
    """Заблокировать исполнитель и доказать независимость HTTP-запроса."""
    with live_server() as (api, _, app):
        worker = app.extensions["practice24_worker"]
        entered, release = Event(), Event()

        def run(_):
            """Дождаться разрешения теста и вернуть результат."""
            entered.set()
            assert release.wait(5)
            return "test-mode", "", 0

        worker.execute = run
        api.create_entity(key, {})
        with worker.background():
            try:
                row = api.create_assignment(
                    key, {"entity": key, "parameter": parameter("async")},
                )
                assert row["stage"] == "queued"
                assert row["triggered"] is None
                assert entered.wait(5)
                assert api.get_assignment(key)["stage"] == "running"
                for method, status in (
                    (api.get_feedback, HTTPStatus.NOT_FOUND),
                    (api.delete_assignment, HTTPStatus.CONFLICT),
                ):
                    with pytest.raises(ApiError) as error:
                        method(key)
                    assert error.value.status == status
            finally:
                release.set()
        assert api.get_assignment(key)["stage"] == "done"
        assert api.get_feedback(key)["output"] == "test-mode"


@given(KEYS)
@settings(max_examples=6, deadline=None)
def test_expired_claim_is_recovered(key):
    """Повторить брошенное задание и отвергнуть устаревший результат."""
    with live_server() as (api, clock, app):
        worker = app.extensions["practice24_worker"]
        old_start = clock()
        api.create_entity(key, {})
        data = {"entity": key, "parameter": parameter("retry")}
        api.create_assignment(key, data)
        assert worker.store.claim(old_start, worker.lease_seconds)
        assert not worker.run_once()
        clock.value += worker.lease_seconds
        assert worker.run_once()
        current = api.get_feedback(key)
        worker.store.finish(key, old_start, dict(current, stage="failed"))
        assert api.get_assignment(key)["triggered"] == clock()
        assert api.get_assignment(key)["stage"] == "done"
        assert api.get_feedback(key) == current
