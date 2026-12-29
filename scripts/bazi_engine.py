# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "lunar-python>=1.4.0",
#     "tzdata>=2025.2",
#     "timezonefinder-data==4.2026.6",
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

from scripts.solar_time import compute_true_solar_time
from engines.bazi.chart import *  # noqa: F401,F403,E402 - legacy public exports
from engines.bazi.chart import (  # noqa: F401,E402
    _SILING_TABLE, _compute_wuxing_distribution, _estimate_siling,
    _parse_datetime_str, _parse_lunar_parts, _pillars_from_eight_char, _year_ganzhi,
)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="中国传统八字确定性排盘与全维结构扫描引擎")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--solar", help="公历出生时间，如 '1995-08-16 14:35'")
    group.add_argument("--lunar", help="农历出生时间，如 '1995-07-21 14:35'")
    group.add_argument("--pillars", help="直接输入四柱干支，如 '乙亥 甲申 己卯 辛未'")

    parser.add_argument("--leap", action="store_true", help="农历输入时标记当月为闰月")
    parser.add_argument("--gender", choices=["male", "female"], help="性别：male(乾造) / female(坤造)")
    parser.add_argument("--city", help="出生地城市名称（用于真太阳时校正）")
    parser.add_argument("--latitude", type=float, help="纬度，北正南负")
    parser.add_argument("--zone", help="当地 IANA 时区，省略时按经纬度自动匹配")
    parser.add_argument("--fold", type=int, choices=(0, 1), help="重复时间第一次或第二次")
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
        latitude=args.latitude, zone=args.zone, fold=args.fold,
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
