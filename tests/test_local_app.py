"""Real loopback tests for the model-free workshop."""
import http.client
import json
from threading import Thread

import pytest

BIRTH = dict(solar="2000-01-01 12:00", latitude=39.9, longitude=116.4, target_year=2026)
EAST = dict(**BIRTH, gender="female")


@pytest.fixture(scope="module")
def request_local():
    from interfaces.local_app import make_server

    with make_server(0) as server:
        assert server.server_address[0] == "127.0.0.1"
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def send(path, payload=None, **headers):
            conn = http.client.HTTPConnection(*server.server_address, timeout=15)
            try:
                data = json.dumps(payload).encode("utf-8") if payload is not None else None
                conn.request("POST" if data else "GET", path, data,
                             {"Content-Type": "application/json", **headers})
                result = conn.getresponse()
                assert result.getheader("Cache-Control") == "no-store"
                return result.status, result.read().decode("utf-8")
            finally:
                conn.close()

        try:
            yield send
        finally:
            server.shutdown()
            thread.join()


def test_local_only(request_local):
    status, page = request_local("/")
    assert status == 200 and "本地版" in page and page.count('class="choice"') == 6
    assert all(x not in page for x in ("会诊", "/consult", "Codex", "gemini", "prepare=true"))
    assert request_local("/consult", {"mode":"fast"})[0] == 404
    assert request_local("/chart/tarot?prepare=true", {})[0] == 400
    assert request_local("/chart/tarot", {}, Origin="https://example.org")[0] == 403
    assert request_local("/", Host="example.org")[0] == 403
    assert request_local("/chart/tarot", {"question":"q"*100000})[0] == 413
    assert request_local("/chart/tarot", {"mode":"council"})[0] == 422
    assert request_local("/chart/tarot", {"spread":[]})[0] == 422
    assert request_local("/sky.png/../README.md")[0] == 404
    status, text = request_local("/chart/astrology", dict(BIRTH, latitude=43.8, longitude=87.6))
    assert status == 422 and "Asia/Urumqi" in json.loads(text)["zones"]


@pytest.mark.parametrize("system,params,term", [
    ("bazi", EAST, "日主为戊土"),
    ("ziwei", EAST, "命宫在"),
    ("liuyao", dict(at="2000-01-01 12:00", lines="977777"), "第1爻"),
    ("liuyao", dict(at="2000-01-01 12:00", lines="777777"), "没有动爻"),
    ("astrology", BIRTH, "太阳在摩羯座"),
    ("tarot", dict(spread="triangle", seed=42), "圣杯骑士"),
    ("cross", EAST, "2026 年"),
])
def test_local_report(request_local, system, params, term):
    status, text = request_local(f"/chart/{system}?report=true", dict(params, question="<img src=x>"))
    assert status == 200
    result = json.loads(text)
    assert "ticket" not in result and result["chart_md"]
    html = result["report_html"]
    assert "本盘导读" in html and term in html
    assert "会诊" not in html and "<img src=x>" not in html
    assert "https://" not in html and "�" not in html and "医疗" in html


def test_guide_is_escaped():
    from core.html_report import render_html
    from core.protocol import EngineRegistry
    data = EngineRegistry().get("tarot").compute(seed=42).chart_data
    data["cards"][0]["name"] = "<script>bad()</script>"
    html = render_html("tarot", data)
    assert "本盘导读" in html and "<script>bad()" not in html
