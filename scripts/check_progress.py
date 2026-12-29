"""Read-only preflight for the scheduled development workflow."""
import re
from pathlib import Path

EXPECTED = [f"{phase}.{number}" for phase, count in enumerate((5, 3, 3, 3, 5, 6), 1)
            for number in range(1, count + 1)]


def complete(text: str) -> bool:
    statuses = re.findall(r"^STATUS: (.*)$", text, re.M)
    results = re.findall(r"^FINAL E2E: (.*)$", text, re.M)
    items = re.findall(r"^- \[([ x])\] (\d+\.\d+)\s", text, re.M)
    return (statuses == ["ALL PHASES COMPLETED & VERIFIED"]
            and results[-1:] == ["PASS"]
            and items == [("x", name) for name in EXPECTED])


if __name__ == "__main__":
    path = Path(__file__).resolve().parents[1] / "PROGRESS.md"
    print("done" if path.exists() and complete(path.read_text(encoding="utf-8")) else "pending")
