# EverAI Timeline Chunk TTS Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Split EverAI dubbing requests into safe SRT chunks and insert every returned audio file unchanged at the chunk's original timeline position.

**Architecture:** Keep chunk construction and timestamp normalization in `backend/everai_project.py`. Make both patched entrypoints process chunks sequentially, persist each completed overlay immediately, and return partial results. Keep the frontend as a state merger that deduplicates overlays and refreshes timeline/preview without reloading the project.

**Tech Stack:** Python 3.12, FastAPI middleware handlers, EverAI WebSocket client, FFmpeg duration probing, browser JavaScript SPA state helpers, existing `app/check_*.py` regression scripts.

## Global Constraints

- Every request chunk must be below `2800` characters; implementation target is `2600` including SRT metadata.
- Never concatenate, split, trim, pad, retime, or tempo-adjust returned EverAI audio.
- Insert one standalone audio overlay per completed chunk.
- Preserve original SRT-relative gaps inside each normalized chunk.
- If `segmentIds` is supplied and none match, return an error; never fall back to all segments.
- Save the full project atomically after every completed chunk.
- Preserve existing video state and overlays.
- Keep `main_patched.py` and `main_fakedevice.py` behavior identical.

---

### Task 1: Add deterministic chunk planning helpers

**Files:**
- Modify: `app/backend/everai_project.py:188-218`
- Test: `app/check_everai_chunking.py`

**Interfaces:**
- Produces `build_srt_chunks(segments, max_chars=2600) -> list[dict]`.
- Each returned dict contains `chunkIndex`, `segmentIds`, `timelineStart`, `timelineEnd`, `srt`.
- Consumes the existing segment shape with `id`, `startTime`, `endTime`, and `translation`/`dubbingText`/`text`.

- [x] **Step 1: Write failing helper tests**

Create a self-contained check script with segments at `10-13`, `15-18`, and `19-22`, asserting that normalized SRT timestamps are `00:00:00,000 --> 00:00:03,000`, `00:00:05,000 --> 00:00:08,000`, and `00:00:09,000 --> 00:00:12,000`. Add a small `max_chars` case that produces multiple chunks without splitting a cue, and assert every normal chunk has `len(srt) <= max_chars`.

- [x] **Step 2: Run the failing checks**

Run: `py -3.12 app/check_everai_chunking.py`

Expected: FAIL because `build_srt_chunks` does not exist.

- [x] **Step 3: Implement chunk planning**

Add private helpers for timestamp formatting with millisecond rounding and SRT cue rendering from a segment. Implement `build_srt_chunks` to:

```python
def build_srt_chunks(segments, max_chars=2600):
    # sort by startTime, then stable input order
    # append complete cues while the rendered SRT stays <= max_chars
    # prefer closing before a gap >= 1.5 seconds when already near the limit
    # normalize each cue by subtracting chunk[0].startTime
    # return chunk metadata and normalized SRT
```

If one cue alone exceeds `max_chars`, return it as a one-cue chunk so its exact API failure remains visible; do not truncate text. Use the existing text priority and skip empty/invalid cues consistently with `build_srt_from_project`.

- [x] **Step 4: Run the helper checks**

Run: `py -3.12 app/check_everai_chunking.py`

Expected: PASS for ordering, relative gaps, cue integrity, chunk metadata, and oversized single-cue behavior.

### Task 2: Replace single-request backend handling with sequential chunk processing

**Files:**
- Modify: `app/main_patched.py:691-818`
- Modify: `app/main_fakedevice.py:646-772`
- Modify: `app/backend/everai_project.py:229-260`
- Test: `app/check_everai_dub_chunk_handler.py`

**Interfaces:**
- Consumes `build_srt_chunks`, `EverAIClient.dub_srt`, `download_audio`, `probe_audio_duration`, `unique_everai_audio_path`, `load_project`, and `save_project`.
- Produces response fields `batchId`, `total`, `completedChunks`, `failedChunks`, and `overlays`.

- [x] **Step 1: Write handler-level regression tests**

Build a source-level and helper-level check that verifies both entrypoints import `build_srt_chunks`, do not call `merge_audio_chunks` in the EverAI handler, create `startTime` from chunk metadata, and calculate `endTime` from probed duration. Add a simulated multi-chunk fixture asserting overlays start at `10.0` and the next chunk's original start, while existing video and overlays remain unchanged.

- [x] **Step 2: Run the failing handler checks**

Run: `py -3.12 app/check_everai_dub_chunk_handler.py`

Expected: FAIL because handlers still send one complete SRT and create one overlay at zero.

- [x] **Step 3: Implement shared backend flow in both entrypoints**

Update target selection so explicit `segmentIds` are authoritative. Create a `batch_id`, build chunks from `target_segments`, choose one new audio sub-lane, and loop in `chunkIndex` order. For each chunk:

```python
result = client.dub_srt(chunk["srt"], title=f"ezmax_{project_id}_{batch_id}_{chunk['chunkIndex']}", ...)
local_path = client.download_audio(result["audio_url"], chunk_path)
duration = probe_audio_duration(local_path, EVERAI_FFMPEG)
overlay = {
    "id": unique_overlay_id,
    "type": "audio",
    "src": local_path,
    "startTime": chunk["timelineStart"],
    "endTime": chunk["timelineStart"] + duration,
    "layer": 1,
    "volume": 1,
    "subLane": audio_sub_lane,
    "source": "everai",
    "batchId": batch_id,
    "chunkIndex": chunk["chunkIndex"],
    "segmentIds": chunk["segmentIds"],
}
full_project["overlays"].append(overlay)
save_project(project_id, full_project)
```

Use unique paths containing batch ID and zero-padded chunk index. On a chunk error, append a structured failure with `chunkIndex`, `segmentIds`, and `error`; continue unless the message clearly indicates exhausted credit or dead session. Keep completed overlays in the project and response. If no chunk completes, return `ok: false`.

- [x] **Step 4: Remove obsolete merge/cut path from this handler**

Remove handler imports and calls to `split_audio_by_segments`/`merge_audio_chunks` that are no longer needed by EverAI dubbing. Leave generic helpers intact if another feature uses them.

- [x] **Step 5: Run backend regression checks**

Run: `py -3.12 app/check_everai_dub_chunk_handler.py`

Expected: PASS for multiple overlays, original start times, actual-duration end times, partial failure persistence, and unchanged existing project fields.

### Task 3: Make frontend overlay merging chunk-safe

**Files:**
- Modify: `app/frontend/everai_dub.js:1-15,270-310`
- Modify: `app/check_frontend.py:1-40`
- Test: `app/check_everai_frontend_chunks.py`

**Interfaces:**
- Consumes backend response `overlays` and `batchId`.
- Produces a project snapshot with each overlay ID present exactly once.

- [x] **Step 1: Write failing frontend checks**

Add checks that the merge path deduplicates by overlay ID, does not synthesize a zero-start overlay from `duration`, and refreshes both timeline and preview after a multi-overlay response.

- [x] **Step 2: Run the failing frontend checks**

Run: `py -3.12 app/check_everai_frontend_chunks.py`

Expected: FAIL because the current merge uses `existing.concat(d.overlays)` without ID deduplication.

- [x] **Step 3: Implement idempotent overlay merge**

Replace concatenation with an ID-indexed merge preserving existing order and appending only new IDs:

```javascript
function mergeOverlays(existing, incoming) {
  var result = Array.isArray(existing) ? existing.slice() : [];
  var seen = new Set(result.map(function (item) { return item && item.id; }));
  (Array.isArray(incoming) ? incoming : []).forEach(function (item) {
    if (!item || !item.id || seen.has(item.id)) return;
    seen.add(item.id);
    result.push(item);
  });
  return result;
}
```

Use it for EverAI responses and retain the existing current project snapshot, video path, segments, and unrelated overlays. Keep user success notification suppressed if the current UI policy already suppresses import notifications; only show an error for a completely failed request or a concise partial-failure warning.

- [x] **Step 4: Run frontend checks**

Run: `py -3.12 app/check_everai_frontend_chunks.py; py -3.12 app/check_frontend.py`

Expected: PASS with no duplicate overlays and all existing frontend invariants intact.

### Task 4: Validate end-to-end static and syntax behavior

**Files:**
- Test: `app/check_everai_chunking.py`
- Test: `app/check_everai_dub_chunk_handler.py`
- Test: `app/check_everai_frontend_chunks.py`

- [x] **Step 1: Run Python compilation**

Run: `py -3.12 -m py_compile app/backend/everai_project.py app/main_patched.py app/main_fakedevice.py`

Expected: exit code 0.

- [x] **Step 2: Run all focused checks**

Run: `py -3.12 app/check_everai_chunking.py; py -3.12 app/check_everai_dub_chunk_handler.py; py -3.12 app/check_everai_frontend_chunks.py; py -3.12 app/check_import_audio.py`

Expected: all focused checks pass; `check_import_audio.py` confirms the change still preserves existing audio/video state.

- [x] **Step 3: Inspect the final diff**

Run: `git -C D:\ezmaxsub diff -- app/backend/everai_project.py app/main_patched.py app/main_fakedevice.py app/frontend/everai_dub.js docs/superpowers`

Expected: only chunk TTS behavior, tests, and its design/plan docs are changed. The workspace currently has no usable Git repository, so if the command reports that, record it and do not attempt a commit.
