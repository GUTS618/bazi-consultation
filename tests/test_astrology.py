from math import atan2, cos, degrees, radians, sin, tan, acos, asin
import pytest

from core.protocol import EngineRegistry


def chart(**kwargs):
    params = dict(solar="2000-01-01 12:00:00", zone="UTC", latitude=51.4779, longitude=0,
                  target_year=2026, transit_at="2026-05-01T12:00:00Z")
    return EngineRegistry().get("astrology").compute(**(params | kwargs)).chart_data


def test_j2000_noon_ut():
    # Apparent geocentric tropical positions at JD 2451545.0 UT.
    c = chart()
    p = c["points"]
    assert len(p) == 14
    for name, expected in {"太阳": 280.369, "月亮": 223.324, "ASC": 24.266,
                           "MC": 279.611, "北交点": 125.045}.items():
        assert abs(p[name]["longitude"] - expected) < 0.05
    assert p["太阳"]["sign"] == "摩羯" and p["太阳"]["house"] == 10
    assert p["月亮"]["dignity"] == ["陷"]
    assert (p["南交点"]["longitude"] - p["北交点"]["longitude"]) % 360 == pytest.approx(180)
    assert c["cusps"] == list(range(0, 360, 30))
    assert c["transit"]["utc"].startswith("2026-05-01")
    assert c["transit"]["aspects"]
    assert c["solar_return"]["local"].startswith("2025-12-31T19:")
    assert abs(c["solar_return"]["points"]["太阳"]["longitude"] - p["太阳"]["longitude"]) < 1e-5


@pytest.mark.parametrize("latitude", [51.4779, -33.9, 0])
def test_placidus_semidiurnal_arcs(latitude):
    c = chart(latitude=latitude, house_system="placidus")
    cusps = c["cusps"]
    assert cusps[0] == pytest.approx(c["points"]["ASC"]["longitude"])
    assert cusps[9] == pytest.approx(c["points"]["MC"]["longitude"])
    assert c["points"]["ASC"]["house"] == 1 and c["points"]["MC"]["house"] == 10
    assert sum((cusps[(i+1)%12] - x) % 360 for i, x in enumerate(cusps)) == pytest.approx(360)
    for i in range(6):
        assert (cusps[i+6] - cusps[i]) % 360 == pytest.approx(180)
    eps = radians(23.43768)
    for i in [10, 11, 1, 2]:
        lon = radians(cusps[i])
        ra = degrees(atan2(sin(lon)*cos(eps), cos(lon)))
        dec = asin(sin(lon)*sin(eps))
        arc = degrees(acos(-tan(radians(latitude))*tan(dec)))
        distance = (ra - 280.457) % 360
        fraction = distance/arc if i > 9 else (distance-arc)/(180-arc)
        assert fraction == pytest.approx(((i-9)%12 if i > 9 else i)/3, abs=0.0002)


def test_polar_and_dst():
    with pytest.raises(ValueError, match="Placidus"):
        chart(latitude=70, house_system="placidus")
    assert chart(latitude=70)["warnings"]
    with pytest.raises(ValueError, match="不存在"):
        chart(solar="2024-03-10 02:30", zone="America/New_York", latitude=40.7, longitude=-74)
    with pytest.raises(ValueError):
        chart(solar="2000-01-01")
    with pytest.raises(ValueError):
        chart(transit_at="2026-05-01 12:00")


def test_wraparound_and_dignity():
    from engines.astrology import aspect, dignity
    assert aspect(359, 1) == {"type": "合", "orb": 2}
    assert aspect(0, 65) is None
    assert aspect(1, 181)["type"] == "冲"
    assert aspect(359, 89)["type"] == "刑"
    assert aspect(15, 135)["type"] == "拱"
    assert aspect(60, 120)["type"] == "六合"
    assert dignity("水星", 5) == ["庙", "旺"]
    assert dignity("太阳", 10) == ["落"]
    assert dignity("海王星", 11) == []


def test_consult_contract():
    engine = EngineRegistry().get("astrology")
    assert "古典" in engine.load_references()
    assert "model_role" in engine.get_round1_schema()["required"]
    assert "critique_of_peer" in engine.get_round2_schema()["required"]
    a = dict(focus_body="太阳", focus_house="一", focus_period="本命")
    assert not engine.compare_round1(a, a)["needs_round2"]
    assert engine.compare_round1(a, a | {"focus_period": "行运"})["needs_round2"]
