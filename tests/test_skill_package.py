import subprocess
import sys
from pathlib import Path
from scripts.install_skill import sync_skill_to_global

def test_sync_skill_and_standalone_uv_run(tmp_path: Path):
    installed_dir = tmp_path / "skills" / "bazi-consultation"
    sync_skill_to_global(installed_dir)
    for rel in [
        "SKILL.md",
        "scripts/__init__.py",
        "scripts/bazi_engine.py",
        "scripts/bazi_relations.py",
        "scripts/solar_time.py",
        "scripts/codex_consult.py",
        "schemas/round1_diagnosis.schema.json",
        "schemas/round2_critique.schema.json",
        "references/classical_framework.md",
        "references/tomb_longevity_shensha.md",
    ]:
        assert (installed_dir / rel).exists(), f"Missing {rel}"

    out_json = tmp_path / "chart.json"
    subprocess.run(
        [
            "uv",
            "run",
            str(installed_dir / "scripts" / "bazi_engine.py"),
            "--solar",
            "1992-11-08 06:20",
            "--gender",
            "male",
            "--city",
            "西安",
            "--out",
            str(out_json),
        ],
        cwd=str(tmp_path),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    assert out_json.exists()


def test_installed_router_cli(tmp_path):
    target = tmp_path / "skill"
    subprocess.run(["uv", "run", "scripts/install_skill.py", "--target", str(target)],
                   check=True, encoding="utf-8")
    for module in ["core", "interfaces", "engines", "scripts", "schemas", "references"]:
        assert (target / module).is_dir()
    subprocess.run(["uv", "run", str(target / "interfaces/cli.py"), "chart", "tarot", "--seed", "2",
                    "--out", "out"], cwd=tmp_path, check=True, encoding="utf-8")
    assert "圣三角" in (tmp_path / "out/chart.md").read_text(encoding="utf-8")


def test_install_rejects_linked_files(tmp_path):
    import pytest
    installed = tmp_path / "skill"
    installed.mkdir()
    other = tmp_path / "user.md"
    other.write_text("保留", encoding="utf-8")
    if sys.platform == "win32":
        # Creating symlinks may require an administrator on Windows.
        with pytest.raises(ValueError):
            sync_skill_to_global(Path(__file__).resolve().parents[1])
        return
    (installed / "SKILL.md").symlink_to(other)
    with pytest.raises(ValueError):
        sync_skill_to_global(installed)
    assert other.read_text(encoding="utf-8") == "保留"
