"""Local civil time → UTC instant and naive apparent solar clock."""
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from zoneinfo import ZoneInfo

from scripts.solar_time import SolarTimeResult, compute_true_solar_time


BOUNDARY_NOTICE = (
    "时区按现代边界自动匹配，历史或边界地区请核对。时区数据 © OpenStreetMap contributors，"
    "Timezone Boundary Builder / timezonefinder-data，ODbL 1.0（opendatacommons.org/licenses/odbl/1-0/）。"
)


class ZoneChoiceRequired(ValueError):
    """User-facing message limited to public zone names from the index."""

    def __init__(self, zones: list[str]):
        self.zones = tuple(zones)
        candidates = "、".join(zones) or "未匹配"
        super().__init__(f"坐标无法唯一确定时区（{candidates}），请显式指定 IANA 时区")


@dataclass(frozen=True)
class GeoTime:
    local: datetime
    utc: datetime
    solar: SolarTimeResult

    @property
    def true_solar(self) -> datetime:
        return self.solar.true_solar_dt


@lru_cache(maxsize=1)
def _finder():
    try:
        from timezonefinder import TimezoneFinder
    except ImportError:
        pass
    else:
        if hasattr(TimezoneFinder, "timezones_at"):
            return TimezoneFinder()
    from core.boundary_data import BoundaryIndex
    return BoundaryIndex()


def resolve_time(wall: datetime, latitude: float, longitude: float, *,
                 zone: str | None = None, fold: int | None = None) -> GeoTime:
    """Use a zone override for historical borders. Never guess during DST folds."""
    if wall.tzinfo is not None or fold not in (None, 0, 1):
        raise ValueError("请输入无时区的钟表时间，fold 仅允许 0 或 1")
    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        raise ValueError("经纬度超出范围")
    automatic = zone is None
    if automatic:
        zones = sorted(set(_finder().timezones_at(lat=latitude, lng=longitude)))
        if len(zones) != 1:
            raise ZoneChoiceRequired(zones)
        zone = zones[0]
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
    solar = compute_true_solar_time(wall, longitude=longitude, utc=utc)
    if automatic:
        solar.warnings.append(BOUNDARY_NOTICE)
    return GeoTime(local, utc, solar)


def birth_clock(wall, *, city=None, longitude=None, latitude=None, zone=None, fold=None):
    """Return the solar clock, calendar reference (UTC+8), and input metadata."""
    if latitude is None and zone is None and fold is None:
        solar = compute_true_solar_time(wall, city, longitude)
        return solar, solar.true_solar_dt, {}
    if latitude is None or longitude is None:
        raise ValueError("全球排盘需要同时提供纬度和经度")
    instant = resolve_time(wall, latitude, longitude, zone=zone, fold=fold)
    calendar = instant.utc.replace(tzinfo=None) + timedelta(hours=8)
    return instant.solar, calendar, {
        "latitude": latitude, "zone": instant.local.tzinfo.key,
        "fold": instant.local.fold, "utc": instant.utc.isoformat(),
    }
