from __future__ import annotations

import math
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator

import imageio_ffmpeg
from PIL import Image, ImageOps

from .effects import Effect, apply_effects

IMAGE_EXTENSIONS = {
    ".bmp",
    ".heic",
    ".heif",
    ".jpeg",
    ".jpg",
    ".png",
    ".tif",
    ".tiff",
    ".webp",
}
VIDEO_EXTENSIONS = {".avi", ".gif", ".mkv", ".mov", ".mp4", ".webm", ".m4v"}
EXPORT_EXTENSIONS = {".bmp", ".gif", ".jpeg", ".jpg", ".mp4", ".png", ".webp"}


def media_type(path: str | Path) -> str | None:
    extension = Path(path).suffix.lower()
    if extension in IMAGE_EXTENSIONS:
        return "image"
    if extension in VIDEO_EXTENSIONS:
        return "video"
    return None


@dataclass
class Media:
    kind: str
    source_path: str
    frames: list[Image.Image]
    fps: float

    @property
    def size(self) -> tuple[int, int]:
        return self.frames[0].size


def load_image(path: str | Path) -> Media:
    source = Path(path)
    with Image.open(source) as image:
        frame = ImageOps.exif_transpose(image).convert("RGB")
    return Media("image", str(source), [frame], 1.0)


def load_video(
    path: str | Path,
    max_width: int = 640,
    max_fps: float = 12,
    max_frames: int = 120,
) -> Media:
    source = Path(path)
    width, height, source_fps = _probe_video(source)
    frames = list(
        _iter_video_frames(
            source,
            width,
            height,
            source_fps=source_fps,
            max_width=max_width,
            max_fps=max_fps,
            max_frames=max_frames,
        )
    )
    if not frames:
        raise ValueError("No video frames could be read")
    step = max(1, math.ceil(source_fps / max_fps))
    return Media("video", str(source), frames, source_fps / step)


def load_media(path: str | Path) -> Media:
    source = Path(path)
    suffix = source.suffix.lower()
    if suffix in IMAGE_EXTENSIONS:
        return load_image(source)
    if suffix in VIDEO_EXTENSIONS:
        return load_video(source)
    raise ValueError(f"Unsupported file type: {suffix or 'unknown'}")


def render_frames(media: Media, effects: list[Effect]) -> list[Image.Image]:
    rendered = []
    previous = None
    for index, frame in enumerate(media.frames):
        result = apply_effects(frame, effects, frame_index=index, previous_frame=previous)
        rendered.append(result)
        previous = frame
    return rendered


def export_image(image: Image.Image, path: str | Path) -> None:
    image.convert("RGB").save(path)


def export_gif(frames: list[Image.Image], path: str | Path, fps: float) -> None:
    _encode_frames(frames, path, fps, ".gif")


def export_mp4(frames: list[Image.Image], path: str | Path, fps: float) -> None:
    _encode_frames(frames, path, fps, ".mp4")


def export_media(
    media: Media,
    effects: list[Effect],
    output_path: str | Path,
    current_frame: int = 0,
) -> None:
    destination = Path(output_path)
    suffix = destination.suffix.lower()
    if suffix not in EXPORT_EXTENSIONS:
        raise ValueError(f"Unsupported export type: {suffix or 'unknown'}")
    if media.kind == "video" and suffix in {".gif", ".mp4"}:
        width, height, source_fps = _probe_video(media.source_path)
        _encode_frames(
            _render_source_frames(media.source_path, width, height, source_fps, effects),
            destination,
            source_fps,
            suffix,
        )
        return
    index = min(max(current_frame, 0), len(media.frames) - 1)
    frame = media.frames[index]
    previous = None
    if media.kind == "video" and index > 0:
        previous = media.frames[index - 1]
    result = apply_effects(frame, effects, frame_index=index, previous_frame=previous)
    if suffix == ".gif":
        export_gif([result], destination, media.fps)
    elif suffix == ".mp4":
        export_mp4([result], destination, media.fps)
    else:
        export_image(result, destination)


def _probe_video(path: Path) -> tuple[int, int, float]:
    result = subprocess.run(
        [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-hide_banner",
            "-nostdin",
            "-i",
            str(path),
            "-t",
            "0",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    output = result.stdout + result.stderr
    for line in output.splitlines():
        if "Video:" not in line:
            continue
        size = re.search(r"\b(\d+)x(\d+)(?=\s|,|$)", line)
        fps = re.search(r"([\d.]+)\s*fps", line)
        if size:
            return int(size.group(1)), int(size.group(2)), float(fps.group(1)) if fps else 30.0
    detail = output.strip().splitlines()[-1] if output.strip() else "unknown FFmpeg error"
    raise ValueError(f"Could not read video metadata: {detail}")


def _iter_video_frames(
    source: Path,
    width: int,
    height: int,
    source_fps: float,
    max_width: int | None = None,
    max_fps: float | None = None,
    max_frames: int | None = None,
) -> Iterator[Image.Image]:
    if max_fps is not None and max_fps <= 0:
        raise ValueError("max_fps must be positive")
    step = max(1, math.ceil(source_fps / max_fps)) if max_fps else 1
    frame_size = width * height * 3
    process = subprocess.Popen(
        [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-hide_banner",
            "-loglevel",
            "error",
            "-nostdin",
            "-i",
            str(source),
            "-map",
            "0:v:0",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    completed = False
    produced = 0
    index = 0
    try:
        while max_frames is None or produced < max_frames:
            data = _read_exact(process.stdout, frame_size)
            if not data:
                completed = True
                break
            if len(data) != frame_size:
                raise RuntimeError("FFmpeg returned an incomplete video frame")
            if index % step == 0:
                frame = Image.frombytes("RGB", (width, height), data)
                if max_width and frame.width > max_width:
                    resized_height = max(1, round(frame.height * max_width / frame.width))
                    frame = frame.resize((max_width, resized_height), Image.Resampling.LANCZOS)
                yield frame
                produced += 1
            index += 1
    finally:
        if process.stdout is not None:
            process.stdout.close()
        if not completed and process.poll() is None:
            process.terminate()
        process.wait()
    if completed and process.returncode != 0:
        raise RuntimeError(f"FFmpeg could not decode the video (exit code {process.returncode})")


def _read_exact(stream, size: int) -> bytes:
    chunks = []
    remaining = size
    while remaining:
        chunk = stream.read(remaining)
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def _render_source_frames(
    source_path: str,
    width: int,
    height: int,
    source_fps: float,
    effects: list[Effect],
) -> Iterator[Image.Image]:
    previous = None
    source = Path(source_path)
    for index, frame in enumerate(
        _iter_video_frames(source, width, height, source_fps=source_fps)
    ):
        result = apply_effects(frame, effects, frame_index=index, previous_frame=previous)
        previous = frame
        yield result


def _encode_frames(
    frames: Iterable[Image.Image],
    path: str | Path,
    fps: float,
    suffix: str,
) -> None:
    iterator = iter(frames)
    try:
        first = next(iterator)
    except StopIteration as exc:
        raise ValueError("Cannot export an empty animation") from exc
    base_size = first.size
    first = _normalize_frame(first, base_size, pad_for_video=suffix == ".mp4")
    size = first.size
    destination = Path(path)
    command = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{size[0]}x{size[1]}",
        "-r",
        str(fps),
        "-i",
        "-",
        "-an",
    ]
    if suffix == ".mp4":
        command += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    elif suffix == ".gif":
        command += ["-f", "gif", "-loop", "0"]
    else:
        raise ValueError(f"Unsupported video export type: {suffix}")
    command.append(str(destination))
    process = subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        if process.stdin is None:
            raise RuntimeError("Could not open FFmpeg input")
        process.stdin.write(first.tobytes())
        for frame in iterator:
            normalized = _normalize_frame(frame, base_size, pad_for_video=suffix == ".mp4")
            process.stdin.write(normalized.tobytes())
        process.stdin.close()
        return_code = process.wait()
        if return_code != 0:
            raise RuntimeError(f"FFmpeg could not encode the output (exit code {return_code})")
    except BrokenPipeError as exc:
        raise RuntimeError("FFmpeg stopped while encoding the output") from exc
    finally:
        if process.stdin is not None and not process.stdin.closed:
            process.stdin.close()
        if process.poll() is None:
            process.kill()
        process.wait()


def _normalize_frame(frame: Image.Image, size: tuple[int, int], pad_for_video: bool) -> Image.Image:
    if frame.size != size:
        frame = frame.resize(size, Image.Resampling.LANCZOS)
    frame = frame.convert("RGB")
    if pad_for_video:
        width, height = frame.size
        if width % 2 or height % 2:
            frame = ImageOps.expand(frame, border=(0, 0, width % 2, height % 2), fill="black")
    return frame
