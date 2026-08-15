from pathlib import Path


ROOT = Path(__file__).resolve().parent
BUNDLE = (ROOT / "frontend" / "assets" / "index-DSUG42fe.js").read_text(
    encoding="utf-8"
)
HTML = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
MICRO = (ROOT / "frontend" / "remove_logo_micro.js").read_text(encoding="utf-8")


def test_remove_logo_allows_micro_resize():
    assert 'data-blur-style="removeLogo"' in HTML
    assert 'id="prop-width-input" type="number" min="0.1"' in HTML
    assert 'id="prop-height-input" type="number" min="0.1"' in HTML
    assert 'remove_logo_micro.js?v=1' in HTML
    assert "const MIN_BLUR_SIZE = 2" in MICRO
    assert "stopImmediatePropagation" in MICRO


if __name__ == "__main__":
    test_remove_logo_allows_micro_resize()
    print("REMOVE_LOGO_MICRO_OK")
