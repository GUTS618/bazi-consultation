# /// script
# requires-python = ">=3.12"
# dependencies = ["lunar-python>=1.4.0", "tzdata>=2025.2", "timezonefinder-data==4.2026.6", "astronomy-engine==2.1.19", "jsonschema>=4.22.0"]
# ///
"""Unified deterministic chart entry point."""
import argparse
import json
from pathlib import Path
import sys
from zoneinfo import ZoneInfoNotFoundError

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.protocol import ChartPacket, EngineRegistry


def _birth(parser, system):
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--solar")
    source.add_argument("--lunar")
    if system == "bazi":
        source.add_argument("--pillars")
        parser.add_argument("--sect", type=int, choices=(1, 2), default=2)
        parser.add_argument("--start-age", type=int)
    parser.add_argument("--leap", action="store_true")
    parser.add_argument("--gender", required=system == "ziwei", choices=("male", "female"))
    parser.add_argument("--city")
    parser.add_argument("--latitude", type=float)
    parser.add_argument("--longitude", type=float)
    parser.add_argument("--zone", help="IANA 时区，默认按经纬度自动匹配")
    parser.add_argument("--fold", type=int, choices=(0, 1))
    parser.add_argument("--target-year", type=int)


def _sky(chart):
    chart.add_argument("--solar", required=True, help="出生地钟表时间，必须包含时分")
    chart.add_argument("--latitude", type=float, required=True)
    chart.add_argument("--longitude", type=float, required=True)
    chart.add_argument("--zone", help="IANA 时区，默认按经纬度自动匹配")
    chart.add_argument("--fold", type=int, choices=(0, 1))
    chart.add_argument("--target-year", type=int)
    chart.add_argument("--house-system", choices=("whole", "placidus"), default="whole")
    chart.add_argument("--transit-at", help="含 UTC 偏移的行运时刻，默认当前")


def _consult(system, session, mode, stage, timeout, force_round2, codex_bin):
    from core.council import Council
    if mode == "fast" and (stage in ("compare", "round2") or force_round2):
        raise ValueError("快速模式不支持双模型比较或二轮复核")
    if timeout <= 0:
        raise ValueError("超时秒数须为正数")
    engine = EngineRegistry().get(system)
    data = json.loads((session / "chart.json").read_text(encoding="utf-8"))
    expected = {"bazi": "pillars", "ziwei": "palaces", "astrology": "points",
                "tarot": "cards", "liuyao": "lines", "cross": "charts"}
    if expected[system] not in data:
        raise ValueError("所选系统与排盘文件不符")
    packet = ChartPacket(system, data["input"], data["warnings"], data,
                         (session / "chart.md").read_text(encoding="utf-8"))
    council = Council(engine, session, packet)
    options = dict(timeout=timeout, codex_bin=codex_bin)
    if stage == "compare":
        return council.compare(force_round2)
    if stage == "round1":
        return council.round1(mode=mode, **options)
    if stage == "round2":
        return council.round2(force_round2, **options)
    return council.run(mode, force_round2, **options)


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="多术数确定性排盘")
    commands = parser.add_subparsers(dest="command", required=True)
    systems = ("bazi", "ziwei", "liuyao", "astrology", "tarot", "cross")
    consult = commands.add_parser("consult")
    consult.add_argument("system", choices=systems)
    consult.add_argument("--mode", choices=("fast", "council"), default="council")
    consult.add_argument("--stage", choices=("run", "round1", "compare", "round2"), default="run")
    consult.add_argument("--session", type=Path, required=True)
    consult.add_argument("--force-round2", action="store_true")
    consult.add_argument("--timeout", type=int, default=180)
    consult.add_argument("--codex-bin")
    cross = commands.add_parser("cross")
    _sky(cross)
    cross.add_argument("--gender", required=True, choices=("male", "female"))
    cross.add_argument("--sect", type=int, choices=(1, 2), default=2)
    cross.add_argument("--question")
    cross.add_argument("--out", type=Path, required=True)
    cross.set_defaults(system="cross")
    render = commands.add_parser("render-html")
    render.add_argument("system", choices=("bazi", "ziwei", "liuyao", "astrology", "tarot", "cross"))
    render.add_argument("--session", required=True, type=Path)
    render.add_argument("--include-consult", action="store_true")
    charts = commands.add_parser("chart").add_subparsers(dest="system", required=True)
    for system in ("bazi", "ziwei", "liuyao", "astrology", "tarot"):
        chart = charts.add_parser(system)
        chart.add_argument("--out", type=Path, required=True)
        chart.add_argument("--question")
        if system == "astrology":
            _sky(chart)
        elif system == "tarot":
            from engines.tarot import SPREADS
            chart.add_argument("--spread", choices=tuple(SPREADS), default="triangle")
            chart.add_argument("--seed", type=int, help="仅限测试复现")
        elif system == "liuyao":
            chart.add_argument("--at", required=True, help="东八区起卦日期与时刻")
            cast = chart.add_mutually_exclusive_group(required=True)
            cast.add_argument("--lines", help="初至上六位 6/7/8/9")
            cast.add_argument("--numbers", nargs="+", type=int)
            cast.add_argument("--method", choices=("time", "coins"))
        else:
            _birth(chart, system)
    inputs = vars(parser.parse_args(argv))
    command = inputs.pop("command")
    if command == "consult":
        from jsonschema import ValidationError
        try:
            print(json.dumps(_consult(**inputs), ensure_ascii=False, indent=2))
        except ValidationError:
            parser.error("会诊 JSON 未通过结构校验")
        except (OSError, RuntimeError, ValueError) as exc:
            parser.error(str(exc))
        return
    if command == "render-html":
        from core.html_report import render_session
        print(render_session(**inputs))
        return
    output = inputs.pop("out")
    engine = EngineRegistry().get(inputs.pop("system"))
    try:
        packet = engine.compute(**inputs)
    except (ValueError, ZoneInfoNotFoundError, RuntimeError) as exc:
        parser.error(str(exc))
    output.mkdir(parents=True, exist_ok=True)
    for name in (("chart", "cross_chart") if packet.system == "cross" else ("chart",)):
        (output / f"{name}.json").write_text(
            json.dumps(packet.chart_data, ensure_ascii=False, indent=2), encoding="utf-8")
        (output / f"{name}.md").write_text(packet.chart_md, encoding="utf-8")
    print(f"{packet.system} 排盘完成，已生成 chart.json 和 chart.md")


if __name__ == "__main__":
    main()
