from __future__ import annotations

import shutil
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
DEFAULT_TARGET = Path.home() / ".agents" / "skills" / "bazi-consultation"


def sync_skill_to_global(target_dir: Path = DEFAULT_TARGET) -> Path:
    target_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT_DIR / "SKILL.md", target_dir / "SKILL.md")

    for subdir in ("scripts", "schemas", "references", "core", "engines", "interfaces"):
        src_sub = ROOT_DIR / subdir
        dst_sub = target_dir / subdir
        if dst_sub.exists():
            shutil.rmtree(dst_sub)
        shutil.copytree(
            src_sub,
            dst_sub,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
        )
    return target_dir


if __name__ == "__main__":
    installed = sync_skill_to_global()
    print(f"Skill synced to: {installed}")
