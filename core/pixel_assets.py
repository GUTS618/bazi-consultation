"""Local, offline artwork. Only allowlisted keys resolve to files."""
from base64 import b64encode
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "assets" / "pixel"
BUILTIN = ROOT / "characters"
ITEMS = ("compass", "chest", "sprout", "scroll", "coins", "plum", "sphere",
         "wand", "cards", "balance", "seal", "shield", "coin", "card")


@dataclass(frozen=True)
class Role:
    name: str
    intro: str
    color: str
    greeting: str
    icon: str


ROLES = {
    "bazi": Role("丹青", "罗盘小道姑", "#ffb279", "告诉我出生的时刻，我们一起读四柱。", "compass"),
    "ziwei": Role("紫垣", "星宫引路人", "#caa4ff", "点亮十二宫，看看群星落在何处。", "wand"),
    "liuyao": Role("疏影", "梅花书院生", "#ff9caa", "先想好一个问题，再摇动三枚铜钱吧。", "coins"),
    "astrology": Role("星澜", "观星魔法师", "#88befd", "准备好经纬度，和我一起转动星盘。", "sphere"),
    "tarot": Role("露娜", "月下读牌人", "#ff99ce", "选一个牌阵，给心事换个观察角度。", "cards"),
    "cross": Role("曦和", "日月守望者", "#7ae1d4", "让我们把同一刻的三张盘放在一起看。", "balance"),
}


@lru_cache(maxsize=40)
def _uri(path, modified_ns, size):
    mime = "png" if path.suffix == ".png" else "svg+xml"
    return f"data:image/{mime};base64," + b64encode(path.read_bytes()).decode("ascii")


def _asset(path):
    stat = path.stat()
    return _uri(path, stat.st_mtime_ns, stat.st_size)


def portrait(system):
    if system not in ROLES:
        raise KeyError(system)
    path = ROOT / "characters" / f"{system}.png"
    return _asset(path if path.is_file() else BUILTIN / f"{system}.svg")


def item(key):
    if key not in ITEMS:
        raise KeyError(key)
    return _asset(ROOT / "items" / f"{key}.svg")


def icon(key):
    return f'<span class="pixel item" aria-hidden="true" style="background-image:url({item(key)})"></span>'
