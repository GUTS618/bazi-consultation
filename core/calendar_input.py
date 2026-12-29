"""Shared Gregorian/lunar input normalization, independent of any engine."""
import re
from datetime import datetime

from lunar_python import Lunar, LunarYear


_LUNAR_DT_RE = re.compile(
    r"^(\d{4})[-/](\d{1,2})[-/](\d{1,2})(?:[ T](\d{1,2}):(\d{1,2})(?::(\d{1,2}))?)?$"
)


def _parse_datetime_str(text: str) -> tuple[datetime, bool]:
    cleaned = text.strip().replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y/%m/%d %H:%M", "%Y-%m-%d", "%Y/%m/%d"):
        try:
            dt = datetime.strptime(cleaned, fmt)
            if fmt in ("%Y-%m-%d", "%Y/%m/%d"):
                return dt.replace(hour=12, minute=0), True
            return dt, False
        except ValueError:
            continue
    raise ValueError(
        f"无法解析时间格式“{text}”，请使用如 '1995-08-16 14:35' 的格式。"
    )


def _parse_lunar_parts(text: str) -> tuple[int, int, int, int, int, int, bool]:
    m = _LUNAR_DT_RE.match(text.strip())
    if not m:
        raise ValueError(
            f"无法解析农历时间格式“{text}”，请使用如 '1995-07-21 14:35' 的格式。"
        )
    year, month, day = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if not (1 <= month <= 12 and 1 <= day <= 30):
        raise ValueError(f"农历月日超出范围（月 1-12，日 1-30）：{text}")
    if m.group(4) is None:
        return year, month, day, 12, 0, 0, True
    hour, minute = int(m.group(4)), int(m.group(5))
    second = int(m.group(6)) if m.group(6) is not None else 0
    if not (0 <= hour <= 23 and 0 <= minute <= 59 and 0 <= second <= 59):
        raise ValueError(f"时间时分秒超出范围：{text}")
    return year, month, day, hour, minute, second, False


def parse_birth(*, solar=None, lunar=None, leap=False) -> tuple[datetime, bool]:
    if bool(solar) == bool(lunar):
        raise ValueError("必须且只能提供一种公历或农历时间")
    if solar:
        return _parse_datetime_str(solar)
    ly, lm, ld, lh, lmin, lsec, assumed_noon = _parse_lunar_parts(lunar)
    leap_m = LunarYear.fromYear(ly).getLeapMonth()
    if leap and leap_m != lm:
        raise ValueError(
            f"农历 {ly} 年不存在闰 {lm} 月（当年闰月：{leap_m if leap_m else '无'}）。"
        )
    eff_month = -lm if leap else lm
    try:
        lunar_init = Lunar.fromYmdHms(ly, eff_month, ld, lh, lmin, lsec)
    except Exception as exc:
        raise ValueError(f"非法的农历日期时间“{lunar}”：{exc}") from exc
    s_conv = lunar_init.getSolar()
    raw_solar_dt = datetime(
        s_conv.getYear(),
        s_conv.getMonth(),
        s_conv.getDay(),
        s_conv.getHour(),
        s_conv.getMinute(),
        s_conv.getSecond(),
    )
    return raw_solar_dt, assumed_noon
