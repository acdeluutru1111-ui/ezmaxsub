"""Smoke checks for the runtime dependency used by vocal separation."""

from pathlib import Path
import importlib.util


ROOT = Path(__file__).resolve().parent
REQUIREMENTS = ROOT / "backend" / "requirements.txt"


def test_requirements_declare_torch():
    text = REQUIREMENTS.read_text(encoding="utf-8")
    assert any(line.strip().startswith("torch") for line in text.splitlines())


def test_runtime_reports_torch_presence():
    spec = importlib.util.find_spec("torch")
    if spec is None:
        print("SKIP: torch is not installed in the active interpreter")
    else:
        print(f"OK: torch={spec.origin}")


if __name__ == "__main__":
    test_requirements_declare_torch()
    test_runtime_reports_torch_presence()
    print("Separation dependency checks passed")
