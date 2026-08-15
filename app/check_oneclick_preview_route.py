"""Regression test for the ASGI fallback of the one-click preview endpoint."""

import asyncio
import importlib
import json
import os
import subprocess
import sys
import tempfile
import types
from unittest import mock
from pathlib import Path


def run_asgi(app, scope, body=b"{}"):
    messages = []
    sent = False

    async def receive():
        nonlocal sent
        if sent:
            return {"type": "http.disconnect"}
        sent = True
        return {"type": "http.request", "body": body, "more_body": False}

    async def send(message):
        messages.append(message)

    asyncio.run(app(scope, receive, send))
    return messages


def test_uvicorn_fallback_handles_preview_request():
    import uvicorn

    captured = {}

    def capture_run(app, *args, **kwargs):
        captured["app"] = app

    uvicorn.run = capture_run
    sys.path.insert(0, __file__.rsplit("\\", 2)[0])
    sys.modules["app_entry"] = types.SimpleNamespace(main=lambda: None)
    module = importlib.import_module("main_patched")
    assert module.main is not sys.modules["app_entry"].main

    async def frozen_app(scope, receive, send):
        await send({"type": "http.response.start", "status": 405, "headers": []})
        await send({"type": "http.response.body", "body": b"Method Not Allowed"})

    uvicorn.run(frozen_app)
    response = run_asgi(
        captured["app"],
        {"type": "http", "method": "POST", "path": "/api/transcript/preview-oneclick-edit", "headers": []},
    )

    assert response[0]["status"] == 400
    assert json.loads(response[1]["body"])["success"] is False


def test_fake_device_entrypoint_registers_preview_route():
    root = os.path.dirname(__file__)
    code = (
        "import sys, types; "
        "sys.path.insert(0, '.'); "
        "sys.modules['app_entry'] = types.SimpleNamespace(main=lambda: None); "
        "import main_fakedevice; "
        "from backend.app import app; "
        "assert any(getattr(r, 'path', None) == '/api/transcript/preview-oneclick-edit' "
        "for r in app.routes); "
        "assert any(getattr(r, 'path', None) == '/api/transcript/preview-metadata' "
        "for r in app.routes)"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=root, capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr or result.stdout


def test_preview_uses_fast_review_encode_settings():
    for filename in ("main_patched.py", "main_fakedevice.py"):
        source = open(os.path.join(os.path.dirname(__file__), filename), encoding="utf-8").read()
        assert "scale=-2:720" in source
        assert '"-preset", "ultrafast"' in source
        assert '"-an"' in source


def test_runtime_preview_source_contract():
    root = Path(__file__).resolve().parent
    export_effects = (root / "frontend" / "export_effects.js").read_text(encoding="utf-8")
    runtime_preview_path = root / "frontend" / "runtime_preview.js"
    runtime_preview = runtime_preview_path.read_text(encoding="utf-8") if runtime_preview_path.exists() else export_effects
    assert "EzMaxRuntimePreview" in export_effects
    assert "preview-oneclick-edit" not in runtime_preview
    assert "requestVideoFrameCallback" in runtime_preview
    assert "previewStartFrame" in runtime_preview
    assert "previewEndFrameExclusive" in runtime_preview
    assert 'frame.style.transform = "scaleX(-1)"' in runtime_preview
    assert 'inset(1px)' in runtime_preview
    assert 'ez:runtime-preview-sync' in runtime_preview
    assert 'createRenderedFallbackPreview' in export_effects


def test_preview_metadata_helper_rejects_missing_input():
    from preview_metadata import probe_preview_metadata

    result = probe_preview_metadata(r"C:\\missing-preview-source.mp4")

    assert result["ok"] is False
    assert isinstance(result["error"], str)


def test_preview_metadata_helper_returns_frame_metrics_from_ffprobe():
    import preview_metadata

    payload = {
        "streams": [{
            "codec_type": "video",
            "avg_frame_rate": "30000/1001",
            "r_frame_rate": "30000/1001",
            "nb_frames": "5",
            "nb_read_frames": "5",
            "duration": "0.166833",
        }],
        "format": {"duration": "0.166833"},
    }
    with tempfile.NamedTemporaryFile(suffix=".mp4") as fixture:
        with mock.patch.object(
            preview_metadata.subprocess,
            "run",
            return_value=types.SimpleNamespace(returncode=0, stdout=json.dumps(payload), stderr=""),
        ):
            result = preview_metadata.probe_preview_metadata(fixture.name)

    assert set(result) == {"ok", "frameRate", "frameCount", "duration", "isVfr"}
    assert result["ok"] is True
    assert result["frameRate"] > 0
    assert result["frameCount"] >= 4
    assert result["duration"] > 0
    assert result["isVfr"] is False


def test_preview_metadata_contract():
    sys.path.insert(0, __file__.rsplit("\\", 2)[0])
    sys.modules.pop("main_patched", None)
    sys.modules["app_entry"] = types.SimpleNamespace(main=lambda: None)
    importlib.import_module("main_patched")
    from backend.app import app

    response = run_asgi(
        app,
        {
            "type": "http",
            "method": "GET",
            "path": "/api/transcript/preview-metadata",
            "query_string": b"path=C%3A%5Ctemp%5Csample.mp4",
            "headers": [],
        },
    )
    try:
        metadata = json.loads(response[1]["body"]) if len(response) > 1 and response[1].get("body") else {}
    except Exception:
        metadata = {}
    assert metadata["ok"] is False
    assert isinstance(metadata["error"], str)


if __name__ == "__main__":
    test_uvicorn_fallback_handles_preview_request()
    test_fake_device_entrypoint_registers_preview_route()
    test_preview_uses_fast_review_encode_settings()
    test_runtime_preview_source_contract()
    test_preview_metadata_helper_rejects_missing_input()
    test_preview_metadata_helper_returns_frame_metrics_from_ffprobe()
    test_preview_metadata_contract()
    print("ONECLICK_PREVIEW_ROUTE_TEST_OK")
