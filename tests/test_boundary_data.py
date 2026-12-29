from core.boundary_data import BoundaryIndex


def test_coordinate_reader():
    index = BoundaryIndex()
    assert index.timezones_at(lat=35.68, lng=139.69) == ["Asia/Tokyo"]
    assert index.timezones_at(lat=41.9029, lng=12.4534) == ["Europe/Vatican"]
    assert index.timezones_at(lat=41.89, lng=12.49) == ["Europe/Rome"]


def test_overlapping_zones():
    index = BoundaryIndex()
    assert set(index.timezones_at(lat=43.8, lng=87.6)) == {"Asia/Shanghai", "Asia/Urumqi"}
