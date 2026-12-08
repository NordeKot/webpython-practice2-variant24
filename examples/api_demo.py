"""Отправить WebM по HTTP, дождаться задачи и сохранить WebP."""

import argparse
from base64 import b64decode, b64encode
from pathlib import Path
from time import monotonic, sleep, time_ns

from practice24.client import ApiClient, ApiError
from practice24.coursework import MAX_VIDEO_BYTES, is_webp

FINAL_STAGES = {"done", "failed"}


def wait_for_result(client, identifier):
    """Периодически читать Assignment до конечного статуса."""
    deadline = monotonic() + 60
    previous = "queued"
    while monotonic() < deadline:
        stage = client.get_assignment(identifier)["stage"]
        if stage != previous:
            print(f"Этап: {stage}", flush=True)
            previous = stage
        if stage in FINAL_STAGES:
            return client.get_feedback(identifier)
        sleep(0.2)
    raise TimeoutError("Задача ещё выполняется. Проверь fetch-assignment.")


def submit(client, input_path, output_path):
    """Создать новую Entity и Assignment, затем получить WebP."""
    if input_path.stat().st_size > MAX_VIDEO_BYTES:
        raise ValueError("WebM превышает 8 МиБ")
    parameter = b64encode(input_path.read_bytes()).decode("ascii")
    identifier = time_ns()
    client.create_entity(identifier, {"platform": "demo"})
    row = client.create_assignment(
        identifier, {"entity": identifier, "parameter": parameter},
    )
    print(f"Assignment {identifier}: {row['stage']}", flush=True)
    result = wait_for_result(client, identifier)
    if result["stage"] == "failed":
        raise ValueError(result["exception"])
    thumbnail = b64decode(result["output"], validate=True)
    if not is_webp(thumbnail):
        raise ValueError("Для получения WebP запусти сервер с test_mode=false")
    output_path.write_bytes(thumbnail)
    print(f"Сохранено: {output_path} ({len(thumbnail)} байт)")


def main():
    """Прочитать параметры демонстрационного клиента."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--url", default="http://127.0.0.1:5000")
    parser.add_argument("--username", default="student")
    parser.add_argument("--password", default="practice24")
    args = parser.parse_args()
    try:
        submit(ApiClient(args.url, args.username, args.password),
               args.input, args.output)
    except (ApiError, OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
