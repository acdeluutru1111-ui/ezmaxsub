"""Helpers: đọc project EzMaxSub, build SRT, cắt audio theo segment."""
import json
import os
import subprocess
import tempfile
import time
from threading import Lock

_PROJECT_LOCKS = {}
_PROJECT_LOCKS_GUARD = Lock()


def _project_lock(project_id):
    with _PROJECT_LOCKS_GUARD:
        return _PROJECT_LOCKS.setdefault(str(project_id), Lock())

ROAMING = os.environ.get("APPDATA", os.path.expanduser("~"))
PROJECTS_DIR = os.path.join(ROAMING, "com.ezmaxsub.app", "projects")


def projects_dir():
    return PROJECTS_DIR


def find_latest_project_id():
    """Tìm project mới nhất (theo mtime của project.json) trong projects dir.

    Trả project_id (tên thư mục) hoặc None nếu không có project nào.
    """
    if not os.path.isdir(PROJECTS_DIR):
        return None
    best = None
    best_mtime = -1
    for name in os.listdir(PROJECTS_DIR):
        pj = os.path.join(PROJECTS_DIR, name, "project.json")
        if not os.path.isfile(pj):
            continue
        try:
            mtime = os.path.getmtime(pj)
        except OSError:
            continue
        if mtime > best_mtime:
            best_mtime = mtime
            best = name
    return best


def load_project(project_id):
    path = os.path.join(PROJECTS_DIR, project_id, "project.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_project(project_id, project):
    path = os.path.join(PROJECTS_DIR, project_id, "project.json")
    directory = os.path.dirname(path)
    os.makedirs(directory, exist_ok=True)
    temp_path = f"{path}.tmp-{os.getpid()}-{time.time_ns()}"
    try:
        with open(temp_path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(project, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp_path, path)
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


def segment_text(seg, fields=("translation", "dubbingText", "text")):
    """Text hiển thị/dub của segment — lấy field đầu tiên có giá trị.

    Ưu tiên translation (bản đầy đủ) để audio đọc đúng nội dung hiển thị.
    """
    for f in fields:
        v = seg.get(f)
        if v:
            return str(v)
    return ""


def _norm(t):
    return " ".join(str(t).split()).lower()


def match_segments_by_selected_text(project, selected_text):
    """Trả danh sách segment khớp vùng text được bôi đen.

    selected_text là text thu được từ bôi đen trong UI. Nó có thể là:
    - nhiều dòng (mỗi dòng 1 câu) — do bôi đen từng card
    - 1 khối text liền (kéo chuột qua nhiều card dính nhau)
    - 1 phần giữa câu (bôi đen không trọn câu)

    Chiến lược: với mỗi dòng (hoặc toàn bộ nếu không có dòng), tìm tất cả
    segment có text xuất hiện trong vùng chọn (hoặc vùng chọn xuất hiện
    trong text segment). Gộp segment duy nhất, giữ thứ tự trong project.
    """
    if not selected_text:
        return []
    lines = [l.strip() for l in selected_text.splitlines() if l.strip()]
    if not lines:
        return []
    segments = project.get("segments", [])
    if not segments:
        return []

    def match_one(chunk):
        """Trả (segment, None) nếu khớp 1 segment, hoặc (None, list) nhiều segment dính nhau."""
        norm_chunk = _norm(chunk)
        if not norm_chunk:
            return None, []
        # 1) Segment chứa toàn bộ chunk (bôi đen 1 câu / giữa câu)
        for seg in segments:
            txt = _norm(segment_text(seg))
            if txt and (norm_chunk in txt or txt in norm_chunk):
                return seg, []
        # 2) Chunk là khối dính nhiều câu → tìm segment nào có text xuất hiện trong chunk
        found = []
        for seg in segments:
            txt = _norm(segment_text(seg))
            if txt and txt in norm_chunk:
                found.append(seg)
        if found:
            # Sắp theo thứ tự segment xuất hiện trong project (đã duyệt tuần tự)
            return None, found
        return None, []

    picked_ids = set()
    picked = []
    for line in lines:
        seg, many = match_one(line)
        if many:
            for s in many:
                if s.get("id") not in picked_ids:
                    picked_ids.add(s.get("id"))
                    picked.append(s)
        elif seg and seg.get("id") not in picked_ids:
            picked_ids.add(seg.get("id"))
            picked.append(seg)
    return picked


def build_srt_from_project(project, field="translation"):
    """Tạo SRT từ segments. Field ưu tiên: translation (bản đầy đủ) → dubbingText → text.

    Bỏ bản rút gọn: luôn gửi bản dịch ĐẦY ĐỦ lên EverAI để audio đọc đúng
    những gì hiển thị trên preview/export.
    """
    lines = []
    n = 0
    for seg in project.get("segments", []):
        text = (seg.get(field) or seg.get("dubbingText") or seg.get("text") or "").strip()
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


def unique_everai_audio_path(out_dir, project_id, overlay_id, ext=".mp3"):
    safe_project = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in str(project_id))
    safe_overlay = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in str(overlay_id))
    ext = ext if str(ext).startswith(".") else f".{ext}"
    return os.path.join(out_dir, f"everai_dub_{safe_project}_{safe_overlay}{ext}")


def split_srt_into_chunks(srt_text, max_chars=2800):
    """Chia SRT thành các chunk ≤ max_chars ký tự, giữ nguyên cue nguyên vẹn.

    Trả list các chuỗi SRT con. Không cắt giữa cue — mỗi chunk kết thúc
    ở ranh giới cue (để EverAI không nhận cue cụt).
    """
    blocks = [b for b in srt_text.strip().split("\n\n") if b.strip()]
    chunks = []
    current = []
    current_len = 0
    for block in blocks:
        block_len = len(block) + 2  # + "\n\n"
        if current and current_len + block_len > max_chars:
            chunks.append("\n\n".join(current) + "\n")
            current = []
            current_len = 0
        current.append(block)
        current_len += block_len
    if current:
        chunks.append("\n\n".join(current) + "\n")
    return chunks


def _fmt_srt_timestamp(seconds):
    total_ms = max(0, int(round(float(seconds) * 1000)))
    hours, remainder = divmod(total_ms, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    seconds_value, milliseconds = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{seconds_value:02d},{milliseconds:03d}"


def _segment_srt_text(seg, index, base_time):
    start = float(seg.get("startTime", 0) or 0) - base_time
    end = float(seg.get("endTime", 0) or 0) - base_time
    text = segment_text(seg).strip()
    return "\n".join([
        str(index),
        f"{_fmt_srt_timestamp(start)} --> {_fmt_srt_timestamp(end)}",
        text,
    ])


def build_srt_chunks(segments, max_chars=2600):
    """Build normalized, timeline-aware SRT chunks for EverAI dubbing.

    Each chunk keeps complete cues and preserves gaps between cues. Timestamps
    are shifted so the first cue starts at zero; the caller places the returned
    audio at ``timelineStart``. A single oversized cue is retained intact.
    """
    limit = max(1, int(max_chars))
    usable = []
    for order, seg in enumerate(segments or []):
        if not isinstance(seg, dict):
            continue
        try:
            start = float(seg.get("startTime", 0) or 0)
            end = float(seg.get("endTime", 0) or 0)
        except (TypeError, ValueError):
            continue
        if end <= start or not segment_text(seg).strip():
            continue
        usable.append((start, order, seg))
    usable.sort(key=lambda item: (item[0], item[1]))

    chunks = []
    current = []

    def rendered(items):
        base = float(items[0][2].get("startTime", 0) or 0)
        blocks = [_segment_srt_text(item[2], index, base) for index, item in enumerate(items, 1)]
        return "\n\n".join(blocks) + "\n", base

    def flush():
        if not current:
            return
        srt, timeline_start = rendered(current)
        last = current[-1][2]
        chunks.append({
            "chunkIndex": len(chunks),
            "segmentIds": [item[2].get("id") for item in current if item[2].get("id") is not None],
            "timelineStart": timeline_start,
            "timelineEnd": float(last.get("endTime", timeline_start) or timeline_start),
            "srt": srt,
        })

    for item in usable:
        if not current:
            current.append(item)
            continue
        previous = current[-1][2]
        gap = item[0] - float(previous.get("endTime", item[0]) or item[0])
        candidate = current + [item]
        candidate_srt, _ = rendered(candidate)
        near_limit_gap = gap >= 1.5 and len(rendered(current)[0]) >= limit * 0.7
        if len(candidate_srt) > limit or near_limit_gap:
            flush()
            current = [item]
        else:
            current.append(item)
    flush()
    return chunks


def merge_audio_chunks(chunk_files, output_path, ffmpeg, log_fn=lambda m: print(m)):
    """Ghép nhiều file audio (mỗi chunk 1 file) thành 1 bằng ffmpeg concat.

    Trả output_path nếu thành công, None nếu lỗi. Dùng filter_complex concat
    để xử lý codec khác nhau giữa các chunk.
    """
    if not chunk_files:
        return None
    if len(chunk_files) == 1:
        import shutil
        shutil.copy2(chunk_files[0], output_path)
        return output_path

    inputs = []
    filter_parts = []
    for i, fp in enumerate(chunk_files):
        inputs.extend(["-i", fp])
        filter_parts.append(f"[{i}:a]")
    filter_graph = "".join(filter_parts) + f"concat=n={len(chunk_files)}:v=0:a=1[out]"
    cmd = [ffmpeg, "-y"] + inputs + ["-filter_complex", filter_graph, "-map", "[out]", output_path]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0:
        log_fn(f"[everai] Merge lỗi: {r.stderr[-300:]}")
        return None
    return output_path if os.path.exists(output_path) and os.path.getsize(output_path) > 100 else None


def split_audio_by_segments(full_audio, segments, out_dir, ffmpeg, log_fn=lambda m: print(m)):
    """Cắt full_audio thành từng file theo startTime/endTime của segment.
    Trả list {id, path, duration_sec} cho segment có thời gian hợp lệ."""
    results = []
    for seg in segments:
        sid = seg.get("id")
        start, end = seg.get("startTime", 0), seg.get("endTime", 0)
        text = (seg.get("translation") or seg.get("dubbingText") or "").strip()
        if not sid or not text or end <= start:
            continue
        out = os.path.join(out_dir, f"tts_{sid}.mp3")
        dur = round(end - start, 3)
        cmd = [ffmpeg, "-y", "-i", full_audio,
               "-ss", f"{start:.3f}", "-to", f"{end:.3f}",
               "-c:a", "libmp3lame", "-q:a", "4", out]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        if r.returncode == 0 and os.path.exists(out) and os.path.getsize(out) > 100:
            results.append({"id": sid, "path": out, "duration_sec": dur})
        else:
            log_fn(f"[everai] Cắt lỗi segment {sid}: {r.stderr[-200:]}")
    return results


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

        # Probe audio outside the lock (no shared state)
        ext = os.path.splitext(audio_filename)[1] or ".mp3"
        if not ext.startswith("."):
            ext = "." + ext
        overlay_id = f"{int(time.time() * 1000)}_{os.urandom(4).hex()}"
        dest_name = f"imported_{overlay_id}{ext}"

        lock = _project_lock(project_id)
        with lock:
            full_project = load_project(project_id)
            out_dir = audio_dir_for_project(full_project)
            os.makedirs(out_dir, exist_ok=True)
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
