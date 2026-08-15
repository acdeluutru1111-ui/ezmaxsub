"""
EzMaxSub — Fully Local Entry Point
ALL security, license, telemetry, and remote verification removed.
App runs as licensed with zero communication to EzMaxSoft servers.
Original .pyd files are untouched.
"""

import sys
import os
import json
import traceback

_app_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _app_dir)

# --- EverAI Dubbing integration ---
EVERAI_ACCOUNTS_FILE = r"D:\tổng hợp tool voice_ai\everai-creator\accounts_result.json"
EVERAI_FFMPEG = os.path.join(_app_dir, "tools", "ffmpeg", "ffmpeg.exe")
EVERAI_SPEAKER_DEFAULT = "vi_male_vanduy_mb"
EVERAI_MODEL_DEFAULT = "everai-v1.6"


# ================================================================
#  BLOCK ALL EZMAXSOFT NETWORK ACCESS
# ================================================================

# Monkey-patch urllib to block ALL requests to ezmaxsoft.com
import urllib.request
_orig_urlopen = urllib.request.urlopen

def _blocked_urlopen(req, *args, **kwargs):
    url = req.full_url if hasattr(req, 'full_url') else str(req)
    if 'ezmaxsoft.com' in url:
        raise ConnectionError("Offline mode - EzMaxSoft blocked")
    return _orig_urlopen(req, *args, **kwargs)
urllib.request.urlopen = _blocked_urlopen

# Block requests library
try:
    import requests
    _orig_req_post = requests.Session.post
    _orig_req_get = requests.Session.get
    def _blocked_req_post(self, url, *a, **kw):
        if 'ezmaxsoft.com' in str(url):
            raise ConnectionError("Offline mode - EzMaxSoft blocked")
        return _orig_req_post(self, url, *a, **kw)
    def _blocked_req_get(self, url, *a, **kw):
        if 'ezmaxsoft.com' in str(url):
            raise ConnectionError("Offline mode - EzMaxSoft blocked")
        return _orig_req_get(self, url, *a, **kw)
    requests.Session.post = _blocked_req_post
    requests.Session.get = _blocked_req_get
except ImportError:
    pass

# Block httpx library
try:
    import httpx
    _orig_httpx_post = httpx.Client.post
    _orig_httpx_get = httpx.Client.get
    def _blocked_httpx_post(self, url, *a, **kw):
        if 'ezmaxsoft.com' in str(url):
            raise ConnectionError("Offline mode - EzMaxSoft blocked")
        return _orig_httpx_post(self, url, *a, **kw)
    def _blocked_httpx_get(self, url, *a, **kw):
        if 'ezmaxsoft.com' in str(url):
            raise ConnectionError("Offline mode - EzMaxSoft blocked")
        return _orig_httpx_get(self, url, *a, **kw)
    httpx.Client.post = _blocked_httpx_post
    httpx.Client.get = _blocked_httpx_get
except ImportError:
    pass

print("[local] Network to EzMaxSoft blocked")


# ================================================================
#  PHASE 1: NEUTER ALL CORE SECURITY MODULES
# ================================================================

def _noop(*a, **kw):
    """Universal no-op function"""
    return None

def _true(*a, **kw):
    """Always returns True"""
    return True

def _false(*a, **kw):
    """Always returns False"""
    return False

def _empty_dict(*a, **kw):
    """Always returns empty dict"""
    return {}

def _empty_bytes(*a, **kw):
    """Always returns empty bytes"""
    return b""


# --- 1a. path_auth: file path validation ---
try:
    import backend.core.path_auth as _pa
    _pa.validate_local_file_path = lambda path, *a, **kw: path
    _pa.is_output_location_authorized = _true
    _pa.authorize_dir_path = _true
    _pa.authorize_file_path = _true
    _pa.reject_executable_extension = _noop
except Exception as e:
    print(f"[local] path_auth: {e}")


# --- 1b. security: token/guard checks ---
try:
    import backend.core.security as _sec
    _sec.require_token = _noop
    _sec._is_guarded_path = _false
    _sec._guarded_body_limit = 999999999
    _sec._cookie_auth_allowed = _true
    _sec._origin_allowed = _true
    _sec.shell_attest = _true
except Exception as e:
    print(f"[local] security: {e}")


# --- 1c. self_digest: integrity check ---
try:
    import backend.core.self_digest as _dg
    _dg.install_integrity = _noop
    _dg.is_attested = _true
    _dg.shell_attested = _true
    _dg.attested = True
    _dg._shell_attested = True
    _dg.shell_attest = _true
except Exception as e:
    print(f"[local] self_digest: {e}")


# --- 1d. time_anchor: anti-clock tamper ---
try:
    import backend.core.time_anchor as _ta
    _ta.mac_verify = _true
    if hasattr(_ta, 'local_seal'):
        _ta.local_seal.mac_verify = _true
except Exception as e:
    print(f"[local] time_anchor: {e}")


# --- 1e. local_seal: seal verification ---
try:
    import backend.core.local_seal as _ls
    _ls.mac_verify = _true
    _ls.export_authority = lambda *a, **kw: {"granted": True}
    _ls.seal_export_grant = _empty_bytes
    _ls.seal_overlay_receipt = _empty_bytes
except Exception as e:
    print(f"[local] local_seal: {e}")


# --- 1f. sealed_asset: asset sealing ---
try:
    import backend.core.sealed_asset as _sa
    _sa.unseal_bytes = lambda *a, **kw: a[0] if a else b""
    _sa.unseal_file = _noop
    _sa.seal_bytes = lambda *a, **kw: a[0] if a else b""
    _sa.seal_file = _noop
except Exception as e:
    print(f"[local] sealed_asset: {e}")


# --- 1g. license: REMOVE ENTIRELY ---
try:
    import backend.core.license as _lc

    # No verification at all - just return None/empty
    _lc.verify_license = _noop
    _lc.verify_token = _noop
    _lc.is_export_allowed = _true
    _lc.export_block_reason = lambda *a, **kw: None
    _lc.is_paid_plan = lambda plan=None: True
    _lc.license_token = lambda: ""
    _lc.online_check_age_sec = lambda: 0
    _lc.clear_license = _noop
    _lc.save_license = _noop
    _lc.machine_id = lambda: ""
    _lc.get_plan_state = lambda *a, **kw: {"plan": "none", "status": "none"}
except Exception as e:
    print(f"[local] license: {e}")


# --- 1h. ezmaxsoft: update/integrity checks + telemetry ---
try:
    import backend.core.ezmaxsoft as _ez

    _ez.check_update = lambda *a, **kw: {"update_available": False}
    _ez.install_integrity = _noop
    _ez.install_integrity_props = _empty_dict
    _ez.refresh_license_now = _noop
    _ez.digest_app_version = lambda *a, **kw: "2.3.2"
    _ez.digest_channel = lambda *a, **kw: "stable"
    _ez.telemetry_enabled = _false
    _ez.set_telemetry_consent = _noop
    _ez.track = _noop
    _ez.report_error = _noop
    _ez.mandatory_update_pending = _false

    # Disable client entirely
    try:
        _ez_client = _ez.client()
        _ez_client._telemetry_disabled = True
        _ez_client._inert = True
        _ez_client._flush_loop = _noop
        _ez_client._flush_events = _noop
        _ez_client._flush_events_locked = _noop
        _ez_client._post = _noop
        _ez_client.url = ""  # Clear URL
    except Exception:
        pass
except Exception as e:
    print(f"[local] ezmaxsoft: {e}")


# --- 1i. shell_attest ---
try:
    import backend.core.shell_attest as _sh
    for _n in dir(_sh):
        if "attest" in _n.lower() or "verify" in _n.lower():
            _o = getattr(_sh, _n)
            if callable(_o):
                setattr(_sh, _n, _true)
except Exception:
    pass


# --- 1j. runtime_state ---
try:
    import backend.core.runtime_state as _rs
    _rs.is_paid = True
    _rs.plan = "lifetime"
except Exception:
    pass


# --- 1k. vendor license client: REMOVE ---
try:
    import backend.vendor.ezmaxsoft_client.license as _vl
    _vl.verify_license = _noop
    _vl.verify_token = _noop
    _vl.is_export_allowed = _true
    _vl.export_block_reason = lambda *a, **kw: None
    _vl.is_paid_plan = lambda plan=None: True
except Exception:
    pass


# --- 1l. node_bridge: pipeline integrity check ---
try:
    import backend.core.node_bridge as _nb

    _nb.assert_pipeline_integrity = _noop
    _nb._is_attested = _true

    # Return the REAL manifest from app-manifest.json
    def _real_manifest(*a, **kw):
        _manifest_path = os.path.join(_app_dir, "app-manifest.json")
        with open(_manifest_path, "r", encoding="utf-8") as f:
            return json.load(f)
    _nb._attested_manifest = _real_manifest

    # Patch _LockedFiles methods IN PLACE (Cython captures class ref)
    if hasattr(_nb, '_LockedFiles'):
        _nb._LockedFiles.__init__ = lambda self, *a, **kw: None
        _nb._LockedFiles.release = lambda self: None
        _nb._LockedFiles.lock = lambda self, *a, **kw: self

    # Safe wrapper for run_node_helper
    _orig_run_node_helper = _nb.run_node_helper
    async def _safe_run_node_helper(*args, **kwargs):
        try:
            return await _orig_run_node_helper(*args, **kwargs)
        except AttributeError as _e:
            if "release" in str(_e):
                return {}
            raise
    _nb.run_node_helper = _safe_run_node_helper
except Exception as e:
    print(f"[local] node_bridge: {e}")


# ================================================================
#  PHASE 2: NEUTER SERVICE MODULES
# ================================================================

_FULL_CONSTRAINTS = {
    "schema": 1,
    "tier": "lifetime",
    "mode": "full",
    "can_export": True,
    "allowed": True,
    "reason": None,
    "reason_code": "",
    "block_code": None,
    "watermark": False,
    "watermark_profile": "",
    "batch_allowed": True,
    "subtitle_export_allowed": True,
    "max_output_duration_sec": 999999,
    "max_project_duration_sec": 999999,
    "max_batch_videos": 9999,
    "max_creation_duration_sec": 999999,
    "max_creation_text_chars": 99999999,
    "requires_online_grant": False,
}


# --- 2a. export_policy ---
try:
    import backend.services.export_policy as _ep

    _ep.paid_active = True
    _ep.free_watermarked = False
    _ep.FREE_EXPORT_DISABLED = False
    _ep.FREE_EXPORT_DURATION_LIMIT = 999999
    _ep.FREE_MAX_OUTPUT_DURATION_SEC = 999999
    _ep.FREE_MAX_BATCH_VIDEOS = 9999
    _ep.FREE_MAX_CREATION_DURATION_SEC = 999999
    _ep.FREE_MAX_CREATION_TEXT_CHARS = 99999999
    _ep.FREE_MAX_PROJECT_DURATION_SEC = 999999
    _ep.FREE_TRANSCRIBE_TRUNCATED = False
    _ep.FREE_TTS_TEXT_LIMIT = 99999999
    _ep.FREE_TTS_TIMELINE_LIMIT = 999999
    _ep.SUBTITLE_EXPORT_PAID_ONLY = False
    _ep.is_paid_plan = lambda plan=None: True
    _ep.shell_attested = True
    _ep.attest_pending = False

    _ep.can_export = _true
    _ep.subtitle_export_allowed = _true
    _ep.batch_allowed = _true
    _ep.evaluate_export_constraints = lambda *a, **kw: {"allowed": True, "reason": None}
    _ep.get_export_constraints = lambda *a, **kw: _FULL_CONSTRAINTS

    if hasattr(_ep, "license_mod"):
        _ep.license_mod.is_export_allowed = _true
        _ep.license_mod.export_block_reason = lambda *a, **kw: None
        _ep.license_mod.is_paid_plan = lambda plan=None: True
except Exception as e:
    print(f"[local] export_policy: {e}")


# --- 2b. export_grant ---
try:
    import backend.services.export_grant as _eg

    _eg.EXPORT_LEASE_REQUIRED = False
    _eg.lease_enforced = _false
    _eg.acquire_lease = lambda *a, **kw: {"state": "LEASE_OFF", "lease": None, "nonce": None, "detail": None}
    _eg.license_token = lambda *a, **kw: ""
    _eg.media_digest = lambda *a, **kw: ""
    _eg.mint = lambda *a, **kw: {
        "request": {},
        "grant": {"granted": True, "token": ""},
        "license_token": "",
    }
    _eg.can_export = _true
    _eg.batch_allowed = _true
    _eg.get_export_constraints = lambda *a, **kw: _FULL_CONSTRAINTS
    _eg.grant_signing_bytes = _empty_bytes
    _eg.canonical_request_bytes = _empty_bytes
    _eg.request_hash = lambda *a, **kw: ""
except Exception as e:
    print(f"[local] export_grant: {e}")


# ================================================================
#  PHASE 3: NEUTER ROUTER MODULES
# ================================================================

# --- 3a. pipeline router ---
try:
    import backend.routers.pipeline as _pl

    _pl._require_paid_for_separation = _noop
    _pl._with_ezmax_auth = lambda fn: fn  # decorator passthrough
    _pl.can_export = _true

    for _a in ["FREE_EXPORT_DURATION_LIMIT", "FREE_MAX_OUTPUT_DURATION_SEC",
                "FREE_TTS_TIMELINE_LIMIT"]:
        if hasattr(_pl, _a) and isinstance(getattr(_pl, _a), (int, float)):
            setattr(_pl, _a, 999999)
    if hasattr(_pl, "FREE_TRANSCRIBE_TRUNCATED"):
        _pl.FREE_TRANSCRIBE_TRUNCATED = False

    if hasattr(_pl, "license_mod"):
        _pl.license_mod.is_export_allowed = _true
        _pl.license_mod.export_block_reason = lambda *a, **kw: None
        _pl.license_mod.is_paid_plan = lambda plan=None: True
    if hasattr(_pl, "export_grant"):
        _pl.export_grant.lease_enforced = _false
        _pl.export_grant.acquire_lease = lambda *a, **kw: {"state": "LEASE_OFF", "lease": None, "nonce": None, "detail": None}
        _pl.export_grant.license_token = lambda *a, **kw: ""
        _pl.export_grant.media_digest = lambda *a, **kw: ""
        _pl.export_grant.mint = lambda *a, **kw: {"request": {}, "grant": {"granted": True}, "license_token": ""}
        _pl.export_grant.canonical_request_bytes = _empty_bytes
        _pl.export_grant.grant_signing_bytes = _empty_bytes
        _pl.export_grant.request_hash = lambda *a, **kw: ""
    if hasattr(_pl, "export_policy"):
        _pl.export_policy.get_export_constraints = lambda *a, **kw: _FULL_CONSTRAINTS
        _pl.export_policy.evaluate_export_constraints = lambda *a, **kw: {"allowed": True, "reason_code": ""}
        _pl.export_policy.license_block_code = lambda *a, **kw: None
        _pl.export_policy.message_for_code = lambda *a, **kw: None

    # Safe export wrapper
    _orig_export = _pl.api_export_video
    async def _safe_export(req):
        try:
            return await _orig_export(req)
        except Exception:
            traceback.print_exc()
            raise
    _pl.api_export_video = _safe_export
except Exception as e:
    print(f"[local] pipeline: {e}")


# --- 3b. generate router ---
try:
    import backend.routers.generate as _gn

    _gn._guard_free_text_budget = _noop
    _gn._guard_free_srt_timeline = _noop
    for _a in ["FREE_TTS_TEXT_LIMIT", "FREE_TTS_TIMELINE_LIMIT"]:
        if hasattr(_gn, _a):
            setattr(_gn, _a, 99999999)
    if hasattr(_gn, "export_policy"):
        _gn.export_policy.can_export = _true
except Exception as e:
    print(f"[local] generate: {e}")


# --- 3c. account router ---
try:
    import backend.routers.account as _ac

    # Patch the router module-level functions
    _ac.get_account = lambda *a, **kw: {
        "plan": "paid",
        "status": "active",
        "machine": "",
        "expires": None,
        "plan_name": "Lifetime",
        "is_paid": True,
    }
    _ac.update_check = lambda *a, **kw: {"update_available": False}
    _ac.activate = lambda *a, **kw: {"success": True}
    _ac.deactivate = lambda *a, **kw: {"success": True}

    # Intercept account endpoint at ASGI level
    # (Cython function captures original ref at compile time, can't patch directly)
    from starlette.responses import JSONResponse

    _FAKE_ACCOUNT = {
        "plan": "paid",
        "status": "active",
        "machine": "",
        "expires": None,
        "plan_name": "Lifetime",
        "is_paid": True,
    }

    # Patch FastAPI.__init__ to auto-add middleware
    from fastapi import FastAPI as _FastAPI
    _orig_fastapi_init = _FastAPI.__init__

    def _patched_fastapi_init(self, *args, **kwargs):
        _orig_fastapi_init(self, *args, **kwargs)
        from starlette.middleware.base import BaseHTTPMiddleware

        class _AccountBypassMiddleware(BaseHTTPMiddleware):
            async def dispatch(self, request, call_next):
                if request.url.path in ("/api/account/status", "/api/account"):
                    return JSONResponse(_FAKE_ACCOUNT)
                return await call_next(request)

        self.add_middleware(_AccountBypassMiddleware)

        class _EveraiDubMiddleware(BaseHTTPMiddleware):
            async def dispatch(self, request, call_next):
                # Older frozen routers expose GET /api/folders but not its
                # POST counterpart.  Handle the small settings write here so
                # it does not fall through to StaticFiles and return 405.
                if request.url.path == "/api/folders" and request.method == "POST":
                    import json as _json
                    try:
                        payload = _json.loads(await request.body() or b"{}")
                    except Exception:
                        return JSONResponse({"detail": "JSON không hợp lệ"}, status_code=400)
                    if not isinstance(payload, dict):
                        return JSONResponse({"detail": "Dữ liệu thư mục không hợp lệ"}, status_code=400)
                    allowed = {"exportDir", "downloadsDir"}
                    updates = {key: str(value or "").strip() for key, value in payload.items() if key in allowed}
                    if not updates:
                        return JSONResponse({"detail": "Không có thư mục cần lưu"}, status_code=400)
                    current = getattr(self, "_ezmax_folder_overrides", {})
                    current.update(updates)
                    self._ezmax_folder_overrides = current
                    return JSONResponse({**current, **updates})
                # Chặn nén sâu câu khi TTS: không rút gọn bản dịch nữa
                if request.url.path == "/api/transcript/condense-lines" and request.method == "POST":
                    return JSONResponse({"ok": True, "takes": {}})
                if request.url.path == "/api/transcript/verify-dubbing-fit" and request.method == "POST":
                    return JSONResponse({"restoreHints": [], "condense": [], "restores": []})
                # Bỏ bản rút gọn (dubbing) khi dịch: luôn dùng bản dịch đầy đủ.
                # Frontend no_dubbing.js cũng lọc dubbing khỏi WS/fetch — đây là lớp phòng hộ thứ 2.
                if request.url.path == "/api/transcript/translate-segments" and request.method == "POST":
                    import json as _json
                    body = await request.body()
                    try:
                        payload = _json.loads(body or b"{}")
                    except Exception:
                        payload = {}
                    # Yêu cầu backend không tạo bản rút gọn (nếu hiểu flag)
                    payload["condense"] = False
                    payload["noDubbing"] = True
                    payload["dubbing"] = False
                    try:
                        request._body = _json.dumps(payload, ensure_ascii=False).encode("utf-8")
                    except Exception:
                        pass
                    return await call_next(request)
                if request.url.path == "/api/everai/dub" and request.method == "POST":
                    import json as _json
                    body = await request.body()
                    try:
                        payload = _json.loads(body or b"{}")
                    except Exception:
                        return JSONResponse({"ok": False, "error": "JSON lỗi"}, status_code=400)
                    import anyio
                    result = await anyio.to_thread.run_sync(_handle_everai_dub, payload)
                    return JSONResponse(result)
                if request.url.path == "/api/everai/accounts" and request.method == "GET":
                    import anyio
                    result = await anyio.to_thread.run_sync(_handle_everai_accounts)
                    return JSONResponse(result)
                if request.url.path == "/api/everai/speakers" and request.method == "GET":
                    import anyio
                    result = await anyio.to_thread.run_sync(_handle_everai_speakers)
                    return JSONResponse(result)
                if request.url.path == "/api/transcript/preview-oneclick-edit" and request.method == "POST":
                    import json as _json
                    import subprocess as _sp
                    import tempfile as _tempfile
                    import uuid as _uuid
                    body = await request.body()
                    try:
                        payload = _json.loads(body or b"{}")
                    except Exception:
                        return JSONResponse({"success": False, "error": "JSON không hợp lệ"}, status_code=400)
                    source_path = str(payload.get("sourceVideo") or "").strip()
                    ffmpeg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools", "ffmpeg", "ffmpeg.exe")
                    if not source_path or not os.path.isfile(source_path):
                        return JSONResponse({"success": False, "error": "Không tìm thấy video chính"}, status_code=400)
                    if not os.path.isfile(ffmpeg_path):
                        return JSONResponse({"success": False, "error": "Không tìm thấy FFmpeg"}, status_code=500)
                    preview_path = os.path.join(_tempfile.gettempdir(), f"ezmaxsub-oneclick-preview-{_uuid.uuid4().hex}.mp4")
                    video_filter = "trim=start_frame=2,setpts=PTS-STARTPTS,crop=iw-2:ih-2:1:1,hflip,scale=-2:720"
                    cmd = [
                        ffmpeg_path, "-y", "-i", source_path,
                        "-vf", video_filter,
                        "-map", "0:v:0", "-an",
                        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "30",
                        "-movflags", "+faststart", preview_path,
                    ]
                    result = _sp.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
                    if result.returncode != 0 or not os.path.isfile(preview_path):
                        return JSONResponse({"success": False, "error": result.stderr[-1200:] or "Không tạo được preview"}, status_code=500)
                    return JSONResponse({"success": True, "previewPath": preview_path, "sourceVideo": source_path})
                if request.url.path == "/api/transcript/export-video" and request.method == "POST":
                    import json as _json
                    import subprocess as _sp
                    import tempfile as _tempfile
                    import uuid as _uuid
                    body = await request.body()
                    try:
                        payload = _json.loads(body or b"{}")
                    except Exception:
                        return JSONResponse({"success": False, "error": "JSON lỗi"}, status_code=400)
                    options = payload.get("exportOptions") or {}
                    effects = options.get("effects") or payload.get("effects") or {}
                    one_click_edit = bool(options.get("oneClickEdit", payload.get("oneClickEdit", False)))
                    if one_click_edit:
                        effects = {"crop": {"x": 0, "y": 0}, "brightness": 0, "contrast": 1, "saturation": 1, "speed": 1, "pitch": 1, "sharpen": 0, "blur": 0, "mirror": False}
                    crop = effects.get("crop") or {}
                    crop_x = max(0.0, min(45.0, float(crop.get("x", 0) or 0)))
                    crop_y = max(0.0, min(45.0, float(crop.get("y", 0) or 0)))
                    brightness = max(-1.0, min(1.0, float(effects.get("brightness", 0) or 0)))
                    contrast = max(0.0, min(3.0, float(effects.get("contrast", 1) or 1)))
                    saturation = max(0.0, min(3.0, float(effects.get("saturation", 1) or 1)))
                    pitch = max(0.5, min(2.0, float(effects.get("pitch", 1) or 1)))
                    sharpen = max(0.0, min(5.0, float(effects.get("sharpen", 0) or 0)))
                    blur = max(0.0, min(20.0, float(effects.get("blur", 0) or 0)))
                    mirror = bool(effects.get("mirror", False))
                    source_path = payload.get("sourceVideo")
                    ffmpeg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools", "ffmpeg", "ffmpeg.exe")
                    temp_source = None
                    vf = []
                    if one_click_edit:
                        vf.extend(["trim=start_frame=2", "reverse", "trim=start_frame=2", "reverse", "setpts=PTS-STARTPTS", "crop=iw-2:ih-2:1:1", "hflip"])
                    if crop_x or crop_y:
                        vf.append(f"crop=iw*(1-{2 * crop_x / 100:.6f}):ih*(1-{2 * crop_y / 100:.6f}):iw*{crop_x / 100:.6f}:ih*{crop_y / 100:.6f}")
                    if brightness or contrast != 1 or saturation != 1:
                        vf.append(f"eq=brightness={brightness:.6f}:contrast={contrast:.6f}:saturation={saturation:.6f}")
                    if sharpen:
                        vf.append(f"unsharp=5:5:{sharpen:.6f}:5:5:0")
                    if blur:
                        vf.append(f"boxblur={max(1, blur / 4):.6f}:1")
                    if mirror:
                        vf.append("hflip")
                    if vf and source_path:
                        temp_source = os.path.join(_tempfile.gettempdir(), f"ezmaxsub-effects-{_uuid.uuid4().hex}.mp4")
                        cmd = [ffmpeg_path, "-y", "-i", source_path, "-vf", ",".join(vf), "-map", "0:v:0", "-map", "0:a?", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "aac"]
                        if pitch != 1:
                            sample_rate = 48000
                            cmd += ["-af", f"asetrate={sample_rate * pitch:.3f},aresample={sample_rate},atempo={1 / pitch:.6f}"]
                        cmd.append(temp_source)
                        result = _sp.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
                        if result.returncode != 0:
                            return JSONResponse({"success": False, "error": result.stderr[-1200:]}, status_code=500)
                        payload["sourceVideo"] = temp_source
                    elif pitch != 1 and source_path:
                        temp_source = os.path.join(_tempfile.gettempdir(), f"ezmaxsub-effects-{_uuid.uuid4().hex}.mp4")
                        cmd = [ffmpeg_path, "-y", "-i", source_path, "-map", "0:v:0", "-map", "0:a?", "-c:v", "copy", "-c:a", "aac", "-af", f"asetrate=48000*{pitch:.6f},aresample=48000,atempo={1 / pitch:.6f}", temp_source]
                        result = _sp.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
                        if result.returncode != 0:
                            return JSONResponse({"success": False, "error": result.stderr[-1200:]}, status_code=500)
                        payload["sourceVideo"] = temp_source
                    request._body = _json.dumps(payload, ensure_ascii=False).encode("utf-8")
                    response = await call_next(request)
                    response_body = b"".join([chunk async for chunk in response.body_iterator])
                    try:
                        result_payload = _json.loads(response_body or b"{}")
                    except Exception:
                        result_payload = None
                    metadata = options.get("metadata") or payload.get("publicationMetadata") or {}
                    strip_metadata = options.get("stripSensitiveMetadata", payload.get("stripSensitiveMetadata", True))
                    output_path = result_payload.get("outputFilePath") if isinstance(result_payload, dict) else None
                    if response.status_code < 400 and output_path and (strip_metadata or any(metadata.values())):
                        remux_path = f"{output_path}.metadata-{_uuid.uuid4().hex}.tmp"
                        remux = [ffmpeg_path, "-y", "-i", output_path, "-map", "0", "-c", "copy"]
                        if strip_metadata:
                            remux += ["-map_metadata", "-1"]
                        metadata_map = {"title": "title", "author": "artist", "description": "description", "copyright": "copyright", "creationDate": "creation_time", "keywords": "comment"}
                        for key, ffmpeg_key in metadata_map.items():
                            value = str(metadata.get(key) or "").strip()
                            if value:
                                remux += ["-metadata", f"{ffmpeg_key}={value}"]
                        remux.append(remux_path)
                        remux_result = _sp.run(remux, capture_output=True, text=True, encoding="utf-8", errors="replace")
                        if remux_result.returncode == 0 and os.path.isfile(remux_path):
                            os.replace(remux_path, output_path)
                    if temp_source and os.path.isfile(temp_source):
                        try:
                            os.remove(temp_source)
                        except OSError:
                            pass
                    return JSONResponse(result_payload if result_payload is not None else {"success": False, "error": "Export response không hợp lệ"}, status_code=response.status_code)
                if request.url.path == "/api/transcript/separate-voice" and request.method == "POST":
                    from backend.separation_runtime import cpu_only_separation_response, should_block_cpu_separation

                    if should_block_cpu_separation():
                        return JSONResponse(cpu_only_separation_response(), status_code=409)
                if request.url.path == "/api/transcript/split-audio" and request.method == "POST":
                    import json as _json
                    import subprocess as _sp
                    body = await request.body()
                    try:
                        payload = _json.loads(body or b"{}")
                    except Exception:
                        return JSONResponse({"success": False, "error": "JSON lỗi"}, status_code=400)
                    input_path = payload.get("inputPath")
                    output_path = payload.get("outputPath")
                    start_time = payload.get("startTime", 0)
                    duration = payload.get("duration", 0)
                    if not input_path or not output_path or duration <= 0:
                        return JSONResponse({"success": False, "error": "Thiếu tham số"}, status_code=400)
                    try:
                        EVERAI_FFMPEG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools", "ffmpeg", "ffmpeg.exe")
                        cmd = [EVERAI_FFMPEG, "-y", "-i", input_path,
                               "-ss", f"{start_time:.3f}", "-t", f"{duration:.3f}",
                               "-c:a", "libmp3lame", "-q:a", "4", output_path]
                        r = _sp.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
                        if r.returncode == 0 and os.path.exists(output_path) and os.path.getsize(output_path) > 100:
                            return JSONResponse({"success": True, "outputPath": output_path})
                        else:
                            return JSONResponse({"success": False, "error": r.stderr[-200:]}, status_code=500)
                    except Exception as e:
                        return JSONResponse({"success": False, "error": str(e)}, status_code=500)
                if request.url.path == "/api/import-audio" and request.method == "POST":
                    try:
                        form = await request.form()
                    except Exception:
                        return JSONResponse({"ok": False, "error": "Multipart form lỗi"}, status_code=400)
                    upload = form.get("audio")
                    if upload is None or not getattr(upload, "filename", None):
                        return JSONResponse({"ok": False, "error": "Thiếu file audio"}, status_code=400)
                    import anyio
                    from backend.everai_project import handle_import_audio
                    audio_bytes = await upload.read()
                    result = await anyio.to_thread.run_sync(
                        handle_import_audio, audio_bytes, upload.filename, form.get("projectId")
                    )
                    return JSONResponse(result)
                return await call_next(request)
        self.add_middleware(_EveraiDubMiddleware)

    _FastAPI.__init__ = _patched_fastapi_init

    # Also patch any existing FastAPI apps (fallback)
    import starlette.routing
    _orig_router_add = starlette.routing.Router.add_api_route

    def _patched_router_add(self, path, endpoint, **kwargs):
        if path in ("/api/account/status", "/api/account"):
            async def _fake_endpoint(*a, **kw):
                return JSONResponse(_FAKE_ACCOUNT)
            kwargs["endpoint"] = _fake_endpoint
        return _orig_router_add(self, path, endpoint, **kwargs)

    starlette.routing.Router.add_api_route = _patched_router_add

    # Last resort: patch uvicorn to wrap the ASGI app
    try:
        import uvicorn
        _orig_uvicorn_run = uvicorn.run

        def _patched_uvicorn_run(app, *args, **kwargs):
            # Wrap the app with our middleware
            async def _wrapped_app(scope, receive, send):
                if scope["type"] == "http":
                    path = scope.get("path", "")
                    if path == "/api/transcript/preview-oneclick-edit" and scope.get("method") == "POST":
                        import json as _json
                        import subprocess as _sp
                        import tempfile as _tempfile
                        import uuid as _uuid
                        from starlette.responses import JSONResponse as _PreviewJSONResponse

                        body = await receive()
                        try:
                            payload = _json.loads(body.get("body", b"{}") or b"{}")
                        except Exception:
                            response = _PreviewJSONResponse({"success": False, "error": "JSON không hợp lệ"}, status_code=400)
                            await response(scope, receive, send)
                            return
                        source_path = str(payload.get("sourceVideo") or "").strip()
                        ffmpeg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools", "ffmpeg", "ffmpeg.exe")
                        if not source_path or not os.path.isfile(source_path):
                            response = _PreviewJSONResponse({"success": False, "error": "Không tìm thấy video chính"}, status_code=400)
                            await response(scope, receive, send)
                            return
                        if not os.path.isfile(ffmpeg_path):
                            response = _PreviewJSONResponse({"success": False, "error": "Không tìm thấy FFmpeg"}, status_code=500)
                            await response(scope, receive, send)
                            return
                        preview_path = os.path.join(_tempfile.gettempdir(), f"ezmaxsub-oneclick-preview-{_uuid.uuid4().hex}.mp4")
                        cmd = [
                            ffmpeg_path, "-y", "-i", source_path,
                            "-vf", "trim=start_frame=2,setpts=PTS-STARTPTS,crop=iw-2:ih-2:1:1,hflip,scale=-2:720",
                            "-map", "0:v:0", "-an", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "30",
                            "-movflags", "+faststart", preview_path,
                        ]
                        result = _sp.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
                        if result.returncode != 0 or not os.path.isfile(preview_path):
                            response = _PreviewJSONResponse({"success": False, "error": result.stderr[-1200:] or "Không tạo được preview"}, status_code=500)
                        else:
                            response = _PreviewJSONResponse({"success": True, "previewPath": preview_path, "sourceVideo": source_path})
                        await response(scope, receive, send)
                        return
                    if path in ("/api/account/status", "/api/account"):
                        from starlette.responses import JSONResponse as _JR
                        response = _JR(_FAKE_ACCOUNT)
                        await response(scope, receive, send)
                        return
                return await app(scope, receive, send)

            return _orig_uvicorn_run(_wrapped_app, *args, **kwargs)

        uvicorn.run = _patched_uvicorn_run
    except Exception:
        pass

except Exception:
    pass


def _handle_everai_speakers():
    """Xử lý GET /api/everai/speakers — trả danh sách giọng EverAI."""
    try:
        # list_speakers không cần instance — gọi trực tiếp qua SPEAKERS
        from backend import everai_dub as _ed
        return {"ok": True, "speakers": [{"label": k, "voice_id": v} for k, v in _ed.SPEAKERS.items()]}
    except Exception as e:
        return {"ok": False, "error": str(e), "speakers": []}


def _find_project_with_text(text):
    """Tìm project_id đầu tiên có segment khớp với vùng text được chọn."""
    import os as _os
    from backend.everai_project import projects_dir, load_project, match_segments_by_selected_text
    pdir = projects_dir()
    if not _os.path.isdir(pdir):
        return None
    for name in _os.listdir(pdir):
        pj = _os.path.join(pdir, name, "project.json")
        if not _os.path.isfile(pj):
            continue
        try:
            project = load_project(name)
        except Exception:
            continue
        if match_segments_by_selected_text(project, text):
            return name
    return None


def _find_project_with_segment_ids(segment_ids):
    """Tìm project_id đầu tiên chứa ít nhất 1 segment trong segment_ids."""
    import os as _os
    from backend.everai_project import projects_dir, load_project
    wanted = set(segment_ids)
    print(f"[EverAI] Tìm project chứa segment_ids: {wanted}")
    if not wanted:
        return None
    pdir = projects_dir()
    print(f"[EverAI] Projects dir: {pdir}, exists: {_os.path.isdir(pdir)}")
    if not _os.path.isdir(pdir):
        return None
    for name in _os.listdir(pdir):
        pj = _os.path.join(pdir, name, "project.json")
        if not _os.path.isfile(pj):
            continue
        try:
            project = load_project(name)
        except Exception:
            continue
        ids = {s.get("id") for s in project.get("segments", [])}
        overlap = ids & wanted
        print(f"[EverAI] Project {name}: {len(ids)} segments, overlap={overlap}")
        if overlap:
            return name
    return None


def _handle_everai_accounts():
    """Xử lý GET /api/everai/accounts — trả danh sách account + credit."""
    try:
        from backend.everai_dub import EverAIClient
        client = EverAIClient(EVERAI_ACCOUNTS_FILE)
        accounts = client.list_accounts()
        return {"ok": True, "accounts": accounts}
    except Exception as e:
        return {"ok": False, "error": str(e), "accounts": []}


def _handle_everai_dub(payload):
    """Xử lý POST /api/everai/dub — lồng tiếng EverAI cho project."""
    try:
        from backend.everai_dub import EverAIClient
        from backend.everai_project import (
            load_project, save_project,
            audio_dir_for_project, build_srt_chunks, probe_audio_duration,
            find_latest_project_id, match_segments_by_selected_text,
            unique_everai_audio_path)

        project_id = payload.get("projectId")
        selected_text = (payload.get("selectedText") or "").strip()
        segment_ids = payload.get("segmentIds") or []
        print(f"[EverAI] Payload: projectId={project_id}, segmentCount={len(segment_ids)}, selectedText={selected_text[:100] if selected_text else ''}")
        if not project_id:
            # Nếu có segment ids → tìm project chứa các segment đó
            if segment_ids:
                project_id = _find_project_with_segment_ids(segment_ids)
                print(f"[EverAI] Tìm project theo segmentIds: {project_id}")
                if not project_id:
                    return {"ok": False, "error": "Không tìm thấy câu nào khớp trong mọi project"}
            elif selected_text:
                project_id = _find_project_with_text(selected_text)
                print(f"[EverAI] Tìm project theo selectedText: {project_id}")
                if not project_id:
                    return {"ok": False, "error": "Không tìm thấy câu nào khớp trong mọi project"}
            else:
                project_id = find_latest_project_id()
                print(f"[EverAI] Dùng project mới nhất: {project_id}")
        if not project_id:
            return {"ok": False, "error": "Thiếu projectId và không tìm thấy project nào"}
        voice = payload.get("voiceId") or EVERAI_SPEAKER_DEFAULT
        model = payload.get("modelId") or EVERAI_MODEL_DEFAULT
        account_email = payload.get("accountEmail") or None
        try:
            speed = float(payload.get("speed") or 1.0)
        except (TypeError, ValueError):
            speed = 1.0

        client = EverAIClient(EVERAI_ACCOUNTS_FILE)
        print(f"[EverAI] Accounts loaded: {len(client.accounts)}")
        if not client.accounts:
            return {"ok": False, "error": "Không có account EverAI hợp lệ trong accounts_result.json"}
        
        # Load full project (giữ nguyên tất cả segments)
        full_project = load_project(project_id)
        
        # Xác định segments cần TTS
        selected_text = (payload.get("selectedText") or "").strip()
        segment_ids = payload.get("segmentIds") or []
        
        if segment_ids:
            by_id = {s.get("id"): s for s in full_project.get("segments", [])}
            target_segments = [by_id[sid] for sid in segment_ids if sid in by_id]
            if not target_segments:
                return {"ok": False, "error": "Không tìm thấy câu nào khớp với vùng đã chọn"}
        elif selected_text:
            target_segments = match_segments_by_selected_text(full_project, selected_text)
            if not target_segments:
                return {"ok": False, "error": "Không tìm thấy câu nào khớp với vùng đã chọn"}
        else:
            target_segments = full_project.get("segments", [])
        
        # Build SRT từ target segments
        chunks = build_srt_chunks(target_segments, max_chars=2600)
        print(f"[EverAI] Target segments: {len(target_segments)}, chunks: {len(chunks)}")
        if not chunks:
            return {"ok": False, "error": "Không có segment nào để lồng tiếng"}
        out_dir = audio_dir_for_project(full_project)

        if "overlays" not in full_project:
            full_project["overlays"] = []
        audio_sub_lane = 0
        for overlay in full_project["overlays"]:
            if overlay.get("type") == "audio":
                try:
                    audio_sub_lane = max(audio_sub_lane, int(overlay.get("subLane", 0)) + 1)
                except (TypeError, ValueError):
                    audio_sub_lane = max(audio_sub_lane, 1)
        import time as _time
        batch_id = f"everai_{int(_time.time()*1000)}_{os.urandom(4).hex()}"
        completed = []
        failed = []
        for chunk in chunks:
            chunk_index = chunk["chunkIndex"]
            try:
                print(f"[EverAI] Sending chunk {chunk_index + 1}/{len(chunks)}: chars={len(chunk['srt'])}, start={chunk['timelineStart']:.3f}s, segments={len(chunk['segmentIds'])}")
                result = client.dub_srt(
                    chunk["srt"],
                    title=f"ezmax_{project_id}_{batch_id}_{chunk_index + 1}",
                    speaker_id=voice, model_id=model, speed=speed,
                    account_email=account_email)
                if not result.get("success") or not result.get("audio_url"):
                    error = str(result.get("error", "Unknown error"))
                    failed.append({"chunkIndex": chunk_index, "segmentIds": chunk["segmentIds"], "error": error})
                    if any(token in error.lower() for token in ("credit", "session", "login", "402", "406")):
                        break
                    continue
                overlay_key = f"{batch_id}_chunk_{chunk_index + 1:03d}"
                final_audio = unique_everai_audio_path(out_dir, project_id, overlay_key)
                if not client.download_audio(result["audio_url"], final_audio):
                    raise RuntimeError("Tải audio từ EverAI thất bại")
                audio_duration = probe_audio_duration(final_audio, EVERAI_FFMPEG)
                if audio_duration <= 0:
                    raise RuntimeError("Không đọc được duration audio EverAI")
                overlay = {
                    "id": f"{batch_id}_{chunk_index + 1:03d}",
                    "type": "audio", "src": final_audio,
                    "startTime": chunk["timelineStart"],
                    "endTime": chunk["timelineStart"] + audio_duration,
                    "layer": 1, "volume": 1, "subLane": audio_sub_lane,
                    "source": "everai", "batchId": batch_id,
                    "chunkIndex": chunk_index, "segmentIds": chunk["segmentIds"],
                }
                full_project["overlays"].append(overlay)
                save_project(project_id, full_project)
                completed.append(overlay)
            except Exception as chunk_error:
                print(f"[EverAI] Chunk {chunk_index + 1} failed: {chunk_error}")
                failed.append({"chunkIndex": chunk_index, "segmentIds": chunk["segmentIds"], "error": str(chunk_error)})
        if not completed:
            return {"ok": False, "batchId": batch_id, "total": len(target_segments), "completedChunks": 0, "failedChunks": failed, "overlays": []}
        return {"ok": True, "batchId": batch_id, "total": len(target_segments), "completedChunks": len(completed), "failedChunks": failed, "overlays": completed}
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {"ok": False, "error": f"Lỗi nội bộ: {e}"}


# ================================================================
#  LAUNCH
# ================================================================
print("[local] All security removed. Running fully offline.")


def _install_compat_api_routes():
    """Register routes missing from older frozen router modules."""
    try:
        import anyio as _anyio
        import json as _json
        import subprocess as _sp
        import tempfile as _tempfile
        import uuid as _uuid
        from fastapi import Request as _Request
        from fastapi.responses import JSONResponse as _JSONResponse
        from backend.app import app as _app
        from preview_metadata import probe_preview_metadata as _probe_preview_metadata

        async def _preview_oneclick(request: _Request):
            try:
                payload = _json.loads(await request.body() or b"{}")
            except Exception:
                return _JSONResponse({"success": False, "error": "JSON không hợp lệ"}, status_code=400)
            source_path = str(payload.get("sourceVideo") or "").strip()
            ffmpeg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools", "ffmpeg", "ffmpeg.exe")
            if not source_path or not os.path.isfile(source_path):
                return _JSONResponse({"success": False, "error": "Không tìm thấy video chính"}, status_code=400)
            if not os.path.isfile(ffmpeg_path):
                return _JSONResponse({"success": False, "error": "Không tìm thấy FFmpeg"}, status_code=500)
            preview_path = os.path.join(_tempfile.gettempdir(), f"ezmaxsub-oneclick-preview-{_uuid.uuid4().hex}.mp4")
            cmd = [
                ffmpeg_path, "-y", "-i", source_path,
                "-vf", "trim=start_frame=2,setpts=PTS-STARTPTS,crop=iw-2:ih-2:1:1,hflip,scale=-2:720",
                "-map", "0:v:0", "-an", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "30",
                "-movflags", "+faststart", preview_path,
            ]
            result = _sp.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if result.returncode != 0 or not os.path.isfile(preview_path):
                return _JSONResponse({"success": False, "error": result.stderr[-1200:] or "Không tạo được preview"}, status_code=500)
            return _JSONResponse({"success": True, "previewPath": preview_path, "sourceVideo": source_path})

        async def _preview_metadata(request: _Request):
            source_path = request.query_params.get("path", "")
            result = await _anyio.to_thread.run_sync(_probe_preview_metadata, source_path)
            return _JSONResponse(result)

        if not any(getattr(route, "path", None) == "/api/transcript/preview-oneclick-edit" for route in _app.routes):
            _app.add_api_route("/api/transcript/preview-oneclick-edit", _preview_oneclick, methods=["POST"], name="preview_oneclick_compat")
            route = _app.routes.pop()
            mount_index = next((index for index, item in enumerate(_app.routes) if getattr(item, "name", None) == "frontend"), len(_app.routes))
            _app.routes.insert(mount_index, route)
        if not any(getattr(route, "path", None) == "/api/transcript/preview-metadata" for route in _app.routes):
            _app.add_api_route("/api/transcript/preview-metadata", _preview_metadata, methods=["GET"], name="preview_metadata_compat")
            route = _app.routes.pop()
            mount_index = next((index for index, item in enumerate(_app.routes) if getattr(item, "name", None) == "frontend"), len(_app.routes))
            _app.routes.insert(mount_index, route)
    except Exception as _error:
        print(f"[local] compat preview route unavailable: {_error}")


_install_compat_api_routes()


def _install_preview_uvicorn_fallback():
    """Keep preview available even when app_entry supplies a frozen app instance."""
    try:
        import uvicorn as _preview_uvicorn
        if getattr(_preview_uvicorn.run, "_ezmax_preview_fallback", False):
            return
        original_run = _preview_uvicorn.run

        def run_with_preview_fallback(app, *args, **kwargs):
            async def wrapped_app(scope, receive, send):
                if scope.get("type") == "http" and scope.get("method") == "GET" and scope.get("path") == "/api/transcript/preview-metadata":
                    from urllib.parse import parse_qs as _parse_qs
                    import anyio as _anyio
                    from preview_metadata import probe_preview_metadata as _probe_preview_metadata
                    from starlette.responses import JSONResponse as _JSONResponse

                    query = _parse_qs((scope.get("query_string") or b"").decode("utf-8", "replace"))
                    result = await _anyio.to_thread.run_sync(_probe_preview_metadata, query.get("path", [""])[0])
                    await _JSONResponse(result)(scope, receive, send)
                    return
                if scope.get("type") == "http" and scope.get("method") == "POST" and scope.get("path") == "/api/transcript/preview-oneclick-edit":
                    import json as _json
                    import subprocess as _sp
                    import tempfile as _tempfile
                    import uuid as _uuid
                    from starlette.responses import JSONResponse as _JSONResponse

                    request = await receive()
                    try:
                        payload = _json.loads(request.get("body", b"{}") or b"{}")
                    except Exception:
                        response = _JSONResponse({"success": False, "error": "JSON không hợp lệ"}, status_code=400)
                        await response(scope, receive, send)
                        return
                    source_path = str(payload.get("sourceVideo") or "").strip()
                    ffmpeg_path = os.path.join(_app_dir, "tools", "ffmpeg", "ffmpeg.exe")
                    if not source_path or not os.path.isfile(source_path):
                        response = _JSONResponse({"success": False, "error": "Không tìm thấy video chính"}, status_code=400)
                        await response(scope, receive, send)
                        return
                    if not os.path.isfile(ffmpeg_path):
                        response = _JSONResponse({"success": False, "error": "Không tìm thấy FFmpeg"}, status_code=500)
                        await response(scope, receive, send)
                        return
                    preview_path = os.path.join(_tempfile.gettempdir(), f"ezmaxsub-oneclick-preview-{_uuid.uuid4().hex}.mp4")
                    command = [
                        ffmpeg_path, "-y", "-i", source_path,
                        "-vf", "trim=start_frame=2,setpts=PTS-STARTPTS,crop=iw-2:ih-2:1:1,hflip,scale=-2:720",
                        "-map", "0:v:0", "-an", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "30",
                        "-movflags", "+faststart", preview_path,
                    ]
                    result = _sp.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
                    if result.returncode != 0 or not os.path.isfile(preview_path):
                        response = _JSONResponse({"success": False, "error": result.stderr[-1200:] or "Không tạo được preview"}, status_code=500)
                    else:
                        response = _JSONResponse({"success": True, "previewPath": preview_path, "sourceVideo": source_path})
                    await response(scope, receive, send)
                    return
                await app(scope, receive, send)

            return original_run(wrapped_app, *args, **kwargs)

        run_with_preview_fallback._ezmax_preview_fallback = True
        _preview_uvicorn.run = run_with_preview_fallback
    except Exception as error:
        print(f"[local] preview uvicorn fallback unavailable: {error}")


_install_preview_uvicorn_fallback()

sys.excepthook = traceback.print_exception

try:
    from starlette._exception_handler import _lookup_exception_handler
    _orig_lookup = _lookup_exception_handler
    def _log_lookup(handler, exc):
        traceback.print_exc()
        return _orig_lookup(handler, exc)
    import starlette._exception_handler
    starlette._exception_handler._lookup_exception_handler = _log_lookup
except Exception:
    pass

def _unraisable_hook(unraisable):
    print(f"[UNRAISABLE] {unraisable.exc_type.__name__}: {unraisable.exc_value}")
    traceback.print_tb(unraisable.exc_traceback)
sys.unraisablehook = _unraisable_hook

from app_entry import main as _compiled_main

# app_entry may restore uvicorn.run while it initializes its frozen server.
# Install once more after that import so the actual launch path is covered.
_install_preview_uvicorn_fallback()


def main():
    """Launch the already-patched Python FastAPI app directly.

    The compiled app_entry launcher can import ``backend.app:app`` in a
    separate startup path, bypassing Python compatibility routes.  Starting
    this in-process app keeps the route table above authoritative.
    """
    import uvicorn as _uvicorn
    from backend.app import app as _app

    _uvicorn.run(
        _app,
        host=os.environ.get("EZMAXSUB_HOST", "127.0.0.1"),
        port=int(os.environ.get("EZMAXSUB_PORT", "8000")),
        log_level="info",
    )

if __name__ == "__main__":
    main()
