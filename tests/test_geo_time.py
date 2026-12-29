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


@pytest.mark.parametrize("lat,lon,key,offset", [
    (35.68,139.69,"Asia/Tokyo",9), (40.71,-74,"America/New_York",-5),
    (27.71,85.32,"Asia/Kathmandu",5.75), (-33.87,151.21,"Australia/Sydney",11),
    (48.86,2.35,"Europe/Paris",1), (51.51,-0.12,"Europe/London",0),
    (39.9,116.4,"Asia/Shanghai",8), (41.9029,12.4534,"Europe/Vatican",1),
    (-29.31,27.48,"Africa/Maseru",2), (0,-150,"Etc/GMT+10",-10),
])
def test_coordinate_lookup(lat, lon, key, offset):
    t = resolve_time(datetime(2000, 1, 1, 12), lat, lon)
    assert t.local.tzinfo.key == key
    assert t.utc == datetime(2000, 1, 1, 12, tzinfo=UTC) - timedelta(hours=offset)


def test_explicit_override_and_auto_history():
    wall = datetime(1990, 7, 1, 12)
    automatic = resolve_time(wall, 39.9, 116.4)
    assert automatic.local.utcoffset() == timedelta(hours=9)
    assert resolve_time(wall, 39.9, 116.4, zone="UTC").utc.hour == 12
    with pytest.raises(ValueError, match="fold"):
        resolve_time(datetime(2024, 11, 3, 1, 30), 40.71, -74)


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


@pytest.mark.parametrize("system", ["bazi", "ziwei", "astrology", "cross"])
def test_auto_zone_attribution(system):
    from core.protocol import EngineRegistry
    from core.html_report import render_html
    engine = EngineRegistry().get(system)
    args = dict(solar="2000-01-01 12:00", latitude=35.68, longitude=139.69, target_year=2026)
    if system != "astrology":
        args["gender"] = "male"
    auto = engine.compute(**args)
    assert auto.input_meta["zone"] == "Asia/Tokyo"
    assert "ODbL" in auto.chart_md and "OpenStreetMap" in render_html(system, auto.chart_data)
    explicit = engine.compute(**args, zone="Asia/Tokyo")
    assert "ODbL" not in explicit.chart_md


def test_ambiguous_location_needs_civil_clock_choice():
    dt = datetime(2000, 1, 1, 12)
    with pytest.raises(ValueError, match="Asia/Shanghai"):
        resolve_time(dt, 43.8, 87.6)
    a = resolve_time(dt, 43.8, 87.6, zone="Asia/Shanghai")
    b = resolve_time(dt, 43.8, 87.6, zone="Asia/Urumqi")
    assert b.utc - a.utc == timedelta(hours=2)
