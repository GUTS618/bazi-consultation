"""Offline RGB/RGBA PNG sprite preparation using only Python's standard library."""
import argparse
from collections import defaultdict
from pathlib import Path
from struct import pack, unpack
import zlib

SIGNATURE = b"\x89PNG\r\n\x1a\n"
SYSTEMS = ("bazi", "ziwei", "liuyao", "astrology", "tarot", "cross")
DEST = Path(__file__).resolve().parents[1] / "assets" / "pixel" / "characters"


def write_png(w, h, pixels):
    def chunk(tag, raw):
        return pack(">I", len(raw)) + tag + raw + pack(">I", zlib.crc32(tag+raw))

    header = pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    raw = b"".join(b"\0" + bytes(x for px in pixels[i:i+w] for x in px)
                   for i in range(0, w*h, w))
    return SIGNATURE + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


def read_png(raw):
    if not raw.startswith(SIGNATURE):
        raise ValueError("请输入 PNG 文件")
    i = 8
    compressed = bytearray()
    while i + 12 <= len(raw):
        n, tag = unpack(">I4s", raw[i:i+8])
        data = raw[i+8:i+8+n]
        if raw[i+n+8:i+n+12] != pack(">I", zlib.crc32(tag+data)):
            raise ValueError("PNG 校验失败")
        if tag == b"IHDR":
            w, h, depth, kind, comp, filt, interlace = unpack(">IIBBBBB", data)
            if (depth != 8 or kind not in (2, 6) or interlace or comp or filt
                    or not 0 < w*h <= 4096**2):
                raise ValueError("仅支持 8 位非隔行 RGB/RGBA PNG，最多 1600 万像素")
            channels = 4 if kind == 6 else 3
        if tag == b"IDAT":
            compressed.extend(data)
        if tag == b"IEND":
            break
        i += n + 12
    else:
        raise ValueError("PNG 不完整")
    stride = channels*w
    size = h*(stride+1)
    buf = zlib.decompressobj().decompress(compressed, size+1)
    if len(buf) != size:
        raise ValueError("PNG 长度异常")
    pixels = []
    prev = bytearray(stride)
    alpha = (255,) if channels == 3 else ()
    for offset in range(0, size, stride+1):
        mode = buf[offset]
        row = bytearray(buf[offset+1:offset+1+stride])
        if mode > 4:
            raise ValueError("未知 PNG 滤波方式")
        if mode:
            for j in range(stride):
                a = row[j-channels] if j >= channels else 0
                b = prev[j]
                if mode == 4:
                    c = prev[j-channels] if j >= channels else 0
                    p = a + b - c
                    da, db, dc = abs(p-a), abs(p-b), abs(p-c)
                    val = a if da <= db and da <= dc else b if db <= dc else c
                else:
                    val = a if mode == 1 else b if mode == 2 else (a+b)//2
                row[j] = (row[j]+val) & 255
        pixels.extend(tuple(row[j:j+channels])+alpha for j in range(0, stride, channels))
        prev = row
    return w, h, pixels


def prepare(w, h, pixels, size):
    """Flood-fill only exterior ivory, keep enclosed eyes and hair highlights."""
    clear = (0, 0, 0, 0)
    pixels = pixels.copy()
    todo = [i for i in range(w*h) if i%w in (0,w-1) or i//w in (0,h-1)]
    seen = bytearray(w*h)
    while todo:
        i = todo.pop()
        if i < 0 or i >= len(pixels) or seen[i]:
            continue
        seen[i] = 1
        r,g,b,a = pixels[i]
        if a >= 100 and min(r,g,b) < 227:
            continue
        pixels[i] = clear
        todo.extend((i-1,i+1,i-w,i+w))
    content = [i for i,p in enumerate(pixels) if p[3]]
    if not content:
        raise ValueError("没有找到前景")
    x0, x1 = min(i%w for i in content), max(i%w for i in content)
    y0, y1 = content[0]//w, content[-1]//w
    step = max(x1-x0+1,y1-y0+1)/(size*.91)
    out = []
    for y in range(size):
        row = round((y0+y1)/2+(y+.5-size/2)*step)
        for x in range(size):
            col = round((x0+x1)/2+(x+.5-size/2)*step)
            out.append(pixels[row*w+col] if 0 <= row < h and 0 <= col < w else clear)
    return out


def vector(pixels):
    """Encode 64px fallback as horizontal runs grouped by palette entry."""
    paths = defaultdict(list)
    for y in range(64):
        x = 0
        while x < 64:
            r,g,b,a = pixels[y*64+x]
            start = x
            x += 1
            while x < 64 and pixels[y*64+x] == (r,g,b,a):
                x += 1
            if a > 120:
                color = ''.join(f'{round(c/17):x}' for c in (r,g,b))
                paths[color].append(f'M{start} {y}h{x-start}v1H{start}z')
    body = ''.join(f'<path fill="#{c}" d="{"".join(d)}"/>' for c,d in paths.items())
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" shape-rendering="crispEdges">{body}</svg>'


def split_sheet(w, h, src):
    """Find the nearest clean vertical gutter in each row of a 3×2 sprite sheet."""
    parts = []
    for y in (0, h//2):
        rows = range(y, y+h//2)

        def score(x):
            return sum(255-min(src[row*w+x][:3]) for row in rows)

        radius = max(2, w//90)
        cuts = [0] + [min(range(x-radius, x+radius+1), key=lambda n: (score(n), abs(n-x)))
                      for x in (w//3, 2*w//3)] + [w]
        for a,b in zip(cuts, cuts[1:]):
            piece = [p for row in rows for p in src[row*w+a:row*w+b]]
            parts.append((b-a,h//2,piece))
    return parts


def main():
    parser = argparse.ArgumentParser(description="处理白底或透明底角色图，输出正方形 PNG")
    parser.add_argument("source", type=Path)
    parser.add_argument("role", choices=(*SYSTEMS, "sheet"))
    parser.add_argument("--output", type=Path, default=DEST)
    parser.add_argument("--fallback", action="store_true", help="同时生成 64×64 SVG")
    args = parser.parse_args()
    w,h,src = read_png(args.source.read_bytes())
    args.output.mkdir(parents=True, exist_ok=True)
    sheet = args.role == "sheet"
    parts = split_sheet(w,h,src) if sheet else [(w,h,src)]
    roles = SYSTEMS if sheet else [args.role]
    for role, (cw,ch,piece) in zip(roles, parts, strict=True):
        out = args.output / role
        out.with_suffix(".png").write_bytes(write_png(192,192,prepare(cw,ch,piece,192)))
        if args.fallback:
            out.with_suffix(".svg").write_text(vector(prepare(cw,ch,piece,64)), encoding="utf-8")


if __name__ == "__main__":
    main()
