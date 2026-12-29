# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "lunar-python>=1.4.0",
#     "jsonschema>=4.22.0",
# ]
# ///
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import jsonschema

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.bazi_engine import generate_bazi_dossier, render_dossier_markdown  # noqa: E402

SCHEMAS_DIR = ROOT_DIR / "schemas"
REFERENCES_DIR = ROOT_DIR / "references"


def _default_codex_bin() -> str:
    if os.name == "nt":
        appdata = os.environ.get("APPDATA")
        if appdata:
            candidate = Path(appdata) / "npm" / "codex.cmd"
            if candidate.exists():
                return str(candidate)
        return shutil.which("codex.cmd") or shutil.which("codex") or "codex.cmd"
    return shutil.which("codex") or "codex"


def resolve_codex_bin(explicit_bin: str | None = None) -> str:
    if explicit_bin:
        return explicit_bin
    if os.name == "nt":
        appdata = os.environ.get("APPDATA")
        if appdata:
            candidate = Path(appdata) / "npm" / "codex.cmd"
            if candidate.exists():
                return str(candidate)
        found = shutil.which("codex.cmd") or shutil.which("codex")
    else:
        found = shutil.which("codex")
    if found:
        return found
    raise FileNotFoundError(
        "未找到 codex CLI，请确认已全局安装 @openai/codex 并加入 PATH，或通过 --codex-bin 指定路径。"
    )


def build_codex_exec_command(
    schema_path: Path,
    output_path: Path,
    codex_bin: str | None = None,
    workdir: Path | None = None,
) -> list[str]:
    resolved_bin = codex_bin or _default_codex_bin()
    cmd = [
        resolved_bin,
        "exec",
        "--skip-git-repo-check",
        "-s",
        "read-only",
        "--ephemeral",
        "--color",
        "never",
        "-c",
        "mcp_servers={}",
    ]
    if workdir is not None:
        cmd.extend(["-C", str(workdir)])
    cmd.extend([
        "--output-schema",
        str(schema_path),
        "-o",
        str(output_path),
        "-",
    ])
    return cmd


def _kill_process_tree(pid: int) -> None:
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(pid)],
            capture_output=True,
            check=False,
        )
    else:
        try:
            os.kill(pid, 9)
        except OSError:
            pass


def _load_and_validate_json(json_path: Path, schema_name: str) -> dict:
    schema = json.loads((SCHEMAS_DIR / schema_name).read_text(encoding="utf-8"))
    data = json.loads(json_path.read_text(encoding="utf-8"))
    jsonschema.validate(instance=data, schema=schema)
    return data


def _read_references_bundle() -> str:
    c1 = (REFERENCES_DIR / "classical_framework.md").read_text(encoding="utf-8")
    c2 = (REFERENCES_DIR / "tomb_longevity_shensha.md").read_text(encoding="utf-8")
    return f"{c1}\n\n---\n\n{c2}"


def build_round1_prompt(chart_data: dict, chart_md: str) -> str:
    refs = _read_references_bundle()
    question = (
        chart_data.get("input", {}).get("question")
        or "全面批断命局层次、过往验盘特征、大运走势及重点流年（2026丙午年）吉凶。"
    )
    focus_year = chart_data["focus_liunian"]["year"]
    focus_pillar = chart_data["focus_liunian"]["pillar"]
    compact_counts = {
        "stem_wuxing_counts": chart_data["structure"]["stem_wuxing_counts"],
        "branch_main_wuxing_counts": chart_data["structure"]["branch_main_wuxing_counts"],
        "all_hidden_stem_wuxing_counts": chart_data["structure"]["all_hidden_stem_wuxing_counts"],
        "boundary_alternates": chart_data["boundary_alternates"],
    }
    return f"""你是一位精通中国传统子平命理的宗师级会诊专家（角色标识：`codex`）。
现在进行【双盲独立初诊】。所有排盘客观事实与典籍合参准则已完整内联在下方提示词中，**严禁调用任何终端命令、脚本或读取外部文件**，请直接进行深度命理推演并输出符合 JSON Schema 的结构化结果。

### 铁律约束
1. **零幻觉铁律**：所有四柱干支、藏干十神、十二长生、四墓库、神煞、大运与 {focus_year} {focus_pillar}流年的刑害克破冲合数据，必须 100% 以排盘档案为准，严禁自行篡改干支或漏看任何一条已标出的冲合刑害关系！
2. **拒绝片面**：八字是多维耦合的大模型。你必须同时把【四墓库开闭与入墓】【十二长生双轨根气】【《渊海子平/子平真诠》格局成败救应】【《滴天髓》气势流通与寒暖调候】【《神峰通考》病药动静真假】【《三命通会》纳音日时与神煞空亡随喜忌同参】以及【大运与 {focus_year} {focus_pillar}年动态引动】全部打通推演，严禁机械数五行个数定强弱！
3. **前事验盘锚点**：在 `verification_anchors` 中给出 2～3 条具体可验证的命主性格底色、家庭宫位象义或过往关键阶段/流年应事特征，供命主核验喜用逻辑。
4. `model_role` 固定填写 `"codex"`，全部内容使用专业清晰的简体中文。

### 求测者核心问题
{question}

---

### 一、确定性排盘全息档案
{chart_md}

### 二、五行分布统计与临界补充数据
`{json.dumps(compact_counts, ensure_ascii=False)}`

---

### 三、五维命理典籍合参规范
{refs}
"""


def build_round2_prompt(
    chart_data: dict,
    chart_md: str,
    gemini_r1: dict,
    codex_r1: dict,
    comparison: dict,
) -> str:
    refs = _read_references_bundle()
    disagreements_str = (
        "\n".join(f"- {d}" for d in comparison["disagreements"])
        or "- 用户指定强制深度交叉挑刺复核"
    )
    return f"""你正在参与【第二轮双模型命理交叉质询与终审攻防】。
所有排盘客观事实、双方首轮初诊结论与典籍准则均已完整内联在下方提示词中，**严禁调用任何终端命令、脚本或读取外部文件**，请直接完成交叉质询与自省修正并输出符合 JSON Schema 的结果。

### 核心分歧焦点
{disagreements_str}

### 交叉挑刺任务要求
1. **严苛挑刺对方（`critique_of_peer`）**：对照确定性排盘中的四墓库、十二长生双轨、神煞空亡、原局×大运×流年刑害克破冲合全矩阵，以及《子平》《滴天髓》《神峰通考》《三命通会》四大典籍，严格审视 `gemini` 初诊是否存在片面之处（如漏看穿害暗合、错判从势真假、忽略寒暖调候急务、错判墓库开闭、把忌神当药神等）；若对方某处论据确实更周密，请客观承认。
2. **深度自省修正（`self_reflection_and_corrections`）**：重审你自己的首轮初诊（`codex_round1`）是否有遗漏或偏颇。若有疏漏请坦诚订正；若维持原判请给出压倒性的干支与古籍依据。

---

### 一、确定性排盘档案
{chart_md}

### 二、另一模型首轮初诊（`gemini_round1.json`）
```json
{json.dumps(gemini_r1, ensure_ascii=False, indent=2)}
```

### 三、你方首轮初诊（`codex_round1.json`）
```json
{json.dumps(codex_r1, ensure_ascii=False, indent=2)}
```

### 四、典籍合参基准
{refs}
"""


def run_codex_with_schema(
    prompt: str,
    schema_name: str,
    output_path: Path,
    timeout: int = 180,
    codex_bin: str | None = None,
    workdir: Path | None = None,
) -> dict:
    resolved_bin = resolve_codex_bin(codex_bin)
    schema_path = SCHEMAS_DIR / schema_name
    output_path.parent.mkdir(parents=True, exist_ok=True)
    eff_workdir = workdir or output_path.parent
    cmd = build_codex_exec_command(
        schema_path, output_path, codex_bin=resolved_bin, workdir=eff_workdir
    )

    prompt_file = output_path.with_suffix(".prompt.md")
    log_file = output_path.with_suffix(".run.log")
    prompt_file.write_text(prompt, encoding="utf-8")

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"

    with (
        prompt_file.open("r", encoding="utf-8") as stdin_fh,
        log_file.open("w", encoding="utf-8") as log_fh,
    ):
        proc = subprocess.Popen(
            cmd,
            stdin=stdin_fh,
            stdout=log_fh,
            stderr=subprocess.STDOUT,
            cwd=str(eff_workdir),
            env=env,
        )
        try:
            returncode = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired as exc:
            _kill_process_tree(proc.pid)
            proc.wait(timeout=5)
            log_fh.flush()
            tail = log_file.read_text(encoding="utf-8", errors="replace")[-1500:]
            err_payload = {
                "error": "timeout",
                "message": f"调用 codex.cmd 超时（>{timeout} 秒），已强制终止进程树。",
                "log_tail": tail,
            }
            output_path.with_suffix(".error.json").write_text(
                json.dumps(err_payload, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            raise RuntimeError(err_payload["message"]) from exc

    log_tail = log_file.read_text(encoding="utf-8", errors="replace")[-1500:]
    if returncode != 0 or not output_path.exists():
        err_payload = {
            "error": "codex_exec_failed",
            "returncode": returncode,
            "log_tail": log_tail,
        }
        output_path.with_suffix(".error.json").write_text(
            json.dumps(err_payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        raise RuntimeError(
            f"codex.cmd 执行失败（退出码 {returncode}）：{log_tail[-500:].strip()}"
        )

    return _load_and_validate_json(output_path, schema_name)


def compare_round1_diagnoses(session_dir: Path, force_round2: bool = False) -> dict:
    gemini_path = session_dir / "gemini_round1.json"
    codex_path = session_dir / "codex_round1.json"

    if not gemini_path.exists():
        raise RuntimeError(
            "防偷看门禁拦截：尚未发现 gemini_round1.json，主模型必须先独立完成初诊落盘后再执行 compare！"
        )
    if not codex_path.exists():
        raise RuntimeError(
            "尚未发现 codex_round1.json，请确认 Codex 首轮初诊已完成。"
        )

    g = _load_and_validate_json(gemini_path, "round1_diagnosis.schema.json")
    c = _load_and_validate_json(codex_path, "round1_diagnosis.schema.json")

    if g["model_role"].strip().lower() == "codex":
        raise RuntimeError(
            "防偷看/防冒充拦截：gemini_round1.json 的 model_role 不得为 'codex'！"
        )
    if c["model_role"].strip().lower() != "codex":
        raise RuntimeError(
            f"codex_round1.json 的 model_role 须为 'codex'，当前为 '{c['model_role']}'。"
        )
    for label, diag in (("Gemini", g), ("Codex", c)):
        if not diag["favorable_wuxing"] or not diag["unfavorable_wuxing"] or not diag["verification_anchors"]:
            raise RuntimeError(
                f"{label} 初诊结果存在空数组（favorable_wuxing / unfavorable_wuxing / verification_anchors 均不可为空）。"
            )
        if set(diag["favorable_wuxing"]) & set(diag["unfavorable_wuxing"]):
            raise RuntimeError(
                f"{label} 初诊结果中喜用神与忌神五行自相重叠：{diag['favorable_wuxing']} vs {diag['unfavorable_wuxing']}"
            )

    disagreements: list[str] = []

    if (
        g["pattern_category"].strip() != c["pattern_category"].strip()
        or g["pattern_status"] != c["pattern_status"]
    ):
        disagreements.append(
            f"【格局定性分歧】Gemini 判为「{g['pattern_category']}（{g['pattern_status']}）」，"
            f"Codex 判为「{c['pattern_category']}（{c['pattern_status']}）」。"
        )

    g_fav, c_fav = set(g["favorable_wuxing"]), set(c["favorable_wuxing"])
    g_unfav, c_unfav = set(g["unfavorable_wuxing"]), set(c["unfavorable_wuxing"])
    cross_conflict = (g_fav & c_unfav) | (c_fav & g_unfav)
    if cross_conflict:
        disagreements.append(
            f"【喜忌颠倒冲突】五行 {sorted(cross_conflict)} 在一方被定为喜用神，在另一方被定为忌神！"
            f"（Gemini 喜{g['favorable_wuxing']}/忌{g['unfavorable_wuxing']} vs Codex 喜{c['favorable_wuxing']}/忌{c['unfavorable_wuxing']}）"
        )
    else:
        if g_fav != c_fav:
            disagreements.append(
                f"【喜用取法差异】Gemini 喜用 {g['favorable_wuxing']}，Codex 喜用 {c['favorable_wuxing']}。"
            )
        if g_unfav != c_unfav:
            disagreements.append(
                f"【忌神(病神)分歧】Gemini 忌神 {g['unfavorable_wuxing']}，Codex 忌神 {c['unfavorable_wuxing']}。"
            )

    if g["tomb_verdict"] != c["tomb_verdict"]:
        disagreements.append(
            f"【四墓库定性分歧】Gemini 判为「{g['tomb_verdict']}」，Codex 判为「{c['tomb_verdict']}」。"
        )

    if g["luck_2026_rating"] != c["luck_2026_rating"]:
        disagreements.append(
            f"【重点流年吉凶分歧】Gemini 定级「{g['luck_2026_rating']}」，Codex 定级「{c['luck_2026_rating']}」。"
        )

    result = {
        "needs_round2": bool(disagreements) or force_round2,
        "forced": force_round2,
        "disagreement_count": len(disagreements),
        "disagreements": disagreements,
        "gemini_headline": {
            "pattern": f"{g['pattern_category']}({g['pattern_status']})",
            "favorable": g["favorable_wuxing"],
            "unfavorable": g["unfavorable_wuxing"],
            "tomb_verdict": g["tomb_verdict"],
            "luck_2026_rating": g["luck_2026_rating"],
        },
        "codex_headline": {
            "pattern": f"{c['pattern_category']}({c['pattern_status']})",
            "favorable": c["favorable_wuxing"],
            "unfavorable": c["unfavorable_wuxing"],
            "tomb_verdict": c["tomb_verdict"],
            "luck_2026_rating": c["luck_2026_rating"],
        },
    }

    (session_dir / "comparison.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return result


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
    p_init.add_argument("--longitude", type=float, help="出生地东经")
    p_init.add_argument("--sect", type=int, choices=[1, 2], default=2, help="早晚子时口径")
    p_init.add_argument("--target-year", type=int, default=None, help="重点流年年份")
    p_init.add_argument("--start-age", type=int, default=None, help="四柱直输起运岁数")
    p_init.add_argument("--question", default=None, help="求测问题")

    p_r1 = sub.add_parser("round1", help="调用 Codex 执行第一轮双盲独立初诊")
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

    args = build_cli().parse_args(argv)
    session_dir = Path(args.session).resolve()
    session_dir.mkdir(parents=True, exist_ok=True)

    if args.cmd == "init":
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
        md = render_dossier_markdown(dossier)
        (session_dir / "chart.json").write_text(
            json.dumps(dossier, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (session_dir / "chart.md").write_text(md, encoding="utf-8")
        print(f"已生成确定性排盘档案：{session_dir / 'chart.json'} 与 {session_dir / 'chart.md'}")
        return 0

    if args.cmd == "round1":
        chart_data = json.loads((session_dir / "chart.json").read_text(encoding="utf-8"))
        chart_md = (session_dir / "chart.md").read_text(encoding="utf-8")
        prompt = build_round1_prompt(chart_data, chart_md)
        out_path = session_dir / "codex_round1.json"
        run_codex_with_schema(
            prompt=prompt,
            schema_name="round1_diagnosis.schema.json",
            output_path=out_path,
            timeout=args.timeout,
            codex_bin=args.codex_bin,
            workdir=session_dir,
        )
        print(f"Codex 首轮独立盲测已完成并校验通过：{out_path}")
        return 0

    if args.cmd == "compare":
        comp = compare_round1_diagnoses(session_dir, force_round2=args.force_round2)
        print(json.dumps(comp, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "round2":
        comp_path = session_dir / "comparison.json"
        comp = (
            json.loads(comp_path.read_text(encoding="utf-8"))
            if comp_path.exists()
            else compare_round1_diagnoses(session_dir, force_round2=True)
        )
        chart_data = json.loads((session_dir / "chart.json").read_text(encoding="utf-8"))
        chart_md = (session_dir / "chart.md").read_text(encoding="utf-8")
        gemini_r1 = _load_and_validate_json(
            session_dir / "gemini_round1.json", "round1_diagnosis.schema.json"
        )
        codex_r1 = _load_and_validate_json(
            session_dir / "codex_round1.json", "round1_diagnosis.schema.json"
        )
        prompt = build_round2_prompt(chart_data, chart_md, gemini_r1, codex_r1, comp)
        out_path = session_dir / "codex_round2.json"
        run_codex_with_schema(
            prompt=prompt,
            schema_name="round2_critique.schema.json",
            output_path=out_path,
            timeout=args.timeout,
            codex_bin=args.codex_bin,
            workdir=session_dir,
        )
        print(f"Codex 二轮交叉挑刺已完成并校验通过：{out_path}")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
