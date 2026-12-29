import pytest
from core.protocol import ChartPacket, DivinationEngine, EngineRegistry


def test_contract_and_registry():
    with pytest.raises(TypeError):
        DivinationEngine()
    registry = EngineRegistry()
    with pytest.raises(KeyError):
        registry.get("unknown")
    bazi = registry.get("bazi")
    assert isinstance(bazi, DivinationEngine)
    with pytest.raises(ValueError):
        registry.register(bazi)
    with pytest.raises(TypeError):
        registry.register(object())


def test_plugin_matches_legacy():
    from scripts.bazi_engine import generate_bazi_dossier, render_dossier_markdown
    inputs = dict(solar="2000-01-01 12:00", city="北京", gender="male", target_year=2026)
    old = generate_bazi_dossier(**inputs)
    engine = EngineRegistry().get("bazi")
    packet = engine.compute(**inputs)
    assert packet == ChartPacket("bazi", old["input"], old["warnings"], old,
                                 render_dossier_markdown(old))
    assert "滴天髓" in engine.load_references()
    assert "model_role" in engine.get_round1_schema()["required"]
    assert "critique_of_peer" in engine.get_round2_schema()["required"]
