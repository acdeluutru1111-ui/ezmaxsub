# EverAI Dubbing Integration into EzMaxSub — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Thêm nút "Lồng tiếng EverAI" vào tab Phụ đề: sau khi OCR + dịch sang tiếng Việt, lấy `dubbingText` của từng segment → gửi lên EverAI Dubbing API (`/voice-dubbing/create-request`) → chờ WebSocket → tải audio → cắt theo từng segment → gắn `audioPath`/`audioValid` vào segment để app coi như TTS đã tạo.

**Architecture:** Backend Python (FastAPI) là nơi duy nhất có source mở. Ta mount thêm router `everai_dub.py` vào app FastAPI bằng pattern monkey-patch đã có trong `main_fakedevice.py` (FastAPI `__init__` + ASGI wrapper). Router nhận `projectId`, đọc `project.json` từ AppData, build SRT từ `dubbingText`, gọi EverAI Dubbing, tải audio, dùng ffmpeg cắt theo `startTime`/`endTime` của từng segment, ghi file `tts_<segmentId>.mp3` vào thư mục video (cùng nơi frontend `qv()` trỏ tới), rồi cập nhật `project.json` (set `audioPath`, `audioValid`, `audioDuration`, `voiceId`). Frontend chỉ cần thêm 1 nút nhỏ gọi endpoint này.

**Tech Stack:** Python 3.12, FastAPI (hiện có), requests + websocket-client (đã có trong everai-creator), ffmpeg (đã có `D:\ezmaxsub\app\tools\ffmpeg\ffmpeg.exe`), JSON project format của EzMaxSub.

## Global Constraints

- Không sửa file `.pyd` (compiled) — chỉ patch runtime qua `main_fakedevice.py` / `main_patched.py`.
- Không sửa `frontend/assets/index-*.js` (bundle minified) — chỉ thêm script riêng `everai_dub.js` vào cuối `frontend/index.html`.
- Không sửa `node_helper.js` (obfuscated) — mọi logic mới nằm trong Python backend.
- Mã nguồn EverAI API lấy từ `D:\tổng hợp tool voice_ai\everai-creator\everai_voice.py` (đã đọc, copy hàm `tts_create`, `ws_create_and_wait`, `merge_audio_files`, `parse_srt`).
- Tài khoản EverAI: đọc `D:\tổng hợp tool voice_ai\everai-creator\accounts_result.json`, dùng account có `sessionid` + `csrftoken`.
- Python 3.12, chạy bằng `py -3.12 main_fakedevice.py`.
- Windows 10/11, đường dẫn UTF-8, nhớ `PYTHONIOENCODING=utf-8` khi chạy script.

---

### Task 1: Module EverAI client `backend/everai_dub.py`

**Files:**
- Create: `D:\ezmaxsub\app\backend\everai_dub.py`

**Interfaces:**
- Produces: `class EverAIClient` với các method:
  - `__init__(self, accounts_file: str, log_fn=None)`
  - `load_accounts() -> list[dict]` — đọc accounts_result.json, lọc account có sessionid+csrftoken
  - `_pick_account() -> dict` — chọn account kế tiếp (round-robin)
  - `dub_srt(self, srt_text: str, title: str, speaker_id: str, model_id: str, speed: float, pitch: float, volume: int, bitrate: str, audio_type: str, enhance: bool) -> dict` — trả `{success, audio_url, error}`
  - `download_audio(self, url: str, dest: str) -> str|None`
  - `get_credits() -> float`

**Cấu trúc request (copy từ everai_voice.py):**
- `POST https://www.everai.vn/voice-dubbing/create-request` body:
  ```json
  {
    "title": title,
    "subtitles": [{"id": "sub1", "number": 1, "timestamp": "00:00:00,000 --> 00:00:03,000", "text": "..."}],
    "dub_mode": "auto",
    "audio_type": "mp3",
    "speed": "1.0",
    "pitch": "1.0",
    "volume": "100",
    "bitrate": "128 kbps",
    "speaker_id": "vi_male_vanduy_mb",
    "model_id": "everai-v1.5",
    "enhance_voice": false
  }
  ```
- Response: `{"status": 1, "result": {"request_id": "..."}}` — nếu `status != 1` raise.
- WebSocket: `wss://www.everai.vn/wstts/authenticated` header `Cookie: <sessionid>; <csrftoken>`, chờ event `dub_event` với `request_id == rid`, `status == "d"` → `url` (hoặc `part_url`), `status == "e"` → error.

- [ ] **Step 1: Viết module `backend/everai_dub.py`** (không cần test tự động — đây là client mạng, test bằng integration thủ công)

```python
"""EverAI Dubbing client — gọi everai.vn API tạo lồng tiếng từ SRT."""
import json
import os
import re
import time
import urllib.request
import urllib.error
from urllib.parse import urljoin

BASE_URL = "https://www.everai.vn"
DUB_CREATE_URL = f"{BASE_URL}/voice-dubbing/create-request"
CREDIT_URL = f"{BASE_URL}/credit-info"
WS_URL = "wss://www.everai.vn/wstts/authenticated"

DEFAULT_SPEAKERS = {
    "🇻🇳 Nam - Văn Duy (MB)": "vi_male_vanduy_mb",
    "🇻🇳 Nữ - Thúy Tiên (MN)": "vi_female_thuytien_mn",
    "🇻🇳 Nữ - Khánh Huyền (MB)": "vi_female_khanhhuyentvc_mb",
}


def parse_srt(text):
    """Parse SRT text → list of {id, number, timestamp, text}."""
    subs = []
    for block in text.strip().replace("\r\n", "\n").split("\n\n"):
        lines = block.strip().split("\n")
        if len(lines) >= 3 and re.match(r"^\d+$", lines[0].strip()) and "-->" in lines[1].strip():
            subs.append({"id": f"sub{lines[0].strip()}", "number": int(lines[0].strip()),
                         "timestamp": lines[1].strip(), "text": " ".join(lines[2:]).strip()})
    return subs


class EverAIClient:
    def __init__(self, accounts_file, log_fn=None):
        self.accounts_file = accounts_file
        self.log = log_fn or (lambda m: print(m))
        self.accounts = []
        self._idx = 0
        self._csrf = ""
        self._raw_cookies = {}
        self.load_accounts()

    def load_accounts(self):
        if not os.path.exists(self.accounts_file):
            self.log(f"[everai] Không tìm thấy {self.accounts_file}")
            return
        try:
            with open(self.accounts_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            self.log(f"[everai] Lỗi đọc accounts: {e}")
            return
        self.accounts = [a for a in data if a.get("success") and a.get("cookies")
                         and a["cookies"].get("sessionid") and a["cookies"].get("csrftoken")]
        self.log(f"[everai] {len(self.accounts)} account sẵn sàng")
        if self.accounts:
            self._apply_account(self.accounts[0])

    def _apply_account(self, acc):
        cookies = acc.get("cookies", {})
        self._raw_cookies = {k: v for k, v in cookies.items() if k != "messages"}
        self._csrf = cookies.get("csrftoken", "")
        self.log(f"[everai] Dùng account: {acc.get('email')}")

    def _pick_account(self):
        if not self.accounts:
            raise RuntimeError("Không có account EverAI hợp lệ")
        acc = self.accounts[self._idx % len(self.accounts)]
        self._idx += 1
        self._apply_account(acc)
        return acc

    def get_credits(self):
        try:
            req = urllib.request.Request(CREDIT_URL)
            req.add_header("Cookie", "; ".join(f"{k}={v}" for k, v in self._raw_cookies.items()))
            with urllib.request.urlopen(req, timeout=10) as resp:
                return float(json.loads(resp.read().decode()).get("total_credits", 0))
        except Exception:
            return 0.0

    def dub_srt(self, srt_text, title="", speaker_id="vi_male_vanduy_mb", model_id="everai-v1.5",
                speed=1.0, pitch=1.0, volume=100, bitrate="128 kbps", audio_type="mp3", enhance=False):
        subs = parse_srt(srt_text)
        if not subs:
            return {"success": False, "audio_url": None, "error": "SRT rỗng hoặc sai định dạng"}
        self._pick_account()
        payload = {
            "title": title or "EzMaxSub dub",
            "subtitles": subs,
            "dub_mode": "auto",
            "audio_type": audio_type,
            "speed": str(speed), "pitch": str(pitch), "volume": str(volume),
            "bitrate": bitrate, "speaker_id": speaker_id, "model_id": model_id,
            "enhance_voice": enhance,
        }
        req = urllib.request.Request(DUB_CREATE_URL, data=json.dumps(payload).encode("utf-8"), method="POST")
        req.add_header("Content-Type", "application/json")
        req.add_header("Origin", BASE_URL)
        req.add_header("Referer", f"{BASE_URL}/voice-dubbing")
        req.add_header("X-Requested-With", "XMLHttpRequest")
        req.add_header("X-CSRFToken", self._csrf)
        req.add_header("Cookie", "; ".join(f"{k}={v}" for k, v in self._raw_cookies.items()))
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                result = json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            try:
                result = json.loads(e.read().decode())
            except Exception:
                return {"success": False, "audio_url": None, "error": f"HTTP {e.code}"}
        if result.get("status") != 1:
            return {"success": False, "audio_url": None, "error": str(result)}
        rid = result.get("result", {}).get("request_id", "")
        if not rid and isinstance(result.get("result"), str):
            rid = result["result"]
        self.log(f"[everai] request_id={rid}, chờ WebSocket...")
        ws_result = self._ws_wait(rid)
        return ws_result

    def _ws_wait(self, rid, timeout=300):
        import websocket
        cookie_str = "; ".join(f"{k}={v}" for k, v in self._raw_cookies.items())
        try:
            ws = websocket.create_connection(WS_URL, header={"Cookie": cookie_str}, timeout=timeout)
            start = time.time()
            while time.time() - start < timeout:
                try:
                    ws.settimeout(5)
                    message = ws.recv()
                except websocket.WebSocketTimeoutException:
                    continue
                if isinstance(message, bytes):
                    message = message.decode("utf-8", errors="replace")
                try:
                    data = json.loads(message)
                    if isinstance(data, str):
                        import ast
                        data = ast.literal_eval(data)
                except Exception:
                    continue
                if not isinstance(data, dict):
                    continue
                evt = data.get("dub_event")
                if not isinstance(evt, dict) or evt.get("request_id", "") != rid:
                    continue
                status = evt.get("status", "")
                audio_url = evt.get("url") or evt.get("part_url", "")
                if status == "d":
                    ws.close()
                    return {"success": True, "audio_url": audio_url, "error": None}
                if status == "e":
                    ws.close()
                    return {"success": False, "audio_url": None, "error": str(evt)}
            ws.close()
            return {"success": False, "audio_url": None, "error": "WebSocket timeout"}
        except Exception as e:
            return {"success": False, "audio_url": None, "error": str(e)}

    def download_audio(self, url, dest):
        try:
            full = urljoin(BASE_URL, url)
            req = urllib.request.Request(full)
            req.add_header("Cookie", "; ".join(f"{k}={v}" for k, v in self._raw_cookies.items()))
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = resp.read()
            with open(dest, "wb") as f:
                f.write(data)
            return dest if os.path.getsize(dest) > 100 else None
        except Exception as e:
            self.log(f"[everai] Download lỗi: {e}")
            return None
```

- [ ] **Step 2: Kiểm tra import + syntax**

Run: `cd D:\ezmaxsub\app && py -3.12 -c "import sys; sys.path.insert(0,'.'); import backend.everai_dub as m; print('OK', hasattr(m,'EverAIClient'))"`
Expected: `OK True`

- [ ] **Step 3: Test integration thủ công với 1 SRT nhỏ**

```bash
cd D:\ezmaxsub\app
set PYTHONIOENCODING=utf-8&& py -3.12 -c "import sys; sys.path.insert(0,'.'); from backend.everai_dub import EverAIClient; c=EverAIClient(r'D:\tổng hợp tool voice_ai\everai-creator\accounts_result.json'); print('credits', c.get_credits()); srt='1\n00:00:00,000 --> 00:00:03,000\nXin chào, đây là bài kiểm tra.\n'; r=c.dub_srt(srt); print(r)"
```
Expected: `credits <số>` và `{'success': True, 'audio_url': '...', 'error': None}` (tốn ~1-2 phút chờ WebSocket). Nếu lỗi, ghi lại response để điều chỉnh headers.

- [ ] **Step 4: Commit**

```bash
git add app/backend/everai_dub.py
git commit -m "feat: thêm EverAI dubbing client cho lồng tiếng"
```

---

### Task 2: Helper build SRT từ project.json + cắt audio theo segment

**Files:**
- Create: `D:\ezmaxsub\app\backend\everai_project.py`

**Interfaces:**
- Consumes: `EverAIClient` từ Task 1 (`dub_srt`, `download_audio`)
- Produces:
  - `projects_dir() -> str` — `C:\Users\<user>\AppData\Roaming\com.ezmaxsub.app\projects`
  - `load_project(project_id: str) -> dict` — đọc `{projects_dir}/{project_id}/project.json`
  - `save_project(project_id, project: dict) -> None`
  - `build_srt_from_project(project: dict, field: str = "dubbingText") -> str` — tạo SRT từ segments (field fallback `translation` → `text`)
  - `audio_dir_for_project(project: dict) -> str` — thư mục lưu audio = thư mục video (`os.path.dirname(videoPath)`), fallback temp
  - `split_audio_by_segments(full_audio: str, segments: list, out_dir: str, ffmpeg: str, log_fn) -> list[dict]` — cắt audio theo `startTime`/`endTime` → `{id, path, duration}`

- [ ] **Step 1: Viết `backend/everai_project.py`**

```python
"""Helpers: đọc project EzMaxSub, build SRT, cắt audio theo segment."""
import json
import os
import subprocess
import tempfile

ROAMING = os.environ.get("APPDATA", os.path.expanduser("~"))
PROJECTS_DIR = os.path.join(ROAMING, "com.ezmaxsub.app", "projects")


def projects_dir():
    return PROJECTS_DIR


def load_project(project_id):
    path = os.path.join(PROJECTS_DIR, project_id, "project.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_project(project_id, project):
    path = os.path.join(PROJECTS_DIR, project_id, "project.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(project, f, ensure_ascii=False, indent=2)


def build_srt_from_project(project, field="dubbingText"):
    """Tạo SRT từ segments. Field ưu tiên: dubbingText → translation → text."""
    lines = []
    n = 0
    for seg in project.get("segments", []):
        text = (seg.get(field) or seg.get("translation") or seg.get("text") or "").strip()
        if not text:
            continue
        start, end = seg.get("startTime", 0), seg.get("endTime", 0)
        if end <= start:
            continue
        n += 1
        lines.append(str(n))
        lines.append(f"{_fmt_ts(start)} --> {_fmt_ts(end)}")
        lines.append(text)
        lines.append("")
    return "\n".join(lines), n


def _fmt_ts(seconds):
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds % 1) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def audio_dir_for_project(project):
    video = project.get("videoPath", "")
    if video and os.path.isdir(os.path.dirname(video)):
        return os.path.dirname(video)
    return tempfile.gettempdir()


def split_audio_by_segments(full_audio, segments, out_dir, ffmpeg, log_fn=lambda m: print(m)):
    """Cắt full_audio thành từng file theo startTime/endTime của segment.
    Trả list {id, path, duration_sec} cho segment có thời gian hợp lệ."""
    results = []
    for seg in segments:
        sid = seg.get("id")
        start, end = seg.get("startTime", 0), seg.get("endTime", 0)
        text = (seg.get("dubbingText") or seg.get("translation") or "").strip()
        if not sid or not text or end <= start:
            continue
        out = os.path.join(out_dir, f"tts_{sid}.mp3")
        dur = round(end - start, 3)
        cmd = [ffmpeg, "-y", "-i", full_audio,
               "-ss", f"{start:.3f}", "-to", f"{end:.3f}",
               "-c:a", "libmp3lame", "-q:a", "4", out]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode == 0 and os.path.exists(out) and os.path.getsize(out) > 100:
            results.append({"id": sid, "path": out, "duration_sec": dur})
        else:
            log_fn(f"[everai] Cắt lỗi segment {sid}: {r.stderr[-200:]}")
    return results
```

- [ ] **Step 2: Test với project mẫu**

```bash
cd D:\ezmaxsub\app
set PYTHONIOENCODING=utf-8&& py -3.12 -c "import sys; sys.path.insert(0,'.'); from backend.everai_project import load_project,build_srt_from_project; p=load_project('p1_thu_n_h_a_qu_i_24e193d8'); srt,n=build_srt_from_project(p); print('segments:',n,'chars:',len(srt)); print(srt[:400])"
```
Expected: in ra SRT với text tiếng Việt (dubbingText), ~76 segments.

- [ ] **Step 3: Commit**

```bash
git add app/backend/everai_project.py
git commit -m "feat: helper build SRT từ project.json và cắt audio theo segment"
```

---

### Task 3: Mount route `/api/everai/dub` vào FastAPI

**Files:**
- Modify: `D:\ezmaxsub\app\main_fakedevice.py` (chèn block trước dòng `from app_entry import main`)
- Modify: `D:\ezmaxsub\app\main_patched.py` (chèn block tương tự)

**Interfaces:**
- Consumes: `EverAIClient`, `load_project`, `save_project`, `build_srt_from_project`, `audio_dir_for_project`, `split_audio_by_segments`
- Produces: HTTP endpoint `POST /api/everai/dub` — request `{projectId, voiceId?, modelId?, speed?, pitch?}` → response `{ok, updated: N, errors: [..]}`

**Pattern mount route (đã có sẵn trong file — copy theo `_AccountBypassMiddleware`):**
- Patch `FastAPI.__init__` để `self.add_middleware(BaseHTTPMiddleware)` — nhưng với route mới ta cần xử lý trong middleware hoặc mount router.

**Cách chọn: dùng middleware trong `FastAPI.__init__` patch (giống account bypass)** — intercept `/api/everai/dub`:

- [ ] **Step 1: Thêm import + hằng số ở đầu file** (sau phần `_app_dir`)

```python
# --- EverAI Dubbing integration ---
APP_DIR = _app_dir
EVERAI_ACCOUNTS_FILE = r"D:\tổng hợp tool voice_ai\everai-creator\accounts_result.json"
EVERAI_FFMPEG = os.path.join(_app_dir, "tools", "ffmpeg", "ffmpeg.exe")
EVERAI_SPEAKER_DEFAULT = "vi_male_vanduy_mb"
EVERAI_MODEL_DEFAULT = "everai-v1.5"
```

- [ ] **Step 2: Thêm hàm xử lý route** (trước phần LAUNCH)

```python
def _handle_everai_dub(payload):
    """Xử lý POST /api/everai/dub. Chạy sync trong threadpool."""
    from backend.everai_dub import EverAIClient
    from backend.everai_project import (
        load_project, save_project, build_srt_from_project,
        audio_dir_for_project, split_audio_by_segments)

    project_id = payload.get("projectId")
    if not project_id:
        return {"ok": False, "error": "Thiếu projectId"}
    voice = payload.get("voiceId") or EVERAI_SPEAKER_DEFAULT
    model = payload.get("modelId") or EVERAI_MODEL_DEFAULT
    speed = float(payload.get("speed") or 1.0)

    client = EverAIClient(EVERAI_ACCOUNTS_FILE)
    project = load_project(project_id)
    srt_text, n = build_srt_from_project(project)
    if n == 0:
        return {"ok": False, "error": "Không có segment nào để lồng tiếng"}

    result = client.dub_srt(srt_text, title=f"ezmax_{project_id}", speaker_id=voice,
                            model_id=model, speed=speed)
    if not result.get("success") or not result.get("audio_url"):
        return {"ok": False, "error": result.get("error", "EverAI fail")}

    out_dir = audio_dir_for_project(project)
    tmp_full = os.path.join(out_dir, f"everai_dub_{project_id}.mp3")
    local = client.download_audio(result["audio_url"], tmp_full)
    if not local:
        return {"ok": False, "error": "Tải audio thất bại"}

    pieces = split_audio_by_segments(local, project["segments"], out_dir, EVERAI_FFMPEG)
    # Map id → piece
    by_id = {p["id"]: p for p in pieces}
    updated = 0
    for seg in project["segments"]:
        p = by_id.get(seg.get("id"))
        if p:
            seg["audioPath"] = p["path"]
            seg["audioValid"] = True
            seg["audioDuration"] = p["duration_sec"]
            seg["audioText"] = seg.get("dubbingText") or seg.get("translation") or ""
            seg["voiceId"] = voice
            seg["audioStale"] = False
            seg.pop("ttsError", None)
            updated += 1
    save_project(project_id, project)
    try:
        os.unlink(tmp_full)
    except OSError:
        pass
    return {"ok": True, "updated": updated, "total": len(pieces)}
```

- [ ] **Step 3: Thêm middleware vào `_patched_fastapi_init`** (trong block account — sửa class `_AccountBypassMiddleware` hoặc thêm middleware mới)

Thêm vào **cùng** middleware hiện có:

```python
    def _patched_fastapi_init(self, *args, **kwargs):
        _orig_fastapi_init(self, *args, **kwargs)
        from starlette.middleware.base import BaseHTTPMiddleware
        from starlette.responses import JSONResponse

        class _EveraiDubMiddleware(BaseHTTPMiddleware):
            async def dispatch(self, request, call_next):
                if request.url.path == "/api/everai/dub" and request.method == "POST":
                    import json as _json
                    body = await request.body()
                    try:
                        payload = _json.loads(body or b"{}")
                    except Exception:
                        return JSONResponse({"ok": False, "error": "JSON lỗi"}, status_code=400)
                    # Chạy sync nặng trong threadpool để không chặn event loop
                    import anyio
                    result = await anyio.to_thread.run_sync(_handle_everai_dub, payload)
                    return JSONResponse(result)
                return await call_next(request)
        self.add_middleware(_EveraiDubMiddleware)
```

> Lưu ý: nếu dùng chung class với `_AccountBypassMiddleware`, chỉ cần thêm nhánh `if` — không cần middleware mới. Nhưng để dễ bảo trì và tránh đè lên account, thêm middleware riêng.

- [ ] **Step 4: Lặp lại Step 1-3 trong `main_patched.py`** (cùng code, khác tên biến — giữ nguyên)

- [ ] **Step 5: Kiểm tra app khởi động + endpoint tồn tại**

```bash
cd D:\ezmaxsub\app
py -3.12 main_fakedevice.py   # chạy nền, mở browser
# Trong browser console:
# fetch("/api/everai/dub", {method:"POST", headers:{"Content-Type":"application/json"}, body: JSON.stringify({projectId:"p1_thu_n_h_a_qu_i_24e193d8"})}).then(r=>r.json()).then(console.log)
```
Expected: chạy vài phút (EverAI xử lý) → `{"ok": true, "updated": N, "total": N}`. Nếu `ok:false`, đọc `error`.

- [ ] **Step 6: Commit**

```bash
git add app/main_fakedevice.py app/main_patched.py
git commit -m "feat: mount /api/everai/dub endpoint để lồng tiếng EverAI"
```

---

### Task 4: Thêm nút UI "Lồng tiếng EverAI" vào frontend

**Files:**
- Modify: `D:\ezmaxsub\app\frontend\index.html` (thêm nút trong `#tts-tab-content` — tab Thuyết minh)
- Create: `D:\ezmaxsub\app\frontend\everai_dub.js` (script riêng, không đụng bundle)

**Interfaces:**
- Consumes: `POST /api/everai/dub`
- Produces: nút bấm → gọi endpoint → hiện trạng thái

- [ ] **Step 1: Thêm nút vào `index.html`** — tìm chỗ `#tab-generate-all-tts-btn` (nút "Tạo giọng cho tất cả") và thêm nút kế bên

```html
<button id="everai-dub-btn" class="...">
  🎬 Lồng tiếng EverAI
</button>
```

- [ ] **Step 2: Tạo `frontend/everai_dub.js`**

```js
// EverAI Dubbing — gọi backend /api/everai/dub sau khi đã dịch phụ đề
(function () {
  const btn = document.getElementById("everai-dub-btn");
  if (!btn) return;
  btn.addEventListener("click", async () => {
    const projectId = window.__projectId; // nếu có; ngược lại lấy từ UI
    if (!projectId) { alert("Không xác định được project"); return; }
    btn.disabled = true;
    btn.textContent = "Đang lồng tiếng... (1-3 phút)";
    try {
      const r = await fetch("/api/everai/dub", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ projectId })
      });
      const d = await r.json();
      if (d.ok) {
        alert(`Đã lồng tiếng ${d.updated}/${d.total} đoạn!`);
        location.reload(); // load lại để audio hiển thị
      } else {
        alert("Lỗi: " + (d.error || "Không rõ"));
      }
    } catch (e) {
      alert("Lỗi: " + e.message);
    } finally {
      btn.disabled = false;
      btn.textContent = "🎬 Lồng tiếng EverAI";
    }
  });
})();
```

> Lưu ý: `window.__projectId` chưa chắc tồn tại. Cần xác định cách frontend lưu project id — sẽ khảo sát trong lúc thực thi. Nếu không có, thêm input để user dán project id, hoặc đọc từ `project.json` mới nhất trong `projects/`.

- [ ] **Step 3: Include script trong `index.html`** — thêm `<script src="/everai_dub.js"></script>` cuối body

- [ ] **Step 4: Test thủ công** — mở app, chọn video, OCR+dịch, sang tab Thuyết minh, bấm nút → chờ → audio xuất hiện trên segments.

- [ ] **Step 5: Commit**

```bash
git add app/frontend/index.html app/frontend/everai_dub.js
git commit -m "feat: thêm nút Lồng tiếng EverAI vào tab Thuyết minh"
```

---

### Task 5: Tài liệu + hướng dẫn sử dụng

**Files:**
- Modify: `D:\ezmaxsub\docs\PROJECT_OVERVIEW.md` (thêm mục EverAI Dubbing)
- Modify: `D:\ezmaxsub\app\HUONG_DAN_CHAY_LOCAL.md` (thêm cấu hình EverAI)

- [ ] **Step 1: Thêm section vào PROJECT_OVERVIEW.md** — mô tả flow, endpoint, config

- [ ] **Step 2: Thêm hướng dẫn vào HUONG_DAN_CHAY_LOCAL.md** — cách dùng, yêu cầu accounts_result.json

- [ ] **Step 3: Commit**

```bash
git add docs/PROJECT_OVERVIEW.md app/HUONG_DAN_CHAY_LOCAL.md
git commit -m "docs: hướng dẫn tích hợp EverAI Dubbing"
```

---

## Self-Review

**Spec coverage:**
- ✅ OCR + dịch → lấy `dubbingText` → SRT (Task 2 `build_srt_from_project`)
- ✅ Gửi lên EverAI Dubbing `/voice-dubbing/create-request` + WebSocket (Task 1 `dub_srt`)
- ✅ Tải audio + cắt theo segment + gắn vào project.json (Task 2 `split_audio_by_segments` + Task 3 `_handle_everai_dub`)
- ✅ Tài khoản từ accounts_result.json, round-robin (Task 1 `load_accounts`/`_pick_account`)
- ✅ Python backend (không đụng node_helper/bundle) (Task 1-3)
- ✅ UI nút bấm (Task 4)

**Placeholder scan:** Không có TBD. Lưu ý duy nhất: `window.__projectId` — cần xác minh khi thực thi, đã ghi chú fallback.

**Type consistency:** `EverAIClient.dub_srt` trả `{success, audio_url, error}` — Task 3 dùng đúng. `split_audio_by_segments` trả `[{id, path, duration_sec}]` — Task 3 map đúng. `build_srt_from_project` trả `(srt, n)` — Task 3 dùng đúng. `audio_dir_for_project` trả str — Task 3 dùng đúng.
