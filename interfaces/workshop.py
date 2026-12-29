"""Generate the single-user workshop, with no network resources beyond this server."""
from pathlib import Path

from core.html_report import TITLES
from core.pixel_assets import ROLES, icon, portrait
from scripts.solar_time import CITY_LONGITUDES

UI = Path(__file__).with_name("ui")


def home():
    cards = []
    for system, role in ROLES.items():
        cards.append(f'''<button class="choice" data-system="{system}" data-hello="{role.greeting}"
         data-name="{role.name}" style="--ink:{role.color}" aria-pressed="{str(system=="bazi").lower()}">
        <span class="art"><img alt="{role.intro} · {role.name}" src="{portrait(system)}"></span>
        <strong>{icon(role.icon)}{TITLES[system]}</strong></button>''')
    page = (UI / "index.html").read_text(encoding="utf-8")
    for key, content in {
        'choices': ''.join(cards),
        'cities': ''.join(f'<option value="{name}"></option>' for name in CITY_LONGITUDES),
        'style': (UI / "style.css").read_text(encoding="utf-8"),
        'script': (UI / "app.js").read_text(encoding="utf-8"),
        'coins': icon("coin")*3, 'cards': icon("card")*3,
        'brand': icon("sphere"), 'help': icon("scroll"), 'case': icon("chest"),
        'wand': icon("wand"), 'privacy': icon("shield"), 'seal': icon("seal"),
    }.items():
        page = page.replace('{{'+key+'}}', content)
    return page
