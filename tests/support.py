"""Сервер на временном порту для проверок через реальный HTTP."""

from contextlib import contextmanager
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from werkzeug.serving import make_server

from practice24.client import ApiClient
from practice24.web import create_app

NOW = 1_800_000_000


class Clock:
    """Управляемые часы для проверки границы пяти минут."""

    value = NOW

    def __call__(self):
        return self.value


@contextmanager
def live_server(test_mode=True):
    """Запустить Flask с изолированной конфигурацией."""
    with TemporaryDirectory() as directory:
        config = Path(directory) / "config.toml"
        config.write_text(
            '[auth]\nusername = "student"\npassword = "practice24"\n'
            f'[server]\ntest_mode = {str(test_mode).lower()}\n'
            'timeout_seconds = 10\n[storage]\npath = "test.sqlite3"\n',
            encoding="utf-8",
        )
        clock = Clock()
        app = create_app(config, clock=clock)
        server = make_server("127.0.0.1", 0, app)
        serve = partial(server.serve_forever, poll_interval=0.01)
        thread = Thread(target=serve)
        thread.start()
        try:
            url = f"http://127.0.0.1:{server.server_port}"
            yield ApiClient(url, "student", "practice24"), clock, app
        finally:
            server.shutdown()
            thread.join()
            server.server_close()
            app.extensions["practice24_model"].store.engine.dispose()
