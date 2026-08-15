# Fix Import Audio Button — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Sửa nút "Import Audio" trong tab Phụ đề để import file audio thật vào timeline (thêm overlay audio) — hiện luôn báo "File không tồn tại" vì frontend gửi đường dẫn file mà trình duyệt từ chối lộ.

**Architecture:** Đưa logic import-audio ra khỏi 2 bản `_handle_import_audio` trùng lặp trong `main_patched.py` / `main_fakedevice.py`, gom vào một hàm duy nhất `handle_import_audio(audio_bytes, audio_filename, ...)` trong `backend/everai_project.py` (file đã có sẵn, đã import ffmpeg/subprocess, đã được cả 2 launch file import — gom而非 tách file, tuân thủ taste "ít file hơn"). Middleware đổi từ đọc JSON-path sang đọc multipart `audio` upload, truyền bytes cho hàm chung. Frontend đổi từ `JSON.stringify({audioPath})` sang `FormData` upload file thật.

**Tech Stack:** Python 3.12, FastAPI/Starlette (multipart qua `python-multipart` đã có trong `requirements.txt`), vanilla JS (`fetch` + `FormData`), `ffmpeg.exe` (shipped tại `app/tools/ffmpeg/ffmpeg.exe`).

## Global Constraints

- **CWD khi chạy lệnh:** `D:\ezmaxsub\app`. Mọi lệnh `py -3.12 ...` và test đều chạy từ thư mục này.
- **Python:** 3.12 (lệnh `py -3.12`). Không dùng pytest — test là script `check_*.py` dùng `assert`, thoát mã 0=pass/≠0=fail, khớp convention `check_*.py` hiện có của repo.
- **Không sửa `.pyd`** (compiled Cython). Chỉ sửa `.py`/`.js`/`.html`.
- **ffmpeg:** phải tồn tại `app/tools/ffmpeg/ffmpeg.exe` (project-shipped). Test skip nếu thiếu.
- **DRY:** `main_patched.py` và `main_fakedevice.py` phải dùng chung `handle_import_audio` từ `backend/everai_project.py` — không copy logic.
- **Giữ chuỗi UI tiếng Việt** nguyên như cũ (không đổi copy/alert).
- **Commit trailer (bắt buộc)** mỗi commit kết thúc bằng:
  ```
  Co-authored-by: CommandCodeBot <noreply@commandcode.ai>
  ```
  Truyền message qua HEREDOC (`git commit -F - <<'EOF' ... EOF`).

## File Structure

| File | Trách nhiệm | Create/Modify |
|------|-------------|---------------|
| `app/backend/everai_project.py` | Thêm `probe_audio_duration()` + `handle_import_audio()` — logic import audio duy nhất, testable | Modify (append 2 hàm + `import time`) |
| `app/check_import_audio.py` | Test TDD red/green cho `handle_import_audio` | Create |
| `app/main_patched.py` | Middleware `/api/import-audio` đọc multipart + gọi hàm chung; xóa `_handle_import_audio` cũ | Modify |
| `app/main_fakedevice.py` | Như trên (giữ sync với main_patched) | Modify |
| `app/frontend/everai_dub.js` | Nút Import Audio upload `FormData` file thật thay vì gửi path JSON | Modify |

**Interfaces contract (xác định bởi Task 1, tiêu thụ bởi Task 2/3/4):**
- `handle_import_audio(audio_bytes: bytes, audio_filename: str, project_id: str|None = None, ffmpeg: str|None = None) -> dict`
  - Trả `{"ok": True, "audioPath": str, "duration": float, "overlayId": str}` khi thành công.
  - Trả `{"ok": False, "error": str}` khi lỗi.
- Endpoint `POST /api/import-audio`: nhận multipart form field `audio` (bắt buộc, file) + `projectId` (tuỳ chọn, string). Response = JSON trả từ `handle_import_audio`.

---

### Task 1: Handler chia sẻ + test TDD trong `everai_project.py`

**Files:**
- Modify: `app/backend/everai_project.py` (thêm `import time` ở đầu; append 2 hàm cuối file)
- Test: `app/check_import_audio.py` (create)

**Interfaces:**
- Produces: `handle_import_audio(audio_bytes, audio_filename, project_id=None, ffmpeg=None) -> dict` và `probe_audio_duration(audio_path, ffmpeg) -> float` trong module `backend.everai_project`.
- Consumes (từ chính module đó, đã có sẵn): `find_latest_project_id()`, `load_project(project_id)`, `save_project(project_id, project)`, `audio_dir_for_project(project)`; module global `PROJECTS_DIR` (test monkeypatch nó).

- [ ] **Step 1: Viết test failing `check_import_audio.py`**

Tạo `app/check_import_audio.py` với nội dung:

```python
"""Test handle_import_audio (TDD) — import audio overlay vao project.

Chay tu D:\\ezmaxsub\\app:  py -3.12 check_import_audio.py
Exit 0 = pass, !=0 = fail.
"""
import io
import json
import os
import struct
import sys
import tempfile
import wave

sys.path.insert(0, os.getcwd())

import backend.everai_project as ep
from backend.everai_project import handle_import_audio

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
    assert r.get("ok") is False and "rong" in r.get("error", "").lower(), r
    print("PASS test_empty")


if __name__ == "__main__":
    test_basic()
    test_empty()
    print("ALL TESTS PASSED")
```

- [ ] **Step 2: Chạy test, xác nhận FAIL (red)**

Chạy từ `D:\ezmaxsub\app`:
```
py -3.12 check_import_audio.py
```
Expected: FAIL với `ImportError: cannot import name 'handle_import_audio' from 'backend.everai_project'` (hàm chưa tồn tại).

- [ ] **Step 3: Thêm `import time` vào `everai_project.py`**

Trong `app/backend/everai_project.py`, sửa 4 dòng import đầu thành 5 dòng (thêm `import time`):

old_string:
```
"""Helpers: đọc project EzMaxSub, build SRT, cắt audio theo segment."""
import json
import os
import subprocess
import tempfile
```
new_string:
```
"""Helpers: đọc project EzMaxSub, build SRT, cắt audio theo segment."""
import json
import os
import subprocess
import tempfile
import time
```

- [ ] **Step 4: Append 2 hàm `probe_audio_duration` + `handle_import_audio` cuối `everai_project.py`**

Thêm vào cuối file `app/backend/everai_project.py` (sau hàm `split_audio_by_segments` cuối cùng):

```python


def probe_audio_duration(audio_path, ffmpeg):
    """Trả duration (giây) của file audio qua ffmpeg, hoặc 0.0 nếu không đọc được."""
    r = subprocess.run(
        [ffmpeg, "-i", audio_path, "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    for line in (r.stderr or "").split("\n"):
        if "Duration:" in line:
            try:
                dur_str = line.split("Duration:")[1].split(",")[0].strip()
                parts = dur_str.split(":")
                return float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])
            except Exception:
                return 0.0
    return 0.0


def handle_import_audio(audio_bytes, audio_filename, project_id=None, ffmpeg=None):
    """Import file audio (bytes upload) vào timeline project — thêm overlay audio.

    Nhận bytes thay vì đường dẫn vì trình duyệt không lộ file.path.

    Returns: dict {ok, error?, audioPath?, duration?, overlayId?}
    """
    try:
        if not audio_bytes:
            return {"ok": False, "error": "File audio rỗng"}
        if ffmpeg is None:
            ffmpeg = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                "tools", "ffmpeg", "ffmpeg.exe",
            )
        if not os.path.isfile(ffmpeg):
            return {"ok": False, "error": f"Không tìm thấy ffmpeg: {ffmpeg}"}

        if not project_id:
            project_id = find_latest_project_id()
        if not project_id:
            return {"ok": False, "error": "Không tìm thấy project"}

        full_project = load_project(project_id)
        out_dir = audio_dir_for_project(full_project)
        os.makedirs(out_dir, exist_ok=True)

        ext = os.path.splitext(audio_filename)[1] or ".mp3"
        if not ext.startswith("."):
            ext = "." + ext
        dest_name = f"imported_{int(time.time())}{ext}"
        dest_path = os.path.join(out_dir, dest_name)
        with open(dest_path, "wb") as f:
            f.write(audio_bytes)

        audio_duration = probe_audio_duration(dest_path, ffmpeg)
        if audio_duration <= 0:
            try:
                os.remove(dest_path)
            except OSError:
                pass
            return {"ok": False, "error": "Không đọc được duration audio. Kiểm tra file có phải audio hợp lệ không."}

        if "overlays" not in full_project:
            full_project["overlays"] = []
        overlay_id = f"{int(time.time() * 1000)}_{os.urandom(4).hex()}"
        full_project["overlays"].append({
            "id": overlay_id,
            "type": "audio",
            "src": dest_path,
            "startTime": 0,
            "endTime": audio_duration,
            "layer": 1,
            "volume": 1,
        })

        save_project(project_id, full_project)
        print(f"[ImportAudio] Imported {audio_filename} -> {dest_path}, duration={audio_duration:.2f}s, overlay={overlay_id}")
        return {"ok": True, "audioPath": dest_path, "duration": audio_duration, "overlayId": overlay_id}
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {"ok": False, "error": f"Lỗi nội bộ: {e}"}
```

- [ ] **Step 5: Chạy test, xác nhận PASS (green)**

Chạy từ `D:\ezmaxsub\app`:
```
py -3.12 check_import_audio.py
```
Expected: in ra `PASS test_basic`, `PASS test_empty`, `ALL TESTS PASSED`, exit 0.

Nếu FAIL vì "không thấy ffmpeg": xác nhận `app/tools/ffmpeg/ffmpeg.exe` tồnạp; nếu thiếu, test skip — nhưng production vẫn cần nó.

- [ ] **Step 6: Commit**

```bash
cd D:\ezmaxsub\app
git add backend/everai_project.py check_import_audio.py
git commit -F - <<'EOF'
fix(import-audio): add shared handle_import_audio + tests

Tách logic import audio ra everai_project.py, nhận bytes thay vì
đường dẫn (browser không lộ file.path).

Co-authored-by: CommandCodeBot <noreply@commandcode.ai>
EOF
```

---

### Task 2: Middleware `main_patched.py` — multipart + hàm chung

**Files:**
- Modify: `app/main_patched.py` (block `/api/import-audio` ở dòng 557-566; xóa hàm `_handle_import_audio` ở dòng 817-884)

**Interfaces:**
- Consumes: `handle_import_audio` từ Task 1.

- [ ] **Step 1: Đổi block middleware `/api/import-audio` sang multipart**

Trong `app/main_patched.py`, thay block:

old_string (dòng 557-566, indent 16/20 spaces):
```
                if request.url.path == "/api/import-audio" and request.method == "POST":
                    import json as _json
                    body = await request.body()
                    try:
                        payload = _json.loads(body or b"{}")
                    except Exception:
                        return JSONResponse({"ok": False, "error": "JSON lỗi"}, status_code=400)
                    import anyio
                    result = await anyio.to_thread.run_sync(_handle_import_audio, payload)
                    return JSONResponse(result)
```
new_string:
```
                if request.url.path == "/api/import-audio" and request.method == "POST":
                    try:
                        form = await request.form()
                    except Exception:
                        return JSONResponse({"ok": False, "error": "Multipart form lỗi"}, status_code=400)
                    upload = form.get("audio")
                    if upload is None or not getattr(upload, "filename", None):
                        return JSONResponse({"ok": False, "error": "Thiếu file audio"}, status_code=400)
                    import anyio
                    from backend.import_audio_helper import handle_import_audio
                    audio_bytes = await upload.read()
                    result = await anyio.to_thread.run_sync(
                        handle_import_audio, audio_bytes, upload.filename, form.get("projectId")
                    )
                    return JSONResponse(result)
```

> **Lưu ý quan trọng (sửa ở Step 2):** dòng `from backend.import_audio_helper import handle_import_audio` là SAI — Task 1 đặt hàm trong `backend.everai_project`. Step 2 sẽ sửa lại đúng. Viết sai cố ý này để Step 2 có một edit riêng rõ ràng (tránh quên).

- [ ] **Step 2: Sửa import đúng module `everai_project`**

old_string:
```
                    from backend.import_audio_helper import handle_import_audio
```
new_string:
```
                    from backend.everai_project import handle_import_audio
```

- [ ] **Step 3: Xóa hàm `_handle_import_audio` cũ (dead code)**

Trong `app/main_patched.py`, xóa toàn bộ hàm (dòng 817-884). Dùng edit_file với old_string = toàn bộ hàm, new_string rỗng.

old_string (toàn bộ hàm — xóa sạch):
```
def _handle_import_audio(payload):
    """Import file audio vào timeline (thêm overlay audio)."""
    try:
        from backend.everai_project import (
            load_project, save_project, audio_dir_for_project, find_latest_project_id)
        import subprocess as _sp
        import shutil
        import time as _time

        audio_path = payload.get("audioPath")
        if not audio_path or not os.path.isfile(audio_path):
            return {"ok": False, "error": f"File không tồn tại: {audio_path}"}

        project_id = payload.get("projectId")
        if not project_id:
            project_id = find_latest_project_id()
        if not project_id:
            return {"ok": False, "error": "Không tìm thấy project"}

        full_project = load_project(project_id)
        out_dir = audio_dir_for_project(full_project)
        os.makedirs(out_dir, exist_ok=True)

        # Copy file vào thư mục audio của project
        ext = os.path.splitext(audio_path)[1] or ".mp3"
        dest_name = f"imported_{int(_time.time())}{ext}"
        dest_path = os.path.join(out_dir, dest_name)
        shutil.copy2(audio_path, dest_path)

        # Lấy duration bằng ffmpeg
        EVERAI_FFMPEG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools", "ffmpeg", "ffmpeg.exe")
        probe_cmd = [EVERAI_FFMPEG, "-i", dest_path, "-f", "null", "-"]
        probe_r = _sp.run(probe_cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        audio_duration = 0.0
        for line in (probe_r.stderr or "").split("\n"):
            if "Duration:" in line:
                try:
                    dur_str = line.split("Duration:")[1].split(",")[0].strip()
                    parts = dur_str.split(":")
                    audio_duration = float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])
                except Exception:
                    pass
                break

        if audio_duration <= 0:
            return {"ok": False, "error": "Không đọc được duration audio. Kiểm tra file có phải audio hợp lệ không."}

        # Thêm overlay audio vào project
        if "overlays" not in full_project:
            full_project["overlays"] = []
        overlay_id = f"{int(_time.time()*1000)}_{os.urandom(4).hex()}"
        full_project["overlays"].append({
            "id": overlay_id,
            "type": "audio",
            "src": dest_path,
            "startTime": 0,
            "endTime": audio_duration,
            "layer": 1,
            "volume": 1
        })

        save_project(project_id, full_project)
        print(f"[ImportAudio] Imported {audio_path} -> {dest_path}, duration={audio_duration:.2f}s, overlay={overlay_id}")
        return {"ok": True, "audioPath": dest_path, "duration": audio_duration, "overlayId": overlay_id}
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {"ok": False, "error": f"Lỗi nội bộ: {e}"}


```
new_string: (rỗng — để edit_file xóa đoạn, bao gồm 2 dòng trắng phía sau)

> Nếu edit_file báo "non-unique", thêm context dòng trước `def _handle_import_audio` (dòng trắng + comment section) để khoá vị trí.

- [ ] **Step 4: Smoke-check cú pháp**

```
py -3.12 -c "import ast; ast.parse(open(r'D:\ezmaxsub\app\main_patched.py', encoding='utf-8').read()); print('OK syntax')"
```
Expected: `OK syntax`.

- [ ] **Step 5: Verify integration (manual, cần server chạy)**

Term 1 — start server (nền):
```
cd D:\ezmaxsub\app
py -3.12 main_patched.py
```
Term 2 — tạo 1 file wav test rồi upload multipart:
```
cd D:\ezmaxsub\app
py -3.12 -c "import wave,struct,io; b=io.BytesIO(); w=wave.open(b,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(struct.pack('<h',16000)*8000); open('t.wav','wb').write(b.getvalue())"
curl.exe -s -F "audio=@t.wav" http://127.0.0.1:8000/api/import-audio
```
Expected: JSON `{"ok":true,"audioPath":"...","duration":1.0,"overlayId":"..."}`.
Nếu trả `{"ok":false,"error":"Không tìm thấy project"}`: app chưa có project nào — mở trình duyệt `http://127.0.0.1:8000`, import 1 video bất kỳ rồi thử lại.

Dọn dẹp: tắt server (Ctrl+C term 1), xoá `app\t.wav`.

- [ ] **Step 6: Commit**

```bash
cd D:\ezmaxsub\app
git add main_patched.py
git commit -F - <<'EOF'
fix(import-audio): main_patched multipart upload + shared handler

Middleware đọc multipart form 'audio' thay vì JSON path; xoá bản
_handle_import_audio trùng lặp.

Co-authored-by: CommandCodeBot <noreply@commandcode.ai>
EOF
```

---

### Task 3: Middleware `main_fakedevice.py` — multipart + hàm chung

**Files:**
- Modify: `app/main_fakedevice.py` (block `/api/import-audio` ở dòng 549-558; xóa hàm `_handle_import_audio` ở dòng 771-837)

**Interfaces:**
- Consumes: `handle_import_audio` từ Task 1.

- [ ] **Step 1: Đổi block middleware `/api/import-audio` sang multipart**

Trong `app/main_fakedevice.py`, thay block:

old_string (dòng 549-558):
```
                if request.url.path == "/api/import-audio" and request.method == "POST":
                    import json as _json
                    body = await request.body()
                    try:
                        payload = _json.loads(body or b"{}")
                    except Exception:
                        return JSONResponse({"ok": False, "error": "JSON lỗi"}, status_code=400)
                    import anyio
                    result = await anyio.to_thread.run_sync(_handle_import_audio, payload)
                    return JSONResponse(result)
```
new_string:
```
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
```

(Lần này import đúng ngay từ đầu — `backend.everai_project`.)

- [ ] **Step 2: Xóa hàm `_handle_import_audio` cũ (dead code)**

Trong `app/main_fakedevice.py`, xóa toàn bộ hàm (dòng 771-837). Khác bản `main_patched.py` ở dòng ffmpeg: dùng `EVERAI_FFMPEG` module-level thay vì định nghĩa local.

old_string (toàn bộ hàm — xóa sạch):
```
def _handle_import_audio(payload):
    """Import file audio vào timeline (thêm overlay audio)."""
    try:
        from backend.everai_project import (
            load_project, save_project, audio_dir_for_project, find_latest_project_id)
        import subprocess as _sp
        import shutil
        import time as _time

        audio_path = payload.get("audioPath")
        if not audio_path or not os.path.isfile(audio_path):
            return {"ok": False, "error": f"File không tồn tại: {audio_path}"}

        project_id = payload.get("projectId")
        if not project_id:
            project_id = find_latest_project_id()
        if not project_id:
            return {"ok": False, "error": "Không tìm thấy project"}

        full_project = load_project(project_id)
        out_dir = audio_dir_for_project(full_project)
        os.makedirs(out_dir, exist_ok=True)

        # Copy file vào thư mục audio của project
        ext = os.path.splitext(audio_path)[1] or ".mp3"
        dest_name = f"imported_{int(_time.time())}{ext}"
        dest_path = os.path.join(out_dir, dest_name)
        shutil.copy2(audio_path, dest_path)

        # Lấy duration bằng ffmpeg
        probe_cmd = [EVERAI_FFMPEG, "-i", dest_path, "-f", "null", "-"]
        probe_r = _sp.run(probe_cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        audio_duration = 0.0
        for line in (probe_r.stderr or "").split("\n"):
            if "Duration:" in line:
                try:
                    dur_str = line.split("Duration:")[1].split(",")[0].strip()
                    parts = dur_str.split(":")
                    audio_duration = float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])
                except Exception:
                    pass
                break

        if audio_duration <= 0:
            return {"ok": False, "error": "Không đọc được duration audio. Kiểm tra file có phải audio hợp lệ không."}

        # Thêm overlay audio vào project
        if "overlays" not in full_project:
            full_project["overlays"] = []
        overlay_id = f"{int(_time.time()*1000)}_{os.urandom(4).hex()}"
        full_project["overlays"].append({
            "id": overlay_id,
            "type": "audio",
            "src": dest_path,
            "startTime": 0,
            "endTime": audio_duration,
            "layer": 1,
            "volume": 1
        })

        save_project(project_id, full_project)
        print(f"[ImportAudio] Imported {audio_path} -> {dest_path}, duration={audio_duration:.2f}s, overlay={overlay_id}")
        return {"ok": True, "audioPath": dest_path, "duration": audio_duration, "overlayId": overlay_id}
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {"ok": False, "error": f"Lỗi nội bộ: {e}"}


```
new_string: (rỗng)

- [ ] **Step 3: Smoke-check cú pháp**

```
py -3.12 -c "import ast; ast.parse(open(r'D:\ezmaxsub\app\main_fakedevice.py', encoding='utf-8').read()); print('OK syntax')"
```
Expected: `OK syntax`.

- [ ] **Step 4: Verify integration (manual, cần server chạy)**

Term 1:
```
cd D:\ezmaxsub\app
py -3.12 main_fakedevice.py
```
Term 2:
```
cd D:\ezmaxsub\app
py -3.12 -c "import wave,struct,io; b=io.BytesIO(); w=wave.open(b,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(struct.pack('<h',16000)*8000); open('t.wav','wb').write(b.getvalue())"
curl.exe -s -F "audio=@t.wav" http://127.0.0.1:8000/api/import-audio
```
Expected: JSON `{"ok":true,...}` (hoặc `"Không tìm thấy project"` nếu chưa có project).
Dọn dẹp: tắt server, xoá `app\t.wav`.

- [ ] **Step 5: Commit**

```bash
cd D:\ezmaxsub\app
git add main_fakedevice.py
git commit -F - <<'EOF'
fix(import-audio): main_fakedevice multipart upload + shared handler

Đồng bộ với main_patched: đọc multipart form 'audio', xoá bản
_handle_import_audio trùng lặp.

Co-authored-by: CommandCodeBot <noreply@commandcode.ai>
EOF
```

---

### Task 4: Frontend `everai_dub.js` — upload FormData

**Files:**
- Modify: `app/frontend/everai_dub.js` (block change handler ở dòng 149-181)

**Interfaces:**
- Consumes: endpoint `POST /api/import-audio` nhận multipart field `audio` (Task 2/3).

- [ ] **Step 1: Thay fetch JSON-path bằng FormData upload**

Trong `app/frontend/everai_dub.js`, thay block:

old_string (dòng 157-163):
```
        // Send file path via IPC (Electron) or use file.name for web
        var filePath = file.path || file.name;
        fetch("/api/import-audio", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ audioPath: filePath }),
        })
```
new_string:
```
        // Upload bytes file thật qua multipart (browser không lộ file.path)
        var fd = new FormData();
        fd.append("audio", file, file.name);
        fetch("/api/import-audio", {
          method: "POST",
          body: fd,
        })
```

(Không set `Content-Type` — trình duyệt tự set `multipart/form-data; boundary=...`.)

- [ ] **Step 2: Verify manual qua UI**

Term 1 — start server:
```
cd D:\ezmaxsub\app
py -3.12 main_patched.py
```
Term 2 — mở trình duyệt: `http://127.0.0.1:8000`. Vào tab Phụ đề, import 1 video, đợi có project. Click nút "Import Audio" (nút xanh lá, trong aside EverAI), chọn 1 file `.mp3`/`.wav`/`.m4a`.
Expected: alert `Đã import audio vào timeline!\nDuration: X.Xs`, rồi trang tự reload. Trước đây: alert `Lỗi import audio: File không tồn tại: <tên file>`.

Dọn dẹp: tắt server.

- [ ] **Step 3: Commit**

```bash
cd D:\ezmaxsub\app
git add frontend/everai_dub.js
git commit -F - <<'EOF'
fix(import-audio): frontend upload FormData thay vì gửi path

Browser không lộ file.path; đổi sang multipart upload bytes file thật.

Co-authored-by: CommandCodeBot <noreply@commandcode.ai>
EOF
```

---

## Self-Review (đã chạy)

**1. Spec coverage:** Lỗi gốc = "frontend gửi path, browser giấu path → backend không thấy file". 
- Sửa frontend gửi bytes (FormData) → Task 4.
- Backend nhận bytes multipart + lưu → Task 1 (`handle_import_audio`) + Task 2/3 (middleware).
- Khử trùng lặp giữa 2 launch file → Task 1 (gom vào 1 hàm) + Task 2/3 (xoá bản cũ).
Đủ.

**2. Placeholder scan:** Không có "TBD/TODO/implement later". Mọi code block có code thật. Verify steps có lệnh + expected output cụ thể.

**3. Type consistency:** `handle_import_audio(audio_bytes, audio_filename, project_id=None, ffmpeg=None)` — Task 1 định nghĩa, Task 2/3 gọi đúng tham số `(audio_bytes, upload.filename, form.get("projectId"))` (truyền đúng 3 đối số positional: audio_bytes, audio_filename, project_id; `ffmpeg` dùng default). Task 4 gửi multipart field tên `audio` + tên file = `file.name` → khớp `upload.filename` bên backend. JSON response field `ok`/`duration`/`error` khớp giữa handler (Task 1) và alert JS (Task 4 giữ nguyên).

**Lưu ý implementation cho người thực hiện Task 2:** Task 2 có cố ý 2 step (Step 1 viết import sai `backend.import_audio_helper`, Step 2 sửa đúng `backend.everai_project`) — làm đúng cả 2, đừng bỏ qua Step 2.

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-08-12-fix-import-audio.md`. Two execution options:

**1. Subagent-Driven (recommended)** — Tôi dispatch 1 subagent mỗi task, review giữa các task, iteration nhanh.

**2. Inline Execution** — Thực thi tuần tự task trong session này, checkpoint review.

Chọn cách nào?
