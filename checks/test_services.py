"""Integration suite for a host with the official MCP SDK, FastAPI and httpx."""
import asyncio
import json
import sys

import pytest
from fastapi.testclient import TestClient
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from interfaces.web_api import app

BASE = dict(solar="2000-01-01 12:00", latitude=39.9, longitude=116.4,
            target_year=2026)
CASES = {
    "bazi": (dict(**BASE, gender="male"), "pillars"),
    "ziwei": (dict(**BASE, gender="female"), "palaces"),
    "astrology": (BASE, "points"),
    "tarot": ({"spread":"choice", "seed":1}, "cards"),
    "liuyao": ({"at":"2000-01-01 12:00", "lines":"977777"}, "lines"),
    "cross": (dict(**BASE, gender="male"), "charts"),
}


def test_mcp_stdio():
    async def run():
        import os
        server = StdioServerParameters(command=sys.executable, args=["-m", "interfaces.mcp_server"],
                                      env={"PYTHONPATH": os.environ.get("PYTHONPATH", ""),
                                           "PYTHONIOENCODING":"utf-8"})
        async with stdio_client(server) as (reader, writer):
            async with ClientSession(reader, writer) as client:
                await client.initialize()
                tools = (await client.list_tools()).tools
                assert {t.name for t in tools} == set(CASES) | {"render_html"}
                for name, (inputs, key) in CASES.items():
                    response = await client.call_tool(name, inputs)
                    assert not response.isError, response.content[0].text
                    data = response.structuredContent
                    assert key in data
                    if "latitude" in inputs:
                        assert data["input"]["zone"] == "Asia/Shanghai"
                    html = await client.call_tool("render_html", {"system":name, "chart":data})
                    assert not html.isError and "<!doctype html>" in html.content[0].text
                ambiguous = dict(BASE, latitude=43.8, longitude=87.6)
                error = await client.call_tool("astrology", ambiguous)
                assert error.isError and "Asia/Urumqi" in error.content[0].text
    asyncio.run(run())


def test_web_all_charts():
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status":"ok"}
        for system, (inputs, key) in CASES.items():
            r = client.post(f"/chart/{system}", json=inputs)
            assert r.status_code == 200, r.text[:150]
            assert key in r.json()["chart_data"]
            if "latitude" in inputs:
                assert r.json()["chart_data"]["input"]["zone"] == "Asia/Shanghai"
            assert r.json()["ticket"] is None
            assert "no-store" in r.headers["cache-control"]
        ambiguous = dict(BASE, latitude=43.8, longitude=87.6, question="private data")
        error = client.post("/chart/astrology", json=ambiguous)
        assert error.status_code == 422 and "Asia/Shanghai" in error.text
        assert "private data" not in error.text
        for system, inputs in [("unknown", {}), ("tarot", {"spread":"x"}),
                               ("bazi", {"solar":"bad"}), ("liuyao", {"lines":"bad"}),
                               ("astrology", {"zone":"UTC"}), ("cross", BASE),
                               ("tarot", {"codex_bin":"private data"})]:
            r = client.post(f"/chart/{system}", json=inputs)
            assert r.status_code in (404, 422)
            assert "private data" not in r.text


def ticket(client):
    return client.post("/chart/tarot?prepare=true", json={"spread":"triangle"}).json()["ticket"]


def test_sse_gate_and_failure(monkeypatch):
    from core.council import Council
    with TestClient(app) as client:
        token = ticket(client)
        for params in ({}, {"primary":{"model_role":"codex"}}):
            r = client.post("/consult", json=dict(ticket=token, mode="council", **params))
            assert r.status_code == 422
        monkeypatch.setenv("PATH", "")
        r = client.post("/consult", json=dict(ticket=token, mode="fast"))
        assert r.status_code == 200 and "text/event-stream" in r.headers["content-type"]
        assert "event: round1" in r.text and "event: error" in r.text
        assert "event: done" not in r.text and token not in r.text
        assert client.post("/consult", json=dict(ticket=token, mode="fast")).status_code == 404


def test_council_sse_protocol(monkeypatch):
    from core.council import Council
    primary = dict(model_role="gemini", focus_position="现在", focus_element="火",
                   focus_arcana="大阿卡纳", position_evidence=["示例"], resonance="示例",
                   alternative="另一看法", verification_anchors=["核实"], overall_summary="示例")
    def invoke(self, prompt, schema, name, **options):
        peer = dict(primary, model_role="codex", focus_element="水")
        data = peer if name=="codex_round1.json" else dict(critique_of_peer="复核",
            self_reflection_and_corrections="更正", revised_evidence=["证据"], final_position_summary="总结")
        (self.session / name).write_text(json.dumps(data), encoding="utf-8")
        return data
    monkeypatch.setattr(Council,"_invoke",invoke)
    with TestClient(app) as client:
        r=client.post("/consult",json=dict(ticket=ticket(client),mode="council",primary=primary))
        assert [s for s in r.text.splitlines() if s.startswith("event:")] == [
            "event: round1","event: compare","event: round2","event: done"]
        assert "总结" in r.text


def test_pixel_home_and_download():
    with TestClient(app) as client:
        r=client.get("/")
        assert r.status_code==200 and "星罗" in r.text
        assert "default-src 'none'" in r.headers['content-security-policy']
        for system,(inputs,_) in CASES.items():
            res=client.post(f'/chart/{system}?report=true',json=inputs)
            assert res.status_code==200
            doc=res.json()['report_html']
            assert 'data:image/png' in doc and 'data:image/svg' in doc
            assert 'report_html' not in client.post(f'/chart/{system}',json=inputs).json()


def test_limit_requests_and_safe_feedback():
    with TestClient(app) as client:
        for payload in (b'{"question":"'+b'x'*130000+b'"}', iter([b'x'*70000,b'y'*70000])):
            r = client.post("/chart/bazi",content=payload,headers={"Content-Type":"application/json"})
            assert r.status_code==413 and r.headers['cache-control']=='no-store'
        assert client.post("/chart/bazi",content=b'{bad json').status_code==422
        polar = dict(BASE, latitude=70.0, longitude=20, house_system="placidus")
        r=client.post("/chart/astrology",json=polar)
        assert r.status_code==422 and "Placidus" in r.text
        invalid=dict(BASE,zone="invalid/not-a-zone", question="private")
        r=client.post("/chart/astrology",json=invalid)
        assert "IANA" in r.text and "private" not in r.text
        repeat = dict(BASE, latitude=40.71,longitude=-74,solar="2024-11-03 01:30")
        r=client.post("/chart/astrology",json=repeat)
        assert r.status_code==422 and "fold" in r.text
        assert client.post("/chart/astrology",json=dict(repeat,fold=0)).status_code==200


def test_one_winner_for_shared_ticket(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    monkeypatch.setenv("PATH","")
    with TestClient(app) as client:
        payload={"ticket":ticket(client),"mode":"fast"}
        with ThreadPoolExecutor(6) as pool:
            codes=list(pool.map(lambda _:client.post("/consult",json=payload).status_code, range(12)))
        assert codes.count(200)==1 and codes.count(404)==11


def test_mcp_hint_and_privacy():
    from interfaces.mcp_server import astrology, liuyao, tarot
    with pytest.raises(ValueError, match="Placidus") as exc:
        astrology("2000-01-01 12:00",70.0,20,house_system="placidus")
    assert "2000" not in str(exc.value)
    assert "初爻" in liuyao.__doc__ and "6" in liuyao.__doc__
    assert "celtic" in tarot.__doc__


def test_overlap_suggests_zones_without_echoing_question():
    with TestClient(app) as client:
        overlap = dict(BASE, latitude=43.8, longitude=87.6, question="private sample")
        response=client.post("/chart/astrology", json=overlap)
        assert response.status_code == 422
        assert set(response.json()["zones"]) == {"Asia/Shanghai","Asia/Urumqi"}
        assert "private sample" not in response.text
        for zone in response.json()["zones"]:
            retry = client.post("/chart/astrology", json=dict(overlap, zone=zone))
            assert retry.status_code == 200 and retry.json()["chart_data"]["input"]["zone"] == zone
