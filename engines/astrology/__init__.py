"""Tropical, geocentric apparent positions. All angles in degrees unless indicated."""
from threading import Lock
from contextlib import nullcontext
from datetime import UTC, datetime, timedelta
from itertools import combinations, product
from math import acos, asin, atan2, cos, degrees, radians, sin, tan

import astronomy as astro

from core.geo_time import BOUNDARY_NOTICE, resolve_time
from core.protocol import ChartPacket, ReferenceEngine

SIGNS = "白羊 金牛 双子 巨蟹 狮子 处女 天秤 天蝎 射手 摩羯 水瓶 双鱼".split()
BODIES = {
    "太阳": astro.Body.Sun, "月亮": astro.Body.Moon, "水星": astro.Body.Mercury,
    "金星": astro.Body.Venus, "火星": astro.Body.Mars, "木星": astro.Body.Jupiter,
    "土星": astro.Body.Saturn, "天王星": astro.Body.Uranus, "海王星": astro.Body.Neptune,
    "冥王星": astro.Body.Pluto,
}
RULERS = "火星 金星 水星 月亮 太阳 水星 金星 火星 木星 土星 土星 木星".split()
EXALTATIONS = {0: "太阳", 1: "月亮", 3: "木星", 5: "水星", 6: "土星", 9: "火星", 11: "金星"}
ASPECTS = ((0, "合", 8), (60, "六合", 4), (90, "刑", 6), (120, "拱", 6), (180, "冲", 8))


def dignity(body, sign):
    opposite = (sign + 6) % 12
    return [label for label, ruler in (("庙", RULERS[sign]), ("旺", EXALTATIONS.get(sign)),
                                       ("落", RULERS[opposite]), ("陷", EXALTATIONS.get(opposite)))
            if body == ruler]


def _delta(a, b):
    return (a - b + 180) % 360 - 180


def aspect(a, b):
    separation = abs(_delta(a, b))
    for exact, name, limit in ASPECTS:
        orb = abs(separation - exact)
        if orb <= limit:
            return {"type": name, "orb": round(orb, 6)}
    return None


def _aspects(points, natal=None):
    pairs = product(points, natal) if natal is not None else combinations(points, 2)
    other = points if natal is None else natal
    result = []
    for left, right in pairs:
        if natal is None and {left, right} == {"北交点", "南交点"}:
            continue
        hit = aspect(points[left]["longitude"], other[right]["longitude"])
        if hit:
            result.append({"from": left, "to": right, **hit})
    return sorted(result, key=lambda item: item["orb"])


def _time(utc):
    return astro.Time.Make(utc.year, utc.month, utc.day, utc.hour, utc.minute,
                           utc.second + utc.microsecond / 1e6)


# astronomy-engine 2.1.19 publishes Pluto segments before finishing their
# interpolation tables. Guard only that body, including across registry instances.
_PLUTO_LOCK = Lock()


def _positions(t):
    positions = {}
    for name, body in BODIES.items():
        with _PLUTO_LOCK if body is astro.Body.Pluto else nullcontext():
            positions[name] = astro.Ecliptic(astro.GeoVector(body, t, True)).elon
    # Meeus, Astronomical Algorithms, mean ascending node of lunar orbit.
    T = t.tt / 36525
    north = 125.0445479 - 1934.1362891*T + 0.0020754*T**2 + T**3/467441 - T**4/60616000
    positions.update({"北交点": north % 360, "南交点": (north + 180) % 360})
    return positions


def _houses(t, lat, lon, system):
    if system not in ("whole", "placidus"):
        raise ValueError("宫制应为 whole 或 placidus")
    if abs(lat) == 90:
        raise ValueError("地理极点无法唯一确定上升点")
    theta = astro.SiderealTime(t) * 15 + lon
    obliquity = asin(astro.Rotation_EQD_ECT(t).rot[2][1])
    phi = radians(lat)
    meridian = radians(theta)

    def ecliptic(ra):
        return degrees(atan2(sin(ra), cos(ra) * cos(obliquity))) % 360

    mc = ecliptic(meridian)
    asc = degrees(atan2(cos(meridian), -sin(meridian)*cos(obliquity)
                        - tan(phi)*sin(obliquity))) % 360
    polar = abs(lat) >= 90 - degrees(obliquity)
    if polar and (asc - mc) % 360 > 180:
        asc = (asc + 180) % 360
    if system == "whole":
        return asc, mc, [(int(asc // 30) + i) % 12 * 30 for i in range(12)], polar
    if polar:
        raise ValueError("极圈内 Placidus 宫尖可能无解，请显式选择 whole 整宫制")

    def intermediate(fraction, below):
        # Solve in right ascension. Divide the semi-diurnal or semi-nocturnal
        # arc of the cusp itself into thirds, not the ecliptic quadrant.
        lo, hi = 0.0, 180.0
        for _ in range(52):
            distance = (lo + hi) / 2
            longitude = ecliptic(radians(theta + distance))
            declination = asin(sin(obliquity) * sin(radians(longitude)))
            arc = degrees(acos(max(-1, min(1, -tan(phi) * tan(declination)))))
            target = arc + fraction * (180 - arc) if below else fraction * arc
            if distance < target:
                lo = distance
            else:
                hi = distance
        return longitude

    quadrant = [mc, intermediate(1/3, False), intermediate(2/3, False),
                asc, intermediate(1/3, True), intermediate(2/3, True)]
    ring = quadrant + [(x + 180) % 360 for x in quadrant]
    return asc, mc, ring[3:] + ring[:3], False


def _point(name, lon, cusps):
    sign = int(lon // 30) % 12
    house = min(range(12), key=lambda i: (lon - cusps[i]) % 360) + 1
    return {"longitude": lon, "sign": SIGNS[sign], "degree": lon % 30,
            "house": house, "dignity": dignity(name, sign)}


def _chart(t, latitude, longitude, system):
    asc, mc, cusps, polar = _houses(t, latitude, longitude, system)
    positions = _positions(t) | {"ASC": asc, "MC": mc}
    points = {k: _point(k, v, cusps) for k, v in positions.items()}
    warnings = ["高纬度地区地平线与黄道夹角特殊，整宫结果需谨慎核对。"] if polar else []
    for name, point in points.items():
        if min(point["degree"], 30 - point["degree"]) < 1:
            warnings.append(f"{name}距星座边界不足 1°。")
        if name not in ("ASC", "MC") and system == "placidus":
            if min(abs(_delta(point["longitude"], c)) for c in cusps) < 1:
                warnings.append(f"{name}距宫尖不足 1°，注意出生时刻误差。")
    return dict(points=points, cusps=cusps, aspects=_aspects(points), warnings=warnings)


def _return(birth, year, target):
    # A return near New Year may fall in the previous or following civil year.
    start = datetime(year, birth.month, 1, tzinfo=UTC) + timedelta(days=birth.day - 6)
    t = astro.SearchSunLongitude(target, _time(start), 12)
    if t is None:
        raise ValueError("生日附近未找到太阳返照")
    # Use the same apparent vector definition as the natal chart.
    for _ in range(4):
        current = astro.Ecliptic(astro.GeoVector(astro.Body.Sun, t, True)).elon
        t = t.AddDays(_delta(target, current) / 0.9856)
    return t


def _render(data):
    meta = data["input"]
    lines = ["# 西方占星 · 回归黄道", "",
             f"{meta['local']} · {meta['zone']} · {meta['house_system']} · 月球平均交点",
             meta["question"] or ""]
    for title, section in (("本命", data), ("当前行运对本命", data["transit"]),
                           ("太阳返照", data["solar_return"])):
        lines += ["", f"## {title}（{section['utc']}）", ""]
        if "cusps" in section:
            lines.append("一至十二宫宫尖：" + "、".join(f"{x:.4f}°" for x in section["cusps"]))
        lines += ["", "|星体或轴点|黄经|星座|宫位|尊贵度|", "|---|---|---|---|---|"]
        for name, p in section["points"].items():
            lines.append(f"|{name}|{p['longitude']:.4f}°|{p['sign']} {p['degree']:.4f}°|"
                         f"{p['house']}|{''.join(p['dignity']) or '—'}|")
        lines += ["", "主要相位（括号内为容许度偏差）"]
        lines.extend(f"- {a['from']} {a['type']} {a['to']}（{a['orb']:.3f}°）" for a in section["aspects"])
        lines.extend(f"- 提示：{w}" for w in section.get("warnings", []))
    lines.append("\n仅供文化与自我反思参考，医疗、投资及心理危机请寻求专业支持。")
    return "\n".join(lines)


class AstrologyEngine(ReferenceEngine):
    system = "astrology"
    comparison_fields = {"focus_body": "重点星体", "focus_house": "重点宫位", "focus_period": "时间层次"}

    def compute(self, *, solar, latitude, longitude, zone=None, fold=None, target_year=None,
                house_system="whole", transit_at=None, question=None):
        if ":" not in solar:
            raise ValueError("计算上升点需要出生时分")
        birth = resolve_time(datetime.fromisoformat(solar), latitude, longitude, zone=zone, fold=fold)
        now = datetime.fromisoformat(transit_at) if transit_at else datetime.now(UTC)
        if now.tzinfo is None:
            raise ValueError("行运时刻须包含 UTC 偏移或 Z")
        now = now.astimezone(UTC)
        year = now.astimezone(birth.local.tzinfo).year if target_year is None else target_year
        if not 2 <= year <= 9998:
            raise ValueError("返照目标年份超出范围")
        data = _chart(_time(birth.utc), latitude, longitude, house_system)
        if zone is None:
            data["warnings"].append(BOUNDARY_NOTICE)
        meta = dict(local=birth.local.isoformat(), zone=birth.local.tzinfo.key, latitude=latitude,
                    longitude=longitude, house_system=house_system, question=question, target_year=year)
        transiting = {k: _point(k, v, data["cusps"]) for k, v in _positions(_time(now)).items()}
        transit = dict(utc=now.isoformat(), points=transiting, aspects=_aspects(transiting, data["points"]))
        t = _return(birth.local, year, data["points"]["太阳"]["longitude"])
        returned = _chart(t, latitude, longitude, house_system)
        utc = t.Utc().replace(tzinfo=UTC)
        returned.update(utc=utc.isoformat(), local=utc.astimezone(birth.local.tzinfo).isoformat())
        data.update(input=meta, utc=birth.utc.isoformat(), transit=transit, solar_return=returned)
        return ChartPacket(self.system, meta, data["warnings"], data, _render(data))
