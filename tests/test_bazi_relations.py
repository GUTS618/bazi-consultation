import pytest
from scripts.bazi_relations import (
    analyze_ganzhi_interactions,
    build_longevity_matrix,
    extract_shensha,
    scan_four_tombs,
    validate_ganzhi_pillar,
)


def test_validate_ganzhi_pillar_rejects_yin_yang_mismatch():
    assert validate_ganzhi_pillar("甲子") == ("甲", "子")
    with pytest.raises(ValueError, match="六十甲子"):
        validate_ganzhi_pillar("甲丑")


def test_yin_stem_longevity_includes_dual_track_note():
    pillars = {"year": "乙亥", "month": "壬午", "day": "乙未", "hour": "庚辰"}
    res = build_longevity_matrix("乙", pillars, dayun_pillar="己卯", liunian_pillar="丙午")
    assert res["day_stem_on_branches"]["month"]["traditional"] == "长生"
    assert "泄气" in res["day_stem_on_branches"]["month"]["ditiansui_note"]
    assert res["sitting_longevity"]["year"]["traditional"] == "死"
    assert res["dual_track_notes"]


def test_four_tombs_open_and_close_signals():
    # 辰戌冲开水火库，子丑合闭金库，申子辰/子辰水局引水库，丙午流年引动丑午害
    pillars = {"year": "壬辰", "month": "庚戌", "day": "癸丑", "hour": "壬子"}
    tombs = scan_four_tombs(pillars, day_stem="癸", liunian_pillar="丙午")
    tomb_branches = {item["branch"] for item in tombs["present_tombs"]}
    assert {"辰", "戌", "丑"} <= tomb_branches
    signals_text = " ".join(tombs["signals"])
    assert "辰戌冲" in signals_text
    assert "子丑六合" in signals_text
    assert "丑午害" in signals_text
    assert "子辰" in signals_text


def test_stem_generation_emitted_in_interactions():
    pillars = {"year": "甲寅", "month": "丙午", "day": "戊戌", "hour": "庚申"}
    rel = analyze_ganzhi_interactions(pillars)
    natal_text = " ".join(item["label"] for item in rel["natal_layer"])
    assert "甲木生丙火" in natal_text
    assert "丙火生戊土" in natal_text


def test_bingwu_2026_simultaneous_multi_relations_not_dropped():
    # Review Focus #4: 原局含子、丑、未、寅，大运丁卯，流年丙午
    # 须同时检出子午冲、丑午害、午未六合、卯午破、寅午半合火，绝不短路遗漏
    pillars = {"year": "甲子", "month": "丁丑", "day": "己未", "hour": "丙寅"}
    rel = analyze_ganzhi_interactions(pillars, dayun_pillar="丁卯", liunian_pillar="丙午")
    liunian_text = " ".join(item["label"] for item in rel["liunian_layer"])
    for expected in ["子午冲", "丑午害", "午未六合", "卯午破", "寅午半合火"]:
        assert expected in liunian_text


def test_sanhe_sanhui_sanxing_zixing_and_stem_clash_combo():
    pillars = {"year": "甲寅", "month": "庚午", "day": "丙戌", "hour": "壬午"}
    rel = analyze_ganzhi_interactions(pillars, dayun_pillar="己巳", liunian_pillar="丙申")
    natal_text = " ".join(item["label"] for item in rel["natal_layer"])
    assert "寅午戌三合火局" in natal_text
    assert "午午自刑" in natal_text
    assert "甲庚冲" in natal_text
    assert "丙壬冲" in natal_text
    liunian_text = " ".join(item["label"] for item in rel["liunian_layer"])
    assert "寅巳申三刑" in liunian_text


def test_shensha_extraction_and_activation():
    # 甲申 辛未 庚戌 戊寅: 庚戌魁罡日、庚见未天乙贵人、庚禄在申、申见寅驿马、甲戊庚三奇、庚戌日甲辰旬空寅卯
    pillars = {"year": "甲申", "month": "辛未", "day": "庚戌", "hour": "戊寅"}
    ss = extract_shensha(pillars, dayun_pillar="壬申", liunian_pillar="丙午")
    all_names = {item["name"] for item in ss["items"]}
    assert {"魁罡", "驿马", "禄神", "天乙贵人", "三奇贵人"} <= all_names
    assert ss["xunkong"]["day_xunkong"] == "寅卯"
