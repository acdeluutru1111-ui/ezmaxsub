from pathlib import Path


ROOT = Path(__file__).resolve().parent
HTML = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
SCRIPT = (ROOT / "frontend" / "export_effects.js").read_text(encoding="utf-8")
MAIN = (ROOT / "main.py").read_text(encoding="utf-8")
DEV_RUN = (ROOT / "dev_run.py").read_text(encoding="utf-8")


def main():
    required_ids = [
        "export-strip-sensitive-metadata", "export-meta-title", "export-meta-author",
        "export-meta-description", "export-meta-copyright", "export-meta-date",
        "export-meta-keywords", "export-effect-crop-x", "export-effect-crop-y",
        "export-effect-brightness", "export-effect-contrast", "export-effect-saturation",
        "export-effect-speed", "export-effect-pitch", "export-effect-sharpen",
        "export-effect-blur", "export-effect-mirror",
    ]
    for element_id in required_ids:
        assert f'id="{element_id}"' in HTML, element_id
    assert 'id="export-strip-sensitive-metadata" type="checkbox" checked' in HTML
    assert 'id="export-meta-draft-btn"' in HTML
    assert 'id="export-oneclick-preview-btn"' in HTML
    assert 'id="export-oneclick-cancel-btn"' in HTML
    assert "/export_effects.js?v=2" in HTML
    for token in (
        "exportOptions", "stripSensitiveMetadata", "publicationMetadata", "effects",
        "metadata", "crop", "brightness", "contrast", "saturation", "speed", "pitch",
        "sharpen", "blur", "mirror", "/api/transcript/export-video",
        "generateDraftMetadata", "crypto.getRandomValues", "generateDraftMetadata",
        "preview-oneclick-edit", "oneClickEdit", "ezmaxsubOneClickPreview",
    ):
        assert token in SCRIPT, token
    assert "Math.max(0, Math.min(45" in SCRIPT
    assert "Math.max(0.25, Math.min(4" in SCRIPT
    assert "Math.max(0.5, Math.min(2" in SCRIPT
    assert "trim=start_frame=2" in SCRIPT or "trim=start_frame=2" in (ROOT / "main_patched.py").read_text(encoding="utf-8")
    assert "from main_patched import main" in MAIN
    assert "from main_patched import main" in DEV_RUN
    print("EXPORT_EFFECTS_OK")


if __name__ == "__main__":
    main()
