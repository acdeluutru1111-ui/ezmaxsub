# Hiệu ứng xuất bản và metadata chính xác Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bổ sung các hiệu ứng export hợp pháp và metadata xuất bản chính xác mà không làm thay đổi file nguồn hoặc timeline project.

**Architecture:** Mở rộng `exportOptions` của project để chứa metadata và các giá trị hiệu ứng. Panel Export cập nhật state này; exporter hiện có chuyển state thành filtergraph FFmpeg và metadata flags, dùng cùng cấu hình cho preview và file cuối.

**Tech Stack:** HTML/JavaScript frontend hiện có, FFmpeg bundled, project JSON/auto-save hiện có, các script kiểm tra Python của repo.

## Global Constraints

- Chỉ hỗ trợ nội dung người dùng có quyền sử dụng.
- Chỉ xóa metadata nhạy cảm và ghi metadata do người dùng cung cấp chính xác.
- Không thêm noise, metadata giả, hoặc logic né tránh hệ thống nhận diện bản quyền.
- Giá trị mặc định phải giữ nguyên hình ảnh, âm thanh và timeline.
- Export luôn tạo file mới, không ghi đè file nguồn.

---

## File Map

- Modify: `app/frontend/index.html` — thêm nhóm điều khiển export metadata/effects và giữ DOM binding ổn định.
- Modify: `app/frontend/assets/index-DSUG42fe.js` — cập nhật state serialize/deserialize, preview binding, filtergraph và lệnh metadata trong exporter bundle hiện tại.
- Create: `app/check_export_effects.py` — kiểm tra tĩnh các control, default, filter và metadata contract.
- Modify: `docs/PROJECT_OVERVIEW.md` — mô tả ngắn workflow export mới và các khóa `exportOptions`.

## Interfaces

`exportOptions` dùng schema ổn định:

```js
{
  stripSensitiveMetadata: true,
  metadata: {
    title: "",
    author: "",
    description: "",
    copyright: "",
    creationDate: "",
    keywords: ""
  },
  effects: {
    crop: { left: 0, right: 0, top: 0, bottom: 0 },
    brightness: 0,
    contrast: 1,
    saturation: 1,
    speed: 1,
    pitch: 1,
    sharpen: 0,
    blur: 0,
    mirror: false
  }
}
```

All numeric values are finite and clamped before serialization and before FFmpeg command creation. Existing projects without these keys use the defaults above.

### Task 1: Add export-options state and migration

**Files:**
- Modify: `app/frontend/assets/index-DSUG42fe.js` near the existing project normalization and `exportOptions` persistence code.
- Test: `app/check_export_effects.py`.

**Interfaces:**
- Produces `normalizeExportOptions(value)` and `serializeExportOptions(value)` behavior used by UI and exporter.

- [ ] **Step 1: Write failing static checks**

  Assert that the bundle contains the option keys, default values, numeric clamping, and backward-compatible fallback when `exportOptions` is absent.

- [ ] **Step 2: Run the check and verify failure**

  Run: `python app/check_export_effects.py`

  Expected: `FAIL` because the new schema and controls do not exist yet.

- [ ] **Step 3: Implement normalization and persistence**

  Add one normalization path that merges project values over defaults, clamps each effect, converts empty metadata to empty strings, and uses the existing project auto-save path. Do not create a second project storage format.

- [ ] **Step 4: Run the focused check**

  Run: `python app/check_export_effects.py`

  Expected: state/schema assertions pass; filter/UI assertions may remain pending until later tasks.

### Task 2: Add the Export panel controls

**Files:**
- Modify: `app/frontend/index.html` near the existing export controls.
- Modify: `app/frontend/assets/index-DSUG42fe.js` near export panel event wiring.
- Test: `app/check_export_effects.py`.

**Interfaces:**
- Consumes normalized `exportOptions`.
- Produces DOM controls with IDs `export-strip-sensitive-metadata`, `export-meta-title`, `export-meta-author`, `export-meta-description`, `export-meta-copyright`, `export-meta-date`, `export-meta-keywords`, and effect controls prefixed `export-effect-`.

- [ ] **Step 1: Add failing DOM assertions**

  Assert that the export panel contains the metadata fields, the enabled-by-default sensitive-metadata checkbox, and controls for crop, brightness, contrast, saturation, speed, pitch, sharpen, blur, and mirror.

- [ ] **Step 2: Run the focused check**

  Run: `python app/check_export_effects.py`

  Expected: DOM assertions fail.

- [ ] **Step 3: Add compact controls**

  Add the metadata group and effect group to the existing Export UI. Use labels in Vietnamese, show numeric values beside sliders, and keep defaults neutral. Do not add a success toast for ordinary option changes.

- [ ] **Step 4: Bind controls to state**

  Wire `input`/`change` events through one update function, normalize immediately, update preview, and schedule the existing auto-save. Loading a project must populate controls from saved values.

- [ ] **Step 5: Run the focused check**

  Run: `python app/check_export_effects.py`

  Expected: all control and default assertions pass.

### Task 3: Build the FFmpeg video/audio filter chain

**Files:**
- Modify: `app/frontend/assets/index-DSUG42fe.js` near the existing FFmpeg exporter/filtergraph builder.
- Test: `app/check_export_effects.py`.

**Interfaces:**
- Produces `buildExportEffectFilters(effects)` returning `{ videoFilters, audioFilters }`.
- `videoFilters` applies crop, color, sharpen, blur and mirror only when non-default.
- `audioFilters` applies speed and pitch while preserving duration relationship.

- [ ] **Step 1: Add filter contract assertions**

  Assert that neutral effects generate no unnecessary filters, mirror emits `hflip`, crop emits bounded crop parameters, and speed/pitch use supported FFmpeg audio filters.

- [ ] **Step 2: Run the focused check and verify failure**

  Run: `python app/check_export_effects.py`

  Expected: filter contract assertions fail.

- [ ] **Step 3: Implement safe filter construction**

  Clamp crop to a valid rectangle, escape/format numeric values with invariant decimal notation, chain filters deterministically, and reject invalid combinations before spawning FFmpeg. Keep existing subtitle, overlay, and timeline layer filters in their current order; append only the new main-output effects at the appropriate stage.

- [ ] **Step 4: Connect the builder to preview and export**

  Reuse normalized values for preview CSS/canvas behavior where supported. The final FFmpeg export must use the same values and must not mutate layer objects or segment timing in project state.

- [ ] **Step 5: Run focused checks**

  Run: `python app/check_export_effects.py`

  Expected: filter assertions pass, including default/no-op behavior.

### Task 4: Implement sensitive-metadata stripping and exact publication metadata

**Files:**
- Modify: `app/frontend/assets/index-DSUG42fe.js` in the existing FFmpeg command assembly.
- Test: `app/check_export_effects.py`.

**Interfaces:**
- Produces deterministic FFmpeg metadata arguments from `exportOptions.metadata`.

- [ ] **Step 1: Add metadata command assertions**

  Assert that stripping adds `-map_metadata -1`, and user-entered values map to the corresponding `-metadata` keys without inventing values.

- [ ] **Step 2: Run the focused check and verify failure**

  Run: `python app/check_export_effects.py`

  Expected: metadata assertions fail.

- [ ] **Step 3: Implement metadata argument generation**

  When `stripSensitiveMetadata` is true, remove container metadata first, then add only non-empty user fields using FFmpeg keys `title`, `artist`, `description`, `copyright`, `creation_time`, and `comment` for keywords. Escape shell/argument values using the existing process-spawn mechanism rather than string concatenation.

- [ ] **Step 4: Preserve export safety**

  Continue writing to a new output path, retain stream mapping and codec behavior, and report FFmpeg failures without deleting the source or project data.

- [ ] **Step 5: Run focused checks**

  Run: `python app/check_export_effects.py`

  Expected: metadata stripping, exact-field mapping, and source-preservation assertions pass.

### Task 5: Regression validation and documentation

**Files:**
- Modify: `docs/PROJECT_OVERVIEW.md` in the export section.
- Modify: `app/check_export_effects.py` if needed for integration assertions.

- [ ] **Step 1: Run focused validation**

  Run: `python app/check_export_effects.py`.

  Expected: `EXPORT_EFFECTS_OK`.

- [ ] **Step 2: Run existing frontend checks**

  Run: `python app/check_frontend.py` and `python app/check_desktop_webview.py`.

  Expected: existing checks remain passing.

- [ ] **Step 3: Run Python compilation checks**

  Run: `python -m py_compile app/check_export_effects.py`.

  Expected: exit code 0.

- [ ] **Step 4: Document the saved schema**

  Add the `exportOptions` keys, neutral defaults, metadata behavior, and source-file preservation rule to `docs/PROJECT_OVERVIEW.md`.

- [ ] **Step 5: Review final diff**

  Run: `git diff --check` and inspect the changed paths. Confirm no generated bundle backups, build artifacts, or unrelated files are modified.

