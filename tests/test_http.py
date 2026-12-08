"""Генерируемые проверки HTTP, XML и реального subprocess."""

from http import HTTPStatus
from urllib.request import Request, urlopen

import pytest
from hypothesis import given, settings, strategies as st

from practice24.client import ApiClient, ApiError
from practice24.xmlio import parse

from .support import live_server

BAD_REQUESTS = st.sampled_from([
    ("PUT", "make-entity/1", b"<entity>", 400),
    ("PUT", "make-entity/1", b"<wrong/>", 400),
    ("PUT", "make-entity/1", b"<entity><x/></entity>", 400),
    ("PUT", "make-entity/1", b"<!DOCTYPE entity><entity/>", 400),
    ("PUT", "make-entity/no", b"<entity/>", 400),
    ("PUT", "make-entity/9223372036854775808", b"<entity/>", 400),
    ("PUT", "make-assignment/1", b"<assignment/>", 400),
    ("POST", "discard-entity", b"<entity/>", 400),
    ("POST", "list-entity", None, 415),
    ("GET", "fetch-entity", None, 400),
    ("GET", "fetch-entity?identifier=1&identifier=2", None, 400),
    ("DELETE", "list-report", None, 405),
    ("POST", "list-entity", b"x" * 65_537, 413),
])


@given(BAD_REQUESTS)
@settings(max_examples=20)
def test_invalid_requests(case):
    """Валидировать XML, размеры, параметры пути и метод."""
    method, route, body, status = case
    with live_server() as (api, _, _):
        with pytest.raises(ApiError) as error:
            api.request(method, route, body)
        assert error.value.status == status
        assert error.value.headers.get_content_type() == "application/xml"
        if status == HTTPStatus.METHOD_NOT_ALLOWED:
            assert "POST" in error.value.headers["Allow"]


@given(st.sampled_from(["missing", "user", "password", "bearer"]))
def test_auth(case):
    """Проверить Basic Auth и заголовок WWW-Authenticate."""
    with live_server() as (api, _, _):
        bad = ApiClient(api.base_url, "student", "practice24")
        wrong_user = ApiClient(api.base_url, "invalid", "practice24")
        values = {
            "missing": "",
            "bearer": "Bearer token",
            "user": wrong_user.authorization,
            "password": ApiClient(api.base_url, "student", "bad").authorization,
        }
        bad.authorization = values[case]
        with pytest.raises(ApiError) as error:
            bad.recent_feedback()
        assert error.value.status == HTTPStatus.UNAUTHORIZED
        assert error.value.headers["WWW-Authenticate"].startswith("Basic ")
        assert error.value.headers.get_content_type() == "application/xml"

        request = Request(f"{api.base_url}/api/list-report", method="POST",
                          headers={"Authorization": api.authorization})
        with urlopen(request, timeout=5) as response:
            assert response.status == HTTPStatus.OK
            assert response.headers.get_content_type() == "application/xml"
            assert parse(response.read()).tag == "records"


@given(st.integers(-100, 100), st.booleans())
@settings(max_examples=6, deadline=None)
def test_subprocess(value, valid):
    """Получить stdout CLI и сохранить сведения об ошибочном вводе."""
    with live_server(test_mode=False) as (api, _, _):
        api.create_entity(1, {})
        parameter = f"[{value}]" if valid else "not-json"
        row = api.create_assignment(2, {"entity": 1, "parameter": parameter})
        feedback = api.get_feedback(2)
        assert row["stage"] == feedback["stage"]
        if valid:
            import json

            assert row["stage"] == "done"
            assert json.loads(feedback["output"]) == {
                "count": 1, "total": value, "min": value, "max": value,
            }
            assert feedback["exception"] == ""
        else:
            assert row["stage"] == "failed"
            assert feedback["output"] == ""
            assert feedback["exception"]

