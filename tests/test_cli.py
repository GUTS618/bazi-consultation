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


@pytest.mark.parametrize("system, args, key", [
    ("astrology", ["--solar", "2000-01-01 12:00", "--zone", "UTC", "--latitude", "51.4779",
                   "--longitude", "0", "--target-year", "2026", "--house-system", "placidus"], "太阳返照"),
    ("tarot", ["--spread", "celtic", "--seed", "42"], "凯尔特十字"),
])
def test_western_chart_cli(system, args, key, tmp_path):
    subprocess.run([sys.executable, "-m", "interfaces.cli", "chart", system,
                    *args, "--out", str(tmp_path)], check=True, encoding="utf-8")
    assert json.loads((tmp_path / "chart.json").read_text(encoding="utf-8"))["input"]
    text = (tmp_path / "chart.md").read_text(encoding="utf-8")
    assert key in text and "�" not in text


def test_cross_and_render_cli(tmp_path):
    cmd = [sys.executable, "-m", "interfaces.cli"]
    subprocess.run(cmd + ["cross", "--solar", "2000-01-01 12:00", "--latitude", "39.9",
                          "--longitude", "116.4", "--zone", "Asia/Shanghai", "--gender", "male",
                          "--target-year", "2026", "--out", str(tmp_path)], check=True, encoding="utf-8")
    for suffix in ("json", "md"):
        assert (tmp_path / f"cross_chart.{suffix}").read_bytes() == (tmp_path / f"chart.{suffix}").read_bytes()
    subprocess.run(cmd + ["render-html", "cross", "--session", str(tmp_path)], check=True, encoding="utf-8")
    assert "三盘" in (tmp_path / "report.html").read_text(encoding="utf-8")


def test_consult_compare_without_network(tmp_path):
    from test_codex_consult import _sample_diag
    cmd = [sys.executable, "-m", "interfaces.cli"]
    subprocess.run(cmd + ["chart", "bazi", "--solar", "2000-01-01 12:00", "--out", str(tmp_path)],
                   check=True, encoding="utf-8")
    for role, element in (("codex","火"), ("gemini","水")):
        (tmp_path / f"{role}_round1.json").write_text(json.dumps(_sample_diag(role,[element],"小吉")),
                                                      encoding="utf-8")
    result = subprocess.run(cmd + ["consult", "bazi", "--session", str(tmp_path), "--stage", "compare"],
                            capture_output=True, check=True, encoding="utf-8")
    assert json.loads(result.stdout)["needs_round2"]


@pytest.mark.parametrize("entry,marker", [
    ("unified", "gemini_round1.json"),
    ("init", "codex_round1.json"),
    ("bazi", "codex_fast.json"),
    ("cross", "gemini_round2.json"),
])
def test_new_chart_cannot_inherit_diagnosis(tmp_path, entry, marker):
    args = ["--solar", "2000-01-01 12:00", "--gender", "male"]
    folder = str(tmp_path)
    commands = {
        "unified": ["-m", "interfaces.cli", "chart", "bazi", "--out", folder],
        "init": ["scripts/codex_consult.py", "init", "--session", folder],
        "bazi": ["scripts/bazi_engine.py", "--out", str(tmp_path / "other.json"),
                 "--md", str(tmp_path / "chart.md")],
        "cross": ["-m", "interfaces.cli", "cross", "--out", folder,
                  "--latitude", "39.9", "--longitude", "116.4"],
    }
    original = {marker: "旧会诊", "chart.json": "旧排盘", "chart.md": "旧报告"}
    for name, text in original.items():
        (tmp_path / name).write_text(text, encoding="utf-8")
    result = subprocess.run([sys.executable, *commands[entry], *args],
                            capture_output=True, encoding="utf-8")
    assert result.returncode == 2 and "新目录" in result.stderr
    assert {f.name: f.read_text(encoding="utf-8") for f in tmp_path.iterdir()} == original


@pytest.mark.parametrize("entry", ["render", "compare"])
def test_invalid_diagnosis_does_not_disclose_contents(tmp_path, entry):
    from interfaces.cli import main
    main(["chart", "bazi", "--solar", "2000-01-01 12:00", "--out", str(tmp_path)])
    (tmp_path / "gemini_round1.json").write_text('{"question":"不应输出的内容"}', encoding="utf-8")
    command = (["-m", "interfaces.cli", "render-html", "bazi", "--include-consult"]
               if entry == "render" else ["scripts/codex_consult.py", "compare"])
    result = subprocess.run([sys.executable, *command, "--session", str(tmp_path)],
                            capture_output=True, encoding="utf-8")
    assert "不应输出的内容" not in result.stderr + result.stdout
    assert result.returncode == 2 and "结构校验" in result.stderr
    assert not (tmp_path / "report.html").exists()
