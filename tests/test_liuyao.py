from collections import Counter

import pytest

from core.protocol import EngineRegistry


def cast(**kwargs):
    return EngineRegistry().get("liuyao").compute(at="2000-01-01 12:00", **kwargs).chart_data


def test_all_64_palaces_and_hidden_relatives():
    charts = [cast(lines="".join("7" if n & (1 << i) else "8" for i in range(6)))
              for n in range(64)]
    assert len({c["original"]["name"] for c in charts}) == 64
    assert Counter(c["original"]["palace"] for c in charts) == dict.fromkeys("乾兑离震巽坎艮坤", 8)
    for c in charts:
        assert c["original"] == c["changed"]
        lines = c["lines"]
        assert abs(next(r["position"] for r in lines if r["role"] == "世") -
                   next(r["position"] for r in lines if r["role"] == "应")) == 3
        visible = {r["relative"] for r in lines}
        hidden = {r["hidden"]["relative"] for r in lines if r["hidden"]}
        assert not visible & hidden
        assert visible | hidden == set("兄弟 子孙 妻财 官鬼 父母".split())


def test_qian_to_kun_and_spirits():
    c = cast(lines="999999")
    assert c["original"]["name"] == c["mutual"]["name"] == "乾为天"
    assert c["changed"]["name"] == "坤为地"
    assert [r["pillar"] for r in c["lines"]] == "甲子 甲寅 甲辰 壬午 壬申 壬戌".split()
    assert [r["changed_pillar"] for r in c["lines"]] == "乙未 乙巳 乙卯 癸丑 癸亥 癸酉".split()
    assert [r["relative"] for r in c["lines"]] == "子孙 妻财 父母 官鬼 兄弟 父母".split()
    assert c["lines"][5]["role"] == "世" and c["lines"][2]["role"] == "应"
    assert c["day"] == "戊午" and c["month"] == "丙子" and c["void"] == "子丑"
    assert c["lines"][0]["spirit"] == "勾陈" and c["lines"][0]["void"]
    assert "申子辰" in {g["branches"] for g in c["triples"]}
    assert "冲" in c["lines"][0]["day_relation"]
    assert c["lines"][0]["season"] == "旺"


def test_single_change_meihua_and_coins():
    c = cast(lines="977777")
    assert c["changed"]["name"] == "天风姤"
    assert c["mutual"]["name"] == "乾为天"
    assert c["changed"]["seat"] == 1
    assert cast(numbers=[1, 1, 1])["values"] == [9, 7, 7, 7, 7, 7]
    assert cast(numbers=[8, 8, 6])["values"] == [8, 8, 8, 8, 8, 6]
    # 己卯年冬月廿五午时：4 + 11 + 25 = 40，40 + 7 = 47
    assert cast(method="time")["values"] == [8, 8, 7, 8, 6, 8]
    coins = cast(method="coins")
    assert len(coins["coins"]) == 6
    assert [sum(row) for row in coins["coins"]] == coins["values"]
    assert cast(lines="".join(map(str, coins["values"])))["lines"] == coins["lines"]


@pytest.mark.parametrize("kwargs", [dict(lines="778"), dict(lines="000000"),
                                    dict(numbers=[1]), dict(numbers=[1, 0]),
                                    dict(lines="777777", numbers=[1, 2])])
def test_bad_inputs(kwargs):
    with pytest.raises(ValueError):
        cast(**kwargs)


def test_progress_retreat_and_framework():
    from engines.liuyao import transition
    assert transition("寅", "卯") == "进神"
    assert transition("戌", "未") == "退神"
    assert transition("辰", "戌") is None
    engine = EngineRegistry().get("liuyao")
    assert "增删卜易" in engine.load_references()
    assert "model_role" in engine.get_round1_schema()["required"]
    assert "critique_of_peer" in engine.get_round2_schema()["required"]
