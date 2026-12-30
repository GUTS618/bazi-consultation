"""A self-contained, network-free report. User data is never interpolated into JS."""
from html import escape
import json
from math import cos, radians, sin
from pathlib import Path

from engines.astrology import SIGNS
from core.pixel_assets import ROLES, portrait, icon
from core.reading_guide import reading_guide

TITLES = {"bazi": "八字四柱", "ziwei": "紫微斗数", "liuyao": "六爻纳甲",
          "astrology": "西方占星", "tarot": "韦特塔罗", "cross": "三盘合参"}
COLORS = {"木": "#367363", "水": "#345b88", "火": "#b54834", "金": "#886422",
          "土": "#925039", "风": "#576881"}


def _e(x):
    return escape(str(x))


def _bazi(data):
    boxes = []
    for key in ("year", "month", "day", "hour"):
        p = data["structure"]["pillar_details"][key]
        marks = "".join(f'<strong style="color:{COLORS[p[k+"_wuxing"]]}">{_e(p[k])}</strong>'
                        for k in ("stem", "branch"))
        boxes.append(f'<div class="pillar"><small>{_e(p["label"])}</small>{marks}'
                     f'<b>{_e(p["stem_ten_god"])}</b><br>{_e(p["nayin"])}</div>')
    luck = data["dayun"]["current_dayun"] or {}
    year = data["focus_liunian"]
    tombs = "、".join(_e(t["position_label"] + t["pillar"] + " · " + t["tomb_type"])
                     for t in data["tombs"]["present_tombs"]) or "原局及当前岁运未见四墓库地支"
    life = data["longevity"]["day_stem_on_branches"]
    stages = "　".join(_e(life[key]["pillar"] + " · " + life[key]["traditional"])
                        for key in ("year", "month", "day", "hour"))
    stars = "".join(f'<li>{_e(star["name"])} · {_e(star["position_label"])}　{_e(star["basis"])}</li>'
                    for star in data["shensha"]["items"])
    return ('<div class="pillars">' + "".join(boxes) + '</div>'
            f'<p>大运　{_e(luck.get("pillar", "未定"))}　／　{_e(year["year"])} 流年　{_e(year["pillar"])}</p>'
            f'<p>{icon("sprout")}日主十二长生　{stages}</p>'
            f'<p>{icon("chest")}四墓库　{tombs}</p>'
            f'<details><summary>{icon("scroll")}神煞与查取依据</summary>'
            f'<ul>{stars or "<li>本盘未列出神煞</li>"}</ul></details>')


def _ziwei(data):
    coords = [(4, 1), (3, 1), (2, 1), (1, 1), (1, 2), (1, 3),
              (1, 4), (2, 4), (3, 4), (4, 4), (4, 3), (4, 2)]
    buttons, notes = [], []
    for i, (p, (row, col)) in enumerate(zip(data["palaces"], coords, strict=True)):
        title = _e(p["name"] + " · " + p["pillar"])
        main = _e(" ".join(p["major"]) or "无主星")
        stars = _e("、".join(p["minor"] + p["romance"]) or "无")
        flying = _e("、".join(f"{v['star']}化{k}入{v['branch']}" for k, v in p["flying"].items()))
        note = (f"{title}　{main}　｜　辅曜 {stars}　｜　飞化 {flying}　｜　"
                f"三方 {_e('、'.join(p['trine']))}，对宫 {_e(p['opposite'])}，夹宫 {_e('、'.join(p['flanks']))}")
        notes.append(note)
        pressed = str(p["name"] == "命宫").lower()
        buttons.append(f'<button class="palace" style="grid-area:{row}/{col}" data-note="{note}" '
                       f'aria-pressed="{pressed}"><small>{_e(p["pillar"])}</small>'
                       f'<b>{_e(p["name"])}</b>{main}</button>')
    selected = next(i for i, p in enumerate(data["palaces"]) if p["name"] == "命宫")
    return ('<div class="square">' + "".join(buttons) +
            f'<div class="center"><small>命 {_e(data["soul"])}　身 {_e(data["body"])}</small>'
            f'<h3>{_e(data["bureau"])}</h3>点击宫位查飞化</div></div>'
            f'<output aria-live="polite">{notes[selected]}</output>')


def _liuyao(data):
    def figure(changed):
        rows = []
        for i, value in enumerate(data["values"]):
            moving = value in (6, 9)
            yang = bool(value % 2) ^ (changed and moving)
            d = "M25 0H175" if yang else "M25 0H91 M109 0H175"
            color = "#b54834" if moving else "#21473f"
            rows.append(f'<g class="yao" transform="translate(0 {149-i*26})">'
                        f'<path stroke="{color}" stroke-width="12" d="{d}"/></g>')
        key, title = ("changed", "变卦") if changed else ("original", "本卦")
        return (f'<div><small>{title}</small><h3>{_e(data[key]["name"])}</h3>'
                f'<svg viewBox="0 0 200 170" role="img" aria-label="{title}">{"".join(rows)}</svg></div>')
    rows = "".join(f'<tr><td>{_e(r["position"])} {_e(r["role"])}</td><td>{_e(r["spirit"])}</td>'
                   f'<td>{_e(r["relative"])}</td><td>{_e(r["pillar"])}</td>'
                   f'<td>{_e(r["changed_pillar"])}</td></tr>' for r in reversed(data["lines"]))
    return (f'<div class="pair">{figure(False)}{figure(True)}</div>'
            f'<p>{icon("plum")}朱色标动爻　·　互卦 {_e(data["mutual"]["name"])}　·　旬空 {_e(data["void"])}</p>'
            '<table><thead><tr><th>爻</th><th>六神</th><th>六亲</th><th>本</th><th>变</th></tr></thead>'
            f'<tbody>{rows}</tbody></table>')


def _wheel(data):
    points = data["points"]
    asc = float(points["ASC"]["longitude"])

    def xy(deg, radius):
        angle = radians(float(deg) - asc)
        return f"{300-radius*cos(angle):.2f}", f"{300+radius*sin(angle):.2f}"

    def line(a, b, attrs=""):
        return f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" {attrs}/>'

    def label(deg, radius, value):
        x, y = xy(deg, radius)
        return f'<text x="{x}" y="{y}">{_e(value)}</text>'

    parts = ['<svg viewBox="0 0 600 600" role="group" aria-label="本命星盘与相位">']
    for r in (288, 247, 210, 159):
        parts.append(f'<circle cx="300" cy="300" r="{r}" stroke="#b7aa8c" fill="none"/>')
    for i in range(360):
        parts.append(line(xy(i, 247), xy(i, 235 if i % 5 == 0 else 242), 'stroke="#b7aa8c"'))
    for i, name in enumerate(SIGNS):
        parts.append(line(xy(i*30, 247), xy(i*30, 288), 'stroke="#b7aa8c"'))
        parts.append(label(i*30+15, 268, name))
    for i, deg in enumerate(data["cusps"]):
        parts.append(line(xy(deg, 159), xy(deg, 247), 'stroke="#92876f"'))
        gap = (data["cusps"][(i+1) % 12] - deg) % 360
        parts.append(label(deg + gap/2, 223, i+1))
    for a in data["aspects"]:
        start, end = [xy(points[a[k]]["longitude"], 159) for k in ("from", "to")]
        color = "#bc4a35" if a["type"] in ("冲", "刑") else "#307769"
        parts.append(line(start, end, f'class="aspect" stroke="{color}" opacity=".58" '
                          f'data-links="{_e(a["from"])} {_e(a["to"])}"'))
    # Separate callouts from true longitudes. Each leader terminates on the aspect ring.
    occupied = []
    for name, p in sorted(points.items(), key=lambda pair: pair[1]["longitude"]):
        deg = float(p["longitude"])
        offset = next(x for n in range(16) for x in (n*17, -n*17)
                      if all(abs((deg+x-o+180) % 360-180) >= 16.9 for o in occupied))
        occupied.append(deg+offset)
        x, y = xy(deg+offset, 185)
        end = xy(deg, 159)
        note = _e(f'{name} · {p["sign"]} {p["degree"]:.3f}° · 第 {p["house"]} 宫 '
                  f'{"、".join(p["dignity"])}')
        parts.append(line(end, (x, y), 'stroke="#285447"'))
        parts.append(f'<circle cx="{end[0]}" cy="{end[1]}" r="3" fill="#285447"/>')
        parts.append(f'<g class="planet" tabindex="0" role="button" aria-pressed="false" '
                     f'data-body="{_e(name)}" data-note="{note}" aria-label="{note}">'
                     f'<rect x="{float(x)-24}" y="{float(y)-13}" width="48" height="26" rx="6"/>'
                     f'{label(deg+offset, 185, name)}</g>')
    parts.append('</svg>')
    return ('<div class="wheel">' + "".join(parts) + '</div>'
            '<output aria-live="polite">选择星体查看落宫与相位，再次选择恢复全盘。</output>'
            '<p>圆点标记实际黄经，标签错开显示。朱线为刑、冲，青线为合、拱、六合。</p>')


def _tarot(data):
    cards = []
    for i, c in enumerate(data["cards"], 1):
        face = "正位" if c["orientation"] == "upright" else "逆位"
        cards.append(f'<article class="card" style="--tone:{COLORS[c["element"]]};--order:{i}">'
                     f'<small>{i:02}　{_e(c["position"])}</small><div class="medallion">{_e(c["element"])}</div>'
                     f'<h3>{_e(c["name"])}</h3><b>{face}</b>　权重 {_e(c["weight"])}'
                     f'<p>{_e(c["meaning"])}</p></article>')
    return (f'<h3>{_e(data["spread"])}</h3><div class="cards">{"".join(cards)}</div>'
            '<p>元素张数　' + _e("　".join(f"{k} {v}" for k,v in data["elements"].items())) + '</p>')


def _comparison(alignment):
    a = alignment
    year = _e(a["year"])
    rows = [
        ("八字", a["bazi_year"], (a["bazi_decade"] or {}).get("pillar", "未入限")),
        ("紫微", a["ziwei_year"], (a["ziwei_decade"] or {}).get("pillar", "未入限")),
        ("占星", a["transit_utc"], a["solar_return_utc"]),
    ]
    body = "".join(f"<tr><th>{label}</th><td>{_e(first)}</td><td>{_e(second)}</td></tr>"
                   for label, first, second in rows)
    return (f'<section><h2>{year} 年对照</h2><table><thead><tr><th>体系</th><th>流年 / 行运时刻</th>'
            f'<th>大运 / 大限 / 返照</th></tr></thead><tbody>{body}</tbody></table></section>')


def _review(system, data, diagnoses):
    titles = {"gemini_round1": "主模型初诊", "codex_round1": "独立初诊", "comparison": "分歧核对",
              "codex_round2": "二轮复核", "gemini_round2": "主模型复核", "codex_fast": "快速解读"}
    details, anchors = [], []
    for k, title in titles.items():
        d = diagnoses.get(k)
        if not d:
            continue
        body = _e(json.dumps(d, ensure_ascii=False, indent=2))
        details.append(f'<details><summary>{title}</summary><pre>{body}</pre></details>')
        anchors.extend(d.get("verification_anchors", []))
    heading = icon("balance") + "会诊记录"
    if not details:
        heading = icon("scroll") + "本盘导读"
        details = [f"<p>{_e(note)}</p>" for note in reading_guide(system, data)]
    if not anchors:
        anchors = ["已核对原始输入与时间口径", "已将可验证事实与个人解释分开记录"]
    checks = "".join(f'<label><input type="checkbox"> {_e(a)}</label>' for a in dict.fromkeys(anchors))
    return (f'<section><h2>{heading}</h2>' + "".join(details) +
            f'<h3>{icon("seal")}验盘核对</h3>{checks}<small>勾选仅在当前页面有效。</small></section>')


def render_html(system, data, *, diagnoses=None):
    renderers = {"bazi": _bazi, "ziwei": _ziwei, "liuyao": _liuyao, "astrology": _wheel, "tarot": _tarot}
    title = TITLES[system]
    role = ROLES[system]
    charts = data["charts"] if system == "cross" else {system: data}
    sections = [_comparison(data["alignment"])] if system == "cross" else []
    for i, (key, chart) in enumerate(charts.items(), 1):
        sections.append(f'<section class="panel"><h2>{icon(ROLES[key].icon)}{TITLES[key]}</h2>'
                        f'{renderers[key](chart)}</section>')
    question = _e(data["input"].get("question") or "")
    warnings = "".join(f'<li>{_e(w)}</li>' for w in data.get("warnings", []))
    extra = f'<section><h3>{icon("scroll")}口径提示</h3><ul>{warnings}</ul></section>' if warnings else ""
    return f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{title} · 排盘手记</title><style>{STYLE}</style></head><body><main>
<nav>{icon("scroll")}星罗手记　·　离线档案<button id="theme" aria-pressed="false">观星夜幕</button></nav>
<header style="--tint:{role.color}"><div class="pixel hero" role="img" aria-label="{role.name}"
 style="background-image:url({portrait(system)})"></div><div><small>✦　{role.intro}　·　{role.name}</small>
<h1>{title}</h1><div class="quote">{icon(role.icon)}{role.greeting}</div></div></header>
{f'<section class="question">{question}</section>' if question else ''}
{''.join(sections)}{extra}{_review(system, data, diagnoses or {})}
<footer>{icon("shield")}仅供文化交流与自我反思，不能预测必然结果。医疗、投资请咨询相应专业人士；心理危机请及时联系当地急救或专业支持。分享前请核对敏感信息。</footer>
</main><script>{SCRIPT}</script></body></html>'''


def render_session(system, session: Path, *, include_consult=False):
    data = json.loads((session / "chart.json").read_text(encoding="utf-8"))
    diagnoses = {}
    if include_consult:
        from core.council import Council
        from core.protocol import EngineRegistry
        diagnoses = Council(EngineRegistry().get(system), session).read_results()
    output = session / "report.html"
    output.write_text(render_html(system, data, diagnoses=diagnoses), encoding="utf-8")
    return output


STYLE = """
*{box-sizing:border-box}body{margin:0;background:#eeece3;color:#1d3b36;font:16px/1.7 system-ui,sans-serif}
main{width:min(960px,96%);margin:30px auto;overflow-wrap:anywhere}
header,section,footer{padding:clamp(15px,4vw,44px);background:#fffdf6;border:1px solid #d6d3c5;margin-bottom:16px}
header{background:radial-gradient(ellipse 42% 145% at 95% 145%,#c1cec4 0 58%,transparent 59%),
radial-gradient(ellipse 45% 120% at 73% 143%,#d9e0d7 0 60%,transparent 61%),#fffdf6;border-top:4px solid #244941}
h1,h2,h3,.pillar,.palace,.medallion{font-family:"Noto Serif CJK SC","Songti SC",serif}
h1{font-size:clamp(32px,6vw,56px);letter-spacing:.13em;margin:.2em 0}
h2{font-size:clamp(21px,4vw,28px);margin:0 0 24px;border-bottom:1px solid #d4c9b1;padding-bottom:14px}
h3,p{margin:.55em 0}em{color:#ad412b;font:italic 22px Georgia,serif;margin-right:18px}
small,footer{color:#55695f;font-size:14px}footer{background:transparent;border:0}
.pillars,.square,.pair,.cards{display:grid;gap:10px;text-align:center}
.pillars,.square{grid-template-columns:repeat(4,minmax(0,1fr))}
.pillar,.card{border:1px solid #cbbd9e;padding:20px 5px;background:linear-gradient(145deg,#f7f3e8,#fffef9)}
.pillar strong{display:block;font-size:clamp(34px,6vw,60px);line-height:1.45}
.pillar b{display:inline-block;margin-top:8px}
.square{max-width:720px;margin:auto;grid-template-rows:repeat(4,minmax(104px,auto));gap:4px}
.center{grid-area:2/2/4/4;align-self:center}
button,summary,.planet,label{cursor:pointer}button{color:inherit}
.palace{border:1px solid #d8cbae;background:#faf7ee;font-size:14px;padding:5px}
.palace b{display:block;font-size:18px}
.palace:hover,.palace:focus-visible{border-color:#b6452c}
.palace[aria-pressed=true]{background:#21473f;color:white}
.palace[aria-pressed=true] small{color:#efe3bf}
output{display:block;padding:16px;background:#f5f1e6;border-left:3px solid #b54e36;margin:18px 0}
.pair{grid-template-columns:1fr 1fr;max-width:600px;margin:auto}
svg{width:100%;display:block}.wheel{max-width:680px;margin:auto}
text{fill:#203f38;font:15px system-ui;text-anchor:middle;dominant-baseline:central}
.planet rect{fill:#f4eee0;stroke:#d4c59e}.planet:hover rect,.planet:focus rect,.planet[aria-pressed=true] rect{fill:#21473f}
.planet:hover text,.planet:focus text,.planet[aria-pressed=true] text{fill:white}.planet text{font-size:14px}
.cards{grid-template-columns:repeat(auto-fit,minmax(148px,1fr))}
.card{border-top:3px solid var(--tone);padding:16px 10px;font-size:14px}
.card h3{font-size:20px}.card b{color:var(--tone)}
.medallion{color:var(--tone);border:3px double currentColor;border-radius:50%;font-size:28px;line-height:60px;width:66px;margin:20px auto}
table{width:100%;table-layout:fixed;border-collapse:collapse;text-align:center}
td,th{padding:10px 4px;border-bottom:1px solid #d8d0bf}
th{background:#f4efe3}summary,label{padding:10px 0;display:block;border-bottom:1px solid #e8e2d8}
summary:before{content:"＋  ";color:#a83d25}details[open] summary:before{content:"－  "}
pre{white-space:pre-wrap;font:inherit}input{accent-color:#21473f}
@media(max-width:600px){body{font-size:14px}main{margin:8px auto}.pillars{gap:4px}.pillar,.palace,.palace small{font-size:12px}
.palace{padding:3px}.palace b{font-size:15px}.cards{grid-template-columns:repeat(2,minmax(0,1fr))}.square{gap:2px}}
@media print{body{background:white}main{width:100%;margin:0}.card,.pair,.square,.wheel,.pillars{break-inside:avoid}section{border:none}}
.pixel{image-rendering:pixelated;background:50% 50%/contain no-repeat}
.item{display:inline-block;width:28px;height:28px;vertical-align:middle;margin-right:10px;transition:transform .2s}
.item:hover{transform:translateY(-4px)}
nav{display:flex;align-items:center;letter-spacing:.08em;font-weight:bold;font-size:14px;margin-bottom:18px}
#theme{margin-left:auto;background:#263055;color:#ffeab5;font:inherit;border:1px solid #bba370;box-shadow:0 3px #ac8555;padding:6px 12px}
header,section{border-radius:6px;box-shadow:0 4px 0 #55473418}
header{display:flex;align-items:center;gap:4%;position:relative;padding:16px 5% 0;border:2px solid #c0a678;
 background:radial-gradient(ellipse at 15% 80%,color-mix(in srgb,var(--tint) 44%,transparent),transparent 60%),#fffcf3}
header>div+div{flex:1;padding:12px 0 26px}
.hero{width:clamp(140px,24vw,230px);aspect-ratio:1;align-self:flex-end;margin-bottom:-1%;animation:breathe 4s ease-in-out infinite;transform-origin:50% 93%}
.quote{display:inline-block;padding:6px 12px;font-size:15px;background:#fff9;border:1px solid #cbad79;border-radius:6px}
.quote .item{width:22px;height:22px}
h1{line-height:1.35;margin:.12em 0 .28em}
section.question{padding:15px 24px;border-left:4px solid #ad6444}
.night{background:#111532;color:#fdf4de}
.night nav,.night h2,.night h1,.night summary:before{color:#ffdf9b}
.night :is(section,.quote,th,output){background:#1e2443;border-color:#57567a}
.night header{background:radial-gradient(ellipse at 15% 70%,#634e73,transparent 55%),#22264d}
.night :is(small,footer){color:#c2c8eb}
.night :is(.palace,.pillar,.card){background:#313961;border-color:#69648c}
.night .palace[aria-pressed=true]{background:#794568}
.night :is(.pillar strong,.card b,.medallion){filter:brightness(2.6) saturate(.7)}
.night :is(td,th,label,summary,h2){border-color:#52577c}
.night .yao path{stroke:#b4eadb}.night .yao path[stroke="#b54834"]{stroke:#ff967b}
.night .wheel text{fill:#f9e5b5}.night .planet rect{fill:#313961}
.night .planet[aria-pressed=true] rect{fill:#854d58}.night .aspect{filter:brightness(1.9)}
@media(prefers-reduced-motion:no-preference){
 .card{animation:reveal .48s ease-out backwards;animation-delay:calc(var(--order)*65ms)}
 @keyframes reveal{from{opacity:0;transform:perspective(600px) rotateY(88deg)}}
}
@keyframes breathe{50%{transform:translateY(-3px)}}
@media(max-width:560px){
 main{margin:16px auto;width:94%}header{padding:10px 8px 0;gap:5px}.hero{width:34%;align-self:center}
 header small{font-size:12px}header>div+div{padding:6px 0 14px}.quote{font-size:13px;line-height:1.5;padding:5px}
 .quote .item{margin-right:4px}.palace{font-size:12px;padding:4px 1px}.palace b{font-size:15px}
 .square{gap:3px}.pillar{padding:10px 0;font-size:12px}.pillars{gap:4px}.pair{grid-template-columns:repeat(2,minmax(0,1fr))}
 .center{font-size:13px}.cards{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(prefers-reduced-motion:reduce),print{*{animation:none!important;transition:none!important}}
@media print{#theme{display:none}body{print-color-adjust:exact}}
"""

SCRIPT = """
(()=>{
const theme=document.getElementById('theme');
theme.addEventListener('click',()=>{
 const night=document.body.classList.toggle('night');
 theme.textContent=night?'宣纸水墨':'观星夜幕';
 theme.setAttribute('aria-pressed',String(night));
});
for(const panel of document.querySelectorAll('.panel')){
 const out=panel.querySelector('output');
 if(!out) continue;
 const initial=out.textContent;
 for(const item of panel.querySelectorAll('[data-note]')){
  const planet=item.classList.contains('planet');
  function choose(){
   const clear=planet && item.getAttribute('aria-pressed')==='true';
   panel.querySelectorAll('[data-note]').forEach(x=>x.setAttribute('aria-pressed',String(!clear&&x===item)));
   out.textContent=clear?initial:item.dataset.note;
   for(const line of panel.querySelectorAll('.aspect')){
    const hit=line.dataset.links.split(' ').includes(item.dataset.body);
    line.style.opacity=clear?'.58':hit?'1':'.06';
    line.style.strokeWidth=!clear&&hit?'2.5':'1';
   }
  }
  item.addEventListener('click',choose);
  if(planet) item.addEventListener('keydown',e=>{
   if(e.key==='Enter'||e.key===' '){e.preventDefault();choose()}
  });
 }
}
})();
"""
