"""Запуск расчёта из UTF-8 файла JSON с результатом в stdout."""

import argparse
import json
from pathlib import Path

from .coursework import calculate


def main():
    """Выполнить один расчёт и вывести JSON."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="входной файл UTF-8")
    args = parser.parse_args()
    try:
        result = calculate(json.loads(args.input.read_text(encoding="utf-8")))
    except (OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()

