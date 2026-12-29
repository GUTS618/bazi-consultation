from datetime import datetime
import pytest
from scripts.solar_time import (
    compute_true_solar_time,
    equation_of_time_minutes,
    resolve_longitude,
)


def test_no_location_keeps_beijing_time_with_notice():
    res = compute_true_solar_time(datetime(1995, 8, 16, 14, 35))
    assert res.true_solar_dt == datetime(1995, 8, 16, 14, 35)
    assert res.longitude is None
    assert any("未提供出生地" in w for w in res.warnings)


def test_chengdu_crosses_midnight_into_previous_day_late_zi():
    # Review Focus #1: 成都(104.06E)平太阳时差 -63.76m 叠加2月初均时差 -14.08m 共 -77.84m
    # 00:35 回退至前一日 23:17 晚子时；00:15 甚至回退至前一日 22:57 亥末临界
    res_zi = compute_true_solar_time(datetime(2024, 2, 4, 0, 35), city="成都")
    assert res_zi.longitude == pytest.approx(104.06, abs=0.2)
    assert res_zi.true_solar_dt.date().day == 3
    assert res_zi.true_solar_dt.hour == 23
    assert res_zi.in_zi_transition is True
    assert any("子时" in w for w in res_zi.warnings)

    res_hai = compute_true_solar_time(datetime(2024, 2, 4, 0, 15), city="成都")
    assert res_hai.true_solar_dt.date().day == 3
    assert res_hai.true_solar_dt.hour == 22
    assert res_hai.in_zi_transition is True


def test_city_suffix_normalization_and_explicit_longitude():
    lon, matched = resolve_longitude("新疆乌鲁木齐市", None)
    assert lon == pytest.approx(87.62, abs=0.3)
    assert matched == "乌鲁木齐"

    lon2, matched2 = resolve_longitude(None, 114.17)
    assert lon2 == pytest.approx(114.17)
    assert matched2 is None


def test_near_shichen_boundary_warning():
    # 120.0E + 均时差微调后接近 01:00 丑时交界
    eot = equation_of_time_minutes(datetime(2025, 4, 15, 1, 0))
    assert abs(eot) < 2.0
    res = compute_true_solar_time(datetime(2025, 4, 15, 1, 3), longitude=120.0)
    assert res.near_shichen_boundary is True
    assert any("时辰交界" in w for w in res.warnings)


def test_unknown_city_raises_clear_error():
    with pytest.raises(ValueError, match="未找到城市"):
        resolve_longitude("亚特兰蒂斯", None)
    # 吉林省未收录城市不得误匹配“吉林市”
    with pytest.raises(ValueError, match="未找到城市"):
        resolve_longitude("吉林省白城市", None)
    assert resolve_longitude("吉林市", None)[0] == pytest.approx(126.55, abs=0.1)
