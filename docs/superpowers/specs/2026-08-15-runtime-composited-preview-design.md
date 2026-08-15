# Runtime-Composited One-click Preview

## Goal

Make One-click Preview behave like a lightweight CapCut-style preview: every visual and audio edit is reflected immediately without creating an FFmpeg preview file. Final export continues to use the existing FFmpeg pipeline.

## Scope

In scope:

- Runtime preview of the main video, subtitles, image/video overlays, audio/TTS layers, transforms, opacity, crop, mirror, blur/background, seek, play/pause, and timeline edits.
- Exact removal of the first two and last two frames when reliable frame metadata is available.
- Runtime fallback for unsupported codecs or unavailable metadata.
- Keeping export behavior and project persistence unchanged.

Out of scope:

- Rewriting the existing editor renderer.
- Changing the FFmpeg export pipeline.
- Adding WebCodecs as a required dependency.

## Architecture

Add a small frontend runtime-preview controller around the existing preview renderer.

- The original media source remains attached to `#preview-video`; Preview does not replace it with a generated URL.
- The existing video/canvas/layer renderer remains authoritative for visual composition.
- A single `timelineTime` master clock coordinates the video element, visual canvas, subtitle timing, and audio overlays.
- State changes mark the composition dirty. Rendering occurs on the next available video frame using `requestVideoFrameCallback`, with `requestAnimationFrame` fallback.
- Static assets and unchanged layers are cached. Dragging/resize operations use a lightweight redraw path and commit a full redraw on release.
- Preview state is local and reversible; cancel restores normal playback without changing project data.

## Frame-accurate One-click window

On video import or first preview, obtain lightweight metadata: frame rate, duration, frame count, and CFR/VFR classification. Cache it with the current source identity.

For CFR media:

- `previewStartFrame = 2`
- `previewEndFrameExclusive = frameCount - 2`
- playback starts at the timestamp of frame 2 and stops before the final two frames

For VFR media, use available frame timestamps. If exact end timestamps cannot be established, use a safe fallback that preserves audio/timeline sync and reports that the last-frame trim is approximate. Export remains authoritative and exact.

The runtime controller must stop visual presentation and scheduled overlay audio at the same logical `timelineTime`; it must not use `reverse` or encode a temporary file.

## Audio behavior

- Main-video audio remains enabled during runtime preview.
- Audio/TTS overlays are scheduled against the master timeline and re-aligned after seek, pause, resume, or speed changes.
- Audio elements are not restarted on every animation frame.
- Existing volume, mute, opacity/audio separation, and imported-audio paths remain unchanged.
- If a media source cannot be decoded by WebView2, the system falls back to the existing server-generated playable preview path.

## Performance safeguards

- No FFmpeg request on Preview click.
- No repeated media reloads.
- Render at the display refresh rate, capped at 60 FPS.
- Reuse decoded media and cached image assets.
- Coalesce bursts of edit events into one render.
- Keep the current backend preview endpoint as a compatibility fallback only.

## UI behavior

- Preview button immediately toggles runtime preview state.
- Status text identifies runtime mode and fallback mode when used.
- Cancel exits preview without changing source media, timeline, overlays, or project JSON.
- Export always uses the original source/project state plus the existing export options.

## Acceptance criteria

1. Clicking Preview does not call `/api/transcript/preview-oneclick-edit` in normal supported playback.
2. Main-video audio remains audible during runtime preview.
3. Editing any visual layer updates the preview without media reload or FFmpeg delay.
4. Moving the playhead keeps subtitle, visual layers, and audio overlays synchronized.
5. CFR media omits exactly two leading and two trailing frames in preview.
6. Cancel leaves project JSON and source media unchanged.
7. Export output remains unchanged from the current FFmpeg path.
8. Unsupported media falls back gracefully instead of breaking the editor.
9. Existing route, Python compile, and frontend regression checks remain green.
