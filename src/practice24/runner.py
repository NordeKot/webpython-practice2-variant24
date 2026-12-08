"""Адаптер от HTTP к вычислительному процессу."""

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

TIMEOUT_MESSAGE = "Время выполнения истекло"


def execute(parameter, test_mode, timeout):
    """Вернуть результат либо текст ошибки и длительность в миллисекундах."""
    if test_mode:
        return "test-mode", "", 0

    started = monotonic()
    with TemporaryDirectory() as directory:
        path = Path(directory) / "input.json"
        path.write_text(parameter, encoding="utf-8")
        try:
            result = subprocess.run(
                [sys.executable, "-m", "practice24.compute", str(path)],
                capture_output=True, encoding="utf-8", timeout=timeout,
                check=False, env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            )
        except subprocess.TimeoutExpired:
            return "", TIMEOUT_MESSAGE, elapsed_ms(started)
        except OSError as error:
            return "", str(error), elapsed_ms(started)
    if result.returncode:
        message = result.stderr.strip() or f"Exit code {result.returncode}"
        return "", message, elapsed_ms(started)
    return result.stdout.strip(), "", elapsed_ms(started)


def elapsed_ms(started):
    """Вычислить длительность независимо от перевода системных часов."""
    return int((monotonic() - started) * 1000)

