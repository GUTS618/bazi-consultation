"""Generate the single-user workshop, with no network resources beyond this server."""
from pathlib import Path

from core.html_report import TITLES
from core.pixel_assets import ROLES, icon, portrait
from scripts.solar_time import CITY_LONGITUDES

UI = Path(__file__).with_name("ui")


POLICY = ("default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
          "img-src 'self' data:; connect-src 'self'; frame-src 'self'; "
          "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")


def home(*, local=False):
    cards = []
    for system, role in ROLES.items():
        cards.append(f'''<button class="choice" data-system="{system}" data-hello="{role.greeting}"
         data-name="{role.name}" style="--ink:{role.color}" aria-pressed="{str(system=="bazi").lower()}">
        <span class="art"><img alt="{role.intro} · {role.name}" src="{portrait(system)}"></span>
        <strong>{icon(role.icon)}{TITLES[system]}</strong></button>''')
    page = (UI / "index.html").read_text(encoding="utf-8")
    script = (UI / "app.js").read_text(encoding="utf-8")
    if not local:
        script += (UI / "consult.js").read_text(encoding="utf-8")
    for key, content in {
        'edition': '本地版' if local else '六术排盘',
        'intro': '本地版 · 排盘与导读均在本机完成' if local else '选择一位引路人，开启你的排盘之旅',
        'notice': '本机计算，不上传输入。' if local else '排盘在本机完成，模型会诊需另行授权。',
        'guidance': ('本盘导读按实际盘面说明读法。问题只作为个人笔记随报告保存。分享前请核对隐私。'
                     if local else '会诊位于排盘结果下方。深度会诊需先将排盘原文和对应的首轮 Schema 交给独立主模型，把生成的初诊 JSON 粘贴到会诊栏。确认授权后才会发送给 Codex。'),
        'consult': '' if local else (UI / "consult.html").read_text(encoding="utf-8"),
        'script': script,
        'query': 'report=true' if local else 'prepare=true&report=true',
        'choices': ''.join(cards),
        'cities': ''.join(f'<option value="{name}"></option>' for name in CITY_LONGITUDES),
        'style': (UI / "style.css").read_text(encoding="utf-8"),
        'coins': icon("coin")*3, 'cards': icon("card")*3,
        'brand': icon("sphere"), 'help': icon("scroll"), 'case': icon("chest"),
        'wand': icon("wand"), 'privacy': icon("shield"), 'seal': icon("seal"),
    }.items():
        page = page.replace('{{'+key+'}}', content)
    return page
