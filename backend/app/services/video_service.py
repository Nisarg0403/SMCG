import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".mov", ".webm"}
ALLOWED_VIDEO_MIME_TYPES = {
    "video/mp4",
    "video/quicktime",
    "video/webm",
}

DURATION_REGEX = re.compile(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)")
RESOLUTION_REGEX = re.compile(r"Video:.*?,\s*(\d{2,5})x(\d{2,5})")


class VideoValidationError(Exception):
    """Raised when an uploaded video fails validation or metadata inspection."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class FFmpegUnavailableError(Exception):
    """Raised when FFmpeg is unavailable for video fallback processing."""


@dataclass
class VideoMetadata:
    duration_seconds: float
    width: Optional[int]
    height: Optional[int]
    mime_type: str
    container_format: str


@dataclass
class VideoFrame:
    timestamp_seconds: float
    timestamp_label: str
    image_bytes: bytes
    mime_type: str = "image/jpeg"


def get_ffmpeg_binary() -> str:
    """Locate ffmpeg executable on PATH or via bundled imageio-ffmpeg."""
    on_path = shutil.which("ffmpeg")
    if on_path:
        return on_path
    try:
        import imageio_ffmpeg

        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and os.path.exists(exe):
            return exe
    except Exception:
        pass
    raise FFmpegUnavailableError(
        "FFmpeg is not available on this server for video fallback processing."
    )


def _has_valid_video_signature(raw_bytes: bytes, ext: str, content_type: Optional[str]) -> bool:
    """Check container magic bytes for MP4, MOV, and WEBM."""
    if len(raw_bytes) < 12:
        return False

    # WEBM / Matroska EBML header: 1A 45 DF A3
    if raw_bytes[:4] == b"\x1a\x45\xdf\xa3":
        return ext == ".webm" or (content_type == "video/webm")

    # ISO Base Media File Format (MP4 / MOV): 'ftyp' at bytes 4..8
    if raw_bytes[4:8] == b"ftyp":
        return ext in (".mp4", ".mov", "") or (
            content_type in ("video/mp4", "video/quicktime", None, "")
        )

    # Some MOV files start with 'moov', 'mdat', 'wide', or 'free' atoms
    if raw_bytes[4:8] in (b"moov", b"mdat", b"wide", b"free", b"pnot"):
        return ext == ".mov" or content_type == "video/quicktime"

    return False


def _format_timestamp(seconds: float) -> str:
    total = int(round(seconds))
    mins, secs = divmod(total, 60)
    return f"{mins:02d}:{secs:02d}"


def _probe_with_ffprobe(video_path: str) -> Optional[tuple[float, Optional[int], Optional[int]]]:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return None
    try:
        proc = subprocess.run(
            [
                ffprobe,
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height:format=duration",
                "-of",
                "json",
                video_path,
            ],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if proc.returncode != 0:
            return None
        data = json.loads(proc.stdout or "{}")
        streams = data.get("streams") or []
        if not streams:
            raise VideoValidationError(
                "No video stream found in the uploaded file.", status_code=400
            )
        duration_raw = (data.get("format") or {}).get("duration")
        if duration_raw is None:
            return None
        duration = float(duration_raw)
        width = streams[0].get("width")
        height = streams[0].get("height")
        return duration, width, height
    except VideoValidationError:
        raise
    except Exception:
        return None


def _probe_with_ffmpeg(video_path: str, ffmpeg_exe: str) -> tuple[float, Optional[int], Optional[int]]:
    proc = subprocess.run(
        [ffmpeg_exe, "-i", video_path],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    stderr = proc.stderr or ""
    if "Video:" not in stderr:
        raise VideoValidationError(
            "Invalid or corrupted video: no video stream detected.",
            status_code=400,
        )
    dur_match = DURATION_REGEX.search(stderr)
    if not dur_match:
        raise VideoValidationError(
            "Unable to read video duration. Please upload a valid MP4, MOV, or WEBM file.",
            status_code=400,
        )
    hours, mins, secs = dur_match.groups()
    duration = int(hours) * 3600 + int(mins) * 60 + float(secs)
    res_match = RESOLUTION_REGEX.search(stderr)
    width = int(res_match.group(1)) if res_match else None
    height = int(res_match.group(2)) if res_match else None
    return duration, width, height


def validate_video_upload(
    raw_bytes: bytes,
    filename: Optional[str],
    content_type: Optional[str],
    max_size_bytes: int,
    max_duration_seconds: int,
) -> VideoMetadata:
    """
    Validate uploaded video size, extension, MIME, file signature, and metadata.
    Does not permanently store the video.
    """
    if not raw_bytes:
        raise VideoValidationError("Uploaded video file is empty.", status_code=400)

    if len(raw_bytes) > max_size_bytes:
        max_mb = max_size_bytes // (1024 * 1024)
        raise VideoValidationError(
            f"Video exceeds the maximum allowed size of {max_mb} MB. Please compress or trim the video.",
            status_code=413,
        )

    ext = Path(filename).suffix.lower() if filename else ""
    if ext and ext not in ALLOWED_VIDEO_EXTENSIONS:
        raise VideoValidationError(
            "Unsupported video format. Allowed formats: MP4, MOV, WEBM.",
            status_code=415,
        )

    normalized_ct = content_type.split(";")[0].strip().lower() if content_type else None
    if normalized_ct and normalized_ct not in ALLOWED_VIDEO_MIME_TYPES:
        raise VideoValidationError(
            "Unsupported video MIME type. Allowed types: video/mp4, video/quicktime, video/webm.",
            status_code=415,
        )

    if not _has_valid_video_signature(raw_bytes, ext, normalized_ct):
        raise VideoValidationError(
            "Invalid video file signature. Please upload a valid MP4, MOV, or WEBM video.",
            status_code=400,
        )

    resolved_ext = ext or (
        ".webm" if normalized_ct == "video/webm" else ".mov" if normalized_ct == "video/quicktime" else ".mp4"
    )
    resolved_mime = normalized_ct or (
        "video/webm" if resolved_ext == ".webm" else "video/quicktime" if resolved_ext == ".mov" else "video/mp4"
    )

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=resolved_ext, delete=False) as tf:
            tf.write(raw_bytes)
            tmp_path = tf.name

        probed = _probe_with_ffprobe(tmp_path)
        if probed is None:
            try:
                ffmpeg_exe = get_ffmpeg_binary()
            except FFmpegUnavailableError as exc:
                raise VideoValidationError(
                    "Unable to inspect video metadata because FFmpeg is not available.",
                    status_code=503,
                ) from exc
            probed = _probe_with_ffmpeg(tmp_path, ffmpeg_exe)

        duration, width, height = probed
        if duration <= 0:
            raise VideoValidationError(
                "Invalid video duration (0 seconds). Please upload a valid video clip.",
                status_code=400,
            )
        if duration > max_duration_seconds:
            raise VideoValidationError(
                f"Video duration ({duration:.1f}s) exceeds the {max_duration_seconds}-second limit. "
                f"Please trim your video to {max_duration_seconds} seconds or less.",
                status_code=400,
            )

        return VideoMetadata(
            duration_seconds=round(duration, 2),
            width=width,
            height=height,
            mime_type=resolved_mime,
            container_format=resolved_ext.lstrip("."),
        )
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


def compute_sample_timestamps(duration_seconds: float, max_frames: int = 6) -> list[float]:
    """Compute representative chronological timestamps covering beginning, middle, and end."""
    if duration_seconds <= 1.5:
        return [round(max(0.0, duration_seconds * 0.5), 2)]

    if duration_seconds <= 5.0:
        count = min(3, max_frames)
    elif duration_seconds <= 15.0:
        count = min(4, max_frames)
    else:
        count = max(3, min(max_frames, int(duration_seconds // 4) + 1))

    start_ts = min(0.2, duration_seconds * 0.05)
    end_ts = max(start_ts, duration_seconds - 0.3)
    if count == 1 or end_ts <= start_ts:
        return [round(start_ts, 2)]

    step = (end_ts - start_ts) / (count - 1)
    return [round(start_ts + i * step, 2) for i in range(count)]


def extract_representative_frames(
    raw_bytes: bytes,
    metadata: VideoMetadata,
    max_frames: int = 6,
) -> list[VideoFrame]:
    """
    Extract representative chronological frames from the video using FFmpeg.
    Temporary files are always cleaned up after processing.
    """
    ffmpeg_exe = get_ffmpeg_binary()
    timestamps = compute_sample_timestamps(metadata.duration_seconds, max_frames=max_frames)
    frames: list[VideoFrame] = []

    with tempfile.TemporaryDirectory(prefix="smcg_video_") as tmp_dir:
        video_path = os.path.join(tmp_dir, f"input.{metadata.container_format}")
        with open(video_path, "wb") as f:
            f.write(raw_bytes)

        for idx, ts in enumerate(timestamps):
            frame_path = os.path.join(tmp_dir, f"frame_{idx:02d}.jpg")
            proc = subprocess.run(
                [
                    ffmpeg_exe,
                    "-y",
                    "-ss",
                    f"{ts:.2f}",
                    "-i",
                    video_path,
                    "-frames:v",
                    "1",
                    "-vf",
                    "scale='min(1024,iw)':'min(1024,ih)':force_original_aspect_ratio=decrease",
                    "-q:v",
                    "3",
                    frame_path,
                ],
                capture_output=True,
                timeout=20,
                check=False,
            )
            if proc.returncode == 0 and os.path.exists(frame_path) and os.path.getsize(frame_path) > 0:
                with open(frame_path, "rb") as img_f:
                    frames.append(
                        VideoFrame(
                            timestamp_seconds=ts,
                            timestamp_label=_format_timestamp(ts),
                            image_bytes=img_f.read(),
                            mime_type="image/jpeg",
                        )
                    )

    if not frames:
        raise VideoValidationError(
            "Could not extract frames from the uploaded video. The file may be corrupted.",
            status_code=400,
        )
    return frames
