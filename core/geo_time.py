"""Local civil time → UTC instant and naive apparent solar clock."""
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from zoneinfo import ZoneInfo

from scripts.solar_time import equation_of_time_minutes


@dataclass(frozen=True)
class GeoTime:
    local: datetime
    utc: datetime
    true_solar: datetime


@lru_cache(maxsize=1)
def _finder():
    try:
        from timezonefinder import TimezoneFinder
    except ImportError as exc:
        raise RuntimeError("坐标查区需要 timezonefinder，或显式指定 IANA zone") from exc
    return TimezoneFinder()


def resolve_time(wall: datetime, latitude: float, longitude: float, *,
                 zone: str | None = None, fold: int | None = None) -> GeoTime:
    """Use a zone override for historical borders. Never guess during DST folds."""
    if wall.tzinfo is not None or fold not in (None, 0, 1):
        raise ValueError("请输入无时区的钟表时间，fold 仅允许 0 或 1")
    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        raise ValueError("经纬度超出范围")
    if zone is None:
        zone = _finder().timezone_at(lat=latitude, lng=longitude)
    if not zone:
        raise ValueError("未匹配到时区，请指定 IANA zone")
    tz = ZoneInfo(zone)
    candidates = {}
    for index in (0, 1):
        utc = wall.replace(tzinfo=tz, fold=index).astimezone(UTC)
        local = utc.astimezone(tz)
        if local.replace(tzinfo=None) == wall:
            candidates[local.fold] = (local, utc)
    if not candidates:
        raise ValueError("该时区不存在此钟表时间")
    if fold is None and len(candidates) > 1:
        raise ValueError("钟表时间重复，请指定 fold=0 或 fold=1")
    if fold is not None and fold not in candidates:
        raise ValueError("fold 与该时刻不符")
    local, utc = candidates[fold or 0]
    minutes = longitude * 4 + equation_of_time_minutes(utc)
    return GeoTime(local, utc, utc.replace(tzinfo=None) + timedelta(minutes=minutes))
