"""Конвертация первого кадра WebM в WebP. Stdout содержит байты файла."""

import argparse
import subprocess
import sys
from pathlib import Path

from .coursework import calculate


def main():
    """Прочитать файл WebM и вывести миниатюру в двоичный stdout."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="входной файл WebM")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--timeout", type=int, default=20)
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("--timeout должен быть положительным")
    try:
        result = calculate(args.input, args.ffmpeg, args.timeout)
    except subprocess.TimeoutExpired:
        parser.exit(2, "Истекло время генерации WebP\n")
    except FileNotFoundError as error:
        parser.exit(2, f"Не найден входной файл или FFmpeg: {error}\n")
    except (OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")
    sys.stdout.buffer.write(result)


if __name__ == "__main__":
    main()
