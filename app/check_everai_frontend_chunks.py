"""Static regression checks for idempotent EverAI overlay merging."""
from pathlib import Path


SOURCE = (Path(__file__).parent / "frontend" / "everai_dub.js").read_text(encoding="utf-8")


def test_frontend_merges_by_id():
    assert "function mergeEveraiOverlays" in SOURCE
    assert "seen.has(item.id)" in SOURCE
    assert "mergeEveraiOverlays(existing, d.overlays)" in SOURCE
    assert "existing.concat(d.overlays)" not in SOURCE
    assert "startTime: 0" not in SOURCE[SOURCE.index("function mergeEveraiOverlays"):]


if __name__ == "__main__":
    test_frontend_merges_by_id()
    print("PASS check_everai_frontend_chunks")
