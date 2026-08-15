"""Lightweight, read-only media metadata probing for preview playback."""

import json
import os
import re
import subprocess
import threading


_APP_DIR = os.path.dirname(os.path.abspath(__file__))
_FFMPEG_DIR = os.path.join(_APP_DIR, "tools", "ffmpeg")
_FFPROBE_PATH = os.path.join(_FFMPEG_DIR, "ffprobe.exe")
_FFMPEG_PATH = os.path.join(_FFMPEG_DIR, "ffmpeg.exe")
_CACHE_LIMIT = 64
_CACHE = {}
_CACHE_LOCK = threading.Lock()


def _error(message):
    return {"ok": False, "error": str(message)}


def _fraction(value):
    text = str(value or "").strip()
    if not text or text in {"0/0", "N/A"}:
        return 0.0
    try:
        if "/" in text:
            numerator, denominator = text.split("/", 1)
            denominator_value = float(denominator)
            return float(numerator) / denominator_value if denominator_value else 0.0
        return float(text)
    except (TypeError, ValueError, ZeroDivisionError):
        return 0.0


def _number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _frame_count(stream, duration, frame_rate):
    for key in ("nb_frames",):
        value = _number(stream.get(key))
        if value > 0:
            return int(round(value))
    return max(0, int(round(duration * frame_rate)))


def _probe_with_ffprobe(source_path):
    command = [
        _FFPROBE_PATH,
        "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=avg_frame_rate,r_frame_rate,nb_frames,duration:format=duration",
        "-of", "json",
        source_path,
    ]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=15, encoding="utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError) as error:
        return _error("ffprobe failed: %s" % error)
    if result.returncode != 0:
        return _error((result.stderr or "ffprobe could not read the media").strip()[-500:])
    try:
        payload = json.loads(result.stdout or "{}")
        stream = (payload.get("streams") or [])[0]
    except (ValueError, IndexError, TypeError):
        return _error("ffprobe returned invalid video metadata")

    average_rate = _fraction(stream.get("avg_frame_rate"))
    real_rate = _fraction(stream.get("r_frame_rate"))
    frame_rate = average_rate or real_rate
    duration = _number(stream.get("duration")) or _number((payload.get("format") or {}).get("duration"))
    frame_count = _frame_count(stream, duration, frame_rate)
    if frame_rate <= 0 or duration <= 0:
        return _error("ffprobe did not return usable video timing")
    if frame_count <= 0:
        frame_count = max(1, int(round(duration * frame_rate)))
    is_vfr = bool(average_rate and real_rate and abs(average_rate - real_rate) > 0.001)
    return {"ok": True, "frameRate": float(frame_rate), "frameCount": int(frame_count), "duration": float(duration), "isVfr": is_vfr}


def _parse_duration(value):
    parts = value.split(":")
    if len(parts) != 3:
        return 0.0
    try:
        return float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])
    except ValueError:
        return 0.0


def _probe_with_ffmpeg(source_path):
    command = [_FFMPEG_PATH, "-hide_banner", "-i", source_path]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=10, encoding="utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError) as error:
        return _error("ffmpeg failed: %s" % error)

    output = "%s\n%s" % (result.stdout or "", result.stderr or "")
    duration_match = re.search(r"Duration:\s*(\d{2}:\d{2}:\d+(?:\.\d+)?)", output)
    rate_match = re.search(r"(\d+(?:\.\d+)?)\s+fps(?:,\s*(\d+(?:\.\d+)?)\s+tbr)?", output)
    duration = _parse_duration(duration_match.group(1)) if duration_match else 0.0
    frame_rate = _number(rate_match.group(1)) if rate_match else 0.0
    frame_count = max(0, int(round(duration * frame_rate)))
    if frame_rate <= 0 or duration <= 0 or frame_count <= 0:
        return _error((result.stderr or "ffmpeg could not read the media").strip()[-500:])
    tbr = _number(rate_match.group(2)) if rate_match and rate_match.group(2) else 0.0
    is_vfr = bool(" vfr" in output.lower() or (tbr and abs(frame_rate - tbr) > 0.001))
    return {"ok": True, "frameRate": float(frame_rate), "frameCount": int(frame_count), "duration": float(duration), "isVfr": is_vfr}


def _cache_result(cache_key, result):
    with _CACHE_LOCK:
        if len(_CACHE) >= _CACHE_LIMIT and cache_key not in _CACHE:
            _CACHE.pop(next(iter(_CACHE)))
        _CACHE[cache_key] = dict(result)


def probe_preview_metadata(source_path: str) -> dict:
    """Return playback timing metadata without rendering or encoding media."""
    if not isinstance(source_path, str) or not source_path.strip():
        return _error("A local media path is required")

    absolute_path = os.path.abspath(os.path.expanduser(source_path.strip()))
    if not os.path.isfile(absolute_path):
        return _error("Media file was not found")
    try:
        stat = os.stat(absolute_path)
    except OSError as error:
        return _error("Unable to inspect media file: %s" % error)

    cache_key = (absolute_path, stat.st_size, stat.st_mtime_ns)
    with _CACHE_LOCK:
        cached = _CACHE.get(cache_key)
    if cached is not None:
        return dict(cached)

    if os.path.isfile(_FFPROBE_PATH):
        result = _probe_with_ffprobe(absolute_path)
    elif os.path.isfile(_FFMPEG_PATH):
        result = _probe_with_ffmpeg(absolute_path)
    else:
        result = _error("Bundled ffprobe.exe and ffmpeg.exe are unavailable")
    _cache_result(cache_key, result)
    return dict(result)
