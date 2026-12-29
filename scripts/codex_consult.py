# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "lunar-python>=1.4.0",
#     "tzdata>=2025.2",
#     "timezonefinder-data==4.2026.6",
#     "jsonschema>=4.22.0",
# ]
# ///
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from jsonschema import ValidationError

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.bazi_engine import generate_bazi_dossier, render_dossier_markdown  # noqa: E402

SCHEMAS_DIR = ROOT_DIR / "schemas"
REFERENCES_DIR = ROOT_DIR / "references"


from core.council import (  # noqa: E402,F401
    Council, _default_codex_bin, _kill_process_tree, _load_and_validate_json,
    build_codex_exec_command, resolve_codex_bin, run_codex_with_schema,
)
from core.session_files import write_chart_files  # noqa: E402
from core.protocol import ChartPacket  # noqa: E402
from engines.bazi import (  # noqa: E402,F401
    BaziEngine, _read_references_bundle, build_round1_prompt, build_round2_prompt,
)


def compare_round1_diagnoses(session_dir: Path, force_round2: bool = False) -> dict:
    return Council(BaziEngine(), session_dir).compare(force_round2)


def build_cli() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="八字双盲初诊与交叉挑刺 Codex 调度器")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="初始化会诊目录并生成确定性排盘 chart.json 与 chart.md")
    p_init.add_argument("--session", required=True, help="单次会诊会话目录路径")
    grp = p_init.add_mutually_exclusive_group(required=True)
    grp.add_argument("--solar", help="公历出生时间")
    grp.add_argument("--lunar", help="农历出生时间")
    grp.add_argument("--pillars", help="直接输入四柱干支")
    p_init.add_argument("--leap", action="store_true", help="农历闰月标记")
    p_init.add_argument("--gender", choices=["male", "female"], help="性别")
    p_init.add_argument("--city", help="出生地城市")
    p_init.add_argument("--latitude", type=float, help="纬度，北正南负")
    p_init.add_argument("--zone", help="当地 IANA 时区，省略时按经纬度自动匹配")
    p_init.add_argument("--fold", type=int, choices=(0, 1), help="重复时间第一次或第二次")
    p_init.add_argument("--longitude", type=float, help="出生地东经")
    p_init.add_argument("--sect", type=int, choices=[1, 2], default=2, help="早晚子时口径")
    p_init.add_argument("--target-year", type=int, default=None, help="重点流年年份")
    p_init.add_argument("--start-age", type=int, default=None, help="四柱直输起运岁数")
    p_init.add_argument("--question", default=None, help="求测问题")

    p_r1 = sub.add_parser("round1", help="调用 Codex 执行第一轮双盲独立初诊")
    p_r1.add_argument("--mode", choices=("fast", "council"), default="council")
    p_r1.add_argument("--session", required=True, help="会话目录路径")
    p_r1.add_argument("--timeout", type=int, default=180, help="超时秒数（默认180）")
    p_r1.add_argument("--codex-bin", default=None, help="自定义 codex.cmd 路径")

    p_cmp = sub.add_parser("compare", help="校验防偷看门禁并比对双方初诊四大核心判准")
    p_cmp.add_argument("--session", required=True, help="会话目录路径")
    p_cmp.add_argument("--force-round2", action="store_true", help="即使一致也强制标记进入第二轮交叉挑刺")

    p_r2 = sub.add_parser("round2", help="针对分歧点调用 Codex 执行第二轮交叉挑刺与自省复核")
    p_r2.add_argument("--session", required=True, help="会话目录路径")
    p_r2.add_argument("--timeout", type=int, default=180, help="超时秒数（默认180）")
    p_r2.add_argument("--codex-bin", default=None, help="自定义 codex.cmd 路径")

    return parser


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = build_cli()
    args = parser.parse_args(argv)
    session_dir = Path(args.session).resolve()
    session_dir.mkdir(parents=True, exist_ok=True)

    if args.cmd == "init":
        packet = BaziEngine().compute(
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
        try:
            write_chart_files(packet.chart_data, packet.chart_md, json_path=session_dir / "chart.json",
                              md_path=session_dir / "chart.md")
        except ValueError as exc:
            parser.error(str(exc))
        print(f"已生成确定性排盘档案：{session_dir / 'chart.json'} 与 {session_dir / 'chart.md'}")
        return 0

    try:
        return _consult(args, session_dir)
    except (ValidationError, json.JSONDecodeError, UnicodeDecodeError):
        parser.error("会诊 JSON 未通过结构校验")
    except (OSError, RuntimeError, ValueError) as exc:
        parser.error(str(exc))


def _consult(args, session_dir: Path) -> int:
    if args.cmd == "compare":
        comp = compare_round1_diagnoses(session_dir, force_round2=args.force_round2)
        print(json.dumps(comp, ensure_ascii=False, indent=2))
        return 0

    data = json.loads((session_dir / "chart.json").read_text(encoding="utf-8"))
    md = (session_dir / "chart.md").read_text(encoding="utf-8")
    packet = ChartPacket("bazi", data["input"], data["warnings"], data, md)
    council = Council(BaziEngine(), session_dir, packet)
    options = dict(timeout=args.timeout, codex_bin=args.codex_bin)
    if args.cmd == "round1":
        council.round1(mode=args.mode, **options)
        name = "codex_fast.json" if args.mode == "fast" else "codex_round1.json"
    else:
        council.round2(force_round2=True, **options)
        name = "codex_round2.json"
    print(f"Codex 会诊已完成并校验通过：{session_dir / name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
