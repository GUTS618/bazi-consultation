from datetime import UTC, datetime, timedelta
import pytest
from core.geo_time import resolve_time


def test_historical_dst_and_true_solar():
    t = resolve_time(datetime(1990, 7, 1, 12), 39.9, 116.4, zone="Asia/Shanghai")
    assert t.utc == datetime(1990, 7, 1, 3, tzinfo=UTC)
    assert t.local.utcoffset() == timedelta(hours=9)
    assert t.true_solar.hour == 10 and 39 <= t.true_solar.minute <= 44


def test_gap_and_fold():
    def ny(month, day, hour, **kwargs):
        return resolve_time(datetime(2024, month, day, hour, 30), 40.71, -74,
                            zone="America/New_York", **kwargs)
    with pytest.raises(ValueError, match="不存在"):
        ny(3, 10, 2)
    with pytest.raises(ValueError, match="fold"):
        ny(11, 3, 1)
    assert ny(11, 3, 1, fold=1).utc - ny(11, 3, 1, fold=0).utc == timedelta(hours=1)


@pytest.mark.parametrize("lat,lon", [(91, 0), (0, -181), (float("nan"), 0)])
def test_invalid_coordinates(lat, lon):
    with pytest.raises(ValueError):
        resolve_time(datetime(2000, 1, 1), lat, lon, zone="UTC")


def test_coordinate_lookup():
    # Boundary data is an external deployment option (ODbL).
    from importlib.util import find_spec
    if find_spec("timezonefinder") is None:
        with pytest.raises(RuntimeError, match="timezonefinder"):
            resolve_time(datetime(2000, 1, 1, 12), 35.68, 139.69)
        t = resolve_time(datetime(2000, 1, 1, 12), 35.68, 139.69, zone="Asia/Tokyo")
    else:
        t = resolve_time(datetime(2000, 1, 1, 12), 35.68, 139.69)
    assert t.local.tzinfo.key == "Asia/Tokyo"
    assert t.utc == datetime(2000, 1, 1, 3, tzinfo=UTC)


def test_global_chart_uses_absolute_solar_term_and_local_hour():
    from core.protocol import EngineRegistry
    engine = EngineRegistry().get("bazi")
    # 2024 立春 16:26 北京时间 = 03:26 纽约时间
    def chart(time):
        return engine.compute(solar=f"2024-02-04 {time}", zone="America/New_York",
                              latitude=40.71, longitude=-74, target_year=2026)
    before, after = chart("03:10"), chart("03:45")
    assert before.chart_data["pillars"]["year"] == "癸卯"
    assert after.chart_data["pillars"]["year"] == "甲辰"
    assert after.chart_data["pillars"]["month"] == "丙寅"
    assert after.chart_data["pillars"]["hour"][1] == "寅"
    assert after.input_meta["utc"] == "2024-02-04T08:45:00+00:00"
    assert "西经" in after.chart_md and "America/New_York" in after.chart_md
    assert after.chart_data["boundary_alternates"]["jieqi_boundary_note"]
    with pytest.raises(ValueError):
        engine.compute(solar="2024-02-04 03:45", zone="America/New_York")


def test_shared_birth_parser():
    from core.calendar_input import parse_birth
    assert parse_birth(lunar="2023-02-20", leap=True) == (datetime(2023, 4, 10, 12), True)
    with pytest.raises(ValueError):
        parse_birth(solar="2000-01-01", lunar="2000-01-01")
