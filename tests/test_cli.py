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


def test_coin_cli_replay(tmp_path):
    for folder, args in [("random", ["--method", "coins"]), ("replay", [])]:
        if not args:
            args = ["--lines", "".join(map(str, original["values"]))]
        subprocess.run([sys.executable, "-m", "interfaces.cli", "chart", "liuyao",
                        "--at", "2000-01-01 12:00", *args, "--out", str(tmp_path / folder)],
                       check=True, encoding="utf-8")
        data = json.loads((tmp_path / folder / "chart.json").read_text(encoding="utf-8"))
        if folder == "random":
            original = data
        else:
            assert original["lines"] == data["lines"]
            assert original["changed"] == data["changed"]
