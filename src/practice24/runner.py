"""Адаптер от фоновой задачи к процессу CLI."""

import os
import subprocess
import sys
from base64 import b64encode
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

from .coursework import decode_parameter

TIMEOUT_MESSAGE = "Время выполнения истекло"
PROCESS_GRACE_SECONDS = 5


def execute(parameter, test_mode, timeout, ffmpeg):
    """Вернуть Base64 WebP, сообщение об ошибке и время в миллисекундах."""
    if test_mode:
        return "test-mode", "", 0

    started = monotonic()
    try:
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.webm"
            path.write_bytes(decode_parameter(parameter))
            result = subprocess.run(
                [sys.executable, "-m", "practice24.compute", str(path),
                 "--ffmpeg", ffmpeg, "--timeout", str(timeout)],
                capture_output=True, timeout=timeout + PROCESS_GRACE_SECONDS,
                check=False, env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            )
    except subprocess.TimeoutExpired:
        return "", TIMEOUT_MESSAGE, elapsed_ms(started)
    except (OSError, ValueError) as error:
        return "", xml_message(str(error)), elapsed_ms(started)
    if result.returncode:
        message = result.stderr.decode("utf-8", errors="replace").strip()
        message = message or f"Exit code {result.returncode}"
        return "", xml_message(message), elapsed_ms(started)
    return b64encode(result.stdout).decode("ascii"), "", elapsed_ms(started)


def xml_message(message):
    """Удалить управляющие символы, запрещённые в XML 1.0."""
    return "".join(c for c in message if c in "\t\n\r" or
                   "\u0020" <= c <= "\ud7ff" or
                   "\ue000" <= c <= "\ufffd" or c >= "\U00010000")


def elapsed_ms(started):
    """Вернуть время работы независимо от перевода системных часов."""
    return int((monotonic() - started) * 1000)
