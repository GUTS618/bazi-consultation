import json
import subprocess
import sys

import pytest


@pytest.mark.parametrize("system, heading", [("ziwei", "紫微斗数"), ("bazi", "八字")])
def test_chart_cli(system, heading, tmp_path):
    subprocess.run([sys.executable, "-m", "interfaces.cli", "chart", system,
                    "--solar", "2000-01-01 12:00", "--gender", "male", "--city", "北京",
                    "--target-year", "2026", "--out", str(tmp_path)],
                   check=True, encoding="utf-8")
    chart = json.loads((tmp_path / "chart.json").read_text(encoding="utf-8"))
    assert chart["input"]["gender"] == "male"
    md = (tmp_path / "chart.md").read_text(encoding="utf-8")
    assert heading in md and "�" not in md
