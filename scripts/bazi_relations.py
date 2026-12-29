from __future__ import annotations

from itertools import combinations

STEMS = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
BRANCHES = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]

STEM_WUXING = {
    "甲": "木", "乙": "木", "丙": "火", "丁": "火", "戊": "土",
    "己": "土", "庚": "金", "辛": "金", "壬": "水", "癸": "水",
}
STEM_YINYANG = {s: ("阳" if i % 2 == 0 else "阴") for i, s in enumerate(STEMS)}

BRANCH_WUXING = {
    "子": "水", "丑": "土", "寅": "木", "卯": "木", "辰": "土", "巳": "火",
    "午": "火", "未": "土", "申": "金", "酉": "金", "戌": "土", "亥": "水",
}

BRANCH_HIDDEN_STEMS: dict[str, list[str]] = {
    "子": ["癸"],
    "丑": ["己", "癸", "辛"],
    "寅": ["甲", "丙", "戊"],
    "卯": ["乙"],
    "辰": ["戊", "乙", "癸"],
    "巳": ["丙", "庚", "戊"],
    "午": ["丁", "己"],
    "未": ["己", "丁", "乙"],
    "申": ["庚", "壬", "戊"],
    "酉": ["辛"],
    "戌": ["戊", "辛", "丁"],
    "亥": ["壬", "甲"],
}

NAYIN_60: dict[str, str] = {
    "甲子": "海中金", "乙丑": "海中金", "丙寅": "炉中火", "丁卯": "炉中火",
    "戊辰": "大林木", "己巳": "大林木", "庚午": "路旁土", "辛未": "路旁土",
    "壬申": "剑锋金", "癸酉": "剑锋金", "甲戌": "山头火", "乙亥": "山头火",
    "丙子": "涧下水", "丁丑": "涧下水", "戊寅": "城头土", "己卯": "城头土",
    "庚辰": "白蜡金", "辛巳": "白蜡金", "壬午": "杨柳木", "癸未": "杨柳木",
    "甲申": "泉中水", "乙酉": "泉中水", "丙戌": "屋上土", "丁亥": "屋上土",
    "戊子": "霹雳火", "己丑": "霹雳火", "庚寅": "松柏木", "辛卯": "松柏木",
    "壬辰": "长流水", "癸巳": "长流水", "甲午": "砂中金", "乙未": "砂中金",
    "丙申": "山下火", "丁酉": "山下火", "戊戌": "平地木", "己亥": "平地木",
    "庚子": "壁上土", "辛丑": "壁上土", "壬寅": "金箔金", "癸卯": "金箔金",
    "甲辰": "覆灯火", "乙巳": "覆灯火", "丙午": "天河水", "丁未": "天河水",
    "戊申": "大驿土", "己酉": "大驿土", "庚戌": "钗钏金", "辛亥": "钗钏金",
    "壬子": "桑柘木", "癸丑": "桑柘木", "甲寅": "大溪水", "乙卯": "大溪水",
    "丙辰": "沙中土", "丁巳": "沙中土", "戊午": "天上火", "己未": "天上火",
    "庚申": "石榴木", "辛酉": "石榴木", "壬戌": "大海水", "癸亥": "大海水",
}

WUXING_SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
WUXING_KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}

LONGEVITY_STAGES = [
    "长生", "沐浴", "冠带", "临官", "帝旺", "衰", "病", "死", "墓", "绝", "胎", "养"
]

# 子平传统阳顺阴逆：start_branch 与 step(+1顺/-1逆)
_LONGEVITY_CONFIG: dict[str, tuple[str, int]] = {
    "甲": ("亥", 1),
    "乙": ("午", -1),
    "丙": ("寅", 1),
    "丁": ("酉", -1),
    "戊": ("寅", 1),
    "己": ("酉", -1),
    "庚": ("巳", 1),
    "辛": ("子", -1),
    "壬": ("申", 1),
    "癸": ("卯", -1),
}

_YIN_TO_YANG_STEM = {"乙": "甲", "丁": "丙", "己": "戊", "辛": "庚", "癸": "壬"}

PILLAR_LABELS = {
    "year": "年柱",
    "month": "月柱",
    "day": "日柱",
    "hour": "时柱",
    "dayun": "大运",
    "liunian": "流年",
}


def validate_ganzhi_pillar(pillar: str) -> tuple[str, str]:
    p = pillar.strip()
    if len(p) != 2 or p[0] not in STEMS or p[1] not in BRANCHES:
        raise ValueError(f"非法干支格式“{pillar}”，须为六十甲子双字干支。")
    s_idx = STEMS.index(p[0])
    b_idx = BRANCHES.index(p[1])
    if s_idx % 2 != b_idx % 2:
        raise ValueError(f"“{pillar}”阴阳错配，不属于合法六十甲子。")
    return p[0], p[1]


def get_ten_god(day_stem: str, target_stem: str) -> str:
    if day_stem == target_stem:
        return "比肩"
    dw, tw = STEM_WUXING[day_stem], STEM_WUXING[target_stem]
    same_polarity = STEM_YINYANG[day_stem] == STEM_YINYANG[target_stem]
    if dw == tw:
        return "比肩" if same_polarity else "劫财"
    if WUXING_SHENG[dw] == tw:
        return "食神" if same_polarity else "伤官"
    if WUXING_SHENG[tw] == dw:
        return "偏印" if same_polarity else "正印"
    if WUXING_KE[dw] == tw:
        return "偏财" if same_polarity else "正财"
    if WUXING_KE[tw] == dw:
        return "七杀" if same_polarity else "正官"
    raise ValueError(f"无法判定十神: {day_stem} vs {target_stem}")


def compute_xunkong(pillar: str) -> str:
    s, b = validate_ganzhi_pillar(pillar)
    diff = (BRANCHES.index(b) - STEMS.index(s)) % 12
    xk_map = {
        0: "戌亥",
        10: "申酉",
        8: "午未",
        6: "辰巳",
        4: "寅卯",
        2: "子丑",
    }
    return xk_map[diff]


def get_longevity_stage(stem: str, branch: str) -> str:
    start_b, step = _LONGEVITY_CONFIG[stem]
    start_idx = BRANCHES.index(start_b)
    b_idx = BRANCHES.index(branch)
    offset = ((b_idx - start_idx) * step) % 12
    return LONGEVITY_STAGES[offset]


def _ditiansui_longevity_note(stem: str, branch: str) -> str:
    """针对阴干逆排及戊己土同宫争议，生成《滴天髓》阴阳同生同死真根气提示。"""
    notes: list[str] = []
    if stem in _YIN_TO_YANG_STEM:
        yang_stem = _YIN_TO_YANG_STEM[stem]
        true_stage = get_longevity_stage(yang_stem, branch)
        trad_stage = get_longevity_stage(stem, branch)
        if stem == "乙" and branch == "午":
            notes.append("子平阴逆作长生，按《滴天髓》木气在午实为火旺泄气死地，无水济则木枯")
        elif stem == "乙" and branch in ("亥", "未"):
            notes.append(f"子平阴逆作{trad_stage}，按五行真气实为木之{true_stage}通根重地")
        elif stem == "丁" and branch == "酉":
            notes.append("子平阴逆作长生，实为丁火财地耗身而非火源，寅午戌未方为火之真根")
        elif stem == "辛" and branch == "子":
            notes.append("子平阴逆作长生，实为金寒水冷伤官泄气死地，申酉丑辰方为生扶通根")
        elif stem == "癸" and branch == "卯":
            notes.append("子平阴逆作长生，实为食神泄气之地，申子辰亥丑方为真水根源")
        elif trad_stage != true_stage:
            notes.append(f"按《滴天髓》阴阳同生同死论，五行真气处于【{true_stage}】")

    if stem in ("戊", "己"):
        water_earth_stage = get_longevity_stage("壬" if stem == "戊" else "癸", branch)
        if branch in ("辰", "戌", "丑", "未"):
            notes.append("四季土本气通根（辰丑湿土蓄水晦火，戌未燥土藏火脆金）")
        else:
            notes.append(f"主流火土同宫；若参水土同宫法则对应【{water_earth_stage}】")

    return "；".join(notes)


def build_longevity_matrix(
    day_stem: str,
    pillars: dict[str, str],
    dayun_pillar: str | None = None,
    liunian_pillar: str | None = None,
) -> dict:
    all_pillars = dict(pillars)
    if dayun_pillar:
        all_pillars["dayun"] = dayun_pillar
    if liunian_pillar:
        all_pillars["liunian"] = liunian_pillar

    day_stem_on_branches: dict[str, dict] = {}
    sitting_longevity: dict[str, dict] = {}
    dual_track_notes: list[str] = []

    for key, gz in all_pillars.items():
        s, b = validate_ganzhi_pillar(gz)
        d_trad = get_longevity_stage(day_stem, b)
        d_note = _ditiansui_longevity_note(day_stem, b)
        day_stem_on_branches[key] = {
            "pillar": gz,
            "branch": b,
            "traditional": d_trad,
            "ditiansui_note": d_note,
        }
        if d_note:
            dual_track_notes.append(f"{PILLAR_LABELS.get(key, key)}({b})对日主{day_stem}：{d_note}")

        s_trad = get_longevity_stage(s, b)
        s_note = _ditiansui_longevity_note(s, b)
        sitting_longevity[key] = {
            "pillar": gz,
            "traditional": s_trad,
            "ditiansui_note": s_note,
        }

    return {
        "day_stem": day_stem,
        "day_stem_on_branches": day_stem_on_branches,
        "sitting_longevity": sitting_longevity,
        "dual_track_notes": dual_track_notes,
    }


_TOMB_META = {
    "辰": {
        "tomb_of": "水库（湿土）",
        "true_entering_wuxing": "水",
        "yin_reverse_entering_stem": "辛",
        "nature": "春末湿土，藏戊乙癸，蓄水培木、晦火生金",
    },
    "戌": {
        "tomb_of": "火库（燥土）",
        "true_entering_wuxing": "火/土",
        "yin_reverse_entering_stem": "乙",
        "nature": "秋末燥土，藏戊辛丁，蓄火脆金、克水燥木",
    },
    "丑": {
        "tomb_of": "金库（寒湿土）",
        "true_entering_wuxing": "金",
        "yin_reverse_entering_stem": "丁/己",
        "nature": "冬末寒土，藏己癸辛，护金蓄水、晦火冻木",
    },
    "未": {
        "tomb_of": "木库（暖燥土）",
        "true_entering_wuxing": "木",
        "yin_reverse_entering_stem": "癸",
        "nature": "夏末燥土，藏己丁乙，盘木藏火、脆金止水",
    },
}


def scan_four_tombs(
    pillars: dict[str, str],
    day_stem: str,
    dayun_pillar: str | None = None,
    liunian_pillar: str | None = None,
) -> dict:
    scoped: dict[str, str] = dict(pillars)
    if dayun_pillar:
        scoped["dayun"] = dayun_pillar
    if liunian_pillar:
        scoped["liunian"] = liunian_pillar

    present_tombs: list[dict] = []
    all_stems_in_chart: list[tuple[str, str]] = []
    branch_positions: list[tuple[str, str]] = []

    for pos, gz in scoped.items():
        s, b = validate_ganzhi_pillar(gz)
        all_stems_in_chart.append((pos, s))
        branch_positions.append((pos, b))
        if b in _TOMB_META:
            meta = _TOMB_META[b]
            entering_items: list[str] = []
            for s_pos, stem_val in [
                (k, validate_ganzhi_pillar(v)[0]) for k, v in scoped.items()
            ]:
                tg = "日主" if (s_pos == "day") else get_ten_god(day_stem, stem_val)
                wx = STEM_WUXING[stem_val]
                if (
                    (b == "辰" and wx == "水")
                    or (b == "戌" and wx in ("火", "土"))
                    or (b == "丑" and wx == "金")
                    or (b == "未" and wx == "木")
                ):
                    entering_items.append(f"{PILLAR_LABELS[s_pos]}天干{stem_val}({tg})入{meta['tomb_of'][:2]}")
                elif get_longevity_stage(stem_val, b) == "墓":
                    entering_items.append(f"{PILLAR_LABELS[s_pos]}天干{stem_val}({tg})按阴逆临墓")

            present_tombs.append(
                {
                    "position": pos,
                    "position_label": PILLAR_LABELS[pos],
                    "pillar": gz,
                    "branch": b,
                    "tomb_type": meta["tomb_of"],
                    "nature": meta["nature"],
                    "hidden_stems": [
                        {"stem": hs, "ten_god": get_ten_god(day_stem, hs)}
                        for hs in BRANCH_HIDDEN_STEMS[b]
                    ],
                    "entering_stems": entering_items,
                }
            )

    # 扫描开库、闭库、刑害破动摇信号
    signals: list[str] = []
    branches_set = {b for _, b in branch_positions}

    if {"辰", "戌"} <= branches_set:
        signals.append("辰戌冲：水库与火库对冲（冲开墓库/激起土旺，需辨喜神得开还是根气被拔）")
    if {"丑", "未"} <= branches_set:
        signals.append("丑未冲：金库与木库对冲（寒暖燥湿激荡开库，查库中藏干辛癸与丁乙损益）")
    if {"丑", "未", "戌"} <= branches_set:
        signals.append("丑未戌三刑齐见：三墓库相刑大动土气，刑开墓库亦防刑伤库中弱根")
    else:
        if {"丑", "戌"} <= branches_set:
            signals.append("丑戌相刑：湿土金库与燥土火库相刑动库，防刑伤辛金丁火")
        if {"未", "戌"} <= branches_set:
            signals.append("未戌相刑（兼未戌破）：木库与火库燥土相刑，火土炎燥刑动库根")
    if sum(1 for _, b in branch_positions if b == "辰") >= 2:
        signals.append("辰辰自刑：水库重叠自刑，湿土气聚或闭塞水根")

    close_pairs = [
        ({"子", "丑"}, "子丑六合：合绊/闭锁丑金库（护金蓄寒或羁绊辛癸难出）"),
        ({"辰", "酉"}, "辰酉六合：合绊/闭锁辰水库（铲断辰中乙木余气，湿土生合辛金）"),
        ({"卯", "戌"}, "卯戌六合：合绊/闭锁戌火库（木火相合化燥或闭戌库）"),
        ({"午", "未"}, "午未六合：合绊未木库（火土相生助燥，未中乙木易从火化或被合绊）"),
    ]
    for req_set, desc in close_pairs:
        if req_set <= branches_set:
            signals.append(desc)

    triad_tomb_combos = [
        ({"申", "子", "辰"}, {"子", "辰"}, "申子辰三合水局：引化辰水库归水势", "子辰半合水（墓地半合）：引动/合化辰水库"),
        ({"亥", "卯", "未"}, {"卯", "未"}, "亥卯未三合木局：引化未木库归木势", "卯未半合木（墓地半合）：引动/合化未木库"),
        ({"寅", "午", "戌"}, {"午", "戌"}, "寅午戌三合火局：引化戌火库归火势", "午戌半合火（墓地半合）：引动/合化戌火库"),
        ({"巳", "酉", "丑"}, {"酉", "丑"}, "巳酉丑三合金局：引化丑金库归金势", "酉丑半合金（墓地半合）：引动/合化丑金库"),
    ]
    for full_set, half_set, full_desc, half_desc in triad_tomb_combos:
        if full_set <= branches_set:
            signals.append(full_desc)
        elif half_set <= branches_set:
            signals.append(half_desc)

    pierce_break_pairs = [
        ({"丑", "午"}, "丑午害（穿）：湿土金库与午火相穿，晦火伤丁或穿坏丑中辛癸"),
        ({"子", "未"}, "子未害（穿）：子水穿入未木库，燥湿相战伤未中丁火或克伤子水"),
        ({"卯", "辰"}, "卯辰害（穿）：卯木穿动辰水库，木克戊土动摇水库"),
        ({"酉", "戌"}, "酉戌害（穿）：戌火库燥火穿害酉金"),
        ({"辰", "丑"}, "辰丑破：水库与金库湿土相破，库气暗动"),
    ]
    for req_set, desc in pierce_break_pairs:
        if req_set <= branches_set:
            signals.append(desc)

    return {
        "present_tombs": present_tombs,
        "has_tombs": bool(present_tombs),
        "signals": signals,
    }


_STEM_COMBOS = {
    frozenset({"甲", "己"}): "甲己合化土",
    frozenset({"乙", "庚"}): "乙庚合化金",
    frozenset({"丙", "辛"}): "丙辛合化水",
    frozenset({"丁", "壬"}): "丁壬合化木",
    frozenset({"戊", "癸"}): "戊癸合化火",
}
_STEM_CLASHES = {
    frozenset({"甲", "庚"}): "甲庚冲",
    frozenset({"乙", "辛"}): "乙辛冲",
    frozenset({"丙", "壬"}): "丙壬冲",
    frozenset({"丁", "癸"}): "丁癸冲",
}
_BRANCH_LIUHE = {
    frozenset({"子", "丑"}): "子丑六合土",
    frozenset({"寅", "亥"}): "寅亥六合木",
    frozenset({"卯", "戌"}): "卯戌六合火",
    frozenset({"辰", "酉"}): "辰酉六合金",
    frozenset({"巳", "申"}): "巳申六合水",
    frozenset({"午", "未"}): "午未六合火土",
}
_BRANCH_ANHE = {
    frozenset({"寅", "丑"}): "寅丑暗合",
    frozenset({"午", "亥"}): "午亥暗合",
    frozenset({"卯", "申"}): "卯申暗合",
    frozenset({"巳", "酉"}): "巳酉暗合（半合兼暗合）",
    frozenset({"子", "巳"}): "子巳暗合",
}
_BRANCH_LIUCHONG = {
    frozenset({"子", "午"}): "子午冲",
    frozenset({"丑", "未"}): "丑未冲",
    frozenset({"寅", "申"}): "寅申冲",
    frozenset({"卯", "酉"}): "卯酉冲",
    frozenset({"辰", "戌"}): "辰戌冲",
    frozenset({"巳", "亥"}): "巳亥冲",
}
_BRANCH_LIUHAI = {
    frozenset({"子", "未"}): "子未害（穿）",
    frozenset({"丑", "午"}): "丑午害（穿）",
    frozenset({"寅", "巳"}): "寅巳害（穿）",
    frozenset({"卯", "辰"}): "卯辰害（穿）",
    frozenset({"申", "亥"}): "申亥害（穿）",
    frozenset({"酉", "戌"}): "酉戌害（穿）",
}
_BRANCH_LIUPO = {
    frozenset({"子", "酉"}): "子酉破",
    frozenset({"寅", "亥"}): "寅亥破（合中带破）",
    frozenset({"卯", "午"}): "卯午破",
    frozenset({"辰", "丑"}): "辰丑破",
    frozenset({"巳", "申"}): "巳申破（合刑带破）",
    frozenset({"未", "戌"}): "未戌破（刑中带破）",
}
_BRANCH_BANHE = {
    frozenset({"申", "子"}): "申子半合水（生地半合）",
    frozenset({"子", "辰"}): "子辰半合水（墓地半合）",
    frozenset({"申", "辰"}): "申辰拱合子水",
    frozenset({"亥", "卯"}): "亥卯半合木（生地半合）",
    frozenset({"卯", "未"}): "卯未半合木（墓地半合）",
    frozenset({"亥", "未"}): "亥未拱合卯木",
    frozenset({"寅", "午"}): "寅午半合火（生地半合）",
    frozenset({"午", "戌"}): "午戌半合火（墓地半合）",
    frozenset({"寅", "戌"}): "寅戌拱合午火",
    frozenset({"巳", "酉"}): "巳酉半合金（生地半合）",
    frozenset({"酉", "丑"}): "酉丑半合金（墓地半合）",
    frozenset({"巳", "丑"}): "巳丑拱合酉金",
}
_BRANCH_PAIR_XING = {
    frozenset({"子", "卯"}): "子卯刑（无礼之刑）",
    frozenset({"寅", "巳"}): "寅巳刑",
    frozenset({"巳", "申"}): "巳申刑",
    frozenset({"丑", "戌"}): "丑戌刑",
    frozenset({"未", "戌"}): "未戌刑",
}
_ZIXING_BRANCHES = {"辰", "午", "酉", "亥"}

_TRIPLE_SANHE = [
    ({"申", "子", "辰"}, "申子辰三合水局"),
    ({"亥", "卯", "未"}, "亥卯未三合木局"),
    ({"寅", "午", "戌"}, "寅午戌三合火局"),
    ({"巳", "酉", "丑"}, "巳酉丑三合金局"),
]
_TRIPLE_SANHUI = [
    ({"寅", "卯", "辰"}, "寅卯辰三会东方木局"),
    ({"巳", "午", "未"}, "巳午未三会南方火局"),
    ({"申", "酉", "戌"}, "申酉戌三会西方金局"),
    ({"亥", "子", "丑"}, "亥子丑三会北方水局"),
]
_TRIPLE_SANXING = [
    ({"寅", "巳", "申"}, "寅巳申三刑（无恩之刑）"),
    ({"丑", "未", "戌"}, "丑未戌三刑（恃势之刑）"),
]


def _scan_scope_interactions(
    ordered_keys: list[str],
    pillar_map: dict[str, str],
    require_key: str | None = None,
) -> list[dict]:
    """扫描指定柱位范围内的所有干支关系；若指定 require_key，仅保留包含该柱位的新增关系。"""
    items: list[dict] = []
    parsed = {k: validate_ganzhi_pillar(pillar_map[k]) for k in ordered_keys}

    # 1. 单柱盖头截脚
    for k in ordered_keys:
        if require_key and k != require_key:
            continue
        s, b = parsed[k]
        main_hs = BRANCH_HIDDEN_STEMS[b][0]
        sw, bw = STEM_WUXING[s], STEM_WUXING[main_hs]
        if WUXING_KE[sw] == bw:
            items.append({
                "category": "单柱盖头",
                "positions": [k],
                "label": f"{PILLAR_LABELS[k]}{pillar_map[k]}盖头（{s}{sw}克坐支{b}本气{main_hs}{bw}）",
            })
        elif WUXING_KE[bw] == sw:
            items.append({
                "category": "单柱截脚",
                "positions": [k],
                "label": f"{PILLAR_LABELS[k]}{pillar_map[k]}截脚（坐支{b}本气{main_hs}{bw}回克{s}{sw}）",
            })

    # 2. 两两柱位天干与地支全部关系（绝不短路）
    for k1, k2 in combinations(ordered_keys, 2):
        if require_key and require_key not in (k1, k2):
            continue
        s1, b1 = parsed[k1]
        s2, b2 = parsed[k2]
        pos_desc = f"{PILLAR_LABELS[k1]}×{PILLAR_LABELS[k2]}"

        # 天干关系
        s_pair = frozenset({s1, s2})
        if s_pair in _STEM_COMBOS:
            items.append({
                "category": "天干五合",
                "positions": [k1, k2],
                "label": f"{pos_desc}：{_STEM_COMBOS[s_pair]}",
            })
        if s_pair in _STEM_CLASHES:
            items.append({
                "category": "天干四冲",
                "positions": [k1, k2],
                "label": f"{pos_desc}：{_STEM_CLASHES[s_pair]}",
            })
        if s1 != s2:
            w1, w2 = STEM_WUXING[s1], STEM_WUXING[s2]
            if WUXING_SHENG[w1] == w2:
                items.append({
                    "category": "天干相生",
                    "positions": [k1, k2],
                    "label": f"{pos_desc}：{s1}{w1}生{s2}{w2}",
                })
            elif WUXING_SHENG[w2] == w1:
                items.append({
                    "category": "天干相生",
                    "positions": [k1, k2],
                    "label": f"{pos_desc}：{s2}{w2}生{s1}{w1}",
                })
            if s_pair not in _STEM_CLASHES:
                if WUXING_KE[w1] == w2:
                    items.append({
                        "category": "天干相克",
                        "positions": [k1, k2],
                        "label": f"{pos_desc}：{s1}{w1}克{s2}{w2}",
                    })
                elif WUXING_KE[w2] == w1:
                    items.append({
                        "category": "天干相克",
                        "positions": [k1, k2],
                        "label": f"{pos_desc}：{s2}{w2}克{s1}{w1}",
                    })

        # 地支成对关系（全部独立判定，互不覆盖）
        if b1 == b2 and b1 in _ZIXING_BRANCHES:
            items.append({
                "category": "地支自刑",
                "positions": [k1, k2],
                "label": f"{pos_desc}：{b1}{b2}自刑",
            })

        b_pair = frozenset({b1, b2})
        for table, cat in [
            (_BRANCH_LIUCHONG, "地支六冲"),
            (_BRANCH_LIUHE, "地支六合"),
            (_BRANCH_BANHE, "地支半合/拱合"),
            (_BRANCH_PAIR_XING, "地支相刑"),
            (_BRANCH_LIUHAI, "地支六害"),
            (_BRANCH_LIUPO, "地支六破"),
            (_BRANCH_ANHE, "地支暗合"),
        ]:
            if b_pair in table:
                items.append({
                    "category": cat,
                    "positions": [k1, k2],
                    "label": f"{pos_desc}：{table[b_pair]}",
                })

    # 3. 三支组合关系（三合局、三会方、三刑）
    for triple_set, label in (_TRIPLE_SANHE + _TRIPLE_SANHUI + _TRIPLE_SANXING):
        matching_keys = [k for k in ordered_keys if parsed[k][1] in triple_set]
        present_branches = {parsed[k][1] for k in matching_keys}
        if present_branches == triple_set:
            if require_key and require_key not in matching_keys:
                continue
            pos_str = "×".join(PILLAR_LABELS[k] for k in matching_keys)
            cat = (
                "地支三合" if "三合" in label
                else ("地支三会" if "三会" in label else "地支三刑")
            )
            items.append({
                "category": cat,
                "positions": matching_keys,
                "label": f"{pos_str}：{label}",
            })

    return items


def analyze_ganzhi_interactions(
    pillars: dict[str, str],
    dayun_pillar: str | None = None,
    liunian_pillar: str | None = None,
) -> dict:
    base_keys = ["year", "month", "day", "hour"]
    pillar_map = {k: pillars[k] for k in base_keys}
    natal_layer = _scan_scope_interactions(base_keys, pillar_map, require_key=None)

    dayun_layer: list[dict] = []
    keys_with_dayun = list(base_keys)
    if dayun_pillar:
        pillar_map["dayun"] = dayun_pillar
        keys_with_dayun.append("dayun")
        dayun_layer = _scan_scope_interactions(
            keys_with_dayun, pillar_map, require_key="dayun"
        )

    liunian_layer: list[dict] = []
    if liunian_pillar:
        pillar_map["liunian"] = liunian_pillar
        keys_with_liunian = keys_with_dayun + ["liunian"]
        liunian_layer = _scan_scope_interactions(
            keys_with_liunian, pillar_map, require_key="liunian"
        )

    return {
        "natal_layer": natal_layer,
        "dayun_layer": dayun_layer,
        "liunian_layer": liunian_layer,
    }


_TIANYI_MAP = {
    "甲": {"丑", "未"}, "戊": {"丑", "未"}, "庚": {"丑", "未"},
    "乙": {"子", "申"}, "己": {"子", "申"},
    "丙": {"亥", "酉"}, "丁": {"亥", "酉"},
    "壬": {"卯", "巳"}, "癸": {"卯", "巳"},
    "辛": {"寅", "午"},
}
_TAIJI_MAP = {
    "甲": {"子", "午"}, "乙": {"子", "午"},
    "丙": {"卯", "酉"}, "丁": {"卯", "酉"},
    "戊": {"辰", "戌", "丑", "未"}, "己": {"辰", "戌", "丑", "未"},
    "庚": {"寅", "亥"}, "辛": {"寅", "亥"},
    "壬": {"巳", "申"}, "癸": {"巳", "申"},
}
_WENCHANG_MAP = {
    "甲": "巳", "乙": "午", "丙": "申", "丁": "酉", "戊": "申",
    "己": "酉", "庚": "亥", "辛": "子", "壬": "寅", "癸": "卯",
}
_LUSHEN_MAP = {
    "甲": "寅", "乙": "卯", "丙": "巳", "丁": "午", "戊": "巳",
    "己": "午", "庚": "申", "辛": "酉", "壬": "亥", "癸": "子",
}
_YANGREN_MAP = {
    "甲": "卯", "乙": "辰", "丙": "午", "丁": "未", "戊": "午",
    "己": "未", "庚": "酉", "辛": "戌", "壬": "子", "癸": "丑",
}
_JINYU_MAP = {
    "甲": "辰", "乙": "巳", "丙": "未", "丁": "申", "戊": "未",
    "己": "申", "庚": "戌", "辛": "亥", "壬": "丑", "癸": "寅",
}
_TIANDE_BY_MONTH = {
    "寅": "丁", "卯": "申", "辰": "壬", "巳": "辛", "午": "亥", "未": "甲",
    "申": "癸", "酉": "寅", "戌": "丙", "亥": "乙", "子": "巳", "丑": "庚",
}
_TIANDEHE_BY_MONTH = {
    "寅": "壬", "卯": "巳", "辰": "丁", "巳": "丙", "午": "寅", "未": "己",
    "申": "戊", "酉": "亥", "戌": "辛", "亥": "庚", "子": "申", "丑": "乙",
}
_YUEDE_BY_MONTH = {
    "寅": "丙", "午": "丙", "戌": "丙",
    "申": "壬", "子": "壬", "辰": "壬",
    "亥": "甲", "卯": "甲", "未": "甲",
    "巳": "庚", "酉": "庚", "丑": "庚",
}
_YUEDEHE_BY_MONTH = {
    "寅": "辛", "午": "辛", "戌": "辛",
    "申": "丁", "子": "丁", "辰": "丁",
    "亥": "己", "卯": "己", "未": "己",
    "巳": "乙", "酉": "乙", "丑": "乙",
}
_FUXING_MAP = {
    "甲": {"寅", "子"}, "丙": {"寅", "子"},
    "乙": {"丑", "卯"}, "癸": {"丑", "卯"},
    "戊": {"申"}, "己": {"未"}, "丁": {"亥"},
    "庚": {"午"}, "辛": {"巳"}, "壬": {"辰"},
}
_XUETANG_CIGUAN_BY_NAYIN_WX = {
    "金": ("巳", "申"),
    "木": ("亥", "寅"),
    "水": ("申", "亥"),
    "土": ("申", "巳"),
    "火": ("寅", "巳"),
}
_HONGLUAN_MAP = {
    "子": "卯", "丑": "寅", "寅": "丑", "卯": "子", "辰": "亥", "巳": "戌",
    "午": "酉", "未": "申", "申": "未", "酉": "午", "戌": "巳", "亥": "辰",
}
_CLASH_PARTNER = {
    "子": "午", "午": "子", "丑": "未", "未": "丑", "寅": "申", "申": "寅",
    "卯": "酉", "酉": "卯", "辰": "戌", "戌": "辰", "巳": "亥", "亥": "巳",
}


def _triad_group_lookup(branch: str) -> dict[str, str]:
    if branch in {"申", "子", "辰"}:
        return {"驿马": "寅", "华盖": "辰", "将星": "子", "咸池桃花": "酉", "劫煞": "巳", "亡神": "亥"}
    if branch in {"寅", "午", "戌"}:
        return {"驿马": "申", "华盖": "戌", "将星": "午", "咸池桃花": "卯", "劫煞": "亥", "亡神": "巳"}
    if branch in {"巳", "酉", "丑"}:
        return {"驿马": "亥", "华盖": "丑", "将星": "酉", "咸池桃花": "午", "劫煞": "寅", "亡神": "申"}
    return {"驿马": "巳", "华盖": "未", "将星": "卯", "咸池桃花": "子", "劫煞": "申", "亡神": "寅"}


def _gu_gua_lookup(year_branch: str) -> tuple[str, str]:
    if year_branch in {"亥", "子", "丑"}:
        return "寅", "戌"
    if year_branch in {"寅", "卯", "辰"}:
        return "巳", "丑"
    if year_branch in {"巳", "午", "未"}:
        return "申", "辰"
    return "亥", "未"


def extract_shensha(
    pillars: dict[str, str],
    dayun_pillar: str | None = None,
    liunian_pillar: str | None = None,
    gender: str | None = None,
) -> dict:
    natal_keys = ["year", "month", "day", "hour"]
    parsed = {k: validate_ganzhi_pillar(pillars[k]) for k in natal_keys}
    year_s, year_b = parsed["year"]
    month_s, month_b = parsed["month"]
    day_s, day_b = parsed["day"]

    active_branches: dict[str, str] = {}
    if dayun_pillar:
        active_branches["大运"] = validate_ganzhi_pillar(dayun_pillar)[1]
    if liunian_pillar:
        active_branches["流年"] = validate_ganzhi_pillar(liunian_pillar)[1]

    items: list[dict] = []

    def _add(name: str, pos: str, basis: str, target_branch: str | None = None) -> None:
        activations: list[str] = []
        if target_branch:
            for act_label, act_b in active_branches.items():
                if act_b == target_branch:
                    activations.append(f"{act_label}{act_b}临值引动")
                elif _CLASH_PARTNER[act_b] == target_branch:
                    activations.append(f"{act_label}{act_b}冲动")
                elif frozenset({act_b, target_branch}) in _BRANCH_LIUHE:
                    activations.append(f"{act_label}{act_b}合动")
        items.append(
            {
                "name": name,
                "position": pos,
                "position_label": PILLAR_LABELS[pos],
                "pillar": pillars[pos],
                "basis": basis,
                "activations": activations,
            }
        )

    # 1. 年干/日干双查贵人神煞（天乙、太极、文昌、福星）
    for src_label, src_stem in (("年干", year_s), ("日干", day_s)):
        for k in natal_keys:
            b = parsed[k][1]
            if b in _TIANYI_MAP[src_stem]:
                _add("天乙贵人", k, f"{src_label}{src_stem}见{b}", b)
            if b in _TAIJI_MAP[src_stem]:
                _add("太极贵人", k, f"{src_label}{src_stem}见{b}", b)
            if b == _WENCHANG_MAP[src_stem]:
                _add("文昌贵人", k, f"{src_label}{src_stem}见{b}", b)
            if b in _FUXING_MAP[src_stem]:
                _add("福星贵人", k, f"{src_label}{src_stem}见{b}", b)

    # 1b. 年命纳音查学堂、词馆
    year_nayin = NAYIN_60[pillars["year"]]
    nayin_wx = year_nayin[-1]
    xt_b, cg_b = _XUETANG_CIGUAN_BY_NAYIN_WX[nayin_wx]
    for k in natal_keys:
        if k == "year":
            continue
        b = parsed[k][1]
        if b == xt_b:
            _add("学堂", k, f"年命纳音{year_nayin}({nayin_wx})见{b}", b)
        if b == cg_b:
            _add("词馆", k, f"年命纳音{year_nayin}({nayin_wx})见{b}", b)

    # 2. 日干专查（禄神、羊刃、飞刃、金舆）
    lu_b = _LUSHEN_MAP[day_s]
    ren_b = _YANGREN_MAP[day_s]
    feiren_b = _CLASH_PARTNER[ren_b]
    jinyu_b = _JINYU_MAP[day_s]
    for k in natal_keys:
        b = parsed[k][1]
        if b == lu_b:
            _add("禄神", k, f"日干{day_s}禄在{b}", b)
        if b == ren_b:
            _add("羊刃", k, f"日干{day_s}刃在{b}", b)
        if b == feiren_b:
            _add("飞刃", k, f"日干{day_s}飞刃在{b}", b)
        if b == jinyu_b:
            _add("金舆", k, f"日干{day_s}见{b}", b)

    # 3. 月支查天德、月德、天月二德合、天医
    tiande_target = _TIANDE_BY_MONTH[month_b]
    tiandehe_target = _TIANDEHE_BY_MONTH[month_b]
    yuede_target = _YUEDE_BY_MONTH[month_b]
    yuedehe_target = _YUEDEHE_BY_MONTH[month_b]
    tianyi_med_branch = BRANCHES[(BRANCHES.index(month_b) - 1) % 12]
    for k in natal_keys:
        s, b = parsed[k]
        if s == tiande_target or b == tiande_target:
            _add("天德贵人", k, f"{month_b}月见{tiande_target}", b)
        if s == tiandehe_target or b == tiandehe_target:
            _add("天德合", k, f"{month_b}月见{tiandehe_target}", b)
        if s == yuede_target:
            _add("月德贵人", k, f"{month_b}月见{yuede_target}", b)
        if s == yuedehe_target:
            _add("月德合", k, f"{month_b}月见{yuedehe_target}", b)
        if b == tianyi_med_branch:
            _add("天医", k, f"{month_b}月天医在{b}", b)

    # 4. 年支/日支三合局查驿马、华盖、将星、咸池桃花、劫煞、亡神
    for src_label, src_b, exclude_pos in (("年支", year_b, "year"), ("日支", day_b, "day")):
        lookup = _triad_group_lookup(src_b)
        for ss_name, target_b in lookup.items():
            for k in natal_keys:
                if k == exclude_pos and ss_name in ("驿马", "咸池桃花", "劫煞", "亡神"):
                    continue
                if parsed[k][1] == target_b:
                    _add(ss_name, k, f"{src_label}{src_b}见{target_b}", target_b)

    # 5. 年支查孤辰、寡宿、红鸾、天喜、勾绞煞、元辰
    gu_b, gua_b = _gu_gua_lookup(year_b)
    hongluan_b = _HONGLUAN_MAP[year_b]
    tianxi_b = _CLASH_PARTNER[hongluan_b]
    yb_idx = BRANCHES.index(year_b)
    goujiao_branches = {BRANCHES[(yb_idx + 3) % 12], BRANCHES[(yb_idx - 3) % 12]}
    yuanchen_b: str | None = None
    if gender in ("male", "female"):
        is_yang_year = STEM_YINYANG[year_s] == "阳"
        is_forward = (is_yang_year and gender == "male") or (not is_yang_year and gender == "female")
        yuanchen_b = BRANCHES[(yb_idx + (7 if is_forward else 5)) % 12]

    for k in natal_keys:
        b = parsed[k][1]
        if b == gu_b:
            _add("孤辰", k, f"年支{year_b}见{b}", b)
        if b == gua_b:
            _add("寡宿", k, f"年支{year_b}见{b}", b)
        if b == hongluan_b:
            _add("红鸾", k, f"年支{year_b}见{b}", b)
        if b == tianxi_b:
            _add("天喜", k, f"年支{year_b}见{b}", b)
        if k != "year" and b in goujiao_branches:
            _add("勾绞煞", k, f"年支{year_b}前后三辰见{b}", b)
        if k != "year" and yuanchen_b and b == yuanchen_b:
            _add("元辰", k, f"年支{year_b}冲前/后一位见{b}", b)

    # 6. 三奇贵人
    natal_stems_set = {parsed[k][0] for k in natal_keys}
    for sanqi_set, sq_label in [
        ({"甲", "戊", "庚"}, "天上三奇(甲戊庚)"),
        ({"乙", "丙", "丁"}, "地下三奇(乙丙丁)"),
        ({"壬", "癸", "辛"}, "人中三奇(壬癸辛)"),
    ]:
        if sanqi_set <= natal_stems_set:
            _add("三奇贵人", "day", sq_label, day_b)

    # 7. 日柱/时柱专论神煞（魁罡、日德、金神、十恶大败、阴阳差错）
    day_gz = pillars["day"]
    hour_gz = pillars["hour"]
    if day_gz in {"壬辰", "庚戌", "庚辰", "戊戌"}:
        _add("魁罡", "day", f"日柱{day_gz}临四魁罡", day_b)
    if day_gz in {"甲寅", "丙辰", "戊辰", "庚辰", "壬戌"}:
        _add("日德", "day", f"日柱{day_gz}临日德", day_b)
    if day_gz in {"乙丑", "己巳", "癸酉"}:
        _add("金神", "day", f"日柱{day_gz}临金神", day_b)
    if hour_gz in {"乙丑", "己巳", "癸酉"}:
        _add("金神", "hour", f"时柱{hour_gz}临金神", parsed["hour"][1])
    if day_gz in {"甲辰", "乙巳", "丙申", "丁亥", "戊戌", "己丑", "庚辰", "辛巳", "壬申", "癸亥"}:
        _add("十恶大败", "day", f"日柱{day_gz}临十恶大败（禄逢空亡）", day_b)
    if day_gz in {"丙子", "丁丑", "戊寅", "辛卯", "壬辰", "癸巳", "丙午", "丁未", "戊申", "辛酉", "壬戌", "癸亥"}:
        _add("阴阳差错", "day", f"日柱{day_gz}临阴阳差错", day_b)

    # 8. 旬空（空亡）落宫扫描
    year_xk = compute_xunkong(pillars["year"])
    day_xk = compute_xunkong(pillars["day"])
    empty_hits: list[str] = []
    for k in natal_keys:
        b = parsed[k][1]
        if k != "day" and b in day_xk:
            _add("空亡", k, f"日柱{day_gz}旬空({day_xk})落{PILLAR_LABELS[k]}{b}", b)
            empty_hits.append(f"{PILLAR_LABELS[k]}{b}落日空({day_xk})")
        if k != "year" and b in year_xk:
            empty_hits.append(f"{PILLAR_LABELS[k]}{b}落年空({year_xk})")

    return {
        "items": items,
        "xunkong": {
            "year_xunkong": year_xk,
            "day_xunkong": day_xk,
            "hits": empty_hits,
        },
    }
