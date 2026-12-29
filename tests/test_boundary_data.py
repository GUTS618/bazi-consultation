from core.boundary_data import BoundaryIndex


def test_coordinate_reader():
    index = BoundaryIndex()
    assert index.timezones_at(lat=35.68, lng=139.69) == ["Asia/Tokyo"]
    assert index.timezones_at(lat=41.9029, lng=12.4534) == ["Europe/Vatican"]
    assert index.timezones_at(lat=41.89, lng=12.49) == ["Europe/Rome"]


def test_overlapping_zones():
    index = BoundaryIndex()
    assert set(index.timezones_at(lat=43.8, lng=87.6)) == {"Asia/Shanghai", "Asia/Urumqi"}


def test_zone_index_prunes_nonlocal_boxes(monkeypatch):
    index = BoundaryIndex()
    visits = []
    original = index.boundaries.in_box

    def record(i,x,y):
        visits.append(i)
        return original(i,x,y)

    monkeypatch.setattr(index.boundaries, "in_box", record)
    assert index.timezones_at(lat=39.9,lng=116.4) == ["Asia/Shanghai"]
    assert len(visits) < len(index.zone_ids)//5
    for lat in (-89, -30, 0, 52, 89):
        assert index.timezones_at(lat=lat,lng=15)
