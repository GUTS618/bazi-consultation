import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Event, Timer
from time import monotonic

import pytest

from core.council import run_codex_with_schema
from core.protocol import EngineRegistry


@pytest.mark.parametrize("year",[1900,2100])
def test_end_years_consistent_across_charts(year):
    data = EngineRegistry().get("cross").compute(
        solar=f"{year}-06-15 12:00", latitude=39.9, longitude=116.4, gender="female",
        target_year=year).chart_data
    assert data["alignment"]["year"] == year
    assert data["charts"]["astrology"]["utc"] == data["input"]["utc"]
    assert data["charts"]["ziwei"]["input"]["utc"] == data["input"]["utc"]


def test_concurrent_inputs_isolated():
    engine=EngineRegistry().get("cross")
    def compute(n):
        return engine.compute(solar="2000-01-01 12:00", gender="male", target_year=2026,
                              latitude=35.68 if n%2 else 39.9, longitude=139.69 if n%2 else 116.4,
                              question=f"虚拟问题 {n}").chart_data
    with ThreadPoolExecutor(4) as pool:
        for n,result in enumerate(pool.map(compute, range(12))):
            assert result["input"]["zone"]==("Asia/Tokyo" if n%2 else "Asia/Shanghai")
            for chart in result["charts"].values():
                assert chart["input"]["question"]==f"虚拟问题 {n}"


def test_cancel_model_tree(tmp_path):
    import os
    if os.name=="nt":
        script=tmp_path/"sleeper.cmd"
        script.write_text(f'@echo off\n"{sys.executable}" -c "import time; time.sleep(40)"\n',
                          encoding="utf-8")
    else:
        script=tmp_path/"sleeper"
        script.write_text("#!/bin/sh\nsleep 40 &\nwait\n",encoding="utf-8")
        script.chmod(0o700)
    cancelled = Event()
    timer = Timer(.3, cancelled.set)
    start = monotonic()
    timer.start()
    try:
        with pytest.raises(RuntimeError,match="取消"):
            run_codex_with_schema("虚拟",{},tmp_path/"result.json",timeout=6,
                                  codex_bin=str(script),cancelled=cancelled)
    finally:
        timer.cancel()
    assert monotonic()-start < 5
    assert not (tmp_path/"result.json").exists()


def test_adapter_messages_never_echo_inputs():
    from interfaces.chart_input import compute_chart, ChartInputError
    engine = EngineRegistry().get("astrology")
    args = {"solar":"2000-01-01 12:00", "latitude":43.8, "longitude":87.6}
    with pytest.raises(ChartInputError,match="Asia/Urumqi"):
        compute_chart(engine, args)
    with pytest.raises(ChartInputError,match="IANA") as caught:
        compute_chart(engine, dict(args,zone="Mars/private"))
    assert "private" not in str(caught.value)
    with pytest.raises(ChartInputError) as caught:
        compute_chart(engine, dict(args,solar="not-valid:private"))
    assert "private" not in str(caught.value)


def test_report_details_escape_inputs_and_coordinate_icons():
    from core.html_report import render_html
    from core.pixel_assets import icon
    packet = EngineRegistry().get("bazi").compute(solar="2000-01-01 12:00",
                                                 gender="female",city="北京",target_year=2026)
    data = packet.chart_data
    data["shensha"]["items"][0]["basis"] = "<img src=x>"
    html = render_html("bazi", data)
    assert icon("sprout") + "日主十二长生" in html and icon("scroll") + "神煞" in html
    assert "天乙贵人" in html and "&lt;img src=x&gt;" in html and "<img src=x>" not in html


def test_workshop_has_cancel_and_timezone_assistance():
    from interfaces.workshop import home
    document = home()
    assert "AbortController" in document and "取消会诊" in document
    assert "zone-options" in document
