# Task 2 Brief: Helper build SRT từ project.json + cắt audio theo segment

**Files:**
- Create: `D:\ezmaxsub\app\backend\everai_project.py`

**Consumes:** `EverAIClient` từ Task 1 (`dub_srt`, `download_audio`) — đã tồn tại tại `backend/everai_dub.py`.

**Produces:**
- `projects_dir() -> str` — `C:\Users\<user>\AppData\Roaming\com.ezmaxsub.app\projects`
- `load_project(project_id: str) -> dict` — đọc `{projects_dir}/{project_id}/project.json`
- `save_project(project_id, project: dict) -> None`
- `build_srt_from_project(project: dict, field: str = "dubbingText") -> tuple[str, int]` — trả `(srt_text, n_segments)`
- `audio_dir_for_project(project: dict) -> str` — thư mục video (`os.path.dirname(videoPath)`), fallback temp
- `split_audio_by_segments(full_audio: str, segments: list, out_dir: str, ffmpeg: str, log_fn) -> list[dict]` — trả `[{id, path, duration_sec}]`

## Code đầy đủ (copy chính xác)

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

## Kiểm tra

```bash
cd D:\ezmaxsub\app
set PYTHONIOENCODING=utf-8&& py -3.12 -c "import sys; sys.path.insert(0,'.'); from backend.everai_project import load_project,build_srt_from_project; p=load_project('p1_thu_n_h_a_qu_i_24e193d8'); srt,n=build_srt_from_project(p); print('segments:',n,'chars:',len(srt)); print(srt[:300])"
```
Expected: in `segments: 76` (hoặc ~76) và SRT tiếng Việt (dubbingText), ~300 ký tự đầu.

## Ghi chú
- KHÔNG commit git.
- Viết report vào `D:\ezmaxsub\.superpowers\sdd\everai-dubbing-integration\task-2-report.md`.
