# Media Mirror and Opacity Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add persistent mirror and opacity editing for the main video and visual overlays, with a consistent no-op opacity field for audio overlays.

**Architecture:** Normalize media properties at the project-state boundary, then route all edits through the existing selected-element/property update path. Preview and export consume the same normalized fields so reload and rendered output agree.

**Tech Stack:** Existing HTML property panel, bundled browser JavaScript in `app/frontend/assets/index-DSUG42fe.js`, existing FFmpeg export composition, Python static regression checks.

## Global Constraints

- Preserve old projects: missing `mirrorX` means `false`; missing `opacity` means `1`.
- Opacity is a normalized number in `[0, 1]` and UI displays a percentage.
- Audio opacity must not alter volume or mute behavior.
- Do not reset video, timeline, overlays, or preview state when editing a property.
- Do not add third-party dependencies.

---

### Task 1: Add failing regression coverage

**Files:**
- Create: `app/check_media_mirror_opacity.py`
- Test: `app/check_media_mirror_opacity.py`

**Interfaces:**
- Consumes the existing HTML and bundle source.
- Produces executable checks for default normalization markers, mirror/opacity controls, selected-layer persistence, and export filter markers.

- [ ] **Step 1: Write the failing checks**

```python
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HTML = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
JS = (ROOT / "frontend" / "assets" / "index-DSUG42fe.js").read_text(encoding="utf-8")

assert "mirrorX" in JS
assert "opacity" in JS
assert "toolbar-mirror" in HTML or "mirror-horizontal" in HTML
assert "prop-media-opacity" in HTML or "prop-opacity-input" in HTML
assert "hflip" in JS
assert "colorchannelmixer" in JS or "alpha" in JS
print("PASS check_media_mirror_opacity")
```

- [ ] **Step 2: Run checks to verify they fail**

Run: `python app/check_media_mirror_opacity.py`

Expected: FAIL because the new mirror control/state/export markers are absent.

- [ ] **Step 3: Keep the checks focused**

The checks must not assert minified variable names or exact generated bundle offsets; assert stable IDs, field names, and FFmpeg filter tokens only.

### Task 2: Add media property controls and state updates

**Files:**
- Modify: `app/frontend/index.html:1360-1810`
- Modify: `app/frontend/assets/index-DSUG42fe.js` in the selected-element/property-panel and project-normalization sections
- Test: `app/check_media_mirror_opacity.py`

**Interfaces:**
- Consumes selected media objects from the existing `activeElement`/`selectedElements` state.
- Produces `setMediaOpacity(value)` and `toggleMediaMirror()` behavior through the existing project update/autosave path.

- [ ] **Step 1: Add stable controls**

Add a media property section containing:

```html
<input id="prop-media-opacity-input" type="range" min="0" max="100" value="100">
<span id="prop-media-opacity-val">100%</span>
<button id="prop-media-mirror-btn" type="button" title="Lật ngang">Lật ngang</button>
```

Show it for the main video and image/video/audio overlays; do not show visual transform controls for subtitle text.

- [ ] **Step 2: Normalize old and new media values**

Use one helper at project load/update boundaries:

```js
function normalizeMediaEditState(media) {
  if (!media || typeof media !== "object") return media;
  return {
    ...media,
    mirrorX: media.mirrorX === true,
    opacity: Math.max(0, Math.min(1, Number.isFinite(Number(media.opacity)) ? Number(media.opacity) : 1)),
  };
}
```

Apply it to the main video transform object and all overlays without replacing unrelated project fields.

- [ ] **Step 3: Wire controls through canonical state**

On slider input, update only the selected media object’s `opacity`; on mirror click, toggle only `mirrorX`. Update the readout, render preview, and invoke the existing autosave scheduler. Audio overlays receive the field but no volume operation.

- [ ] **Step 4: Run the regression check**

Run: `python app/check_media_mirror_opacity.py`

Expected: still FAIL only on export markers if export work is not complete; UI/state assertions pass.

### Task 3: Apply mirror and opacity in preview

**Files:**
- Modify: `app/frontend/assets/index-DSUG42fe.js` in media overlay creation/render functions
- Test: `app/check_media_mirror_opacity.py`

**Interfaces:**
- Consumes normalized `mirrorX` and `opacity` from main video/overlay state.
- Produces visual preview styles/canvas transforms without affecting subtitle layers.

- [ ] **Step 1: Add preview assertions**

Extend the check with stable tokens for `scaleX(-1)` or canvas horizontal transform and an opacity assignment based on the normalized media field.

- [ ] **Step 2: Apply visual state to main video**

Set the video element’s transform to `scaleX(-1)` when `videoTransform.mirrorX` is true and set its CSS opacity from `videoTransform.opacity`.

- [ ] **Step 3: Apply visual state to image/video overlays**

Apply the same transform and opacity to each media overlay element/canvas draw operation. Keep text/subtitle rendering outside this transform so captions remain readable and unmirrored.

- [ ] **Step 4: Refresh only affected preview state**

Use the existing render/refresh function after property changes; do not reload the source video or clear timeline rows.

- [ ] **Step 5: Run checks**

Run: `python app/check_media_mirror_opacity.py; python app/check_frontend.py`

Expected: both PASS.

### Task 4: Apply visual properties during FFmpeg export

**Files:**
- Modify: `app/frontend/assets/index-DSUG42fe.js` in export composition/filter construction
- Test: `app/check_media_mirror_opacity.py`

**Interfaces:**
- Consumes normalized main-video and visual-overlay properties.
- Produces filter graph tokens for `hflip` and alpha scaling; leaves audio inputs/routing unchanged.

- [ ] **Step 1: Add export filter assertions**

Assert that the composition builder references `mirrorX`, uses `hflip` for enabled mirror, and uses alpha/opacity for visual overlays without adding `volume` for `opacity`.

- [ ] **Step 2: Add main-video export transform**

When `videoTransform.mirrorX` is true, prepend `hflip` to the main video chain. Preserve the existing chain when false.

- [ ] **Step 3: Add overlay export transform**

For each image/video overlay, apply `hflip` conditionally and multiply alpha by the normalized opacity before the existing overlay operation. Do not apply opacity to audio streams.

- [ ] **Step 4: Run checks**

Run: `python app/check_media_mirror_opacity.py; python app/check_everai_frontend_chunks.py`

Expected: PASS.

### Task 5: Validate compatibility and document behavior

**Files:**
- Modify: `docs/PROJECT_OVERVIEW.md` media/editor section
- Test: `app/check_import_audio.py`, `app/check_media_mirror_opacity.py`

**Interfaces:**
- Consumes the completed editor behavior.
- Produces documentation and a final regression result.

- [ ] **Step 1: Document fields and audio behavior**

Document `mirrorX`, `opacity`, old-project defaults, visual export behavior, and that audio opacity is metadata/UI-only and never changes volume.

- [ ] **Step 2: Run syntax validation**

Run: `python -m py_compile app/backend/everai_project.py app/main_patched.py app/main_fakedevice.py`

Expected: exit code 0.

- [ ] **Step 3: Run focused regression suite**

Run: `python app/check_media_mirror_opacity.py; python app/check_frontend.py; python app/check_import_audio.py`

Expected: all applicable checks PASS; any existing FFmpeg-dependent skips are reported, not altered.

## Self-review

- Covers main video, image/video overlays, audio metadata, preview, autosave, reload compatibility, and FFmpeg export.
- Uses stable IDs and field names instead of brittle minified symbols.
- No placeholders or unbounded refactors are included.
