"""Фоновый исполнитель сохраняемой в SQLite очереди."""

from contextlib import contextmanager
from logging import getLogger
from threading import Event, Thread

from sqlalchemy.exc import OperationalError

POLL_SECONDS = 0.1


class Worker:
    """Захватить задачу, запустить CLI и опубликовать результат."""

    def __init__(self, store, clock, execute, lease_seconds):
        self.store = store
        self.clock = clock
        self.execute = execute
        self.lease_seconds = lease_seconds

    def run_once(self):
        """Обработать одну задачу и сообщить, было ли что обрабатывать."""
        started = int(self.clock())
        task = self.store.claim(started, self.lease_seconds)
        if task is None:
            return False
        key = task["identifier"]
        output, error, duration = self.execute(task["parameter"])
        feedback = dict(identifier=key, assignment=key,
                        created=int(self.clock()), cache_hit=0,
                        stage="failed" if error else "done", output=output,
                        exception=error, duration=duration)
        self.store.finish(key, started, feedback)
        return True

    def serve(self, stopped):
        """Выполнять задания до сигнала остановки."""
        while not stopped.is_set():
            try:
                if self.run_once():
                    continue
            except OperationalError:
                getLogger(__name__).exception("Ошибка работы очереди SQLite")
            stopped.wait(POLL_SECONDS)

    @contextmanager
    def background(self):
        """Управлять потоком в пределах жизненного цикла сервера."""
        stopped = Event()
        thread = Thread(target=self.serve, args=(stopped,), name="webp-worker")
        thread.start()
        try:
            yield
        finally:
            stopped.set()
            thread.join()
