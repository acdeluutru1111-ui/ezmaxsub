from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SOURCE = (ROOT / "desktop_webview.py").read_text(encoding="utf-8")
DOC = (ROOT / "DESKTOP_WEBVIEW2.md").read_text(encoding="utf-8")


def test_webview2_shell_uses_existing_backend():
    assert 'gui="edgechromium"' in SOURCE
    assert 'URL = f"http://{HOST}:{PORT}"' in SOURCE
    assert 'str(entry.name)' in SOURCE
    assert "taskkill" in SOURCE
    assert "window.events.closed" in SOURCE
    assert "Python312" in SOURCE
    assert "server_error_webview.log" in SOURCE


def test_double_click_runtime_bootstraps_python312():
    assert "ModuleNotFoundError" in SOURCE
    assert "os.execv" in SOURCE
    assert "Python312" in SOURCE


def test_packaging_is_lightweight():
    assert "PyInstaller" in DOC
    assert "--onedir" in DOC
    assert "Rust" in DOC
    assert "Visual Studio" in DOC
    index = (ROOT / "app" / "frontend" / "index.html").read_text(encoding="utf-8")
    assert "separate-vocal-btn" not in index


if __name__ == "__main__":
    test_webview2_shell_uses_existing_backend()
    test_double_click_runtime_bootstraps_python312()
    test_packaging_is_lightweight()
    print("DESKTOP_WEBVIEW_OK")
