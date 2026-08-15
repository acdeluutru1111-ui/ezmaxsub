"""Regression checks for EverAI SRT chunk planning."""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from backend.everai_project import build_srt_chunks


def test_preserves_relative_timestamps():
    segments = [
        {"id": "s1", "startTime": 10, "endTime": 13, "translation": "A"},
        {"id": "s2", "startTime": 15, "endTime": 18, "translation": "B"},
        {"id": "s3", "startTime": 19, "endTime": 22, "translation": "C"},
    ]
    chunks = build_srt_chunks(segments)
    assert len(chunks) == 1, chunks
    srt = chunks[0]["srt"]
    assert "00:00:00,000 --> 00:00:03,000" in srt
    assert "00:00:05,000 --> 00:00:08,000" in srt
    assert "00:00:09,000 --> 00:00:12,000" in srt
    assert chunks[0]["timelineStart"] == 10
    assert chunks[0]["segmentIds"] == ["s1", "s2", "s3"]


def test_splits_complete_cues_under_limit():
    segments = [
        {"id": str(index), "startTime": index, "endTime": index + 1, "text": "x" * 40}
        for index in range(5)
    ]
    chunks = build_srt_chunks(segments, max_chars=150)
    assert len(chunks) > 1, chunks
    assert all(len(chunk["srt"]) <= 150 for chunk in chunks)
    assert [sid for chunk in chunks for sid in chunk["segmentIds"]] == ["0", "1", "2", "3", "4"]
    for chunk in chunks:
        assert chunk["srt"].count("--> ") == len(chunk["segmentIds"])


def test_keeps_single_oversized_cue_intact():
    text = "x" * 300
    chunks = build_srt_chunks([
        {"id": "large", "startTime": 4, "endTime": 5, "text": text}
    ], max_chars=100)
    assert len(chunks) == 1
    assert text in chunks[0]["srt"]


if __name__ == "__main__":
    test_preserves_relative_timestamps()
    test_splits_complete_cues_under_limit()
    test_keeps_single_oversized_cue_intact()
    print("PASS check_everai_chunking")
