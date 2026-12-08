"""Фабрика Flask и входная точка сервера."""

import argparse
import tomllib
from functools import partial
from hmac import compare_digest
from http import HTTPStatus
from pathlib import Path
from time import time

from flask import Flask, request
from werkzeug.exceptions import HTTPException

from .model import Model
from .routes import api, reply
from .runner import execute
from .storage import SQLiteStore, StoreError
from .xmlio import element


def create_app(config_path="config.toml", *, clock=time):
    """Загрузить настройки и создать приложение."""
    config_path = Path(config_path)
    with config_path.open("rb") as stream:
        settings = tomllib.load(stream)
    app = Flask(__name__)
    app.config.update(MAX_CONTENT_LENGTH=65_536, SETTINGS=settings)
    runner = partial(execute, test_mode=settings["server"]["test_mode"],
                     timeout=settings["server"]["timeout_seconds"])
    database = config_path.parent / settings["storage"]["path"]
    app.extensions["practice24_model"] = Model(
        SQLiteStore(database), clock, runner,
    )
    app.register_blueprint(api)
    app.before_request(partial(authorize, settings["auth"]))
    app.register_error_handler(HTTPException, http_error)
    app.register_error_handler(ValueError, bad_request)
    app.register_error_handler(StoreError, store_error)
    return app


def authorize(auth):
    """Проверить HTTP Basic Auth по настройкам из TOML."""
    credentials = request.authorization
    if credentials and credentials.type == "basic":
        user = (credentials.username or "").encode("utf-8")
        password = (credentials.password or "").encode("utf-8")
        user_ok = compare_digest(user, auth["username"].encode("utf-8"))
        pass_ok = compare_digest(password, auth["password"].encode("utf-8"))
        if user_ok and pass_ok:
            return None
    response = error_response(HTTPStatus.UNAUTHORIZED, "Требуется Basic Auth")
    response.headers["WWW-Authenticate"] = (
        'Basic realm="practice24", charset="UTF-8"'
    )
    return response


def error_response(status, message):
    """Вернуть ошибку в том же формате, что и данные."""
    return reply(element("error", {"message": message}), status)


def http_error(error):
    """Сохранить служебные заголовки Werkzeug для ошибок HTTP."""
    response = error_response(error.code, error.description)
    headers = error.get_response().headers
    for name in ("Allow", "Retry-After"):
        if name in headers:
            response.headers[name] = headers[name]
    return response


def bad_request(error):
    """Обработать некорректный параметр запроса."""
    return error_response(HTTPStatus.BAD_REQUEST, str(error))


def store_error(error):
    """Обработать ошибку модели."""
    return error_response(error.status, str(error))


def main():
    """Запустить локальный Flask-сервер."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config.toml")
    args = parser.parse_args()
    app = create_app(args.config)
    server = app.config["SETTINGS"]["server"]
    app.run(host=server["host"], port=server["port"])


if __name__ == "__main__":
    main()
