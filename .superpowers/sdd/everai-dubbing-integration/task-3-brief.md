# Task 3 Brief: Mount route `/api/everai/dub` vào FastAPI

**Files:**
- Modify: `D:\ezmaxsub\app\main_fakedevice.py` (chèn block trước dòng `from app_entry import main`)
- Modify: `D:\ezmaxsub\app\main_patched.py` (chèn block tương tự)

**Consumes:**
- `EverAIClient` (Task 1) — `backend/everai_dub.py`
- `load_project`, `save_project`, `build_srt_from_project`, `audio_dir_for_project`, `split_audio_by_segments` (Task 2) — `backend/everai_project.py`

**Produces:** HTTP endpoint `POST /api/everai/dub` — request `{projectId, voiceId?, modelId?, speed?}` → response `{ok, updated, total, error?}`

## Pattern mount route (đã có trong file — copy theo `_AccountBypassMiddleware`)

Cả 2 file đều đã có block `_patched_fastapi_init` (trong phần 3c account) với:
```python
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
    _FastAPI.__init__ = _patched_fastapi_init
```

## Việc cần làm

### Step 1: Thêm hằng số ở đầu file (sau phần `_app_dir`)

Trong **cả 2 file**, thêm ngay sau `sys.path.insert(0, _app_dir)`:

```python
# --- EverAI Dubbing integration ---
EVERAI_ACCOUNTS_FILE = r"D:\tổng hợp tool voice_ai\everai-creator\accounts_result.json"
EVERAI_FFMPEG = os.path.join(_app_dir, "tools", "ffmpeg", "ffmpeg.exe")
EVERAI_SPEAKER_DEFAULT = "vi_male_vanduy_mb"
EVERAI_MODEL_DEFAULT = "everai-v1.5"
```

### Step 2: Thêm hàm xử lý route (trước phần `# LAUNCH`)

Trong **cả 2 file**, thêm hàm này (trước dòng `print("[local] All security removed...")` hoặc trước `from app_entry import main`):

```python
def _handle_everai_dub(payload):
    """Xử lý POST /api/everai/dub — lồng tiếng EverAI cho project."""
    from backend.everai_dub import EverAIClient
    from backend.everai_project import (
        load_project, save_project, build_srt_from_project,
        audio_dir_for_project, split_audio_by_segments)

    project_id = payload.get("projectId")
    if not project_id:
        return {"ok": False, "error": "Thiếu projectId"}
    voice = payload.get("voiceId") or EVERAI_SPEAKER_DEFAULT
    model = payload.get("modelId") or EVERAI_MODEL_DEFAULT
    try:
        speed = float(payload.get("speed") or 1.0)
    except (TypeError, ValueError):
        speed = 1.0

    client = EverAIClient(EVERAI_ACCOUNTS_FILE)
    if not client.accounts:
        return {"ok": False, "error": "Không có account EverAI hợp lệ trong accounts_result.json"}
    try:
        project = load_project(project_id)
    except Exception as e:
        return {"ok": False, "error": f"Không đọc được project: {e}"}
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

### Step 3: Thêm middleware EverAI vào `_patched_fastapi_init`

Trong **cả 2 file**, sửa hàm `_patched_fastapi_init` — thêm class middleware mới và `self.add_middleware(...)`:

Sau dòng `class _AccountBypassMiddleware(BaseHTTPMiddleware): ... self.add_middleware(_AccountBypassMiddleware)`, thêm:

```python
        class _EveraiDubMiddleware(BaseHTTPMiddleware):
            async def dispatch(self, request, call_next):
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
                return await call_next(request)
        self.add_middleware(_EveraiDubMiddleware)
```

> Lưu ý: `anyio` là dependency của FastAPI/starlette nên đã có sẵn. `JSONResponse` đã import sẵn trong block account (`from starlette.responses import JSONResponse`). Nếu trong file chưa có import đó ở scope phù hợp, thêm `from starlette.responses import JSONResponse` ngay trong hàm.

### Step 4: Lặp lại Step 1-3 trong `main_patched.py`

Hai file độc lập — phải thêm block vào CẢ HAI (giống hệt, trừ tên biến `_app_dir` — cùng tên trong cả 2).

### Step 5: Kiểm tra

1. Syntax check (cả 2 file):
   ```
   cd D:\ezmaxsub\app
   py -3.12 -c "import ast; ast.parse(open('main_fakedevice.py',encoding='utf-8').read()); print('fakedevice OK')"
   py -3.12 -c "import ast; ast.parse(open('main_patched.py',encoding='utf-8').read()); print('patched OK')"
   ```

2. Test middleware logic đơn lẻ (không cần chạy cả app): tạo script test nhỏ tạm thời (KHÔNG lưu vào project — dùng tempfile) hoặc chỉ xác nhận `_handle_everai_dub` import được:
   ```
   cd D:\ezmaxsub\app
   set PYTHONIOENCODING=utf-8&& py -3.12 -c "import sys; sys.path.insert(0,'.'); import main_fakedevice as m; print('has handler:', hasattr(m,'_handle_everai_dub')); print('consts:', m.EVERAI_ACCOUNTS_FILE)"
   ```
   Expected: `has handler: True` và in ra đường dẫn accounts.
   (Lưu ý: import main_fakedevice sẽ chạy toàn bộ patches — có thể in nhiều log `[local]...`; cũng có thể import lỗi vì `app_entry` ở cuối — nếu import lỗi ở `from app_entry import main`, ta vẫn kiểm tra được bằng cách đọc file. Nếu cách này fail, dùng cách thủ công: chạy app `py -3.12 main_fakedevice.py` nền rồi gọi fetch.)

3. Nếu import main_fakedevice bị lỗi do app_entry, kiểm tra thủ công: chạy app nền, gọi:
   ```
   curl -s -X POST http://127.0.0.1:8000/api/everai/dub -H "Content-Type: application/json" -d "{\"projectId\":\"p1_thu_n_h_a_qu_i_24e193d8\"}"
   ```
   Expected: `{"ok": false, "error": "..."}` (có thể lỗi vì thiếu account/credit — nhưng endpoint phải TỒN TẠI, không phải 404). KHÔNG cần chạy full dub (tốn credit + lâu).

## Ghi chú
- KHÔNG commit git.
- KHÔNG sửa các phần khác của 2 file (chỉ thêm block).
- Viết report vào `D:\ezmaxsub\.superpowers\sdd\everai-dubbing-integration\task-3-report.md`.
