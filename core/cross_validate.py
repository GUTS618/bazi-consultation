"""Shared civil input, three independent calculations and a factual alignment."""
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

from core.calendar_input import parse_birth
from core.geo_time import BOUNDARY_NOTICE, resolve_time
from core.protocol import ChartPacket, EngineRegistry, ReferenceEngine


class CrossEngine(ReferenceEngine):
    system = "cross"
    comparison_fields = {"theme": "主要议题", "support": "证据范围", "period": "时间范围"}

    def __init__(self, registry: EngineRegistry):
        self.registry = registry

    def compute(self, *, solar, gender, latitude, longitude, zone=None, fold=None,
                target_year=None, house_system="whole", transit_at=None, question=None, sect=2):
        birth, assumed = parse_birth(solar=solar)
        if assumed:
            raise ValueError("三盘合参需要明确出生时分")
        location = resolve_time(birth, latitude, longitude, zone=zone, fold=fold)
        tz = location.local.tzinfo
        year = datetime.now(tz).year if target_year is None else target_year
        if transit_at is None:
            # Mid-year falls after both the lunar new year and Li Chun.
            transit_at = datetime(year, 7, 1, 12, tzinfo=tz).isoformat()
        at = datetime.fromisoformat(transit_at)
        if at.tzinfo is None or at.astimezone(tz).year != year:
            raise ValueError("行运时刻须带时区，并落在出生地的目标年内")
        shared = dict(solar=birth.isoformat(), zone=tz.key, latitude=latitude, longitude=longitude,
                      fold=location.local.fold, target_year=year, question=question)
        options = {
            "bazi": dict(gender=gender, sect=sect), "ziwei": dict(gender=gender),
            "astrology": dict(house_system=house_system, transit_at=transit_at),
        }
        with ThreadPoolExecutor(max_workers=3) as pool:
            futures = {key: pool.submit(self.registry.get(key).compute, **shared, **kwargs)
                       for key, kwargs in options.items()}
            packets = {key: future.result() for key, future in futures.items()}

        charts = {key: packet.chart_data for key, packet in packets.items()}
        b, z, a = charts["bazi"], charts["ziwei"], charts["astrology"]
        if not b["input"]["utc"] == z["input"]["utc"] == a["utc"] == location.utc.isoformat():
            raise ValueError("三盘出生时刻不一致")
        alignment = dict(year=year, bazi_year=b["focus_liunian"]["pillar"],
                         bazi_decade=b["dayun"]["current_dayun"], ziwei_year=z["annual"]["pillar"],
                         ziwei_decade=z["current_decade"], transit_utc=a["transit"]["utc"],
                         solar_return_utc=a["solar_return"]["utc"])
        warnings = list(dict.fromkeys(w for packet in packets.values() for w in packet.warnings))
        if zone is None:
            warnings.append(BOUNDARY_NOTICE)
        warnings.append("按公历年份索引；八字以立春、紫微以农历正月初一换年，行运仅为单个时刻的快照。")
        meta = dict(shared, gender=gender, sect=sect, house_system=house_system,
                    transit_at=at.astimezone(UTC).isoformat(), utc=location.utc.isoformat())
        data = dict(input=meta, warnings=warnings, alignment=alignment, charts=charts)
        bd = (alignment["bazi_decade"] or {}).get("pillar", "未入限")
        zd = (alignment["ziwei_decade"] or {}).get("pillar", "未入限")
        header = [
            "# 三盘合参 · 结构事实", "", f"共同出生时刻 {meta['utc']} · {tz.key}", "",
            f"## {year} 年对照", "", "|体系|年运或时点|大运、大限或返照|", "|---|---|---|",
            f"|八字|{alignment['bazi_year']}|{bd}|", f"|紫微|{alignment['ziwei_year']}|{zd}|",
            f"|占星|{alignment['transit_utc']}|太阳返照 {alignment['solar_return_utc']}|",
            "", "\n\n".join(warnings), "", "跨盘共振属于解释假设，需分别列证，不将相同输入重复计为独立证据。",
        ]
        md = "\n".join(header) + "\n\n" + "\n\n---\n\n".join(p.chart_md for p in packets.values())
        return ChartPacket(self.system, meta, warnings, data, md)
