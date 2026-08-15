"""Test handle_import_audio (TDD) — import audio overlay vao project.

Chay tu D:\ezmaxsub\app:  py -3.12 check_import_audio.py
Exit 0 = pass, !=0 = fail.
"""
import io
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import threading
import wave

sys.path.insert(0, os.getcwd())

import backend.everai_project as ep
from backend.everai_project import handle_import_audio, load_project, save_project

FFMPEG = os.path.join(os.getcwd(), "tools", "ffmpeg", "ffmpeg.exe")


def make_wav_bytes(seconds=1.0, rate=8000):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        n = int(seconds * rate)
        w.writeframes(b"".join(struct.pack("<h", 16000) for _ in range(n)))
    return buf.getvalue()


def test_basic():
    if not os.path.isfile(FFMPEG):
        print("SKIP test_basic: khong thay", FFMPEG)
        return
    tmp = tempfile.mkdtemp(prefix="importaudio_")
    ep.PROJECTS_DIR = tmp
    proj_dir = os.path.join(tmp, "proj1")
    os.makedirs(proj_dir)
    with open(os.path.join(proj_dir, "project.json"), "w", encoding="utf-8") as f:
        json.dump({"videoPath": os.path.join(tmp, "video.mp4"), "overlays": []}, f)

    wav = make_wav_bytes(1.0)
    r = handle_import_audio(wav, "clip.wav", ffmpeg=FFMPEG)

    assert r.get("ok") is True, r
    assert 0.9 <= r["duration"] <= 1.1, r
    assert os.path.isfile(r["audioPath"]), "dest file thieu"
    with open(os.path.join(proj_dir, "project.json"), encoding="utf-8") as f:
        saved = json.load(f)
    assert len(saved["overlays"]) == 1, saved
    assert saved["overlays"][0]["type"] == "audio"
    assert saved["overlays"][0]["endTime"] == r["duration"]
    print("PASS test_basic")


def test_empty():
    r = handle_import_audio(b"", "x.mp3", ffmpeg=FFMPEG)
    assert r.get("ok") is False and "rỗng" in r.get("error", "").lower(), r
    print("PASS test_empty")


def test_everai_audio_is_standalone_overlay():
    for filename in ("main_fakedevice.py", "main_patched.py"):
        source = Path(__file__).with_name(filename).read_text(encoding="utf-8")
        start = source.index("def _handle_everai_dub(payload):")
        end = source.index("\n\n# ================================================================", start)
        handler = source[start:end]
        assert 'first_seg["audioPath"]' not in handler, filename
        assert '"overlays": completed' in handler, filename
        assert '"startTime": chunk["timelineStart"]' in handler, filename
    print("PASS test_everai_audio_is_standalone_overlay")


def test_everai_audio_uses_unique_file_per_overlay():
    """Regression: repeated EverAI dubs must not overwrite one shared mp3."""
    for filename in ("main_fakedevice.py", "main_patched.py"):
        source = Path(__file__).with_name(filename).read_text(encoding="utf-8")
        start = source.index("def _handle_everai_dub(payload):")
        end = source.index("\n\n# ================================================================", start)
        handler = source[start:end]
        assert 'f"everai_dub_{project_id}.mp3"' not in handler, filename
        assert "unique_everai_audio_path" in handler, filename
    print("PASS test_everai_audio_uses_unique_file_per_overlay")


def test_everai_dub_flushes_project_before_request():
    source = Path(__file__).parent.joinpath("frontend", "everai_dub.js").read_text(encoding="utf-8")
    dub_start = source.index('fetch("/api/everai/dub"')
    prelude = source[max(0, dub_start - 500):dub_start]
    assert "flushBeforeDub" in prelude, "EverAI dub must flush current watermark/overlay state first"
    print("PASS test_everai_dub_flushes_project_before_request")


def test_refresh_timeline_rerenders_audio_layers():
    source = Path(__file__).parent.joinpath("frontend", "assets", "index-DSUG42fe.js").read_text(encoding="utf-8")
    marker = "window.__ezmaxRefreshTimeline=()=>"
    start = source.index(marker)
    body = source[start:start + 220]
    assert "ce()" in body, "timeline refresh must rerender the canonical timeline"
    assert ".tl-imported-audio" not in body, "timeline refresh should not rely on append-only audio DOM"
    print("PASS test_refresh_timeline_rerenders_audio_layers")


def test_preserve_video_state():
    """Regression: audio import must preserve video state and existing overlays."""
    if not os.path.isfile(FFMPEG):
        print("SKIP test_preserve_video_state: khong thay", FFMPEG)
        return
    tmp = tempfile.mkdtemp(prefix="importaudio_")
    ep.PROJECTS_DIR = tmp
    proj_dir = os.path.join(tmp, "proj-video")
    os.makedirs(proj_dir)

    original = {
        "videoPath": r"C:\\media\\edited-source.mp4",
        "segments": [{"id": "seg-1", "startTime": 0, "endTime": 2, "text": "hello"}],
        "videoSegments": [{
            "id": "main_video", "name": "Main Video", "startTime": 0,
            "endTime": 2, "trimStart": 0, "sourceStart": 0, "sourceEnd": 2,
            "x": 0, "y": 0, "width": 337.7, "height": 190,
            "hasBeenTransformed": True,
        }],
        "mainVideoElement": {
            "x": 0, "y": 0, "width": 337.7, "height": 190,
            "startTime": 0, "endTime": 2, "hasBeenTransformed": True,
        },
        "overlays": [{
            "id": "existing-overlay", "type": "blur", "startTime": 0,
            "endTime": 2, "layer": 1,
        }],
    }

    with open(os.path.join(proj_dir, "project.json"), "w", encoding="utf-8") as f:
        json.dump(original, f)

    wav = make_wav_bytes(1.0)
    r = handle_import_audio(wav, "clip.wav", project_id="proj-video", ffmpeg=FFMPEG)
    assert r.get("ok") is True, r

    saved = load_project("proj-video")
    assert saved["videoPath"] == original["videoPath"], "videoPath lost"
    assert saved["videoSegments"] == original["videoSegments"], "videoSegments lost"
    assert saved["mainVideoElement"] == original["mainVideoElement"], "mainVideoElement lost"
    assert saved["segments"] == original["segments"], "segments lost"
    assert saved["overlays"][0] == original["overlays"][0], "existing overlay lost"
    assert len(saved["overlays"]) == 2, f"expected 2 overlays, got {len(saved['overlays'])}"
    assert saved["overlays"][1]["type"] == "audio"
    print("PASS test_preserve_video_state")


def test_save_project_is_valid_json():
    """Atomic write: save_project must always produce valid JSON."""
    tmp = tempfile.mkdtemp(prefix="atomicwrite_")
    ep.PROJECTS_DIR = tmp
    project_dir = os.path.join(tmp, "proj")
    os.makedirs(project_dir)

    first = {"videoPath": "first.mp4", "videoSegments": [], "overlays": []}
    second = {"videoPath": "second.mp4", "videoSegments": [{"id": "main_video"}], "overlays": []}

    save_project("proj", first)
    with open(os.path.join(project_dir, "project.json"), encoding="utf-8") as f:
        assert json.load(f) == first

    save_project("proj", second)
    with open(os.path.join(project_dir, "project.json"), encoding="utf-8") as f:
        assert json.load(f) == second

    print("PASS test_save_project_is_valid_json")


def test_concurrent_imports_keep_both_overlays():
    """Concurrent imports must not lose overlays or video state."""
    if not os.path.isfile(FFMPEG):
        print("SKIP test_concurrent_imports_keep_both_overlays: khong thay", FFMPEG)
        return
    tmp = tempfile.mkdtemp(prefix="importconcurrent_")
    ep.PROJECTS_DIR = tmp
    proj_dir = os.path.join(tmp, "proj-concurrent")
    os.makedirs(proj_dir)

    fixture = {
        "videoPath": r"C:\\media\\test.mp4",
        "videoSegments": [{"id": "main_video"}],
        "mainVideoElement": {"x": 0, "y": 0},
        "segments": [{"id": "seg-1"}],
        "overlays": [{"id": "existing-overlay", "type": "blur"}],
    }
    with open(os.path.join(proj_dir, "project.json"), "w", encoding="utf-8") as f:
        json.dump(fixture, f)

    wav1 = make_wav_bytes(1.0)
    wav2 = make_wav_bytes(0.5)
    results = [None, None]
    barrier = threading.Barrier(2)

    def do_import(idx, audio_bytes):
        barrier.wait()
        results[idx] = handle_import_audio(audio_bytes, f"clip{idx}.wav", project_id="proj-concurrent", ffmpeg=FFMPEG)

    t1 = threading.Thread(target=do_import, args=(0, wav1))
    t2 = threading.Thread(target=do_import, args=(1, wav2))
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    assert results[0].get("ok") is True, results[0]
    assert results[1].get("ok") is True, results[1]
    assert results[0]["audioPath"] != results[1]["audioPath"], "concurrent imports must not share one audio file"

    saved = load_project("proj-concurrent")
    assert saved["videoPath"] == fixture["videoPath"], "videoPath lost"
    assert saved["videoSegments"] == fixture["videoSegments"], "videoSegments lost"
    assert saved["mainVideoElement"] == fixture["mainVideoElement"], "mainVideoElement lost"
    assert saved["segments"] == fixture["segments"], "segments lost"
    assert saved["overlays"][0] == fixture["overlays"][0], "existing overlay lost"
    assert len(saved["overlays"]) == 3, f"expected 3 overlays, got {len(saved['overlays'])}"
    audio_overlays = [o for o in saved["overlays"] if o["type"] == "audio"]
    assert len(audio_overlays) == 2, f"expected 2 audio overlays, got {len(audio_overlays)}"
    print("PASS test_concurrent_imports_keep_both_overlays")


if __name__ == "__main__":
    test_basic()
    test_empty()
    test_everai_audio_is_standalone_overlay()
    test_everai_audio_uses_unique_file_per_overlay()
    test_everai_dub_flushes_project_before_request()
    test_refresh_timeline_rerenders_audio_layers()
    test_preserve_video_state()
    test_save_project_is_valid_json()
    test_concurrent_imports_keep_both_overlays()
    print("ALL TESTS PASSED")
