"""Миниатюра WebP из первого видеокадра файла WebM."""

import subprocess
from base64 import b64decode
from binascii import Error
from io import BytesIO

TOPIC = "Асинхронная генерация миниатюр WebP для файлов WebM"
MAX_VIDEO_BYTES = 8 * 1024 * 1024
MAX_BASE64_LENGTH = 4 * ((MAX_VIDEO_BYTES + 2) // 3)
MAX_FRAME_PIXELS = 4096 * 2160
MAX_WIDTH = 320
MAX_HEIGHT = 180
MAX_EBML_HEADER = 4096
EBML_ID = 0x1A45DFA3
DOCTYPE_ID = 0x4282
VINT_MARKER = 0x80


def read_vint(stream, *, keep_marker=False):
    """Прочитать EBML-идентификатор или длину элемента."""
    first = stream.read(1)
    if not first or not first[0]:
        raise ValueError("Повреждён заголовок EBML")
    width = 9 - first[0].bit_length()
    rest = stream.read(width - 1)
    if len(rest) != width - 1:
        raise ValueError("Неполный заголовок EBML")
    if keep_marker:
        return int.from_bytes(first + rest, "big")
    mask = (VINT_MARKER >> (width - 1)) - 1
    return int.from_bytes(bytes([first[0] & mask]) + rest, "big")


def validate_webm(stream):
    """Проверить EBML DocType перед передачей файла в FFmpeg."""
    if read_vint(stream, keep_marker=True) != EBML_ID:
        raise ValueError("Ожидается WebM с заголовком EBML")
    size = read_vint(stream)
    if size > MAX_EBML_HEADER:
        raise ValueError("Слишком большой заголовок EBML")
    data = stream.read(size)
    if len(data) != size:
        raise ValueError("Неполный заголовок EBML")
    header = BytesIO(data)
    while header.tell() < size:
        element = read_vint(header, keep_marker=True)
        length = read_vint(header)
        if length > size - header.tell():
            raise ValueError("Неполный элемент заголовка EBML")
        value = header.read(length)
        if element == DOCTYPE_ID:
            if value != b"webm":
                raise ValueError("DocType файла должен быть webm")
            return
    raise ValueError("В заголовке WebM отсутствует DocType")


def decode_parameter(parameter):
    """Прочитать стандартный Base64 без пробелов и проверить контейнер."""
    if len(parameter) > MAX_BASE64_LENGTH:
        raise ValueError("WebM превышает 8 МиБ")
    try:
        video = b64decode(parameter, validate=True)
    except (Error, ValueError) as error:
        raise ValueError("parameter должен содержать Base64") from error
    if len(video) > MAX_VIDEO_BYTES:
        raise ValueError("WebM превышает 8 МиБ")
    validate_webm(BytesIO(video))
    return video


def is_webp(data):
    """Проверить, что stdout содержит полный RIFF/WebP."""
    size = int.from_bytes(data[4:8], "little")
    return (len(data) >= 12 and data[:4] == b"RIFF"
            and data[8:12] == b"WEBP" and size + 8 == len(data))


def calculate(path, ffmpeg, timeout):
    """Вернуть байты WebP, извлечённые из первого кадра WebM."""
    with path.open("rb") as stream:
        if path.stat().st_size > MAX_VIDEO_BYTES:
            raise ValueError("WebM превышает 8 МиБ")
        validate_webm(stream)
    scale = (
        f"scale=w='min(iw,{MAX_WIDTH})':h='min(ih,{MAX_HEIGHT})'"
        ":force_original_aspect_ratio=decrease,setsar=1"
    )
    command = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin",
        "-protocol_whitelist", "file,pipe",
        "-max_pixels", str(MAX_FRAME_PIXELS),
        "-f", "matroska,webm", "-threads", "1", "-i", str(path.resolve()),
        "-map", "0:v:0", "-frames:v", "1", "-filter_threads", "1",
        "-vf", scale, "-c:v", "libwebp", "-threads", "1",
        "-f", "webp", "pipe:1",
    ]
    completed = subprocess.run(
        command, capture_output=True, timeout=timeout, check=False,
    )
    if completed.returncode or not is_webp(completed.stdout):
        message = completed.stderr.decode("utf-8", errors="replace").strip()
        raise ValueError(message or "В WebM не удалось получить видеокадр")
    return completed.stdout
