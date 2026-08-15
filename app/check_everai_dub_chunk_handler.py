"""Static regression checks for chunked EverAI handler behavior."""
from pathlib import Path


ROOT = Path(__file__).parent


def check_handler(path):
    source = path.read_text(encoding="utf-8")
    start = source.index("def _handle_everai_dub(payload):")
    handler = source[start:]
    assert "build_srt_chunks(target_segments, max_chars=2600)" in handler
    assert "chunk[\"srt\"]" in handler
    assert "chunk[\"timelineStart\"]" in handler
    assert "probe_audio_duration(final_audio" in handler
    assert '"source": "everai"' in handler
    assert '"segmentIds": chunk["segmentIds"]' in handler
    assert "save_project(project_id, full_project)" in handler
    assert "merge_audio_chunks" not in handler
    assert '"startTime": 0' not in handler


def test_both_entrypoints_are_chunked():
    check_handler(ROOT / "main_patched.py")
    check_handler(ROOT / "main_fakedevice.py")


if __name__ == "__main__":
    test_both_entrypoints_are_chunked()
    print("PASS check_everai_dub_chunk_handler")
