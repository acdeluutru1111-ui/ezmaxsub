# EverAI timeline chunk TTS

## Goal

When the user creates EverAI TTS for all or selected subtitle segments, split the selected SRT into safe chunks and add each returned EverAI audio file to the project timeline unchanged.

The timeline position comes from the original SRT timing. EverAI audio duration is never trimmed, concatenated, split, or tempo-adjusted.

## Current issue

`POST /api/everai/dub` currently builds one SRT request, sends it once, downloads one audio file, and adds a single audio overlay beginning at zero. The existing helper can split SRT but the handler does not use it. This overloads long requests and does not preserve each chunk's original timeline position.

## Scope

In scope:

- TTS for all segments or explicitly selected segment IDs.
- SRT chunking below EverAI's request limit.
- Sequential EverAI requests.
- One unchanged output audio file and one audio overlay per completed chunk.
- Project persistence after every completed chunk.
- Partial success reporting.

Out of scope:

- Concatenating chunk files.
- Creating per-segment audio files.
- Modifying segment audio fields.
- Retiming, trimming, padding, or tempo adjustment.
- WebSocket/SSE progress streaming.

## Data model

One TTS invocation creates a `batchId`. Each planned chunk contains:

```json
{
  "batchId": "everai_1786600000000_abc123",
  "chunkIndex": 0,
  "segmentIds": ["segment-1", "segment-2"],
  "timelineStart": 10.0,
  "timelineEnd": 22.0,
  "srt": "normalized timestamps beginning at 00:00:00,000"
}
```

Each completed chunk adds exactly one overlay:

```json
{
  "id": "1786600000123_def456",
  "type": "audio",
  "src": "D:\\project\\everai_dub_everai_1786600000000_abc123_chunk_001.mp3",
  "startTime": 10.0,
  "endTime": 22.34,
  "layer": 1,
  "volume": 1,
  "subLane": 2,
  "source": "everai",
  "batchId": "everai_1786600000000_abc123",
  "chunkIndex": 0,
  "segmentIds": ["segment-1", "segment-2"]
}
```

`endTime` is `timelineStart + probed audio duration`; it is not derived from the SRT's final timestamp.

## Chunking

1. Select only the requested segments. If `segmentIds` is supplied but matches none, return an error; never fall back to all segments.
2. Sort selected segments by original project/timeline order.
3. Use the text priority `translation`, then `dubbingText`, then `text`.
4. Greedily group complete SRT cues into chunks under 2600 characters, including SRT metadata.
5. Prefer a chunk boundary at an inter-segment gap of at least 1.5 seconds when a suitable boundary exists before the size limit.
6. A segment whose standalone cue exceeds the limit remains a one-cue chunk and is sent as-is; its API error is reported precisely rather than corrupting text.
7. Normalize every cue timestamp by subtracting that chunk's first segment start time. Relative pauses inside the chunk remain unchanged.

Example: original cues `10-13`, `15-18`, and `19-22` become `0-3`, `5-8`, and `9-12`. The returned audio overlay begins at 10 seconds, preserving the two-second pause.

## Execution and persistence

The backend processes chunks in index order. For each chunk it submits to EverAI, waits for completion, downloads the returned audio to a batch/chunk-specific path, probes its duration, appends the overlay to the full project, and atomically saves the project before continuing.

All overlays produced by one batch use the same new `subLane`, selected once before the first save. Existing overlays and video data remain untouched.

## Failure handling

- A failed chunk does not remove completed overlays or files.
- Processing continues after a failed chunk unless the error indicates the selected account has no usable credit/session; then stop because later chunks will fail for the same reason.
- The response includes `completedChunks`, `failedChunks`, and `overlays` for completed chunks.
- A later retry uses the failed chunk's segment IDs, creating a new batch; it never duplicates a successful overlay during the original request.
- The frontend merges only response overlays by unique overlay ID and refreshes the timeline/preview without reloading the full project.

## API response

Success or partial success:

```json
{
  "ok": true,
  "batchId": "everai_...",
  "total": 42,
  "completedChunks": 4,
  "failedChunks": [],
  "overlays": []
}
```

If every chunk fails, return `ok: false` with detailed failures and no overlay additions.

## Validation

- Unit tests cover chunk size, cue integrity, normalized timestamps, preserved relative gaps, and a single oversized cue.
- Handler tests simulate multiple completed chunks and confirm overlays are placed at each chunk's original start time.
- Regression tests confirm failed later chunks keep earlier overlays and existing video/overlays intact.
- Frontend tests or static checks confirm duplicate overlay IDs are not appended twice.
