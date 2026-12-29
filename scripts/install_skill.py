from __future__ import annotations

import shutil
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
DEFAULT_TARGET = Path.home() / ".agents" / "skills" / "bazi-consultation"


def sync_skill_to_global(target_dir: Path = DEFAULT_TARGET) -> Path:
    target_dir = target_dir.expanduser().resolve()
    if target_dir == ROOT_DIR or target_dir in ROOT_DIR.parents:
        raise ValueError("安装目录不得覆盖仓库或上级目录")
    if target_dir.is_relative_to(ROOT_DIR) and target_dir.relative_to(ROOT_DIR).parts[0] in (
        "scripts", "schemas", "references", "core", "engines", "interfaces", "assets"
    ):
        raise ValueError("安装目录不得在待复制的源码下")
    target_dir.mkdir(parents=True, exist_ok=True)
    if (target_dir / "SKILL.md").is_symlink():
        raise ValueError("拒绝覆盖链接文件")
    for name in ("scripts", "schemas", "references", "core", "engines", "interfaces", "assets"):
        folder = target_dir / name
        if folder.is_symlink() or any(f.is_symlink() for f in folder.rglob("*")):
            raise ValueError("安装目录不能包含符号链接")
    shutil.copy2(ROOT_DIR / "SKILL.md", target_dir / "SKILL.md")

    for subdir in ("scripts", "schemas", "references", "core", "engines", "interfaces", "assets"):
        src_sub = ROOT_DIR / subdir
        dst_sub = target_dir / subdir
        shutil.copytree(
            src_sub,
            dst_sub,
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
        )
    return target_dir


if __name__ == "__main__":
    import argparse
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="安装多术数会诊技能")
    parser.add_argument("--target", type=Path, default=DEFAULT_TARGET)
    installed = sync_skill_to_global(parser.parse_args().target)
    print(f"Skill synced to: {installed}")
