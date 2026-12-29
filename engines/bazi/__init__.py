from __future__ import annotations

import json
from pathlib import Path

from core.protocol import ChartPacket, DivinationEngine
from .chart import generate_bazi_dossier, render_dossier_markdown

ROOT_DIR = Path(__file__).resolve().parents[2]
SCHEMAS_DIR = ROOT_DIR / "schemas"
REFERENCES_DIR = ROOT_DIR / "references"


class BaziEngine(DivinationEngine):
    system = "bazi"

    def compute(self, **inputs) -> ChartPacket:
        data = generate_bazi_dossier(**inputs)
        return ChartPacket(self.system, data["input"], data["warnings"], data,
                           render_dossier_markdown(data))

    def load_references(self) -> str:
        return _read_references_bundle()

    def get_round1_schema(self) -> dict:
        return json.loads((SCHEMAS_DIR / "round1_diagnosis.schema.json").read_text(encoding="utf-8"))

    def get_round2_schema(self) -> dict:
        return json.loads((SCHEMAS_DIR / "round2_critique.schema.json").read_text(encoding="utf-8"))

    def round1_prompt(self, packet):
        return build_round1_prompt(packet.chart_data, packet.chart_md)

    def round2_prompt(self, packet, primary, peer, comparison):
        return build_round2_prompt(packet.chart_data, packet.chart_md, primary, peer, comparison)

    def validate_round1(self, diagnosis):
        if set(diagnosis["favorable_wuxing"]) & set(diagnosis["unfavorable_wuxing"]):
            raise RuntimeError("初诊结果中喜用神与忌神五行自相重叠")

    def compare_round1(self, primary, peer, force_round2=False):
        return _compare(primary, peer, force_round2)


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


def _compare(g: dict, c: dict, force_round2: bool) -> dict:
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
    return result
