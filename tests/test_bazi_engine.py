import pytest
from scripts.bazi_engine import generate_bazi_dossier, render_dossier_markdown


def test_solar_chart_with_dayun_and_2026_bingwu():
    dossier = generate_bazi_dossier(
        solar="1995-08-16 14:35", gender="male", city="北京", target_year=2026
    )
    assert dossier["pillars"]["year"] == "乙亥"
    assert dossier["pillars"]["month"] == "甲申"
    assert dossier["focus_liunian"]["year"] == 2026
    assert dossier["focus_liunian"]["pillar"] == "丙午"
    assert len(dossier["dayun"]["pillars"]) == 10
    md = render_dossier_markdown(dossier)
    assert "丙午" in md and "四墓库" in md and "十二长生" in md


def test_lunar_leap_month_valid_and_invalid():
    # Review Focus #2: 2023年有闰二月(含闰二月廿九)及二月三十，无闰三月
    valid = generate_bazi_dossier(lunar="2023-02-15 10:00", leap=True, gender="female")
    assert valid["pillars"]["year"] == "癸卯"
    valid_30 = generate_bazi_dossier(lunar="2023-02-30 10:00", leap=False, gender="female")
    assert valid_30["pillars"]["year"] == "癸卯"
    valid_leap_29 = generate_bazi_dossier(lunar="2023-02-29 10:00", leap=True, gender="female")
    assert valid_leap_29["pillars"]["year"] == "癸卯"
    with pytest.raises(ValueError, match="闰"):
        generate_bazi_dossier(lunar="2023-03-15 10:00", leap=True, gender="female")


def test_zi_transition_boundary_subwindows_produce_distinct_alternates():
    # 22:57 亥末临子与 00:05 早子初均须给出真正跨时辰/跨口径的备选四柱而非原样重复
    r_hai_end = generate_bazi_dossier(solar="2024-02-04 00:15", city="成都", gender="male", sect=2)
    alt_hai = r_hai_end["boundary_alternates"]["alternate_sect_pillars"]
    assert alt_hai is not None
    assert (alt_hai["day"], alt_hai["hour"]) != (r_hai_end["pillars"]["day"], r_hai_end["pillars"]["hour"])

    r_early_zi = generate_bazi_dossier(solar="2024-02-04 00:19", longitude=120.0, gender="male", sect=2)
    alt_ez = r_early_zi["boundary_alternates"]["alternate_sect_pillars"]
    assert alt_ez is not None
    assert (alt_ez["day"], alt_ez["hour"]) != (r_early_zi["pillars"]["day"], r_early_zi["pillars"]["hour"])


def test_date_only_solar_emits_assumed_noon_warning():
    res = generate_bazi_dossier(solar="1995-08-16", gender="male")
    assert any("未提供具体出生时辰" in w for w in res["warnings"])


def test_pillars_input_validation_and_missing_gender():
    # Review Focus #3: 甲丑阴阳错配报错；合法四柱缺性别仍正常产出原局与丙午流年关系
    with pytest.raises(ValueError, match="六十甲子"):
        generate_bazi_dossier(pillars="甲丑 丙寅 戊戌 癸亥")
    res = generate_bazi_dossier(pillars="甲辰 丙寅 戊戌 癸丑", target_year=2026)
    assert res["dayun"]["available"] is False
    assert res["focus_liunian"]["pillar"] == "丙午"
    assert res["tombs"]["present_tombs"]


def test_zi_transition_includes_alternate_sect_pillars():
    # Review Focus #1 延续: 2024-02-04 00:35 在成都真太阳时为 2024-02-03 23:17 晚子时
    res = generate_bazi_dossier(
        solar="2024-02-04 00:35", city="成都", gender="male", sect=2
    )
    alt = res["boundary_alternates"]["alternate_sect_pillars"]
    assert alt is not None
    assert alt["day"] != res["pillars"]["day"]
