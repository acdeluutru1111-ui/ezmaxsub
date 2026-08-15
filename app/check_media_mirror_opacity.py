"""Regression checks for media mirror and opacity editing."""
from pathlib import Path


ROOT = Path(__file__).resolve().parent
HTML = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
JS = (ROOT / "frontend" / "assets" / "index-DSUG42fe.js").read_text(encoding="utf-8")
MEDIA_JS = (ROOT / "frontend" / "media_edit.js").read_text(encoding="utf-8")


def main():
    assert "mirrorX" in MEDIA_JS
    assert "opacity" in MEDIA_JS
    assert "prop-media-mirror-btn" in HTML
    assert "prop-media-opacity" in HTML or "prop-opacity-input" in HTML
    assert "buildMediaExportFilter" in MEDIA_JS
    assert "hflip" in MEDIA_JS
    assert "colorchannelmixer" in MEDIA_JS or "alpha" in MEDIA_JS
    assert "mainMediaState" in MEDIA_JS
    assert "localStorage" in MEDIA_JS
    assert "text-black" in HTML
    print("PASS check_media_mirror_opacity")


if __name__ == "__main__":
    main()
