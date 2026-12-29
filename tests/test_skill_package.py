import subprocess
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
