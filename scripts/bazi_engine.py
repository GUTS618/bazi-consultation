# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "lunar-python>=1.4.0",
# ]
# ///
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from lunar_python import Lunar, LunarYear, Solar  # noqa: E402

from scripts.bazi_relations import (  # noqa: E402
    BRANCH_HIDDEN_STEMS,
    BRANCH_WUXING,
    BRANCHES,
    NAYIN_60,
    PILLAR_LABELS,
    STEM_WUXING,
    STEM_YINYANG,
    STEMS,
    analyze_ganzhi_interactions,
    build_longevity_matrix,
    compute_xunkong,
    extract_shensha,
    get_longevity_stage,
    get_ten_god,
    scan_four_tombs,
    validate_ganzhi_pillar,
)
from scripts.solar_time import compute_true_solar_time  # noqa: E402

JIAZI_60 = [f"{STEMS[i % 10]}{BRANCHES[i % 12]}" for i in range(60)]

# 《渊海子平》月令人元分野司权天数参考（按节后第 N 日计）
_SILING_TABLE: dict[str, list[tuple[int, str]]] = {
    "寅": [(7, "戊"), (14, "丙"), (31, "甲")],
    "卯": [(10, "甲"), (31, "乙")],
    "辰": [(9, "乙"), (12, "癸"), (31, "戊")],
    "巳": [(5, "戊"), (14, "庚"), (31, "丙")],
    "午": [(10, "丙"), (19, "己"), (31, "丁")],
    "未": [(9, "丁"), (12, "乙"), (31, "己")],
    "申": [(7, "戊"), (14, "壬"), (31, "庚")],
    "酉": [(10, "庚"), (31, "辛")],
    "戌": [(9, "辛"), (12, "丁"), (31, "戊")],
    "亥": [(7, "戊"), (12, "甲"), (31, "壬")],
    "子": [(10, "壬"), (31, "癸")],
    "丑": [(9, "癸"), (12, "辛"), (31, "己")],
}


_LUNAR_DT_RE = re.compile(
    r"^(\d{4})[-/](\d{1,2})[-/](\d{1,2})(?:[ T](\d{1,2}):(\d{1,2})(?::(\d{1,2}))?)?$"
)


def _parse_datetime_str(text: str) -> tuple[datetime, bool]:
    cleaned = text.strip().replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y/%m/%d %H:%M", "%Y-%m-%d", "%Y/%m/%d"):
        try:
            dt = datetime.strptime(cleaned, fmt)
            if fmt in ("%Y-%m-%d", "%Y/%m/%d"):
                return dt.replace(hour=12, minute=0), True
            return dt, False
        except ValueError:
            continue
    raise ValueError(
        f"无法解析时间格式“{text}”，请使用如 '1995-08-16 14:35' 的格式。"
    )


def _parse_lunar_parts(text: str) -> tuple[int, int, int, int, int, int, bool]:
    m = _LUNAR_DT_RE.match(text.strip())
    if not m:
        raise ValueError(
            f"无法解析农历时间格式“{text}”，请使用如 '1995-07-21 14:35' 的格式。"
        )
    year, month, day = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if not (1 <= month <= 12 and 1 <= day <= 30):
        raise ValueError(f"农历月日超出范围（月 1-12，日 1-30）：{text}")
    if m.group(4) is None:
        return year, month, day, 12, 0, 0, True
    hour, minute = int(m.group(4)), int(m.group(5))
    second = int(m.group(6)) if m.group(6) is not None else 0
    if not (0 <= hour <= 23 and 0 <= minute <= 59 and 0 <= second <= 59):
        raise ValueError(f"时间时分秒超出范围：{text}")
    return year, month, day, hour, minute, second, False


def _year_ganzhi(solar_year: int) -> str:
    return Solar.fromYmd(solar_year, 6, 15).getLunar().getYearInGanZhiExact()


def _estimate_siling(month_branch: str, days_after_jie: float) -> str:
    day_num = max(1, int(days_after_jie) + 1)
    for upper_day, stem in _SILING_TABLE[month_branch]:
        if day_num <= upper_day:
            return f"节后第{day_num}日，参考《渊海子平》人元分野由【{stem}{STEM_WUXING[stem]}】司权"
    last_stem = _SILING_TABLE[month_branch][-1][1]
    return f"节后第{day_num}日，参考《渊海子平》人元分野由【{last_stem}{STEM_WUXING[last_stem]}】司权"


def _pillars_from_eight_char(solar_dt: datetime, sect: int) -> tuple[dict[str, str], object, object]:
    s_obj = Solar.fromYmdHms(
        solar_dt.year,
        solar_dt.month,
        solar_dt.day,
        solar_dt.hour,
        solar_dt.minute,
        solar_dt.second,
    )
    lunar_obj = s_obj.getLunar()
    ec = lunar_obj.getEightChar()
    ec.setSect(sect)
    pillars = {
        "year": ec.getYear(),
        "month": ec.getMonth(),
        "day": ec.getDay(),
        "hour": ec.getTime(),
    }
    return pillars, lunar_obj, ec


def _compute_wuxing_distribution(pillars: dict[str, str], day_stem: str) -> dict:
    stem_counts = {wx: 0 for wx in ("木", "火", "土", "金", "水")}
    branch_main_counts = {wx: 0 for wx in ("木", "火", "土", "金", "水")}
    hidden_counts = {wx: 0 for wx in ("木", "火", "土", "金", "水")}

    pillar_details: dict[str, dict] = {}
    for key in ("year", "month", "day", "hour"):
        gz = pillars[key]
        s, b = validate_ganzhi_pillar(gz)
        stem_counts[STEM_WUXING[s]] += 1
        branch_main_counts[BRANCH_WUXING[b]] += 1
        hs_list = []
        for idx, hs in enumerate(BRANCH_HIDDEN_STEMS[b]):
            hidden_counts[STEM_WUXING[hs]] += 1
            role = "本气" if idx == 0 else ("中气" if idx == 1 else "余气")
            hs_list.append({
                "stem": hs,
                "wuxing": STEM_WUXING[hs],
                "ten_god": get_ten_god(day_stem, hs),
                "tier": role,
            })
        pillar_details[key] = {
            "label": PILLAR_LABELS[key],
            "pillar": gz,
            "stem": s,
            "stem_wuxing": STEM_WUXING[s],
            "stem_ten_god": "日主" if key == "day" else get_ten_god(day_stem, s),
            "branch": b,
            "branch_wuxing": BRANCH_WUXING[b],
            "nayin": NAYIN_60[gz],
            "xunkong": compute_xunkong(gz),
            "hidden_stems": hs_list,
        }

    return {
        "pillar_details": pillar_details,
        "stem_wuxing_counts": stem_counts,
        "branch_main_wuxing_counts": branch_main_counts,
        "all_hidden_stem_wuxing_counts": hidden_counts,
        "month_branch": pillar_details["month"]["branch"],
        "month_main_qi": pillar_details["month"]["hidden_stems"][0],
    }


def generate_bazi_dossier(
    solar: str | None = None,
    lunar: str | None = None,
    leap: bool = False,
    pillars: str | None = None,
    gender: str | None = None,
    city: str | None = None,
    longitude: float | None = None,
    sect: int = 2,
    target_year: int | None = None,
    start_age: int | None = None,
    question: str | None = None,
) -> dict:
    provided = sum(1 for x in (solar, lunar, pillars) if x)
    if provided != 1:
        raise ValueError("必须在 --solar、--lunar、--pillars 三种输入方式中任选且仅选一种。")
    if sect not in (1, 2):
        raise ValueError("--sect 仅支持 1（晚子时换日柱）或 2（默认，晚子时不换日柱）。")
    if gender is not None and gender not in ("male", "female"):
        raise ValueError("--gender 仅支持 'male'（乾造）或 'female'（坤造）。")

    if target_year is None:
        target_year = datetime.now().year

    warnings: list[str] = []
    boundary_alternates: dict[str, object] = {
        "alternate_sect_pillars": None,
        "jieqi_boundary_note": None,
    }

    input_meta: dict[str, object] = {
        "gender": gender,
        "gender_label": "乾造（男）" if gender == "male" else ("坤造（女）" if gender == "female" else "未指定性别"),
        "sect": sect,
        "sect_desc": "晚子时(23:00-23:59)日柱算当日、时柱作次日早子时" if sect == 2 else "子时23:00起直接换算次日日柱",
        "question": question or "",
    }

    dayun_info: dict[str, object]
    current_dayun_pillar: str | None = None

    if pillars is not None:
        parts = pillars.strip().split()
        if len(parts) != 4:
            raise ValueError(f"--pillars 须输入以空格分隔的四柱干支（如 '甲辰 丙寅 戊戌 癸丑'），当前收到：{pillars}")
        for p in parts:
            validate_ganzhi_pillar(p)
        pillar_dict = {"year": parts[0], "month": parts[1], "day": parts[2], "hour": parts[3]}
        day_stem = pillar_dict["day"][0]
        input_meta["mode"] = "pillars"
        input_meta["raw_input"] = pillars
        warnings.append("当前为直接四柱输入模式，无具体出生年月日，无法校核真太阳时、节气交节精确分钟及胎元命宫身宫。")

        base_meta = {
            "tai_yuan": None,
            "ming_gong": None,
            "shen_gong": None,
            "prev_jie": None,
            "next_jie": None,
            "siling_reference": f"月支为{pillar_dict['month'][1]}，藏干{BRANCH_HIDDEN_STEMS[pillar_dict['month'][1]]}（无出生日，无法精算节后第几日司权）",
        }

        if gender in ("male", "female") and start_age is not None:
            is_yang_year = STEM_YINYANG[pillar_dict["year"][0]] == "阳"
            forward = (is_yang_year and gender == "male") or (not is_yang_year and gender == "female")
            step = 1 if forward else -1
            m_idx = JIAZI_60.index(pillar_dict["month"])
            dy_list = []
            for i in range(1, 11):
                gz = JIAZI_60[(m_idx + i * step) % 60]
                s, b = gz[0], gz[1]
                dy_list.append({
                    "index": i,
                    "pillar": gz,
                    "stem_ten_god": get_ten_god(day_stem, s),
                    "longevity_on_day_stem": get_longevity_stage(day_stem, b),
                    "nayin": NAYIN_60[gz],
                    "start_age": start_age + (i - 1) * 10,
                    "end_age": start_age + i * 10 - 1,
                    "start_year": None,
                    "end_year": None,
                })
            dayun_info = {
                "available": True,
                "direction": "顺排" if forward else "逆排",
                "start_note": f"按手动指定起运岁数 {start_age} 岁排盘（无出生年份，故不映射具体公历年份）",
                "current_dayun": None,
                "pillars": dy_list,
            }
        else:
            dayun_info = {
                "available": False,
                "reason": "直接输入四柱且未同时提供性别与起运岁数，大运暂略；补充生辰与性别后可精算起运交脱。",
                "current_dayun": None,
                "pillars": [],
            }
    else:
        if lunar is not None:
            ly, lm, ld, lh, lmin, lsec, assumed_noon = _parse_lunar_parts(lunar)
            leap_m = LunarYear.fromYear(ly).getLeapMonth()
            if leap and leap_m != lm:
                raise ValueError(
                    f"农历 {ly} 年不存在闰 {lm} 月（当年闰月：{leap_m if leap_m else '无'}）。"
                )
            eff_month = -lm if leap else lm
            try:
                lunar_init = Lunar.fromYmdHms(ly, eff_month, ld, lh, lmin, lsec)
            except Exception as exc:
                raise ValueError(f"非法的农历日期时间“{lunar}”：{exc}") from exc
            s_conv = lunar_init.getSolar()
            raw_solar_dt = datetime(
                s_conv.getYear(),
                s_conv.getMonth(),
                s_conv.getDay(),
                s_conv.getHour(),
                s_conv.getMinute(),
                s_conv.getSecond(),
            )
            input_meta["mode"] = "lunar"
            input_meta["raw_input"] = f"{lunar}{' (闰月)' if leap else ''}"
        else:
            assert solar is not None
            raw_solar_dt, assumed_noon = _parse_datetime_str(solar)
            input_meta["mode"] = "solar"
            input_meta["raw_input"] = solar

        if assumed_noon:
            warnings.append(
                "未提供具体出生时辰，当前暂按 12:00（午时）占位排盘；时柱及相关墓库、神煞、冲合关系仅供参考，建议补充出生时分！"
            )

        solar_res = compute_true_solar_time(raw_solar_dt, city=city, longitude=longitude)
        warnings.extend(solar_res.warnings)
        true_dt = solar_res.true_solar_dt

        pillar_dict, lunar_obj, ec = _pillars_from_eight_char(true_dt, sect=sect)
        day_stem = pillar_dict["day"][0]

        input_meta["clock_solar_time"] = raw_solar_dt.strftime("%Y-%m-%d %H:%M:%S")
        input_meta["true_solar_time"] = true_dt.strftime("%Y-%m-%d %H:%M:%S")
        input_meta["lunar_display"] = str(lunar_obj)
        input_meta["city_matched"] = solar_res.city_matched
        input_meta["longitude"] = solar_res.longitude
        input_meta["total_solar_offset_minutes"] = solar_res.total_offset_minutes

        # 早晚子时及亥子交界备选四柱对照
        if solar_res.in_zi_transition:
            if true_dt.hour == 23:
                alt_sect = 1 if sect == 2 else 2
                alt_pillars, _, _ = _pillars_from_eight_char(true_dt, sect=alt_sect)
                boundary_alternates["alternate_sect_pillars"] = {
                    "sect": alt_sect,
                    "sect_desc": "晚子时直接换算次日日柱" if alt_sect == 1 else "晚子时不换日柱",
                    **alt_pillars,
                }
            elif true_dt.hour == 22 and true_dt.minute >= 50:
                adj_dt = true_dt.replace(hour=23, minute=5, second=0)
                alt_pillars, _, _ = _pillars_from_eight_char(adj_dt, sect=sect)
                boundary_alternates["alternate_sect_pillars"] = {
                    "sect": sect,
                    "sect_desc": "跨入23:00晚子时临界备选四柱",
                    **alt_pillars,
                }
            elif true_dt.hour == 0 and true_dt.minute < 10:
                adj_dt = true_dt - timedelta(minutes=15)
                alt_pillars, _, _ = _pillars_from_eight_char(adj_dt, sect=2)
                boundary_alternates["alternate_sect_pillars"] = {
                    "sect": 2,
                    "sect_desc": "退回前一日23:50晚子时(日柱不换)临界备选四柱",
                    **alt_pillars,
                }

        # 节气交节精确分钟与距离
        prev_jie = lunar_obj.getPrevJie()
        next_jie = lunar_obj.getNextJie()
        pj_dt, _ = _parse_datetime_str(prev_jie.getSolar().toYmdHms())
        nj_dt, _ = _parse_datetime_str(next_jie.getSolar().toYmdHms())
        min_since_prev = (true_dt - pj_dt).total_seconds() / 60.0
        min_to_next = (nj_dt - true_dt).total_seconds() / 60.0

        if abs(min_since_prev) <= 120.0 or abs(min_to_next) <= 120.0:
            near_name = prev_jie.getName() if abs(min_since_prev) <= abs(min_to_next) else next_jie.getName()
            near_min = min(abs(min_since_prev), abs(min_to_next))
            note = f"出生真太阳时距离节气【{near_name}】交节仅 {near_min:.1f} 分钟，月柱（或年柱）处于换令极敏感区间！"
            warnings.append(note)
            boundary_alternates["jieqi_boundary_note"] = note

        base_meta = {
            "tai_yuan": f"{ec.getTaiYuan()}({NAYIN_60[ec.getTaiYuan()]})",
            "ming_gong": f"{ec.getMingGong()}({NAYIN_60[ec.getMingGong()]})",
            "shen_gong": f"{ec.getShenGong()}({NAYIN_60[ec.getShenGong()]})",
            "prev_jie": {
                "name": prev_jie.getName(),
                "time": prev_jie.getSolar().toYmdHms(),
                "hours_elapsed": round(min_since_prev / 60.0, 2),
            },
            "next_jie": {
                "name": next_jie.getName(),
                "time": next_jie.getSolar().toYmdHms(),
                "hours_remaining": round(min_to_next / 60.0, 2),
            },
            "siling_reference": _estimate_siling(
                pillar_dict["month"][1], min_since_prev / 1440.0
            ),
        }

        if gender in ("male", "female"):
            yun = ec.getYun(1 if gender == "male" else 0)
            dy_raw = yun.getDaYun(11)
            dy_list = []
            current_dy_obj: dict | None = None
            for d in dy_raw[1:11]:
                gz = d.getGanZhi()
                s, b = gz[0], gz[1]
                entry = {
                    "index": d.getIndex(),
                    "pillar": gz,
                    "stem_ten_god": get_ten_god(day_stem, s),
                    "longevity_on_day_stem": get_longevity_stage(day_stem, b),
                    "nayin": NAYIN_60[gz],
                    "start_age": d.getStartAge(),
                    "end_age": d.getEndAge(),
                    "start_year": d.getStartYear(),
                    "end_year": d.getEndYear(),
                }
                dy_list.append(entry)
                if d.getStartYear() <= target_year <= d.getEndYear():
                    current_dy_obj = entry
                    current_dayun_pillar = gz

            dayun_info = {
                "available": True,
                "direction": "顺排" if yun.isForward() else "逆排",
                "start_offset": f"出生后 {yun.getStartYear()} 年 {yun.getStartMonth()} 个月 {yun.getStartDay()} 天起运",
                "start_solar_date": yun.getStartSolar().toYmd(),
                "current_dayun": current_dy_obj,
                "childhood_limit_note": (
                    f"{target_year}年尚未交入第一步大运（处于童限期）"
                    if current_dy_obj is None and dy_list and target_year < dy_list[0]["start_year"]
                    else None
                ),
                "pillars": dy_list,
            }
        else:
            dayun_info = {
                "available": False,
                "reason": "未提供性别（--gender male|female），无法确定大运顺逆与起运岁数。",
                "current_dayun": None,
                "pillars": [],
            }

    focus_gz = _year_ganzhi(target_year)
    f_stem, f_branch = validate_ganzhi_pillar(focus_gz)

    surrounding_years = []
    for y in range(target_year - 2, target_year + 4):
        ygz = _year_ganzhi(y)
        ys, yb = ygz[0], ygz[1]
        surrounding_years.append({
            "year": y,
            "pillar": ygz,
            "nayin": NAYIN_60[ygz],
            "stem_ten_god": get_ten_god(day_stem, ys),
            "branch_main_ten_god": get_ten_god(day_stem, BRANCH_HIDDEN_STEMS[yb][0]),
            "longevity_on_day_stem": get_longevity_stage(day_stem, yb),
            "is_focus": y == target_year,
        })

    structure = _compute_wuxing_distribution(pillar_dict, day_stem)
    longevity = build_longevity_matrix(
        day_stem,
        pillar_dict,
        dayun_pillar=current_dayun_pillar,
        liunian_pillar=focus_gz,
    )
    tombs = scan_four_tombs(
        pillar_dict,
        day_stem=day_stem,
        dayun_pillar=current_dayun_pillar,
        liunian_pillar=focus_gz,
    )
    interactions = analyze_ganzhi_interactions(
        pillar_dict,
        dayun_pillar=current_dayun_pillar,
        liunian_pillar=focus_gz,
    )
    shensha = extract_shensha(
        pillar_dict,
        dayun_pillar=current_dayun_pillar,
        liunian_pillar=focus_gz,
        gender=gender,
    )

    focus_liunian = {
        "year": target_year,
        "pillar": focus_gz,
        "nayin": NAYIN_60[focus_gz],
        "xunkong": compute_xunkong(focus_gz),
        "stem": f_stem,
        "stem_ten_god": get_ten_god(day_stem, f_stem),
        "branch": f_branch,
        "hidden_stems": [
            {"stem": hs, "ten_god": get_ten_god(day_stem, hs)}
            for hs in BRANCH_HIDDEN_STEMS[f_branch]
        ],
        "longevity_on_day_stem": get_longevity_stage(day_stem, f_branch),
        "sitting_longevity": get_longevity_stage(f_stem, f_branch),
        "triggered_interactions": [item["label"] for item in interactions["liunian_layer"]],
        "surrounding_liunian": surrounding_years,
    }

    return {
        "input": input_meta,
        "warnings": warnings,
        "boundary_alternates": boundary_alternates,
        "pillars": pillar_dict,
        "base_meta": base_meta,
        "structure": structure,
        "longevity": longevity,
        "tombs": tombs,
        "interactions": interactions,
        "shensha": shensha,
        "dayun": dayun_info,
        "focus_liunian": focus_liunian,
    }


def render_dossier_markdown(dossier: dict) -> str:
    lines: list[str] = []
    inp = dossier["input"]
    p = dossier["pillars"]
    pd = dossier["structure"]["pillar_details"]
    bm = dossier["base_meta"]
    lg = dossier["longevity"]
    tb = dossier["tombs"]
    inter = dossier["interactions"]
    ss = dossier["shensha"]
    dy = dossier["dayun"]
    fl = dossier["focus_liunian"]

    lines.append("# 八字确定性全息排盘与结构扫描档案")
    lines.append("")
    lines.append("## 一、本底信息与临界校验")
    lines.append(f"- **造别**：{inp['gender_label']} | **输入**：`{inp['raw_input']}` ({inp['mode']})")
    if inp.get("true_solar_time"):
        loc = inp.get("city_matched") or (f"东经 {inp['longitude']}°" if inp.get("longitude") else "标准北京时间(120.0°E)")
        lines.append(
            f"- **钟表公历**：{inp['clock_solar_time']} | **真太阳时**：{inp['true_solar_time']}（{loc}，总修正 {inp['total_solar_offset_minutes']} 分钟）"
        )
        lines.append(f"- **农历表示**：{inp['lunar_display']} | **子时口径**：{inp['sect_desc']}")
    if inp.get("question"):
        lines.append(f"- **求测事项**：{inp['question']}")
    if bm.get("tai_yuan"):
        lines.append(f"- **胎元**：{bm['tai_yuan']} | **命宫**：{bm['ming_gong']} | **身宫**：{bm['shen_gong']}")
    if bm.get("prev_jie"):
        pj, nj = bm["prev_jie"], bm["next_jie"]
        lines.append(
            f"- **节气交节**：上一节【{pj['name']}】{pj['time']}（已过 {pj['hours_elapsed']} 小时） | 下一节【{nj['name']}】{nj['time']}（尚距 {nj['hours_remaining']} 小时）"
        )
    lines.append(f"- **人元分野**：{bm['siling_reference']}")

    if dossier["warnings"]:
        lines.append("- **临界与排盘提示**：")
        for w in dossier["warnings"]:
            lines.append(f"  - ⚠️ {w}")
    alt = dossier["boundary_alternates"].get("alternate_sect_pillars")
    if isinstance(alt, dict):
        lines.append(
            f"  - 🔄 **另一子时口径备选四柱（{alt['sect_desc']}）**：`{alt['year']} {alt['month']} {alt['day']} {alt['hour']}`"
        )

    lines.append("")
    lines.append("## 二、四柱干支、十神、藏干与十二长生表")
    lines.append("| 维度 | 年柱 | 月柱 | 日柱 | 时柱 |")
    lines.append("|---|---|---|---|---|")
    keys = ["year", "month", "day", "hour"]
    lines.append("| **十神(天干)** | " + " | ".join(pd[k]["stem_ten_god"] for k in keys) + " |")
    lines.append("| **四柱干支** | " + " | ".join(f"**{p[k]}**" for k in keys) + " |")
    lines.append(
        "| **藏干(十神)** | "
        + " | ".join(
            "、".join(f"{h['stem']}({h['ten_god']})" for h in pd[k]["hidden_stems"])
            for k in keys
        )
        + " |"
    )
    lines.append(
        "| **日主十二长生(阳顺阴逆)** | "
        + " | ".join(lg["day_stem_on_branches"][k]["traditional"] for k in keys)
        + " |"
    )
    lines.append(
        "| **本柱自坐长生** | "
        + " | ".join(lg["sitting_longevity"][k]["traditional"] for k in keys)
        + " |"
    )
    lines.append("| **纳音** | " + " | ".join(pd[k]["nayin"] for k in keys) + " |")
    lines.append("| **旬空** | " + " | ".join(pd[k]["xunkong"] for k in keys) + " |")

    if lg["dual_track_notes"]:
        lines.append("")
        lines.append("### 十二长生双轨辨析（《滴天髓》真根气对照）")
        for note in lg["dual_track_notes"]:
            lines.append(f"- {note}")

    lines.append("")
    lines.append("## 三、四墓库（辰戌丑未）专题扫描")
    if not tb["present_tombs"]:
        lines.append("- 原局及当前岁运未见辰、戌、丑、未四墓库地支。")
    else:
        for t in tb["present_tombs"]:
            enter_str = "；".join(t["entering_stems"]) if t["entering_stems"] else "无明显透干直接入墓"
            lines.append(
                f"- **{t['position_label']} {t['pillar']}【{t['branch']}·{t['tomb_type']}】**：{t['nature']} | 入墓/临墓信号：{enter_str}"
            )
    if tb["signals"]:
        lines.append("- **开库 / 闭库 / 刑冲破害动摇信号**：")
        for sig in tb["signals"]:
            lines.append(f"  - {sig}")

    lines.append("")
    lines.append("## 四、天干地支刑、害、克、破、冲、合全矩阵（三层穿透）")
    for layer_key, layer_title in [
        ("natal_layer", "1. 原局四柱内部作用"),
        ("dayun_layer", "2. 当前大运介入原局新增作用"),
        ("liunian_layer", f"3. {fl['year']} {fl['pillar']}流年介入岁运原局新增作用"),
    ]:
        lines.append(f"### {layer_title}")
        layer_items = inter[layer_key]
        if not layer_items:
            lines.append("- （无新增显著冲合刑害关系或该层未启用）")
        else:
            for it in layer_items:
                lines.append(f"- [{it['category']}] {it['label']}")

    lines.append("")
    lines.append("## 五、神煞与空亡映射（须结合五行喜忌同参）")
    lines.append(
        f"- **年柱旬空**：{ss['xunkong']['year_xunkong']} | **日柱旬空**：{ss['xunkong']['day_xunkong']} | **落空提示**：{'；'.join(ss['xunkong']['hits']) or '原局他支未落空亡'}"
    )
    for item in ss["items"]:
        act = f"（岁运引动：{'、'.join(item['activations'])}）" if item["activations"] else ""
        lines.append(f"- **{item['name']}** @ {item['position_label']}{item['pillar']}：{item['basis']}{act}")

    lines.append("")
    lines.append(f"## 六、大运序列与 {fl['year']} {fl['pillar']}年专项聚焦")
    if dy["available"]:
        lines.append(
            f"- **大运顺逆**：{dy['direction']} | {dy.get('start_offset') or dy.get('start_note', '')}"
        )
        cur = dy.get("current_dayun")
        if cur:
            lines.append(
                f"- **当前所在大运**：**{cur['pillar']}**（{cur['start_year']}-{cur['end_year']}，约 {cur['start_age']}-{cur['end_age']} 岁，天干{cur['stem_ten_god']}，日主临{cur['longevity_on_day_stem']}，纳音{cur['nayin']}）"
            )
        elif dy.get("childhood_limit_note"):
            lines.append(f"- **当前阶段**：{dy['childhood_limit_note']}")
        lines.append("")
        lines.append("| 步数 | 大运干支 | 天干十神 | 日主长生 | 纳音 | 起止年龄 | 起止年份 |")
        lines.append("|---|---|---|---|---|---|---|")
        for d in dy["pillars"]:
            yr_range = f"{d['start_year']}-{d['end_year']}" if d["start_year"] else "-"
            lines.append(
                f"| 第{d['index']}步 | **{d['pillar']}** | {d['stem_ten_god']} | {d['longevity_on_day_stem']} | {d['nayin']} | {d['start_age']}-{d['end_age']}岁 | {yr_range} |"
            )
    else:
        lines.append(f"- {dy['reason']}")

    lines.append("")
    lines.append(f"### 重点流年：{fl['year']} **{fl['pillar']}** 年（{fl['nayin']}）")
    lines.append(
        f"- 天干 **{fl['stem']}**（{fl['stem_ten_god']}），地支 **{fl['branch']}** 藏 "
        + "、".join(f"{h['stem']}({h['ten_god']})" for h in fl["hidden_stems"])
        + f"；日主于流年支临【{fl['longevity_on_day_stem']}】，流年自坐【{fl['sitting_longevity']}】。"
    )
    lines.append("- **近六年流年承接序列**：" + " → ".join(
        f"{'**' if y['is_focus'] else ''}{y['year']}{y['pillar']}({y['stem_ten_god']}/{y['longevity_on_day_stem']}){'**' if y['is_focus'] else ''}"
        for y in fl["surrounding_liunian"]
    ))

    return "\n".join(lines) + "\n"


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="中国传统八字确定性排盘与全维结构扫描引擎")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--solar", help="公历出生时间，如 '1995-08-16 14:35'")
    group.add_argument("--lunar", help="农历出生时间，如 '1995-07-21 14:35'")
    group.add_argument("--pillars", help="直接输入四柱干支，如 '乙亥 甲申 己卯 辛未'")

    parser.add_argument("--leap", action="store_true", help="农历输入时标记当月为闰月")
    parser.add_argument("--gender", choices=["male", "female"], help="性别：male(乾造) / female(坤造)")
    parser.add_argument("--city", help="出生地城市名称（用于真太阳时校正）")
    parser.add_argument("--longitude", type=float, help="出生地东经度数（优先于 --city）")
    parser.add_argument("--sect", type=int, choices=[1, 2], default=2, help="子时口径：2=晚子时不换日柱(默认)，1=23:00换次日日柱")
    parser.add_argument("--target-year", type=int, default=None, help="重点推演的目标流年公历年份（默认取当前年份）")
    parser.add_argument("--start-age", type=int, default=None, help="仅 --pillars 模式下可选：手动指定起运岁数")
    parser.add_argument("--question", default=None, help="求测者重点关注的问题")
    parser.add_argument("--out", help="输出结构化 JSON 文件路径")
    parser.add_argument("--md", help="输出可读 Markdown 报告文件路径")
    return parser


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = build_arg_parser()
    args = parser.parse_args(argv)

    dossier = generate_bazi_dossier(
        solar=args.solar,
        lunar=args.lunar,
        leap=args.leap,
        pillars=args.pillars,
        gender=args.gender,
        city=args.city,
        longitude=args.longitude,
        sect=args.sect,
        target_year=args.target_year,
        start_age=args.start_age,
        question=args.question,
    )
    md_text = render_dossier_markdown(dossier)

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(dossier, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.md:
        md_path = Path(args.md)
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(md_text, encoding="utf-8")
    if not args.out and not args.md:
        print(md_text)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
