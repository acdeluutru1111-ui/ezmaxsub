# Task 2 Brief — Lightweight media metadata probing

Read this first; it is the exact requirements for Task 2.

Context: Task 1 added RED tests for runtime preview and metadata. This task implements only the metadata layer; runtime controller work is a later task.

Owned files:
- Create `app/preview_metadata.py`.
- Modify `app/main_patched.py` and `app/main_fakedevice.py` to expose the metadata endpoint.
- Modify `app/check_oneclick_preview_route.py` only if needed to add focused metadata checks.
- Do not modify frontend production files.

Required helper:

```python
probe_preview_metadata(source_path: str) -> dict
```

Return exactly these success fields:

```python
{"ok": True, "frameRate": float, "frameCount": int, "duration": float, "isVfr": bool}
```

Return `{ok: False, error: str}` for missing/invalid input or probe failure.

Use the bundled FFmpeg tool directory to locate `ffprobe.exe` first and fall back to `ffmpeg.exe -i` only when ffprobe is unavailable. Parse frame rate, frame count, duration, and CFR/VFR indicators. Cache results in a bounded in-memory dictionary keyed by absolute path, file size, and modification time. Never render or encode video.

Expose `GET /api/transcript/preview-metadata?path=<local path>` in both entrypoints. Validate the path, run probing off the event loop, and return the exact JSON result. Use the existing Python compatibility patterns and do not touch `.pyd` files.

Testing:
- Add a focused test that calls the helper with a small fixture or an existing local media file when available.
- Test missing input returns `ok == False`.
- Test successful metadata has `frameRate > 0`, `frameCount >= 4`, and boolean `isVfr`.
- The full check script still has a later runtime contract RED failure; report that separately rather than treating it as a metadata failure.
- Run Python 3.12 compile checks for both entrypoints.

Write the full report to `.superpowers/sdd/runtime-composited-preview/task-2-report.md`. No Git commits are possible in this workspace.
