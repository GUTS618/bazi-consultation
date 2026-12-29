"""Golden outputs exported independently from iztro 2.7.1, default zh-CN."""
import json
from pathlib import Path

import pytest

from core.protocol import EngineRegistry

CASES = json.loads((Path(__file__).parent / "fixtures/ziwei.json").read_text(encoding="utf-8"))


@pytest.fixture
def engine():
    return EngineRegistry().get("ziwei")


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["solar"])
def test_iztro_golden(engine, case):
    packet = engine.compute(solar=case["solar"], gender=case["gender"], target_year=2026)
    chart = packet.chart_data
    assert chart["bureau"] == case["bureau"]
    assert chart["body"] == case["body"]
    effects = {v["star"]: k for k, v in chart["natal"].items()}
    rows = []
    for p in chart["palaces"]:
        groups = [" ".join(sorted(s + effects.get(s, "") for s in p[key]))
                  for key in ("major", "minor", "romance")]
        rows.append([p["pillar"], p["name"], p["decade"], *groups])
        assert len(p["trine"]) == 3 and len(p["flanks"]) == 2
        for change in p["flying"].values():
            dest = next(x for x in chart["palaces"] if x["pillar"][1] == change["branch"])
            assert change["star"] in dest["major"] + dest["minor"]
    assert rows == case["rows"]
    assert chart["annual"]["pillar"] == "丙午"
    assert "三方四正" in packet.chart_md and "宫干飞化" in packet.chart_md


def test_lunar_and_global(engine):
    a = engine.compute(lunar="2023-02-20 12:00", leap=True, gender="female")
    b = engine.compute(solar="2023-04-10 12:00", gender="female")
    assert a.chart_data["palaces"] == b.chart_data["palaces"]
    c = engine.compute(solar="2023-04-10 12:00", gender="female",
                       latitude=40.71, longitude=-74, zone="America/New_York")
    assert c.input_meta["utc"].startswith("2023-04-10T16")
    assert c.input_meta["true_solar_time"].startswith("2023-04-10 11:")
    with pytest.raises(ValueError):
        engine.compute(lunar="2023-03-19", leap=True, gender="male")


def test_ziwei_consult(engine):
    assert "三合" in engine.load_references() and "飞星" in engine.load_references()
    assert "model_role" in engine.get_round1_schema()["required"]
    assert "critique_of_peer" in engine.get_round2_schema()["required"]
    a = dict(focus_palace="命宫", key_change="禄", period_focus="大限")
    assert not engine.compare_round1(a, a)["needs_round2"]
    assert engine.compare_round1(a, dict(a, key_change="权"))["needs_round2"]
