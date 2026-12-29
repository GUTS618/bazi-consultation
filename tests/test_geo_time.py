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
