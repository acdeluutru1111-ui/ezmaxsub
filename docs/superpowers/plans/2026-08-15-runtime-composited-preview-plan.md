# Runtime-Composited One-click Preview Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the slow FFmpeg-generated One-click Preview with a runtime-composited preview that keeps video/audio/layers synchronized while leaving final export unchanged.

**Architecture:** Add a small frontend runtime-preview controller around the existing `#preview-video`/`#preview-canvas` renderer. It owns a logical preview window, master timeline clock, frame boundaries, and audio resynchronization, while the existing FFmpeg export path remains authoritative. Add a lightweight backend metadata endpoint only for frame timing and retain the current generated-preview route as a codec fallback.

**Tech Stack:** Vanilla browser JavaScript, HTML5 video/audio, Canvas 2D, `requestVideoFrameCallback` with `requestAnimationFrame` fallback, FastAPI compatibility middleware in Python, bundled FFmpeg/ffprobe for metadata, existing check scripts and Python 3.12.

## Global Constraints

- Preview click must not invoke FFmpeg for supported media.
- Final export must continue using the existing FFmpeg pipeline and payload contract.
- Existing project JSON, timeline state, media paths, and compiled `.pyd` files must remain unchanged.
- Runtime preview must preserve main-video audio and synchronize audio/TTS overlays through one logical timeline clock.
- CFR media must omit exactly two leading and two trailing frames; VFR media must use timestamp metadata or use the documented safe fallback.
- Unsupported media must fall back to the existing generated playable preview instead of breaking the editor.
- Both `main_patched.py` and `main_fakedevice.py` must expose the metadata/fallback behavior.

---

### Task 1: Add failing runtime-preview contract tests

**Files:**
- Modify: `app/check_oneclick_preview_route.py`
- Test: `app/check_oneclick_preview_route.py`

**Interfaces:**
- Produces test expectations for `window.EzMaxRuntimePreview` and the metadata response fields used by later tasks.

- [ ] **Step 1: Write failing tests for runtime preview behavior**

Add tests that read the frontend source and assert:

```python
assert "EzMaxRuntimePreview" in export_effects
assert "preview-oneclick-edit" not in the normal runtime-preview function body
assert "requestVideoFrameCallback" in runtime_preview
assert "previewStartFrame" in runtime_preview
assert "previewEndFrameExclusive" in runtime_preview
```

Add a Python ASGI contract test for metadata validation:

```python
assert metadata["frameRate"] > 0
assert metadata["frameCount"] >= 4
assert metadata["isVfr"] in (True, False)
```

- [ ] **Step 2: Run the test and verify it fails for the missing runtime controller**

Run:

```powershell
& 'C:\Users\ADMIN\AppData\Local\Programs\Python\Python312\python.exe' app\check_oneclick_preview_route.py
```

Expected: FAIL because `runtime_preview.js` and the runtime controller contract do not exist yet.

- [ ] **Step 3: Commit the test-only change**

```powershell
git add app/check_oneclick_preview_route.py
git commit -m "test: define runtime preview contract"
```

---

### Task 2: Implement lightweight media metadata probing

**Files:**
- Create: `app/preview_metadata.py`
- Modify: `app/main_patched.py` near the compatibility middleware and route installation
- Modify: `app/main_fakedevice.py` near the compatibility route installation
- Test: `app/check_oneclick_preview_route.py`

**Interfaces:**
- Produces `probe_preview_metadata(source_path: str) -> dict`.
- Returns `{ok: bool, frameRate: float, frameCount: int, duration: float, isVfr: bool, error?: str}`.
- Adds `GET /api/transcript/preview-metadata?path=<local-path>` to both Python entrypoints.

- [ ] **Step 1: Write the failing metadata unit checks**

Use a small generated test video or an existing fixture and assert:

```python
result = probe_preview_metadata(video_path)
assert result["ok"] is True
assert result["frameRate"] == expected_fps
assert result["frameCount"] == expected_frame_count
assert result["isVfr"] is False
```

For missing input, assert `ok == False` and a JSON-safe error string.

- [ ] **Step 2: Run the checks and verify they fail**

Run the focused check from `app/check_oneclick_preview_route.py` and confirm the helper/import or endpoint is missing.

- [ ] **Step 3: Implement `probe_preview_metadata`**

Use the bundled FFmpeg tool directory to locate `ffprobe.exe` first and fall back to `ffmpeg.exe -i` only when ffprobe is unavailable. Parse JSON output for `avg_frame_rate`, `nb_frames`, `duration`, and stream/container frame-rate fields. Mark `isVfr` when the nominal and average rates differ materially or frame count is unavailable.

Cache results in a bounded in-memory dictionary keyed by absolute path, file size, and modification time.

- [ ] **Step 4: Register the GET endpoint in both entrypoints**

Validate the local path, call the helper in a worker thread, return the exact result schema, and never invoke a video render operation.

- [ ] **Step 5: Run tests and verify they pass**

Run:

```powershell
& 'C:\Users\ADMIN\AppData\Local\Programs\Python\Python312\python.exe' app/check_oneclick_preview_route.py
```

Expected: metadata tests pass and the existing route tests remain green.

- [ ] **Step 6: Commit the metadata layer**

```powershell
git add app/preview_metadata.py app/main_patched.py app/main_fakedevice.py app/check_oneclick_preview_route.py
git commit -m "feat: add cached preview frame metadata"
```

---

### Task 3: Build the runtime preview controller

**Files:**
- Create: `app/frontend/runtime_preview.js`
- Modify: `app/frontend/index.html` to load `runtime_preview.js` after `export_effects.js`
- Test: `app/check_oneclick_preview_route.py`

**Interfaces:**
- Exposes `window.EzMaxRuntimePreview` with:

```javascript
{
  enter(options) -> Promise<void>,
  cancel() -> void,
  isActive() -> boolean,
  state() -> object,
  notifyProjectChanged() -> void
}
```

- `state()` includes `active`, `sourceVideo`, `previewStartFrame`, `previewEndFrameExclusive`, `frameRate`, `isVfr`, and `fallback`.

- [ ] **Step 1: Write failing controller behavior checks**

Assert the controller source contains and implements:

```javascript
previewStartFrame = 2;
previewEndFrameExclusive = frameCount - 2;
video.currentTime = previewStartFrame / frameRate;
video.requestVideoFrameCallback(...);
```

Assert that `enter()` does not assign a generated stream URL to `video.src`.

- [ ] **Step 2: Run the test and verify it fails**

Run the focused script and confirm the file/controller does not exist.

- [ ] **Step 3: Implement source-preserving enter/cancel**

`enter()` must:

1. Read the current project snapshot and source video path.
2. Request `/api/transcript/preview-metadata`.
3. Save original play/pause/currentTime state without changing project JSON.
4. Keep the existing `video.src` and configure the logical preview window.
5. Seek to frame 2 and start the runtime clock.
6. Update the One-click status and expose state for export integration.

`cancel()` must stop the clock, restore the previous media time/play state, clear runtime transforms, and never delete or overwrite media files.

- [ ] **Step 4: Implement frame-window control**

Use `requestVideoFrameCallback` when available. On every callback, derive the displayed frame index from `mediaTime * frameRate`, skip presentation before frame 2, stop at `previewEndFrameExclusive`, and schedule the next callback. For VFR metadata, use the returned timestamp table; if unavailable, set `fallbackFrameTrim = true` and stop at a conservative duration boundary.

Use `requestAnimationFrame` only as a display fallback; do not use it as the audio clock.

- [ ] **Step 5: Implement dirty-frame scheduling**

Coalesce `notifyProjectChanged()` calls into one render request. Reuse the current canvas renderer and redraw only when a video frame or project state changes. Do not reload the video element after ordinary layer edits.

- [ ] **Step 6: Run controller tests and verify they pass**

Run the focused checks and confirm the controller contract is green.

- [ ] **Step 7: Commit the controller**

```powershell
git add app/frontend/runtime_preview.js app/frontend/index.html app/check_oneclick_preview_route.py
git commit -m "feat: add runtime composited preview controller"
```

---

### Task 4: Synchronize visual layers and audio overlays

**Files:**
- Modify: `app/frontend/runtime_preview.js`
- Modify: `app/frontend/media_edit.js` only where the existing public refresh hook is needed
- Modify: `app/frontend/assets/index-DSUG42fe.js` at the existing playback bridge (`uS`) that exposes `playPreviewAudio`, `stopSegmentAudio`, `clearSegmentAudio`, and `seekToTimelineTime`
- Test: `app/check_oneclick_preview_route.py` plus browser smoke checks

**Interfaces:**
- Controller consumes `window.__ezmaxGetProjectSnapshot()` and the existing preview render hooks.
- Audio adapter exposes `syncToTimeline(time: number, playing: boolean, rate: number) -> void` and `stopAll() -> void` to the controller.

- [ ] **Step 1: Write failing synchronization tests**

Cover:

```javascript
syncToTimeline(12.5, true, 1);
// main video and every active audio overlay use the same logical timeline time
```

Assert seek/pause/resume does not create duplicate audio elements or restart an overlay every frame.

- [ ] **Step 2: Run the tests and verify the missing adapter behavior**

Run the existing frontend checks plus the new focused checks and confirm failure before implementation.

- [ ] **Step 3: Add a master-clock adapter**

Use the main video media time as the clock for normal playback. Connect the bridge at `uS` to the controller through `window.__ezmaxPreviewAudioBridge = { syncToTimeline, stopAll }`. On seek, pause, resume, speed change, or preview boundary, explicitly align every active audio element to `timelineTime - overlay.start`. Keep muted/hidden layers out of the scheduler. Do not alter project JSON.

- [ ] **Step 4: Connect existing edit events**

Call `notifyProjectChanged()` after media edit, layer transform, opacity, subtitle, timeline, and audio state changes. Prefer existing event/public hooks; do not add polling.

- [ ] **Step 5: Add runtime visual effect state**

Apply mirror/crop/brightness/contrast/saturation/blur at runtime to the same composition root used for the preview. Keep per-layer transforms in their current renderer. Ensure selection handles remain usable and are not mirrored with the content layer.

- [ ] **Step 6: Run browser smoke checks**

Verify import, play, pause, seek, subtitle edit, image/video overlay edit, audio import, TTS audio, mute, opacity, mirror, crop, cancel, and export. Record that no preview request or media reload occurs during normal runtime preview.

- [ ] **Step 7: Commit synchronization work**

```powershell
git add app/frontend/runtime_preview.js app/frontend/media_edit.js app/frontend/index.html
git commit -m "feat: synchronize runtime preview layers and audio"
```

---

### Task 5: Integrate the One-click UI and fallback

**Files:**
- Modify: `app/frontend/export_effects.js`
- Modify: `app/frontend/runtime_preview.js`
- Modify: `app/frontend/index.html` status copy if required
- Test: `app/check_oneclick_preview_route.py`

**Interfaces:**
- `createOneClickPreview()` calls `window.EzMaxRuntimePreview.enter()`.
- `cancelOneClickPreview()` calls `window.EzMaxRuntimePreview.cancel()`.
- Export bridge reads `state().active` and continues sending the existing `oneClickEdit` payload.

- [ ] **Step 1: Write failing integration checks**

Assert that `export_effects.js` no longer fetches `/api/transcript/preview-oneclick-edit` during normal preview and that cancel calls the runtime controller.

- [ ] **Step 2: Run the checks and verify they fail**

Confirm the old fetch-and-replace implementation is still detected.

- [ ] **Step 3: Replace the normal preview flow**

Remove only the normal fetch/temporary-URL path. Keep the backend endpoint available for fallback. On runtime controller failure due codec/metadata, call the existing endpoint and mark `state().fallback = true`.

- [ ] **Step 4: Preserve export behavior**

Keep `payload.oneClickEdit`, `payload.sourceVideo`, `exportOptions`, effects, metadata, and strip-sensitive-metadata fields unchanged. Export must still start from the original source video.

- [ ] **Step 5: Run frontend and Python checks**

Run:

```powershell
& 'C:\Users\ADMIN\AppData\Local\Programs\Python\Python312\python.exe' app/check_oneclick_preview_route.py
& 'C:\Users\ADMIN\AppData\Local\Programs\Python\Python312\python.exe' -m py_compile app/main_patched.py
& 'C:\Users\ADMIN\AppData\Local\Programs\Python\Python312\python.exe' -m py_compile app/main_fakedevice.py
```

- [ ] **Step 6: Commit integration**

```powershell
git add app/frontend/export_effects.js app/frontend/runtime_preview.js app/frontend/index.html app/check_oneclick_preview_route.py
git commit -m "feat: switch one-click preview to runtime mode"
```

---

### Task 6: Verify packaged distribution and regression behavior

**Files:**
- Modify: `dist\EzMaxSub\app\main_patched.py` by copying the verified source
- Modify: `dist\EzMaxSub\app\main_fakedevice.py` by copying the verified source
- Modify: `dist\EzMaxSub\app\frontend\runtime_preview.js` and related frontend files by copying verified source assets
- Test: packaged WebView2 smoke run and all existing `app/check_*.py` scripts relevant to export/import/media

- [ ] **Step 1: Copy the complete verified app tree into `dist\EzMaxSub\app`**

Do not rebuild the EXE unless `desktop_webview.py` changes; the launcher is designed to load the adjacent `app` tree.

- [ ] **Step 2: Verify source/dist hashes for changed files**

Compare SHA-256 hashes for every changed source and packaged file.

- [ ] **Step 3: Run final verification**

Run the runtime-preview contract, Python compile checks, existing export/effects/media checks, and a WebView2 smoke start. Confirm:

- no `/api/transcript/preview-oneclick-edit` request during supported runtime preview;
- main audio and overlay audio stay synchronized;
- exact CFR frame window works;
- fallback works for unsupported media;
- export output and project persistence remain unchanged.

- [ ] **Step 4: Commit the packaged update**

```powershell
git add dist/EzMaxSub/app
git commit -m "chore: package runtime preview"
```
