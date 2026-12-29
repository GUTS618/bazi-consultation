from pathlib import Path
from base64 import b64decode
import pytest
from xml.etree import ElementTree as ET

SYSTEMS = "bazi ziwei liuyao astrology tarot cross".split()


def test_six_original_portraits():
    from core.pixel_assets import ROLES, portrait, item, ITEMS
    from scripts.process_pixel_assets import read_png
    assert list(ROLES) == SYSTEMS
    pngs = set()
    for key, role in ROLES.items():
        assert role.name and role.intro and role.color.startswith("#") and role.greeting
        uri = portrait(key)
        assert uri.startswith("data:image/png;base64,")
        raw = b64decode(uri.split(",")[1])
        w,h,pixels = read_png(raw)
        assert w == h >= 96 and pixels[0][3] == 0
        pngs.add(raw)
    assert len(pngs) == 6 and len(ITEMS) >= 12
    for key in ITEMS:
        svg = ET.fromstring(b64decode(item(key).split(",")[1]))
        assert svg.get('shape-rendering') == 'crispEdges' and svg.get("viewBox") == "0 0 24 24"


def test_svg_fallback_and_replacement(tmp_path,monkeypatch):
    from core import pixel_assets as assets
    base=assets.ROOT
    monkeypatch.setattr(assets,"ROOT",tmp_path)
    for key in SYSTEMS:
        svg=ET.fromstring(b64decode(assets.portrait(key).split(",")[1]))
        assert svg.get("viewBox")=="0 0 64 64" and svg.get("shape-rendering")=="crispEdges"
    (tmp_path/"characters").mkdir()
    (tmp_path/"characters/bazi.png").write_bytes((base/"characters/bazi.png").read_bytes())
    assert assets.portrait('bazi').startswith('data:image/png;')
    with pytest.raises(KeyError):
        assets.portrait('../secret')


def test_removes_connected_background_and_preserves_white_highlights():
    from scripts.process_pixel_assets import read_png, write_png, prepare
    white, ink = (255,255,255,255),(40,40,40,255)
    original = [white if x not in range(1,4) or y not in range(2,5) or (x,y)==(2,3)
                else ink for y in range(7) for x in range(7)]
    encoded=write_png(7,7,original)
    assert read_png(encoded)==(7,7,original)
    result=prepare(7,7,original,64)
    assert result[32*64+32]==white and result[0][3]==0 and ink in result
    with pytest.raises(ValueError):
        read_png(encoded[:41])


def test_bazi_tombs():
    from core.html_report import render_html
    from core.protocol import EngineRegistry
    from core.pixel_assets import item
    chart=EngineRegistry().get("bazi").compute(solar="2000-01-01 12:00",target_year=2026).chart_data
    html=render_html("bazi",chart)
    assert item("chest") in html and "四墓库" in html


def test_install_pixel_assets(tmp_path):
    from scripts.install_skill import sync_skill_to_global
    dest=sync_skill_to_global(tmp_path/"test")
    assert (dest/"assets/pixel/characters/cross.png").is_file()


@pytest.mark.parametrize("key",SYSTEMS)
def test_pixel_report(key):
    from core.html_report import render_html
    from core.pixel_assets import ROLES,portrait,item
    from core.protocol import EngineRegistry
    inputs=dict(solar="2000-01-01 12:00",latitude=35.68,longitude=139.69,target_year=2026)
    if key!='astrology':
        inputs["gender"]="female"
    inputs={"liuyao":dict(at="2000-01-01 12:00", lines="977777"),"tarot":dict(seed=42)}.get(key,inputs)
    html=render_html(key,EngineRegistry().get(key).compute(**inputs).chart_data)
    assert portrait(key) in html and ROLES[key].greeting in html
    assert item(ROLES[key].icon) in html and item("shield") in html
    assert "img-src data:" in html and "image-rendering:pixelated" in html
    assert 'id="theme"' in html and 'prefers-reduced-motion' in html


def test_workshop():
    from interfaces.workshop import home
    from core.pixel_assets import portrait
    document=home()
    assert all(portrait(k) in document for k in SYSTEMS)
    for word in ('/chart/', '/consult','report.html','双盲','image-rendering:pixelated'):
        assert word in document


def test_sheet_uses_white_gutter():
    from scripts.process_pixel_assets import split_sheet
    white=(255,255,255,255)
    black=(40,40,40,255)
    src=[white if i%60 in (18,39) or i//60==20 else black for i in range(60*40)]
    parts=split_sheet(60,40,src)
    assert len(parts)==6 and parts[0][0]==18
