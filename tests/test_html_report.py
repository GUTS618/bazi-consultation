from html.parser import HTMLParser
import pytest

from core.protocol import EngineRegistry
from core.html_report import render_html
from test_cross_validate import INPUT


class Structure(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.ids = set()
        self.classes = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append(tag)
        assert tag not in ("iframe", "object", "link", "embed", "img")
        assert "src" not in attrs and not any(k.startswith("on") for k in attrs)
        self.classes.extend(attrs.get("class", "").split())
        if "id" in attrs:
            assert attrs["id"] not in self.ids
            self.ids.add(attrs["id"])


@pytest.mark.parametrize("name,params,selector,count", [
    ("bazi", INPUT, "pillar", 4),
    ("ziwei", INPUT, "palace", 12),
    ("liuyao", {"at":"2000-01-01 12:00", "lines":"977777"}, "yao", 12),
    ("astrology", {k:v for k,v in INPUT.items() if k != "gender"}, "planet", 14),
    ("tarot", {"spread":"celtic","seed":0}, "card", 10),
    ("cross", INPUT, "panel", 3),
])
def test_offline_html(name, params, selector, count):
    bad = '</script><img src=x onerror="bad()">'
    packet = EngineRegistry().get(name).compute(**params, question=bad)
    html = render_html(name, packet.chart_data, diagnoses={
        "gemini_round1": {"verification_anchors":["验盘示例"], "overall_summary": bad},
        "codex_round1": {"overall_summary":"另一观点"},
    })
    parser = Structure()
    parser.feed(html)
    assert parser.classes.count(selector) == count
    assert bad not in html and "�" not in html and "https://" not in html
    assert "验盘示例" in html and "另一观点" in html
    assert "checkbox" in html and "医疗" in html and "投资" in html
    if name in {"astrology", "cross"}:
        assert parser.classes.count("aspect") > 0
    if name == "liuyao":
        assert parser.tags.count("svg") == 2


def test_render_session_enforces_blind_gate(tmp_path):
    import json
    from core.html_report import render_session
    from test_codex_consult import _sample_diag
    packet = EngineRegistry().get("bazi").compute(**INPUT)
    (tmp_path / "chart.json").write_text(json.dumps(packet.chart_data), encoding="utf-8")
    for role in ("codex", "gemini"):
        diag = _sample_diag(role, ["火"], "小吉")
        (tmp_path / f"{role}_round1.json").write_text(json.dumps(diag), encoding="utf-8")
        if role == "codex":
            with pytest.raises(RuntimeError, match="gemini_round1"):
                render_session("bazi", tmp_path, include_consult=True)
    path = render_session("bazi", tmp_path, include_consult=True)
    assert "早年学业顺遂" in path.read_text(encoding="utf-8")
    path = render_session("bazi", tmp_path)
    assert "早年学业顺遂" not in path.read_text(encoding="utf-8")


def test_escape_external_chart_fields():
    chart = EngineRegistry().get("liuyao").compute(at="2000-01-01 12:00", lines="777777").chart_data
    chart["lines"][0]["position"] = "<img src=x>"
    assert "<img" not in render_html("liuyao", chart)
