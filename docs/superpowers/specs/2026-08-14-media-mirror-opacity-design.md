# Media Mirror and Opacity Design

## Goal

Add per-layer horizontal mirror and opacity editing for the main video and image/video overlays, while exposing a consistent opacity field for audio overlays without changing their volume.

## Data model

- Main video stores `videoTransform.mirrorX` and `videoTransform.opacity`.
- Every visual overlay stores `mirrorX` and `opacity`.
- Every audio overlay stores `opacity` for persistence and a consistent property panel; this value has no audio effect.
- Missing values from old projects normalize to `mirrorX: false` and `opacity: 1`.
- Opacity is clamped to `[0, 1]` at input and render boundaries.

## UI and preview

- Add a shared opacity slider to the media property panel with a percentage readout.
- Add a mirror-horizontal button for the selected main video or image/video overlay.
- Preview applies opacity immediately and mirrors only the selected media source, not subtitles or unrelated layers.
- Changes update the canonical project snapshot, trigger the existing autosave path, and refresh the relevant preview without resetting the timeline.

## Export

- The export composition receives normalized mirror and opacity metadata.
- Main video uses an `hflip` video filter when enabled and applies opacity only where the composition supports it.
- Image/video overlays use `hflip` and alpha scaling before overlaying.
- Audio overlay opacity is ignored by FFmpeg; audio routing and volume remain unchanged.

## Compatibility and testing

- Existing projects without these fields render unchanged.
- Add static/runtime regression checks for normalization, selected-layer updates, preview styles, and export filter generation.
- Run the existing frontend and import/audio checks plus Python syntax validation.
