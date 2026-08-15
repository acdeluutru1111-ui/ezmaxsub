"""Lightweight WebView2 shell for the existing EzMaxSub backend."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path


def load_webview():
    try:
        import webview as runtime
        return runtime
    except ModuleNotFoundError as error:
        current = Path(sys.executable).resolve()
        candidates = [
            Path(os.environ.get("EZMAXSUB_PYTHON", "")),
            Path(os.environ.get("LocalAppData", "")) / "Programs" / "Python" / "Python312" / "python.exe",
            Path("C:/Python312/python.exe"),
        ]
        for candidate in candidates:
            if not candidate.is_file() or candidate.resolve() == current:
                continue
            os.execv(str(candidate), [str(candidate), str(Path(__file__).resolve()), *sys.argv[1:]])
        raise error


webview = load_webview()


HOST = "127.0.0.1"
PORT = 8000
URL = f"http://{HOST}:{PORT}"
CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def project_root() -> Path:
    base = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
    return base / "app" if getattr(sys, "frozen", False) else base


def python_command() -> list[str]:
    if not getattr(sys, "frozen", False) and Path(sys.executable).name.lower().startswith("python"):
        return [sys.executable]
    configured = os.environ.get("EZMAXSUB_PYTHON", "").strip()
    if configured:
        return [configured]
    candidates = [
        Path(os.environ.get("LocalAppData", "")) / "Programs" / "Python" / "Python312" / "python.exe",
        Path("C:/Python312/python.exe"),
    ]
    for candidate in candidates:
        if candidate.is_file():
            return [str(candidate)]
    launcher = shutil.which("py")
    if launcher:
        return [launcher, "-3.12"]
    python = shutil.which("python") or shutil.which("python3")
    if python:
        return [python]
    raise RuntimeError("Không tìm thấy Python 3.12. Đặt EZMAXSUB_PYTHON hoặc cài Python 3.12.")


def start_backend(root: Path) -> subprocess.Popen:
    entry = root / "main_patched.py"
    if not entry.is_file():
        raise RuntimeError(f"Không tìm thấy backend: {entry}")
    log_path = root / "server_output_webview.log"
    error_path = root / "server_error_webview.log"
    stdout = log_path.open("a", encoding="utf-8")
    stderr = error_path.open("a", encoding="utf-8")
    try:
        process = subprocess.Popen(
            [*python_command(), str(entry.name)],
            cwd=root,
            stdin=subprocess.DEVNULL,
            stdout=stdout,
            stderr=stderr,
            creationflags=CREATE_NO_WINDOW,
        )
    finally:
        stdout.close()
        stderr.close()
    return process


def backend_ready(timeout: float = 90.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f"{URL}/health", timeout=0.5) as response:
                if response.status < 500:
                    return True
        except (OSError, urllib.error.URLError):
            time.sleep(0.25)
    return False


def stop_backend(process: subprocess.Popen | None) -> None:
    if process is None or process.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/PID", str(process.pid), "/T", "/F"],
            check=False,
            creationflags=CREATE_NO_WINDOW,
        )
    else:
        process.terminate()
        process.wait(timeout=5)


def main() -> int:
    backend = None
    try:
        backend = start_backend(project_root())
        if not backend_ready():
            raise RuntimeError("Backend không phản hồi tại http://127.0.0.1:8000 trong 90 giây.")
        window = webview.create_window("EzMaxSub", URL, min_size=(1100, 700))
        window.events.closed += lambda: stop_backend(backend)
        webview.start(gui="edgechromium", debug=False)
        return 0
    except Exception as error:
        stop_backend(backend)
        print(f"EzMaxSub không thể khởi động: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
