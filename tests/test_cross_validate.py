from threading import Barrier

import pytest

from core.protocol import EngineRegistry

INPUT = dict(solar="2000-01-01 12:00", latitude=39.9, longitude=116.4,
             zone="Asia/Shanghai", gender="male", target_year=2026)


def test_parallel_and_time_alignment(monkeypatch):
    registry = EngineRegistry()
    barrier = Barrier(3, timeout=5)
    for system in ("bazi", "ziwei", "astrology"):
        plugin = registry.get(system)
        def sync(compute=plugin.compute, **inputs):
            barrier.wait()
            return compute(**inputs)
        monkeypatch.setattr(plugin, "compute", sync)
    engine = registry.get("cross")
    packet = engine.compute(**INPUT)
    c = packet.chart_data
    b, z, a = (c["charts"][k] for k in ("bazi", "ziwei", "astrology"))
    assert b["input"]["utc"] == z["input"]["utc"] == a["utc"]
    assert b["input"]["true_solar_time"] == z["input"]["true_solar_time"]
    assert c["alignment"]["year"] == 2026
    assert c["alignment"]["bazi_year"] == c["alignment"]["ziwei_year"] == "丙午"
    assert c["alignment"]["transit_utc"] == "2026-07-01T04:00:00+00:00"
    assert c["alignment"]["bazi_decade"]["pillar"] == "甲戌"
    assert "戊辰" in packet.chart_md and "太阳返照" in packet.chart_md
    assert "独有" in engine.load_references()
    assert "model_role" in engine.get_round1_schema()["required"]
    assert "critique_of_peer" in engine.get_round2_schema()["required"]


def test_reject_cross_year_drift():
    with pytest.raises(ValueError, match="目标年"):
        EngineRegistry().get("cross").compute(**INPUT, transit_at="2026-12-31T23:00:00Z")
