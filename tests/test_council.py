import json
import pytest

from core.council import Council
from core.protocol import EngineRegistry
from test_codex_consult import _sample_diag


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


@pytest.fixture
def council(tmp_path):
    engine = EngineRegistry().get("bazi")
    packet = engine.compute(solar="2000-01-01 12:00", city="北京")
    return Council(engine, tmp_path, packet)


def test_gate_before_codex(council, tmp_path):
    with pytest.raises(RuntimeError, match="gemini_round1"):
        council.round1()
    diag = _sample_diag("gemini", ["火"], "小吉")
    for field, invalid in [("model_role", " "), ("model_role", "codex"),
                           ("verification_anchors", []), ("overall_summary", " "),
                           ("unfavorable_wuxing", ["火"])]:
        write(tmp_path / "gemini_round1.json", {**diag, field: invalid})
        with pytest.raises(RuntimeError):
            council.round1()


def test_fast_and_blind(council, tmp_path, monkeypatch):
    calls = []

    def invoke(*, prompt, output_path, **kwargs):
        calls.append(prompt)
        result = _sample_diag("codex", ["火"], "小吉")
        write(output_path, result)
        return result

    monkeypatch.setattr("core.council.run_codex_with_schema", invoke)
    assert council.run(mode="fast")["model_role"] == "codex"
    assert not (tmp_path / "codex_round1.json").exists()
    diag = _sample_diag("gemini", ["水"], "小凶")
    diag["overall_summary"] = "私密初诊"
    write(tmp_path / "gemini_round1.json", diag)
    council.round1()
    assert "私密初诊" not in calls[-1] and "心理" in calls[-1]
    assert council.compare()["needs_round2"]
    council.round2()
    assert "私密初诊" in calls[-1]
    write(tmp_path / "gemini_round1.json", {**diag, "model_role": "codex"})
    with pytest.raises(RuntimeError, match="model_role"):
        council.round2()
    assert len(calls) == 3


def test_failed_call_leaves_only_safe_error(council, tmp_path, monkeypatch):
    def fail(**kwargs):
        raise RuntimeError("私密初诊")
    monkeypatch.setattr("core.council.run_codex_with_schema", fail)
    with pytest.raises(RuntimeError):
        council.run(mode="fast")
    error = (tmp_path / "codex_fast.error.json").read_text(encoding="utf-8")
    assert "私密初诊" not in error
    assert not (tmp_path / "codex_fast.json").exists()


def test_primary_role_must_be_independent(council, tmp_path):
    write(tmp_path / "gemini_round1.json", _sample_diag("unknown", ["火"], "小吉"))
    with pytest.raises(RuntimeError, match="model_role"):
        council.round1(codex_bin="unreachable")


def test_consensus_only_runs_one_round(council, tmp_path, monkeypatch):
    diag = _sample_diag("gemini", ["火"], "小吉")
    write(tmp_path / "gemini_round1.json", diag)
    calls = []

    def invoke(**options):
        calls.append(options["output_path"].name)
        return {**diag, "model_role": "codex"}

    monkeypatch.setattr("core.council.run_codex_with_schema", invoke)
    result = council.run()
    assert result["round2"] is None
    assert result["comparison"]["needs_round2"] is False
    assert calls == ["codex_round1.json"]


@pytest.mark.parametrize("name", ["codex_fast", "codex_round1"])
def test_failed_retry_never_publishes_previous_result(council, tmp_path, name, monkeypatch):
    write(tmp_path / f"{name}.json", _sample_diag("codex", ["水"], "小吉"))
    if name == "codex_round1":
        write(tmp_path / "gemini_round1.json", _sample_diag("gemini", ["火"], "小吉"))

    def fail(**options):
        raise RuntimeError("模拟中断")

    monkeypatch.setattr("core.council.run_codex_with_schema", fail)
    with pytest.raises(RuntimeError, match="中断"):
        council.round1(mode="fast" if name == "codex_fast" else "council")
    assert (tmp_path / f"{name}.json").exists()
    with pytest.raises(RuntimeError, match="上次调用失败"):
        council.read_results()
    if name == "codex_round1":
        with pytest.raises(RuntimeError, match="上次调用失败"):
            council.compare()
