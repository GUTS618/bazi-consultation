import os
import json
from pathlib import Path
import pytest
from scripts.codex_consult import build_codex_exec_command, compare_round1_diagnoses


def _sample_diag(role: str, fav: list[str], rating: str, pattern: str = "正官格") -> dict:
    dim = {
        "root_longevity_tomb": "根气详析",
        "ziping_pattern": "格局详析",
        "ditiansui_flow_climate": "调候流通详析",
        "shenfeng_bingyao": "病药详析",
        "sanming_nayin_shensha": "神煞纳音详析",
        "dayun_and_2026_bingwu": "丙午流年详析",
    }
    default_unfav = [wx for wx in ["水", "火"] if wx not in fav][:1]
    return {
        "model_role": role,
        "pattern_category": pattern,
        "pattern_status": "成格",
        "favorable_wuxing": fav,
        "unfavorable_wuxing": default_unfav,
        "tomb_verdict": "墓库已开得用",
        "luck_2026_rating": rating,
        "verification_anchors": ["早年学业顺遂", "逢冲之年变动"],
        "dimensions": dim,
        "overall_summary": "综合评断",
    }


def test_codex_command_uses_cmd_wrapper_and_ephemeral_readonly(tmp_path: Path):
    cmd = build_codex_exec_command(
        tmp_path / "s.json", tmp_path / "out.json", workdir=tmp_path
    )
    assert Path(cmd[0]).name == ("codex.cmd" if os.name == "nt" else "codex")
    assert "--skip-git-repo-check" in cmd
    assert "read-only" in cmd
    assert "--ephemeral" in cmd
    assert "-C" in cmd
    assert "mcp_servers={}" in cmd


def test_timeout_kills_process_tree_without_hanging(tmp_path: Path):
    import sys
    import time
    from scripts.codex_consult import run_codex_with_schema

    # 模拟一个派生子进程并长期占用管道的包装脚本，验证 timeout 能在数秒内干净终止整棵进程树
    if os.name == "nt":
        sleeper = tmp_path / "fake_codex.cmd"
        sleeper.write_text(
            f'@echo off\r\n"{sys.executable}" -c "import time; time.sleep(60)"\r\n',
            encoding="utf-8",
        )
    else:
        sleeper = tmp_path / "fake_codex"
        sleeper.write_text("#!/bin/sh\nsleep 60 &\nwait\n", encoding="utf-8")
        sleeper.chmod(0o700)
    t0 = time.monotonic()
    with pytest.raises(RuntimeError, match="超时"):
        run_codex_with_schema(
            prompt="test",
            schema_name="round1_diagnosis.schema.json",
            output_path=tmp_path / "codex_round1.json",
            timeout=2,
            codex_bin=str(sleeper),
            workdir=tmp_path,
        )
    elapsed = time.monotonic() - t0
    assert elapsed < 10.0


def test_anti_peeking_gate_blocks_compare_without_gemini_round1(tmp_path: Path):
    # Review Focus #5: 未先落盘 gemini_round1.json 时拒绝比对
    (tmp_path / "codex_round1.json").write_text(
        json.dumps(_sample_diag("codex", ["火", "木"], "小吉"), ensure_ascii=False),
        encoding="utf-8",
    )
    with pytest.raises(RuntimeError, match="gemini_round1.json"):
        compare_round1_diagnoses(tmp_path)


def test_divergence_detection_triggers_round2_on_conflicting_wuxing_or_2026(tmp_path: Path):
    (tmp_path / "codex_round1.json").write_text(
        json.dumps(_sample_diag("codex", ["火", "土"], "大吉"), ensure_ascii=False),
        encoding="utf-8",
    )
    (tmp_path / "gemini_round1.json").write_text(
        json.dumps(_sample_diag("gemini", ["金", "水"], "小凶"), ensure_ascii=False),
        encoding="utf-8",
    )
    comp = compare_round1_diagnoses(tmp_path)
    assert comp["needs_round2"] is True
    assert len(comp["disagreements"]) >= 2


def test_consensus_skips_round2_unless_forced(tmp_path: Path):
    (tmp_path / "codex_round1.json").write_text(
        json.dumps(_sample_diag("codex", ["火", "木"], "小吉"), ensure_ascii=False),
        encoding="utf-8",
    )
    (tmp_path / "gemini_round1.json").write_text(
        json.dumps(_sample_diag("gemini", ["火", "木"], "小吉"), ensure_ascii=False),
        encoding="utf-8",
    )
    comp = compare_round1_diagnoses(tmp_path)
    assert comp["needs_round2"] is False

    comp_forced = compare_round1_diagnoses(tmp_path, force_round2=True)
    assert comp_forced["needs_round2"] is True


def test_unfavorable_wuxing_divergence_and_role_guard(tmp_path: Path):
    c_diag = _sample_diag("codex", ["火"], "小吉")
    c_diag["unfavorable_wuxing"] = ["金"]
    g_diag = _sample_diag("gemini", ["火"], "小吉")
    g_diag["unfavorable_wuxing"] = ["水"]

    (tmp_path / "codex_round1.json").write_text(
        json.dumps(c_diag, ensure_ascii=False), encoding="utf-8"
    )
    (tmp_path / "gemini_round1.json").write_text(
        json.dumps(g_diag, ensure_ascii=False), encoding="utf-8"
    )
    comp = compare_round1_diagnoses(tmp_path)
    assert comp["needs_round2"] is True
    assert any("忌神" in d for d in comp["disagreements"])

    # 复制 codex_round1 冒充 gemini_round1 (model_role=="codex") 必须被拦截
    (tmp_path / "gemini_round1.json").write_text(
        json.dumps(c_diag, ensure_ascii=False), encoding="utf-8"
    )
    with pytest.raises(RuntimeError, match="model_role"):
        compare_round1_diagnoses(tmp_path)
