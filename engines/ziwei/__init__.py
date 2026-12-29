"""紫微斗数，按寅至丑顺序输出；内部位置均以子为 0。"""
from datetime import datetime
import json
from pathlib import Path

from lunar_python import Solar

from core.calendar_input import parse_birth
from core.geo_time import birth_clock
from core.protocol import ChartPacket, DivinationEngine
from scripts.bazi_relations import BRANCHES, NAYIN_60, STEMS

ROOT = Path(__file__).resolve().parents[2]
NAMES = "命宫 兄弟 夫妻 子女 财帛 疾厄 迁移 仆役 官禄 田宅 福德 父母".split()
BUREAUS = {"水": 2, "木": 3, "金": 4, "土": 5, "火": 6}
# 甲至癸，每行依次禄、权、科、忌。
CHANGES = (
    "廉贞 破军 武曲 太阳", "天机 天梁 紫微 太阴", "天同 天机 文昌 廉贞",
    "太阴 天同 天机 巨门", "贪狼 太阴 右弼 天机", "武曲 贪狼 天梁 文曲",
    "太阳 武曲 太阴 天同", "巨门 太阳 文曲 文昌", "天梁 紫微 左辅 武曲",
    "破军 巨门 太阴 贪狼",
)


def _stars(day, month, hour, stem, branch, bureau):
    # 补足局数求商，从寅起，奇退偶进。天府与紫微关于寅申轴对称。
    extra = -day % bureau
    purple = 2 + (day + extra) // bureau - 1 + (-extra if extra % 2 else extra)
    treasury = 4 - purple
    major = {
        "紫微": purple, "天机": purple - 1, "太阳": purple - 3, "武曲": purple - 4,
        "天同": purple - 5, "廉贞": purple - 8, "天府": treasury, "太阴": treasury + 1,
        "贪狼": treasury + 2, "巨门": treasury + 3, "天相": treasury + 4,
        "天梁": treasury + 5, "七杀": treasury + 6, "破军": treasury + 10,
    }
    lu = BRANCHES.index("寅卯巳午巳午申酉亥子"[stem])
    minor = {
        "左辅": 4 + month - 1, "右弼": 10 - month + 1,
        "文昌": 10 - hour, "文曲": 4 + hour,
        "天魁": BRANCHES.index("丑子亥亥丑子丑午卯卯"[stem]),
        "天钺": BRANCHES.index("未申酉酉未申未寅巳巳"[stem]),
        "禄存": lu, "擎羊": lu + 1, "陀罗": lu - 1,
        "天马": (2, 11, 8, 5)[branch % 4],
        "火星": (2, 3, 1, 9)[branch % 4] + hour,
        "铃星": (3 if branch % 4 == 2 else 10) + hour,
        "地空": 11 - hour, "地劫": 11 + hour,
    }
    return {"major": major, "minor": minor, "romance": {"红鸾": 3 - branch, "天喜": 9 - branch}}


def _layout(lunar, hour, gender, target_year):
    year = lunar.getYearInGanZhi()
    stem, branch = STEMS.index(year[0]), BRANCHES.index(year[1])
    month = abs(lunar.getMonth()) + int(lunar.getMonth() < 0 and lunar.getDay() > 15)
    soul, body = (1 + month - hour) % 12, (1 + month + hour) % 12

    def pillar(index):
        return STEMS[(2 * (stem + 1) + (index - 2) % 12) % 10] + BRANCHES[index]

    element = NAYIN_60[pillar(soul)][-1]
    bureau = BUREAUS[element]
    stars = _stars(lunar.getDay(), month, hour, stem, branch, bureau)
    positions = {name: BRANCHES[i % 12] for group in stars.values() for name, i in group.items()}

    def transformations(gan):
        return {effect: {"star": star, "branch": positions[star]}
                for effect, star in zip("禄权科忌", CHANGES[STEMS.index(gan)].split(), strict=True)}

    direction = 1 if (stem % 2 == 0) == (gender == "male") else -1
    age = target_year - lunar.getYear() + 1
    annual = STEMS[(target_year - 4) % 10] + BRANCHES[(target_year - 4) % 12]
    palaces = []
    current = None
    for i in range(2, 14):
        index = i % 12
        start = bureau + ((index - soul) * direction % 12) * 10
        name = NAMES[(soul - index) % 12]
        if start <= age <= start + 9:
            current = {"name": name, "pillar": pillar(index), "ages": [start, start + 9],
                       "changes": transformations(pillar(index)[0])}
        palaces.append({
            "name": name, "pillar": pillar(index), "is_body": index == body,
            "decade": [start, start + 9], "annual_name": NAMES[((target_year - 4) - index) % 12],
            "trine": [BRANCHES[(index + delta) % 12] for delta in (0, 4, 8)],
            "opposite": BRANCHES[(index + 6) % 12],
            "flanks": [BRANCHES[(index + delta) % 12] for delta in (-1, 1)],
            "flying": transformations(pillar(index)[0]),
            **{group: [star for star, pos in members.items() if pos % 12 == index]
               for group, members in stars.items()},
        })
    return {
        "year_pillar": year, "soul": BRANCHES[soul], "body": BRANCHES[body],
        "bureau": element + "〇一二三四五六"[bureau] + "局", "palaces": palaces,
        "natal": transformations(year[0]), "direction": "顺" if direction == 1 else "逆",
        "current_decade": current,
        "annual": {"year": target_year, "pillar": annual, "age": age, "changes": transformations(annual[0])},
    }


def _describe(items):
    return "、".join(f"{v['star']}化{k}入{v['branch']}" for k, v in items.items())


def _render(chart):
    meta, annual = chart["input"], chart["annual"]
    lines = [
        "# 紫微斗数排盘", "",
        f"钟表时间 {meta['clock']}，真太阳时口径 {meta['true_solar_time']}，农历 {meta['lunar']}。",
        f"{chart['year_pillar']}年，命宫在{chart['soul']}，身宫在{chart['body']}，"
        f"{chart['bureau']}，大限{chart['direction']}行。",
        "生年四化：" + _describe(chart["natal"]),
        f"流年 {annual['year']} {annual['pillar']}，虚岁 {annual['age']}：" + _describe(annual["changes"]),
    ]
    decade = chart["current_decade"]
    if decade:
        lines.append(f"本限 {decade['pillar']}{decade['name']}：{_describe(decade['changes'])}")
    if meta["question"]:
        lines.append("问题：" + meta["question"])
    lines.extend("提示：" + warning for warning in chart["warnings"])
    for p in chart["palaces"]:
        stars = "、".join(p["major"] + p["minor"] + p["romance"]) or "无列示星曜"
        lines.extend(["", f"## {p['pillar']} · {p['name']}" + ("（身宫）" if p["is_body"] else ""),
                      f"{stars}。大限 {p['decade'][0]}–{p['decade'][1]} 岁，流年{p['annual_name']}。",
                      f"三方四正：{'、'.join(p['trine'])}，对宫{p['opposite']}；夹宫：{'、'.join(p['flanks'])}。",
                      "宫干飞化：" + _describe(p["flying"])])
    lines.append("\n仅供文化交流与自我反思，医疗、投资或心理危机请寻求专业支持。")
    return "\n\n".join(lines)


class ZiweiEngine(DivinationEngine):
    system = "ziwei"

    def compute(self, *, gender, solar=None, lunar=None, leap=False, city=None, longitude=None,
                latitude=None, zone=None, fold=None, target_year=None, question=None):
        if gender not in ("male", "female"):
            raise ValueError("大限方向需要指定 male 或 female")
        wall, assumed = parse_birth(solar=solar, lunar=lunar, leap=leap)
        clock, _, geo = birth_clock(wall, city=city, longitude=longitude, latitude=latitude,
                                    zone=zone, fold=fold)
        dt = clock.true_solar_dt
        date = Solar.fromYmd(dt.year, dt.month, dt.day).getLunar()
        hour = ((dt.hour + 1) // 2) % 12
        chart = _layout(date, hour, gender, datetime.now().year if target_year is None else target_year)
        meta = {"clock": str(wall), "true_solar_time": str(dt)[:19], "lunar": str(date),
                "gender": gender, "longitude": clock.longitude, "hour": BRANCHES[hour],
                "question": question, **geo}
        warnings = [w.replace("，已附备选口径供验盘核对", "，本盘按零点换日") for w in clock.warnings]
        if assumed:
            warnings.append("未提供时刻，暂按午时排盘。")
        if date.getMonth() < 0:
            warnings.append("闰月初一至十五依本月，十六起依次月安命。")
        if not chart["current_decade"]:
            warnings.append("目标流年在十二大限范围外。")
        chart.update(input=meta, warnings=warnings)
        return ChartPacket(self.system, meta, warnings, chart, _render(chart))

    def load_references(self):
        return (ROOT / "references/ziwei_framework.md").read_text(encoding="utf-8")

    def get_round1_schema(self):
        return json.loads((ROOT / "schemas/ziwei_round1.schema.json").read_text(encoding="utf-8"))

    def get_round2_schema(self):
        return json.loads((ROOT / "schemas/ziwei_round2.schema.json").read_text(encoding="utf-8"))

    def compare_round1(self, primary, peer, force_round2=False):
        fields = {"focus_palace": "重点宫位", "key_change": "关键四化", "period_focus": "时间层次"}
        differences = [f"{label}：{primary[k]} / {peer[k]}" for k, label in fields.items()
                       if primary[k] != peer[k]]
        return {"needs_round2": bool(differences) or force_round2, "forced": force_round2,
                "disagreements": differences, "disagreement_count": len(differences)}
