"""Read the pinned timezonefinder-data 4.2026.6 polygon layout with the stdlib.

The data package supplies polygons.fbs, NPY integer arrays and ODbL boundary
data. See references/timezone_data.md for attribution and the version contract.
"""
from ast import literal_eval
import json
from math import prod
from mmap import ACCESS_READ, mmap
from struct import unpack_from

from timezonefinder_data import DATA_DIR


def _integers(directory, name):
    """Only the four little-endian, C-order NPY v1 integer types in this dataset."""
    data = (directory / f"{name}.npy").read_bytes()
    if data[:8] != b"\x93NUMPY\x01\x00":
        raise ValueError("不支持的时区索引格式")
    start = 10 + unpack_from("<H", data, 8)[0]
    header = literal_eval(data[10:start].decode("ascii"))
    if header["fortran_order"]:
        raise ValueError("时区索引排列方式不符")
    code = {"<u2": "H", "<u4": "I", "<i4": "i", "|u1": "B"}[header["descr"]]
    return unpack_from(f"<{prod(header['shape'])}{code}", data, start)


def _target(buf, field):
    """FlatBuffers relative offset."""
    return field + unpack_from("<I", buf, field)[0]


def _field(buf, table, index):
    vtable = table - unpack_from("<i", buf, table)[0]
    return table + unpack_from("<H", buf, vtable + 4 + index * 2)[0]


def _axis(buf, start, count, bits, base):
    packed = int.from_bytes(buf[start:start + (count * bits + 7) // 8], "little")
    mask = (1 << bits) - 1
    for _ in range(count):
        yield base + (packed & mask) * 10
        packed >>= bits


class _Rings:
    def __init__(self, folder):
        with (folder / "coordinates.bin").open("rb") as stream:
            self.buf = mmap(stream.fileno(), 0, access=ACCESS_READ)
        root = _target(self.buf, 0)
        version = unpack_from("<H", self.buf, _field(self.buf, root, 1))[0]
        if self.buf[4:8] != b"TZFP" or version != 3:
            raise ValueError("时区多边形数据版本不符")
        self.polygons = _target(self.buf, _field(self.buf, root, 0)) + 4
        self.boxes = tuple(zip(*(_integers(folder, key) for key in ("xmin", "xmax", "ymin", "ymax")),
                               strict=True))
        self.offsets = _integers(folder, "block_offsets")
        self.bases = _integers(folder, "block_bases")
        self.ranges = _integers(folder, "block_ranges")
        self.widths = _integers(folder, "block_widths")
        self.sizes = _integers(folder, "nr_vertices")

    def in_box(self, i, x, y):
        left, right, bottom, top = self.boxes[i]
        return left <= x <= right and bottom <= y <= top

    def contains(self, i, x, y):
        table = _target(self.buf, self.polygons + i * 4)
        pos = _target(self.buf, _field(self.buf, table, 0)) + 4
        inside = False
        # Each block owns up to 128 edges and repeats the next block's
        # first vertex, including the closing edge of the final block.
        remaining = self.sizes[i]
        for block in range(self.offsets[i], self.offsets[i+1]):
            n = min(128, remaining) + 1
            remaining -= n - 1
            low, high = self.ranges[2*block:2*block+2]
            wx, wy = self.widths[2*block:2*block+2]
            # Each axis starts on its own 32-bit word boundary.
            y_start = pos + 4 * ((n * wx + 31) // 32)
            x_start = pos
            pos = y_start + 4 * ((n * wy + 31) // 32)
            if not low <= y < high:
                continue
            points = zip(_axis(self.buf, x_start, n, wx, self.bases[block]),
                         _axis(self.buf, y_start, n, wy, low))
            a, b = next(points)
            for c, d in points:
                if (b > y) != (d > y):
                    # Integer ray crossing, with a half-open latitude interval.
                    det = (c - a) * (y - b) - (x - a) * (d - b)
                    if (det > 0 if d > b else det < 0):
                        inside = not inside
                a, b = c, d
        return inside


class BoundaryIndex:
    def __init__(self):
        self.names = (DATA_DIR / "timezone_names.txt").read_text(encoding="utf-8").splitlines()
        self.zone_ids = _integers(DATA_DIR, "zone_ids")
        self.boundaries = _Rings(DATA_DIR / "boundaries")
        # Integer-degree bands avoid scanning all exterior boxes for each birth.
        # This index contains only public geometry, never user coordinates.
        self.bands: dict[int, list[int]] = {}
        for i, (_, _, south, north) in enumerate(self.boundaries.boxes):
            for band in range(south // 10_000_000, north // 10_000_000 + 1):
                self.bands.setdefault(band, []).append(i)
        self.holes = _Rings(DATA_DIR / "holes")
        self.refs = _integers(DATA_DIR / "holes", "poly_ref")
        self.registry = json.loads((DATA_DIR / "hole_registry.json").read_text(encoding="utf-8"))

    def _in_hole(self, ring, x, y):
        count, first = self.registry.get(str(ring), (0, 0))
        for hole in range(first, first + count):
            if not self.holes.in_box(hole, x, y):
                continue
            # Enclave holes can reuse another zone's exterior ring.
            ref = self.refs[hole]
            rings, i = (self.boundaries, ref) if ref >= 0 else (self.holes, -1-ref)
            if rings.contains(i, x, y):
                return True
        return False

    def timezones_at(self, *, lat, lng):
        x, y = int(lng * 10_000_000), int(lat * 10_000_000)
        matches = set()
        for i in self.bands.get(y // 10_000_000, ()):
            if (self.boundaries.in_box(i, x, y) and self.boundaries.contains(i, x, y)
                    and not self._in_hole(i, x, y)):
                matches.add(self.names[self.zone_ids[i]])
        return sorted(matches)
