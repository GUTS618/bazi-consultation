"""京房八宫纳甲。位 0 是初爻，阳为 1，阴为 0。"""
from datetime import datetime
import json
from pathlib import Path
import secrets

from lunar_python import Solar

from core.protocol import ChartPacket, DivinationEngine
from scripts.bazi_relations import BRANCHES, BRANCH_WUXING, WUXING_KE, WUXING_SHENG, compute_xunkong

ROOT = Path(__file__).resolve().parents[2]
TRIGRAMS = "坤震坎兑艮离巽乾"
EARLY = "乾兑离震巽坎艮坤"
# 每宫按本宫、一世至五世、游魂、归魂排列。
PALACES = {
    "乾": "乾为天 天风姤 天山遁 天地否 风地观 山地剥 火地晋 火天大有",
    "兑": "兑为泽 泽水困 泽地萃 泽山咸 水山蹇 地山谦 雷山小过 雷泽归妹",
    "离": "离为火 火山旅 火风鼎 火水未济 山水蒙 风水涣 天水讼 天火同人",
    "震": "震为雷 雷地豫 雷水解 雷风恒 地风升 水风井 泽风大过 泽雷随",
    "巽": "巽为风 风天小畜 风火家人 风雷益 天雷无妄 火雷噬嗑 山雷颐 山风蛊",
    "坎": "坎为水 水泽节 水雷屯 水火既济 泽火革 雷火丰 地火明夷 地水师",
    "艮": "艮为山 山火贲 山天大畜 山泽损 火泽睽 天泽履 风泽中孚 风山渐",
    "坤": "坤为地 地雷复 地泽临 地天泰 雷天大壮 泽天夬 水天需 水地比",
}
MASKS = (0, 1, 3, 7, 15, 31, 23, 16)
NAJIA = {
    "乾": "甲子 甲寅 甲辰 壬午 壬申 壬戌",
    "坤": "乙未 乙巳 乙卯 癸丑 癸亥 癸酉",
    "震": "庚子 庚寅 庚辰 庚午 庚申 庚戌",
    "巽": "辛丑 辛亥 辛酉 辛未 辛巳 辛卯",
    "坎": "戊寅 戊辰 戊午 戊申 戊戌 戊子",
    "离": "己卯 己丑 己亥 己酉 己未 己巳",
    "艮": "丙辰 丙午 丙申 丙戌 丙子 丙寅",
    "兑": "丁巳 丁卯 丁丑 丁亥 丁酉 丁未",
}
SPIRITS = "青龙 朱雀 勾陈 螣蛇 白虎 玄武".split()
ADVANCE = ("亥子", "寅卯", "巳午", "申酉", "丑辰", "辰未", "未戌", "戌丑")


def transition(original, changed):
    if original + changed in ADVANCE:
        return "进神"
    if changed + original in ADVANCE:
        return "退神"
    return None


def _hexagram(bits):
    for palace, names in PALACES.items():
        mask = bits ^ (TRIGRAMS.index(palace) * 9)
        if mask in MASKS:
            n = MASKS.index(mask)
            seat = (6, 1, 2, 3, 4, 5, 4, 3)[n]
            return {"name": names.split()[n], "palace": palace,
                    "element": "金金火木木水土土"[EARLY.index(palace)],
                    "lower": TRIGRAMS[bits & 7], "upper": TRIGRAMS[bits >> 3],
                    "seat": seat, "response": (seat + 2) % 6 + 1,
                    "stage": "本宫 一世 二世 三世 四世 五世 游魂 归魂".split()[n]}
    raise ValueError("卦码超出六爻范围")


def _pillars(chart):
    return NAJIA[chart["lower"]].split()[:3] + NAJIA[chart["upper"]].split()[3:]


def _relation(source, target):
    """关系名以 source 为主语。"""
    if source == target:
        return "比和"
    if WUXING_SHENG[source] == target:
        return "生"
    if WUXING_KE[source] == target:
        return "克"
    if WUXING_SHENG[target] == source:
        return "受生"
    return "受克"


def _links(source, target):
    a, b = BRANCHES.index(source), BRANCHES.index(target)
    result = [_relation(BRANCH_WUXING[source], BRANCH_WUXING[target])]
    if a == b:
        result.append("临")
    if abs(a - b) == 6:
        result.append("冲")
    if (a + b) % 12 == 1:
        result.append("合")
    return result


def _relative(element, pillar):
    return {"比和": "兄弟", "生": "子孙", "克": "妻财", "受生": "父母", "受克": "官鬼"}[
        _relation(element, BRANCH_WUXING[pillar[1]])]


def _cast(method, lines, numbers, date, hour):
    if sum(arg is not None for arg in (method, lines, numbers)) != 1:
        raise ValueError("请选择一种起卦方式")
    if lines is not None:
        if not isinstance(lines, str) or len(lines) != 6 or set(lines) - set("6789"):
            raise ValueError("从初爻到上爻输入六位 6、7、8、9")
        return list(map(int, lines)), []
    if method == "coins":
        coins = [[2 + secrets.randbelow(2) for _ in range(3)] for _ in range(6)]
        return [sum(row) for row in coins], coins
    if method == "time":
        upper = BRANCHES.index(date.getYearInGanZhi()[1]) + 1 + abs(date.getMonth()) + date.getDay()
        lower = upper + hour + 1
        moving = lower
    elif numbers is not None:
        if len(numbers) not in (2, 3) or any(type(n) is not int or n < 1 for n in numbers):
            raise ValueError("报数须提供两个或三个正整数")
        upper, lower = numbers[:2]
        moving = numbers[2] if len(numbers) == 3 else upper + lower
    else:
        raise ValueError("起卦方式应为 coins 或 time")
    bits = sum(TRIGRAMS.index(EARLY[(n - 1) % 8]) << shift for n, shift in ((upper, 3), (lower, 0)))
    values = [7 if bits & (1 << i) else 8 for i in range(6)]
    pos = (moving - 1) % 6
    values[pos] = 9 if values[pos] == 7 else 6
    return values, []


def _decorate(original, changed, values, month, day):
    element = original["element"]
    base = _pillars(original)
    transformed = _pillars(changed)
    visible = {_relative(element, pillar) for pillar in base}
    void = compute_xunkong(day)
    start = (0, 0, 1, 1, 2, 3, 4, 4, 5, 5)["甲乙丙丁戊己庚辛壬癸".index(day[0])]
    rows = []
    for i, pillar in enumerate(base):
        pos = i + 1
        branch, other = pillar[1], transformed[i][1]
        hidden = NAJIA[original["palace"]].split()[i]
        relative = _relative(element, hidden)
        moving = values[i] in (6, 9)
        month_links = _links(month[1], branch)
        season = {"比和": "旺", "生": "相", "受生": "休", "受克": "囚", "克": "死"}[month_links[0]]
        rows.append({
            "position": pos, "moving": moving, "value": values[i],
            "role": {original["seat"]: "世", original["response"]: "应"}.get(pos, ""),
            "pillar": pillar, "element": BRANCH_WUXING[branch],
            "relative": _relative(element, pillar), "spirit": SPIRITS[(start + i) % 6],
            "season": season, "month_relation": month_links, "day_relation": _links(day[1], branch),
            "void": branch in void, "changed_void": other in void,
            "hidden": None if relative in visible else {"pillar": hidden, "relative": relative,
                                                         "relation": _links(branch, hidden[1])},
            "changed_pillar": transformed[i], "changed_relative": _relative(element, transformed[i]),
            "transition": transition(branch, other) if moving else None,
            "return_relation": _links(other, branch) if moving else [],
            "interactions": [{"target": j + 1, "relation": _links(branch, target[1])}
                             for j, target in enumerate(base) if i != j] if moving else [],
        })
    return rows


def _triples(rows, month, day):
    sources = {"月": month[1], "日": day[1]}
    for row in rows:
        if row["moving"]:
            sources[f"动{row['position']}"] = row["pillar"][1]
            sources[f"变{row['position']}"] = row["changed_pillar"][1]
    groups = []
    for branches, element in zip(("申子辰", "亥卯未", "寅午戌", "巳酉丑"), "水木火金"):
        if set(branches) <= set(sources.values()):
            groups.append({"branches": branches, "element": element,
                           "sources": {k: v for k, v in sources.items() if v in branches}})
    return groups


def _render(chart):
    names = [chart[k]["name"] for k in ("original", "changed", "mutual")]
    lines = ["# 六爻纳甲与梅花易数", "",
             f"本卦 {names[0]} → 变卦 {names[1]}，互卦 {names[2]}。",
             f"{chart['original']['palace']}宫 · {chart['original']['stage']}，"
             f"月建 {chart['month']}，日辰 {chart['day']}，旬空 {chart['void']}。",
             f"起卦时间 {chart['input']['at']}，初爻至上爻 {''.join(map(str, chart['values']))}。",
             chart["input"]["question"] or "", ""]
    for r in reversed(chart["lines"]):
        mark = {6: "⚋ ×", 7: "⚊", 8: "⚋", 9: "⚊ ○"}[r["value"]]
        lines.append(f"### {r['position']}爻 {mark} {r['role']} {r['spirit']} "
                     f"{r['relative']}{r['pillar']}{r['element']} → {r['changed_relative']}{r['changed_pillar']}")
        lines.append(f"月令{r['season']}，月{'/'.join(r['month_relation'])}，日{'/'.join(r['day_relation'])}"
                     + ("，旬空" if r["void"] else ""))
        if r["hidden"]:
            lines.append(f"伏神 {r['hidden']['relative']}{r['hidden']['pillar']}")
        if r["moving"]:
            lines.append(f"变爻对本爻 {'/'.join(r['return_relation'])} {r['transition'] or ''}")
            lines.append("动爻作用：" + "、".join(
                f"对{x['target']}爻{'/'.join(x['relation'])}" for x in r["interactions"]))
        lines.append("")
    lines.append("三合候选：" + ("、".join(g["branches"] + g["element"] for g in chart["triples"]) or "无"))
    lines.append("仅供文化交流，旺衰术语不指健康或寿命。医疗、投资或心理危机请寻求专业支持。")
    return "\n".join(lines)


class LiuyaoEngine(DivinationEngine):
    system = "liuyao"

    def compute(self, *, at, method=None, lines=None, numbers=None, question=None):
        dt = datetime.fromisoformat(at)
        if dt.tzinfo is not None or len(at.strip()) <= 10:
            raise ValueError("请输入东八区钟表日期和时刻，不附时区")
        date = Solar.fromYmdHms(dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second).getLunar()
        month, day = date.getMonthInGanZhiExact(), date.getDayInGanZhiExact2()
        values, coins = _cast(method, lines, numbers, date, ((dt.hour + 1) // 2) % 12)
        bits = sum((v % 2) << i for i, v in enumerate(values))
        mask = sum(1 << i for i, v in enumerate(values) if v in (6, 9))
        original, changed = _hexagram(bits), _hexagram(bits ^ mask)
        mutual = _hexagram(((bits >> 1) & 7) | (((bits >> 2) & 7) << 3))
        rows = _decorate(original, changed, values, month, day)
        meta = {"at": str(dt), "method": method or ("lines" if lines else "numbers"),
                "numbers": numbers, "question": question}
        chart = dict(input=meta, original=original, changed=changed, mutual=mutual, values=values,
                     coins=coins, month=month, day=day, void=compute_xunkong(day), lines=rows,
                     triples=_triples(rows, month, day), warnings=[])
        return ChartPacket(self.system, meta, chart["warnings"], chart, _render(chart))

    def load_references(self):
        return (ROOT / "references/liuyao_framework.md").read_text(encoding="utf-8")

    def get_round1_schema(self):
        return json.loads((ROOT / "schemas/liuyao_round1.schema.json").read_text(encoding="utf-8"))

    def get_round2_schema(self):
        return json.loads((ROOT / "schemas/liuyao_round2.schema.json").read_text(encoding="utf-8"))

    def compare_round1(self, primary, peer, force_round2=False):
        fields = {"focus_relative": "用神", "key_line": "关键爻", "main_relation": "主要关系"}
        differences = [f"{label}：{primary[k]} / {peer[k]}" for k, label in fields.items()
                       if primary[k] != peer[k]]
        return {"needs_round2": bool(differences) or force_round2, "forced": force_round2,
                "disagreements": differences, "disagreement_count": len(differences)}
