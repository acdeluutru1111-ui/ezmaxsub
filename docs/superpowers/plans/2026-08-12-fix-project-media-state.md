# Preserve Video State During Audio Import and Project Reload — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Prevent importing audio, reloading, or any subsequent project load from removing the edited video from the timeline and preview.

**Architecture:** Treat the backend project JSON as the source of truth and make audio import update it without racing stale frontend autosaves. The frontend will stop forcing a reload after import, merge the backend-created audio overlay into the current editor state, and serialize a complete video-preserving snapshot. The backend will write project JSON atomically so a reload cannot observe a partially written file.

**Tech Stack:** Python 3.12, FastAPI/Starlette middleware, vanilla JavaScript bundle, JSON project files, FFmpeg, repository `check_*.py` assertion scripts.

## Global Constraints

- Do not modify compiled `.pyd` files.
- Keep the existing multipart `/api/import-audio` contract: field `audio`, optional field `projectId`, JSON response with `ok`, `audioPath`, `duration`, and `overlayId`.
- Preserve existing project fields, especially `videoPath`, `videoSegments`, `mainVideoElement`, `segments`, and existing overlays.
- Do not use a timed autosave-block as the correctness mechanism; correctness must come from ordering, merge, and complete snapshots.
- Follow the existing test convention: executable `app/check_*.py` scripts run from `D:\ezmaxsub\app` with `py -3.12`.
- Keep Vietnamese user-facing text unchanged unless a new error is required.
- Do not change unrelated import, OCR, translation, TTS, or export behavior.

---

### Task 1: Add a regression test for stale autosave preservation

**Files:**
- Modify: `app/check_import_audio.py`
- Test fixture code: `app/check_import_audio.py`

**Interfaces:**
- Consumes: `backend.everai_project.handle_import_audio`, `load_project`, and `save_project`.
- Produces: a failing regression test proving an audio import must retain video state and existing overlays.

- [ ] **Step 1: Extend the fixture with complete video state**

Change the test project JSON from only `videoPath` and empty overlays to a representative editor snapshot:

```python
original = {
    "videoPath": r"C:\\media\\edited-source.mp4",
    "segments": [{"id": "seg-1", "startTime": 0, "endTime": 2, "text": "hello"}],
    "videoSegments": [{
        "id": "main_video", "name": "Main Video", "startTime": 0,
        "endTime": 2, "trimStart": 0, "sourceStart": 0, "sourceEnd": 2,
        "x": 0, "y": 0, "width": 337.7, "height": 190,
        "hasBeenTransformed": True,
    }],
    "mainVideoElement": {
        "x": 0, "y": 0, "width": 337.7, "height": 190,
        "startTime": 0, "endTime": 2, "hasBeenTransformed": True,
    },
    "overlays": [{
        "id": "existing-overlay", "type": "blur", "startTime": 0,
        "endTime": 2, "layer": 1,
    }],
}
```

Use `original` when writing `project.json` and keep the existing WAV fixture so the test remains independent of a real video file.

- [ ] **Step 2: Add the failing preservation assertions**

After `handle_import_audio(...)`, reload the saved JSON and assert the backend update is additive:

```python
assert saved["videoPath"] == original["videoPath"]
assert saved["videoSegments"] == original["videoSegments"]
assert saved["mainVideoElement"] == original["mainVideoElement"]
assert saved["segments"] == original["segments"]
assert saved["overlays"][0] == original["overlays"][0]
assert len(saved["overlays"]) == 2
assert saved["overlays"][1]["type"] == "audio"
```

- [ ] **Step 3: Run the regression test and verify the failure**

Run from `D:\ezmaxsub\app`:

```powershell
py -3.12 check_import_audio.py
```

Expected: the existing basic import test may pass, while the new test fails if the save path drops or replaces any video-state field. If it passes immediately, keep the test and proceed to the concurrency test in Task 2; the failure must be observed before production changes are made.

- [ ] **Step 4: Commit the test-only change when repository history is available**

```powershell
git add check_import_audio.py
git commit -m "test(import-audio): preserve edited video state"
```

If `D:\ezmaxsub` is not a Git worktree, do not initialize Git; retain the file change and record that commit validation is unavailable.

### Task 2: Make project JSON writes atomic

**Files:**
- Modify: `app/backend/everai_project.py:39-49`
- Test: `app/check_import_audio.py`

**Interfaces:**
- Consumes: existing `save_project(project_id, project)` callers.
- Produces: the same `save_project` signature and JSON format, with atomic replacement semantics.

- [ ] **Step 1: Add a test that observes only complete JSON**

Add a focused test using a temporary project and repeated writes. The test should call `save_project` with two complete snapshots and then parse the file after each call:

```python
def test_save_project_is_valid_json(tmp_path):
    ep.PROJECTS_DIR = str(tmp_path)
    project_dir = tmp_path / "proj"
    project_dir.mkdir()
    first = {"videoPath": "first.mp4", "videoSegments": [], "overlays": []}
    second = {"videoPath": "second.mp4", "videoSegments": [{"id": "main_video"}], "overlays": []}
    ep.save_project("proj", first)
    assert json.loads((project_dir / "project.json").read_text(encoding="utf-8")) == first
    ep.save_project("proj", second)
    assert json.loads((project_dir / "project.json").read_text(encoding="utf-8")) == second
```

- [ ] **Step 2: Implement temp-file plus replace**

Replace direct `open(path, "w")` writing with a same-directory temporary file, flush it, then replace the destination:

```python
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
```

Use the module's existing `time` import. Do not alter project data or key ordering beyond what `json.dump` already does.

- [ ] **Step 3: Run focused tests**

```powershell
py -3.12 check_import_audio.py
```

Expected: all import and JSON-write tests pass.

- [ ] **Step 4: Commit the atomic-write change when possible**

```powershell
git add backend/everai_project.py check_import_audio.py
git commit -m "fix(project): write project JSON atomically"
```

### Task 3: Replace reload-after-import with an editor-state merge

**Files:**
- Modify: `app/frontend/everai_dub.js:1-17,175-190`
- Modify: `app/frontend/assets/index-DSUG42fe.js` at the editor API bridge and state helpers

**Interfaces:**
- Consumes: import response `{ok, audioPath, duration, overlayId}` and the editor's existing state object `a`, snapshot function `fv()`, render functions, and autosave bridge.
- Produces: an import flow that never calls `location.reload()` and preserves the current `videoPath`, `videoSegments`, `mainVideoElement`, subtitle segments, and pre-existing overlays.

- [ ] **Step 1: Add a browser-level regression harness or deterministic helper test**

Because the production frontend is a bundled vanilla JS file, first extract a small pure helper into `app/frontend/everai_dub.js` (or an adjacent non-bundled helper loaded by it) with this contract:

```javascript
function mergeImportedAudioOverlay(project, result) {
  if (!result || result.ok !== true) return project;
  const overlays = Array.isArray(project.overlays) ? project.overlays.slice() : [];
  overlays.push({
    id: result.overlayId,
    type: "audio",
    src: result.audioPath,
    startTime: 0,
    endTime: Number(result.duration) || 0,
    layer: 1,
    volume: 1,
  });
  return { ...project, overlays };
}
```

Test that this helper preserves all existing video fields by reference/value and only appends one overlay. Use the repository's available browser test mechanism if present; otherwise add a Node-free assertion script that executes the helper in a minimal VM and run it with the installed JavaScript runtime.

- [ ] **Step 2: Remove the timed autosave interception**

Delete the `window.fetch` wrapper and the `window.__blockAutoSaveUntil` logic from `everai_dub.js`. It is timing-dependent and cannot cancel an already sent stale autosave.

- [ ] **Step 3: Pass the active project identifier to import**

When building `FormData`, append the current project ID if the editor exposes it; otherwise let the backend choose the latest project:

```javascript
if (window.__currentProjectId) {
  fd.append("projectId", window.__currentProjectId);
}
```

Do not send a filesystem path from the browser.

- [ ] **Step 4: Replace the reload with a merge and one ordered save**

After a successful import response, call the editor bridge/state update instead of reloading:

```javascript
if (d && d.ok) {
  const current = window.__ezmaxGetProjectSnapshot?.();
  const merged = mergeImportedAudioOverlay(current || {}, d);
  window.__ezmaxApplyProjectSnapshot?.(merged);
  await window.__ezmaxFlushProjectSave?.(merged);
  window.__ezmaxRefreshTimeline?.();
  window.__ezmaxRefreshPreview?.();
  alert("Đã import audio vào timeline!\nDuration: " + (d.duration || 0).toFixed(1) + "s");
}
```

The actual bundle integration must use existing functions rather than duplicate render logic: update `a.overlays`, call the existing overlay normalization helper, redraw timeline/preview, and trigger the existing autosave scheduler only after the merge. If the source bundle is generated elsewhere, update that source and regenerate `index-DSUG42fe.js`; do not hand-edit a generated file without documenting the exact build command.

- [ ] **Step 5: Ensure the snapshot always carries video state**

Update the editor snapshot used by the import save path so it includes at minimum:

```javascript
{
  videoPath: a.videoPath,
  videoSegments: a.videoSegments,
  mainVideoElement: a.mainVideoElement,
  segments: a.segments,
  overlays: a.overlays,
  timelineBookmarks: a.timelineBookmarks || [],
  trackStates: a.trackStates || null
}
```

Do not construct an import-specific snapshot containing only overlays.

- [ ] **Step 6: Run the frontend checks**

Run:

```powershell
py -3.12 check_frontend.py
```

Expected: no duplicate import handler, the import button still exists, and the shipped frontend contains the new no-reload behavior. Also search:

```powershell
rg -n "location\.reload|__blockAutoSaveUntil|auto-save-project" frontend\everai_dub.js frontend\assets\index-DSUG42fe.js
```

`location.reload` and `__blockAutoSaveUntil` must not be part of the import flow; normal autosave references may remain.

### Task 4: Serialize import ordering on the backend

**Files:**
- Modify: `app/backend/everai_project.py:252-310`
- Modify: `app/main_patched.py:557-571`
- Modify: `app/main_fakedevice.py` matching the import middleware block
- Test: `app/check_import_audio.py`

**Interfaces:**
- Consumes: multipart upload and optional `projectId`.
- Produces: one import operation per project, preserving the newest complete project snapshot.

- [ ] **Step 1: Add a project-scoped lock test**

Add two concurrent calls with different audio bytes and the same `project_id`, then assert the final JSON is valid, retains the original video fields, and contains two audio overlays. Use a `threading.Barrier` only to start both handlers together; do not assert ordering between the two audio files.

```python
def test_concurrent_imports_keep_both_overlays():
    # create complete project fixture and two valid WAV byte strings
    # start two threads calling handle_import_audio(..., project_id="proj")
    # assert both results are ok
    # assert len(saved["overlays"]) == 3
    # assert saved["videoPath"] and saved["videoSegments"] match fixture
```

- [ ] **Step 2: Add a module-level lock map**

Use a lock keyed by the canonical project ID, not one global lock for unrelated projects:

```python
from threading import Lock

_PROJECT_LOCKS = {}
_PROJECT_LOCKS_GUARD = Lock()

def _project_lock(project_id):
    with _PROJECT_LOCKS_GUARD:
        return _PROJECT_LOCKS.setdefault(str(project_id), Lock())
```

Wrap only the read-modify-write section in `handle_import_audio`:

```python
lock = _project_lock(project_id)
with lock:
    full_project = load_project(project_id)
    # choose output path, append overlay, save_project(full_project)
```

Keep FFmpeg probing outside the lock where safe; the final project read and append must occur inside it. Do not drop an existing overlay when another import completes first.

- [ ] **Step 3: Make both middleware launchers call the same handler**

Verify `main_patched.py` and `main_fakedevice.py` both:

1. parse `await request.form()`;
2. require `form["audio"]`;
3. read upload bytes;
4. pass `audio_bytes`, filename, and optional `projectId` to `backend.everai_project.handle_import_audio`;
5. return its JSON result.

Remove any remaining path-based `_handle_import_audio(payload)` implementation.

- [ ] **Step 4: Run concurrent and syntax checks**

```powershell
py -3.12 check_import_audio.py
py -3.12 -c "import ast; ast.parse(open('main_patched.py', encoding='utf-8').read()); ast.parse(open('main_fakedevice.py', encoding='utf-8').read()); print('PY_SYNTAX_OK')"
```

Expected: all tests pass and syntax check prints `PY_SYNTAX_OK`.

### Task 5: Verify end-to-end behavior without destructive project changes

**Files:**
- No production file changes expected.
- Optional: `docs/PROJECT_OVERVIEW.md` if behavior documentation needs updating.

- [ ] **Step 1: Start one local server instance**

Before starting, check port ownership to avoid testing against the wrong process:

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen | Format-Table -AutoSize
```

If an existing server is already serving the app, use it only after confirming its process and loaded frontend asset; do not start a second server on port 8000.

- [ ] **Step 2: Upload a generated WAV through the API**

From `D:\ezmaxsub\app`, generate a one-second WAV in a temporary path and upload it:

```powershell
py -3.12 -c "import io,wave,struct; b=io.BytesIO(); w=wave.open(b,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(struct.pack('<h',16000)*8000); open('check-import.wav','wb').write(b.getvalue())"
curl.exe -s -F "audio=@check-import.wav" http://127.0.0.1:8000/api/import-audio
```

Expected: `ok: true`, positive duration, and an overlay ID. Remove only the generated `check-import.wav` after the test.

- [ ] **Step 3: Verify persisted project invariants**

Read the newest project JSON and verify:

```powershell
$p = Get-ChildItem "$env:APPDATA\com.ezmaxsub.app\projects" -Recurse -Filter project.json | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$j = Get-Content -Raw $p.FullName | ConvertFrom-Json
if (!$j.videoPath -or !$j.videoSegments -or !$j.mainVideoElement) { throw 'video state missing' }
if (!(@($j.overlays) | Where-Object type -eq 'audio')) { throw 'audio overlay missing' }
Write-Output 'PROJECT_INVARIANTS_OK'
```

- [ ] **Step 4: Exercise the UI reload path manually**

With a disposable project copy or a user-approved test project:

1. open a video;
2. move/trim or transform the video so `videoSegments` and `mainVideoElement` are non-default;
3. import audio;
4. confirm video remains visible in preview and timeline without a page reload;
5. perform another edit that triggers autosave;
6. reload/open the project;
7. confirm video state and audio overlay both remain.

- [ ] **Step 5: Run the complete available checks**

```powershell
py -3.12 check_import_audio.py
py -3.12 check_frontend.py
py -3.12 check_api.py
```

Record any pre-existing unrelated failures separately; do not modify unrelated code to make them pass.

### Task 6: Update documentation and final review

**Files:**
- Modify: `docs/PROJECT_OVERVIEW.md` only if the documented import/reload behavior is stale.

- [ ] **Step 1: Document the invariant**

Add a short note to the audio import section:

```markdown
### Project-state invariant

Import audio is additive: it appends an audio overlay to the complete project
snapshot and must preserve `videoPath`, `videoSegments`, `mainVideoElement`,
subtitle segments, and existing overlays. The UI updates in place; it does not
reload the page as part of a successful import.
```

- [ ] **Step 2: Review the final diff**

```powershell
git diff --check
git diff --stat
rg -n "location\.reload|__blockAutoSaveUntil|def _handle_import_audio|from backend\.import_audio_helper" app
```

Expected: no import-flow reload hack, no obsolete duplicate handler, and no whitespace errors. If Git is unavailable, inspect modified files directly and report that limitation.

- [ ] **Step 3: Commit or hand off the changes**

```powershell
git add app/backend/everai_project.py app/main_patched.py app/main_fakedevice.py app/frontend/everai_dub.js app/frontend/assets/index-DSUG42fe.js app/check_import_audio.py docs/PROJECT_OVERVIEW.md
git commit -m "fix(project): preserve video state during audio import"
```

Do not create a commit if the workspace is not a Git worktree or if the user did not request commits; provide the verified file list instead.

