from collections import Counter

import pytest

from core.protocol import EngineRegistry


def test_full_deck():
    from engines.tarot import DECK
    assert len(DECK) == len({c["name"] for c in DECK}) == 78
    assert Counter(c["suit"] for c in DECK) == {"大阿卡纳": 22, "权杖": 14, "圣杯": 14,
                                               "宝剑": 14, "星币": 14}
    for card in DECK:
        assert card["upright"] != card["reversed"] and card["element"] in "火水风土"
        assert card["upright"].strip() and card["reversed"].strip()


@pytest.mark.parametrize("spread,count", [("triangle", 3), ("choice", 5), ("celtic", 10), ("relationship", 6)])
def test_spreads(spread, count):
    e = EngineRegistry().get("tarot")
    c = e.compute(spread=spread, seed=0)
    assert c == e.compute(spread=spread, seed=0)
    assert c != e.compute(spread=spread, seed=1)
    data = c.chart_data
    cards = data["cards"]
    assert len(cards) == len({c["name"] for c in cards}) == count
    assert len({c["position"] for c in cards}) == count
    assert all(c["weight"] > 0 and c["meaning"] == c[c["orientation"]] for c in cards)
    assert sum(data["elements"].values()) == count
    for i, a in enumerate(cards):
        for j, b in enumerate(cards):
            pair = data["resonance"][i][j]
            assert pair["same_number"] == (i != j and a["number"] == b["number"])
            assert pair["both_major"] == (i != j and a["suit"] == b["suit"] == "大阿卡纳")
    assert "复现" in c.chart_md
    assert e.compute(spread=spread).input_meta["seed"] is None


def test_secret_shuffle_and_consult(monkeypatch):
    from engines import tarot
    calls = []
    def choose(n):
        calls.append(n)
        return n - 1
    monkeypatch.setattr(tarot.secrets, "randbelow", choose)
    engine = EngineRegistry().get("tarot")
    c = engine.compute(spread="triangle")
    assert calls[:77] == list(range(78, 1, -1))
    assert calls[-3:] == [2, 2, 2]
    assert c.chart_data["cards"][0]["name"] == "愚人"
    assert "牌位" in engine.load_references()
    assert "model_role" in engine.get_round1_schema()["required"]
    assert "critique_of_peer" in engine.get_round2_schema()["required"]
    with pytest.raises(ValueError):
        engine.compute(spread="invalid")
