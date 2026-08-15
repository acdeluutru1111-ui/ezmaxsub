# One-click Edit Preview Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task with verification checkpoints.

**Goal:** Add a non-destructive One-click Edit preview for the main video layer, applying horizontal mirror, a 1px crop on each side, and removal of the first and last two video frames before export.

**Architecture:** The frontend requests a temporary preview file from the existing FastAPI wrapper. The backend preprocesses only the main source video with FFmpeg, returns a streamable preview path, and stores the active preview separately from project state. The normal export request reuses the same effect values only after the user confirms export; cancel restores the original source URL.

**Tech Stack:** Vanilla JavaScript, FastAPI/Starlette middleware, FFmpeg, existing export pipeline.

## Global Constraints

- Do not mutate the project timeline, overlay layers, or independent audio layers.
- Preview is temporary and must not overwrite the original source video.
- One-click Edit uses exactly `hflip`, a 1px crop on each edge, and removes two frames from both ends.
- Export remains a separate explicit action after preview confirmation.
- Keep source and `dist/EzMaxSub` frontend/backend payloads synchronized.

---

### Task 1: Add failing static checks for preview contract

**Files:**
- Modify: `app/check_export_effects.py`

**Interfaces:**
- Requires UI identifiers and backend endpoint names defined by this plan.
- Produces assertions for later frontend/backend work.

- [ ] **Step 1: Add assertions for preview button, cancel button, preview endpoint, and frame trim options.**
- [ ] **Step 2: Run `python app/check_export_effects.py` and verify it fails because the new contract is absent.**

### Task 2: Implement temporary preview backend

**Files:**
- Modify: `app/main_patched.py:531`

**Interfaces:**
- Consumes JSON `{sourceVideo: string, oneClickEdit: true}` at `POST /api/transcript/preview-oneclick-edit`.
- Produces JSON `{previewPath: string, sourceVideo: string}` or a clear HTTP error.

- [ ] **Step 1: Add a dedicated middleware branch before the normal export branch.**
- [ ] **Step 2: Validate the source path and build FFmpeg filters for two-frame head/tail trimming, `crop=iw-2:ih-2:1:1`, and `hflip`.**
- [ ] **Step 3: Encode to a temporary H.264/AAC MP4 without replacing the source and return its path.**
- [ ] **Step 4: Reuse the existing stream-file URL mechanism so the frontend can play the result.**
- [ ] **Step 5: Run `python -m py_compile app/main_patched.py`.**

### Task 3: Implement preview/cancel frontend flow

**Files:**
- Modify: `app/frontend/index.html:2590`
- Modify: `app/frontend/export_effects.js`

**Interfaces:**
- Button `export-oneclick-preview-btn` starts preview generation.
- Button `export-oneclick-cancel-btn` clears preview state.
- `window.ezmaxsubOneClickPreview` stores `{sourceVideo, previewPath}` for the current session.

- [ ] **Step 1: Add the two buttons and a compact status label beside the export effects controls.**
- [ ] **Step 2: Add a click handler that posts to `/api/transcript/preview-oneclick-edit`, swaps only the main preview source, and does not alter timeline data.**
- [ ] **Step 3: Add cancel handling that restores the original source and clears temporary state.**
- [ ] **Step 4: Ensure export requests use the confirmed preview source and one-click effect payload only when preview is active.**
- [ ] **Step 5: Keep the existing export button as the only action that renders the final file.**

### Task 4: Update checks and documentation

**Files:**
- Modify: `app/check_export_effects.py`
- Modify: `docs/PROJECT_OVERVIEW.md`

**Interfaces:**
- Static checks cover the complete preview contract and preserve existing export checks.

- [ ] **Step 1: Run the static checker and verify it passes.**
- [ ] **Step 2: Run `node --check app/frontend/export_effects.js`.**
- [ ] **Step 3: Document the non-destructive preview-to-export flow.**

### Task 5: Synchronize distribution payload and verify

**Files:**
- Modify: `dist/EzMaxSub/app/frontend/index.html`
- Modify: `dist/EzMaxSub/app/frontend/export_effects.js`
- Modify: `dist/EzMaxSub/app/main_patched.py`

**Interfaces:**
- Built EXE payload receives the same source and preview behavior as browser/server mode.

- [ ] **Step 1: Copy the three source payload files into `dist/EzMaxSub`.**
- [ ] **Step 2: Compare hashes for source and distribution copies.**
- [ ] **Step 3: Run `python app/check_export_effects.py`, `node --check app/frontend/export_effects.js`, and `python -m py_compile app/main_patched.py`.**
- [ ] **Step 4: Report that live media playback/export still requires a manual UI smoke test with a real video.**
