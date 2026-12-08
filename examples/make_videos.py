"""Сгенерировать пять небольших WebM для демонстрации."""

import argparse
import subprocess
from pathlib import Path

VIDEOS = (
    ("01-wide", 640, 360, "libvpx", "testsrc2"),
    ("02-portrait", 360, 640, "libvpx-vp9", "testsrc2"),
    ("03-small", 160, 90, "libvpx", "testsrc2"),
    ("04-square", 400, 400, "libvpx-vp9", "testsrc2"),
    ("05-4x3", 640, 480, "libvpx", "testsrc2"),
)


def make_video(directory, ffmpeg, video):
    """Выпустить короткий синтетический клип через FFmpeg."""
    name, width, height, codec, pattern = video
    path = directory / f"{name}.webm"
    subprocess.run(
        [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
         "-i", f"{pattern}=size={width}x{height}:rate=5:duration=1",
         "-c:v", codec, "-threads", "1", "-an", str(path)],
        check=True, timeout=30,
    )
    return path


def main():
    """Подготовить каталог примеров."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    media = Path("examples/media")
    parser.add_argument("--directory", type=Path, default=media)
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    for video in VIDEOS:
        print(make_video(args.directory, args.ffmpeg, video))


if __name__ == "__main__":
    main()
