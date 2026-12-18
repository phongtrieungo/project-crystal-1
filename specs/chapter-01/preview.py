"""Write a portable offline atlas from the checked CH01-02 manifest."""
from html import escape
from itertools import groupby
from pathlib import Path

import topology

COLORS = {"T": "#215448", "#": "#263a45", "~": "#227d92", "B": "#765445",
          ",": "#85aa75", ".": "#dfcda1", "=": "#b18c63"}
NAMES = {"gate": "North gate", "return": "Return passage", "stairs": "Gallery stairs",
         "seal": "Mirror seal", "mouth": "Cave mouth", "barrier": "East barrier",
         "sign": "Harbor signpost", "warden": "Resonant Warden", "sen": "Keeper Sen",
         "left": "West mirror", "right": "East mirror", "cache": "Supply cache",
         "chest": "Cave chest", "flood_mark": "Flood mark", "fork": "Reedwood fork"}
STYLE = """
*{box-sizing:border-box}body{margin:0;background:#f4efe2;color:#193b37;font:16px/1.5 system-ui}
main{max-width:1190px;margin:auto;padding:4vw}header{border-bottom:2px solid;padding-bottom:20px}
h1,h2{font:normal 48px Georgia,serif;margin:8px 0}h2{font-size:30px}
small,strong{letter-spacing:.12em;font-size:12px;text-transform:uppercase}p{margin:6px 0}
nav{display:flex;flex-wrap:wrap;gap:7px;margin:24px 0}
button{border:1px solid #9bac9e;border-radius:5px;padding:8px 12px;font:inherit;color:inherit;background:transparent;cursor:pointer}
button:hover,button[aria-pressed=true]{color:white;background:#195148}
section{display:grid;grid-template-columns:minmax(0,2.3fr) minmax(255px,1fr);gap:28px;margin:30px 0 56px}
svg{width:100%;max-height:590px;display:block;background:#172d35;border-radius:10px}
ul{list-style:none;padding:0}li{margin:6px 0;font-size:15px}
i{display:inline-block;width:24px;text-align:center;border-radius:50%;font:600 13px/24px system-ui;margin-right:8px}
.route{color:#ab3f27}.key{display:flex;flex-wrap:wrap;gap:10px 16px;font-size:13px;margin-top:12px}
.key span:before{content:'';background:var(--color);display:inline-block;width:12px;height:12px;margin-right:5px}
aside{border-top:1px solid #9bac9e;padding-top:12px}summary{cursor:pointer}
@media(max-width:780px){section{grid-template-columns:1fr}h1{font-size:35px}}
@media print{nav{display:none}section{break-inside:avoid}body{print-color-adjust:exact}}
"""


def diagram(world, key, paths):
    area = world["maps"][key]
    grid = area["grid"]
    w, h = len(grid[0]), len(grid)
    title = escape(area["name"])
    svg = [f'<svg viewBox="-8 -8 {w*28+16} {h*28+16}" role="img" aria-label="{title} tile plan">']
    for y, row in enumerate(grid):
        for x, tile in enumerate(row):
            color = COLORS.get(tile, COLORS["."])
            if key in ("upper", "lower", "vault") and color == COLORS["."]:
                color = "#93aaa9"
            svg.append(f'<g transform="translate({28*x} {28*y})"><title>{x}, {y} · {tile}</title>'
                       f'<rect width="28" height="28" fill="{color}" stroke="#152f3420"/>')
            if tile == "T":
                svg.append('<path d="M14 4L24 23H4Z" fill="#35735c"/>')
            if tile == "~":
                svg.append('<path d="M4 15q5 -4 10 0t10 0" fill="none" stroke="#57a9b7"/>')
            if tile == "B":
                svg.append('<path d="M0 14H28" stroke="#936c54" stroke-width="3"/>')
            svg.append('</g>')
    for path in paths:
        points = " ".join(f"{28*x+14},{28*y+14}" for x, y in path)
        svg.append(f'<polyline points="{points}" fill="none" stroke="#bd4424" stroke-width="5" '
                   'stroke-linejoin="round" stroke-linecap="round"/>')
    labels = []

    def mark(pos, name, color):
        x, y = pos
        n = len(labels) + 1
        labels.append(f'<li><i style="background:{color}">{n}</i>{escape(name)} · {x},{y}</li>')
        svg.append(f'<g transform="translate({28*x+14} {28*y+14})"><title>{escape(name)}</title>'
                   f'<circle r="12" fill="{color}" stroke="#183537" stroke-width="1.5"/>'
                   f'<text y="5" font-family="system-ui" font-weight="700" font-size="14" '
                   f'text-anchor="middle" fill="#173537">{n}</text></g>')

    if key == world["start"][0]:
        mark(world["start"][1:], "Start", "#ffffff")
    for name, link in world["links"].items():
        for here, other in (link["ends"], link["ends"][::-1]):
            if here[0] != key:
                continue
            _, x, y, ax, ay = here
            label = NAMES.get(name, "Door") + " → " + world["maps"][other[0]]["name"]
            mark((x, y), label, "#ffd079" if link["requires"] != "open" else "#96e4da")
            svg.append(f'<circle cx="{28*ax+14}" cy="{28*ay+14}" r="5" fill="white" stroke="#163d41" stroke-width="2"/>')
    for name, pos in area["points"].items():
        mark(pos, NAMES.get(name, name.title()), "#ffe8c1")
    svg.append("</svg>")
    return f"""<section id="{key}"><div>{''.join(svg)}
    <div class="key"><span style="--color:#bd4424">Route</span><span style="--color:#96e4da">Open exit</span>
    <span style="--color:#ffd079">Gated exit</span> ◉ Arrival · Coordinates start at 0,0 in the northwest</div></div>
    <aside><strong>{w} × {h} tiles · North ↑</strong><h2>{title}</h2><ul>{''.join(labels)}</ul></aside></section>"""


def render(world, legs):
    maps = world["maps"]
    nav = "".join(f'<button data-map="{k}">{escape(a["name"])}</button>' for k, a in maps.items())
    panels = "".join(diagram(world, key, [path for k, _, path in legs if k == key]) for key in maps)
    route = []
    for key, group in groupby(legs, key=lambda leg: leg[0]):
        visits = list(group)
        stops = " → ".join(NAMES.get(label, label.title()) for _, label, _ in visits)
        count = sum(len(path)-1 for _, _, path in visits)
        route.append(f'<li><b>{escape(maps[key]["name"])}</b> · {escape(stops)} · {count} steps</li>')
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1"><title>The Fading Light · Atlas</title>
    <style>{STYLE}</style><main><header><small>Project Crystal / Chapter 01 / Map study</small>
    <h1>The Fading Light</h1><p>{len(maps)} maps · {len(world['links'])} two-way crossings ·
    {sum(len(path)-1 for _, _, path in legs)} walking steps</p></header>
    <nav aria-label="Show map">{nav}<button data-map="all">All maps</button></nav>
    <details><summary class="route">Follow the route from the lantern to the harbor road</summary>
    <p>Get Sen’s pass. Align both mirrors. Beat the Warden to unlock the return passage.
    Bring the lens to Sen to open the east barrier. Confirm departure at the signpost.</p>
    <ol>{''.join(route)}</ol></details>{panels}
    <p>Planning geometry · Red lines show walking only. Repeated visits share a line.
    Map selection changes the diagram, never the route.</p></main>""" + """
    <script>
    const tabs = document.querySelectorAll('nav button');
    function show(key) {
      for (const tab of tabs) tab.setAttribute('aria-pressed', tab.dataset.map === key);
      for (const panel of document.querySelectorAll('section'))
        panel.style.display = key === 'all' || panel.id === key ? '' : 'none';
    }
    for (const tab of tabs) tab.onclick = () => show(tab.dataset.map);
    show('ford');
    </script></html>"""


if __name__ == "__main__":
    html = render(*topology.check())
    output = Path(__file__).resolve().parents[2] / "build/chapter-01/atlas.html"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html, encoding="utf-8")
    print(output)
