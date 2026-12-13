"""Renders the static Dutch page (one self-contained HTML file, no external requests)."""
from __future__ import annotations

from datetime import date
from html import escape

from . import config, model

MONTHS = ["januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus",
          "september", "oktober", "november", "december"]


def nl_date(day: date) -> str:
    return f"{day.day} {MONTHS[day.month - 1]} {day.year}"


def nl_num(value: float, decimals: int = 1, sign: bool = False) -> str:
    text = f"{value:+.{decimals}f}" if sign else f"{value:.{decimals}f}"
    return text.replace(".", ",").replace("-", "−")


def nl_int(value: int) -> str:
    return f"{value:,}".replace(",", ".")


def pct(p: float, suffix: str = "%") -> str:
    """Whole percentages; never shows 0 or 100 for something that is merely unlikely or likely."""
    if p <= 0:
        return "–"
    if p < 0.005:
        return f"&lt;1{suffix}"
    if p >= 1:
        return f"100{suffix}"
    if p > 0.995:
        return f"&gt;99{suffix}"
    return f"{round(p * 100)}{suffix}"


def heat(p: float) -> str:
    """CSS class for the sequential (one-hue) colour scale; more likely = stronger."""
    if p <= 0:
        return "h"
    for level, limit in enumerate((0.01, 0.05, 0.10, 0.20, 0.35, 0.50, 0.75)):
        if p < limit:
            return f"h h{level}"
    return "h h7"


def club(key: str) -> str:
    """Full club name on wide screens, short name on phones."""
    full, short = escape(config.NAME[key]), escape(config.SHORT[key])
    if full == short:
        return full
    return f'<span class="nl">{full}</span><span class="ns">{short}</span>'


def exact(p: float) -> str:
    return nl_num(p * 100, 1) + "%"


CSS = """
:root{color-scheme:light;--plane:#f6f5f1;--surface:#fff;--ink:#191919;--ink2:#5f5f5f;--line:#e4e2dc;
--line2:#c9c6bd;--accent:#1757ac;--pos:#257de0;--neg:#dc3c3d;--range:#9dc8f7;--dot:#0f4a96;
--h0:#e9f2fe;--h1:#cce3fd;--h2:#b6d5f8;--h3:#9dc8f7;--h4:#6aabf1;--h5:#2370cd;--h6:#1757ac;--h7:#0e3d7e;
--hi-ink:#fff;--lo-ink:#191919;--home:#257de0;--draw:#c2c2c2;--away:#f47230}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--plane:#0b0b0b;--surface:#191919;--ink:#efefef;
--ink2:#a3a3a3;--line:#2c2c2c;--line2:#474747;--accent:#84b9f3;--pos:#338ced;--neg:#eb6263;--range:#1b64be;
--dot:#b6d5f8;--h0:#17263a;--h1:#122f57;--h2:#0e3d7e;--h3:#0f4a96;--h4:#1757ac;--h5:#2370cd;--h6:#6aabf1;
--h7:#b6d5f8;--hi-ink:#0b0b0b;--lo-ink:#efefef;--home:#338ced;--draw:#5c5c5c;--away:#e76624}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--plane);color:var(--ink);font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:760px;margin:0 auto;padding:0 12px 48px}
header{padding:28px 4px 8px}
.kicker{margin:0;font-size:13px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--accent)}
h1{margin:4px 0 8px;font-size:34px;line-height:1.1;letter-spacing:-.02em}
.lede{margin:0 0 12px;font-size:17px;color:var(--ink2)}
.stamp{margin:0;font-size:14px}
.stamp b{white-space:nowrap}
.pending{margin:8px 0 0;font-size:13px;color:var(--ink2)}
nav{display:flex;gap:6px;overflow-x:auto;padding:14px 4px 6px;scrollbar-width:none}
nav::-webkit-scrollbar{display:none}
nav a{flex:none;padding:7px 12px;border:1px solid var(--line2);border-radius:999px;font-size:14px;
color:var(--ink);text-decoration:none;background:var(--surface)}
section{margin-top:14px;background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:16px 12px 14px}
h2{margin:0 0 4px;font-size:21px;line-height:1.2;letter-spacing:-.01em}
h3{margin:14px 0 2px;font-size:16px}
p{margin:8px 0}
.sub{margin:4px 0 12px;font-size:14.5px;color:var(--ink2)}
.short dt{font-weight:700;margin-top:10px}
.short dd{margin:2px 0 0;font-size:15px}
.short{margin:0}
table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
th,td{padding:7px 4px;text-align:right;border-bottom:1px solid var(--line);white-space:nowrap}
thead th{font-size:12px;font-weight:600;color:var(--ink2);vertical-align:bottom;border-bottom:1px solid var(--line2)}
tbody tr:last-child td,tbody tr:last-child th{border-bottom:0}
th.club,td.club{text-align:left;font-weight:600}
.nl{display:none}
td.rank{color:var(--ink2);width:22px;text-align:right;padding-right:6px}
.sortbar{display:flex;align-items:center;gap:6px;margin:0 0 8px;font-size:13px;color:var(--ink2)}
.sortbar button{font:inherit;color:var(--ink);background:transparent;border:1px solid var(--line2);
border-radius:999px;padding:5px 11px;cursor:pointer}
.sortbar button[aria-pressed=true]{background:var(--ink);color:var(--surface);border-color:var(--ink)}
td.diff{width:42%;padding-left:10px}
.dv{display:flex;align-items:center;gap:6px;justify-content:flex-end}
.dbar{position:relative;flex:1;height:14px;min-width:56px}
.dbar::before{content:"";position:absolute;left:50%;top:-3px;bottom:-3px;width:1px;background:var(--line2)}
.dbar i{position:absolute;top:2px;height:10px;border-radius:0 3px 3px 0;background:var(--pos);left:50%}
.dbar i.n{background:var(--neg);left:auto;right:50%;border-radius:3px 0 0 3px}
.dnum{width:38px;text-align:right}
.key{display:flex;flex-wrap:wrap;gap:4px 14px;margin:10px 0 0;font-size:12.5px;color:var(--ink2)}
.key span{display:inline-flex;align-items:center;gap:5px}
.sw{display:inline-block;width:12px;height:10px;border-radius:2px;background:var(--pos)}
.sw.n{background:var(--neg)}.sw.r{background:var(--range);width:22px;height:8px;border-radius:4px}
.sw.d{background:var(--dot);width:8px;height:8px;border-radius:50%}
.take{margin:10px 0 0;font-size:14.5px}
td.avg{width:36px;font-weight:700;padding-right:10px}
.pts th.track,.pts td.track{width:60%;padding:0 22px 0 18px}
.pts td.track{border-bottom:1px solid var(--line)}
.axis{position:relative;height:16px;font-size:11px;font-weight:400;color:var(--ink2)}
.axis span{position:absolute;transform:translateX(-50%)}
.tr{position:relative;height:34px}
.tr .g{position:absolute;top:0;bottom:0;width:1px;background:var(--line)}
.tr .r{position:absolute;top:13px;height:8px;border-radius:4px;background:var(--range)}
.tr .d{position:absolute;top:12px;width:10px;height:10px;margin-left:-5px;border-radius:50%;background:var(--dot);
box-shadow:0 0 0 2px var(--surface)}
.tr .lo,.tr .hi{position:absolute;top:8px;font-size:11.5px;line-height:18px;color:var(--ink2);padding:0 4px;background:var(--surface)}
.odds{table-layout:fixed}
.odds th,.odds td{padding:0;border-bottom:1px solid var(--surface)}
.odds thead th{padding:4px 2px;border-bottom:0;text-align:center}
.odds thead tr.grp th{font-size:11px;letter-spacing:.04em;text-transform:uppercase;border-bottom:2px solid var(--line2)}
.odds thead tr.grp th.gap{border-bottom:0}
.odds td.club,.odds th.club{padding:8px 4px;width:29%;border-bottom:1px solid var(--line)}
.h{text-align:center;color:var(--ink2);font-size:13.5px}
.odds td.h{height:34px;border-left:2px solid var(--surface)}
.h0{background:var(--h0);color:var(--lo-ink)}.h1{background:var(--h1);color:var(--lo-ink)}
.h2{background:var(--h2);color:var(--lo-ink)}.h3{background:var(--h3);color:var(--lo-ink)}
.h4{background:var(--h4);color:var(--lo-ink)}.h5{background:var(--h5);color:#fff}
.h6{background:var(--h6);color:var(--hi-ink)}.h7{background:var(--h7);color:var(--hi-ink)}
@media (prefers-color-scheme:dark){.h4,.h5{color:#fff}}
.odds td.sep,.odds th.sep{border-left:10px solid var(--surface)}
.legend{margin:10px 0 0;padding:0;list-style:none;font-size:13px;color:var(--ink2)}
.legend b{color:var(--ink)}
.scroll{overflow-x:auto;margin:0 -12px;padding:0 12px 4px;-webkit-overflow-scrolling:touch}
.grid{width:auto;border-collapse:separate;border-spacing:0;font-size:12px}
.grid th,.grid td{padding:0;border:0}
.grid td.h,.grid thead th{min-width:31px;width:31px;height:30px;border-left:1px solid var(--surface);border-bottom:1px solid var(--surface)}
.grid thead th{font-size:12px;text-align:center;color:var(--ink);height:24px;border-bottom:1px solid var(--line2)}
.grid thead tr.zone th{font-size:10px;font-weight:600;color:var(--ink2);height:18px;border-bottom:2px solid var(--line2);letter-spacing:.02em}
.grid thead tr.zone th.gap{border-bottom-color:transparent}
.grid .club{position:sticky;left:0;z-index:1;background:var(--surface);min-width:86px;width:86px;max-width:86px;
padding:0 8px 0 0;font-size:13px;border-bottom:1px solid var(--line)}
.grid .z{border-left:6px solid var(--surface)!important}
.hint{margin:8px 0 0;font-size:12.5px;color:var(--ink2)}
.scale{display:flex;align-items:center;gap:0;margin:10px 0 0;font-size:11.5px;color:var(--ink2)}
.scale i{display:block;width:26px;height:10px}
.scale span{margin:0 6px;white-space:nowrap}
.warn{margin:0 0 12px;padding:8px 10px;border-left:3px solid var(--accent);background:var(--plane);font-size:14px;border-radius:0 6px 6px 0}
a.cta{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-top:14px;padding:14px 16px;
border-radius:14px;background:var(--accent);color:var(--surface);text-decoration:none;font-weight:600}
a.cta small{display:block;font-weight:400;opacity:.9;font-size:13.5px}
a.cta span.arrow{font-size:22px;line-height:1}
a.back{display:inline-block;margin:14px 4px 0;font-size:15px}
.day{margin:22px 4px 0;font-size:13px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--ink2)}
.match{margin-top:8px}
.teams{display:grid;grid-template-columns:1fr 1fr;gap:2px 12px}
.teams .t{font-size:19px;font-weight:700;line-height:1.2;letter-spacing:-.01em}
.teams .m{font-size:13px;color:var(--ink2)}
.teams .a{text-align:right}
.wdl{display:grid;grid-template-columns:1fr auto 1fr;gap:0 8px;margin:14px 0 6px;align-items:end}
.wdl div{font-size:12.5px;color:var(--ink2)}
.wdl b{display:block;font-size:22px;line-height:1.15;color:var(--ink);font-variant-numeric:tabular-nums}
.wdl .c{text-align:center}.wdl .a{text-align:right}
.bar3{display:flex;gap:2px;height:8px}
.bar3 i{display:block;height:8px;border-radius:4px;min-width:3px}
.bar3 .bh,.sw.bh{background:var(--home)}.bar3 .bd,.sw.bd{background:var(--draw)}.bar3 .ba,.sw.ba{background:var(--away)}
.facts{margin:12px 0 0;font-size:14.5px}
.facts div{display:flex;justify-content:space-between;gap:12px;padding:6px 0;border-top:1px solid var(--line)}
.facts dt{color:var(--ink2)}.facts dd{margin:0;text-align:right;font-variant-numeric:tabular-nums}
.stk{margin-top:4px;font-size:14px;table-layout:fixed}
.stk caption{text-align:left;font-size:13px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--ink2);padding:12px 0 2px}
.stk th.what{text-align:left;font-weight:400;white-space:normal;width:46%;padding-left:0}
.stk tbody th.what b{font-weight:600}
.stk td{font-weight:600}
details{border-top:1px solid var(--line);padding:10px 0}
details:last-of-type{padding-bottom:0}
summary{cursor:pointer;font-weight:600}
details p,details li{font-size:15px}
details ul,details ol{padding-left:20px;margin:8px 0}
footer{margin-top:14px;padding:4px;font-size:13px;color:var(--ink2)}
footer ul{padding-left:18px;margin:6px 0}
a{color:var(--accent)}
@media (min-width:560px){.nl{display:inline}.ns{display:none}main{padding:0 20px 64px}section{padding:20px 20px 18px}.scroll{margin:0 -20px;padding:0 20px 4px}
h1{font-size:44px}table{font-size:15px}.grid td.h,.grid thead th{min-width:34px;width:34px}.grid .club{min-width:120px;width:120px;max-width:120px}}
"""

JS = """
document.querySelectorAll('.sortbar button').forEach(function(b){b.addEventListener('click',function(){
var k=b.dataset.sort,tb=document.querySelector('#xpts tbody'),rows=[].slice.call(tb.rows);
rows.sort(function(x,y){return k==='stand'?x.dataset.stand-y.dataset.stand:y.dataset[k]-x.dataset[k]});
rows.forEach(function(r){tb.appendChild(r)});
document.querySelectorAll('.sortbar button').forEach(function(o){o.setAttribute('aria-pressed',o===b)});});});
"""


def _xpts_section(ctx: dict, order: list[str]) -> str:
    table, xpts = ctx["table_xg"], ctx["xpts"]
    behind = ""
    if ctx["extra_results"]:
        n = len(ctx["extra_results"])
        behind = (f'<p class="warn"><b>Deze tabel loopt t/m {nl_date(ctx["xg_date"])}.</b> Van de {n} '
                  f'{"wedstrijd" if n == 1 else "wedstrijden"} daarna zijn de xG-cijfers nog niet gepubliceerd.</p>')
    diffs = {k: table[k]["points"] - xpts[k] for k in order}
    scale = max(4.0, max(abs(d) for d in diffs.values()))
    rows = []
    for position, k in enumerate(order, start=1):
        d = diffs[k]
        width = abs(d) / scale * 50
        bar = f'<i class="{"n" if d < 0 else ""}" style="width:{width:.1f}%"></i>'
        rows.append(
            f'<tr data-stand="{position}" data-xpts="{xpts[k]:.3f}" data-diff="{d:.3f}">'
            f'<td class="rank">{position}</td><th scope="row" class="club">{club(k)}</th>'
            f'<td>{table[k]["played"]}</td><td><b>{table[k]["points"]}</b></td>'
            f'<td>{nl_num(xpts[k])}</td>'
            f'<td class="diff"><div class="dv"><div class="dbar">{bar}</div>'
            f'<span class="dnum">{nl_num(d, 1, sign=True)}</span></div></td></tr>')
    lucky = max(order, key=lambda k: diffs[k])
    unlucky = min(order, key=lambda k: diffs[k])
    best = max(order, key=lambda k: xpts[k] / max(1, table[k]["played"]))
    take = (f'<b>{escape(config.NAME[lucky])}</b> haalde de meeste punten bovenop wat de kansen waard '
            f'waren ({nl_num(diffs[lucky], 1, sign=True)}). <b>{escape(config.NAME[unlucky])}</b> kwam het '
            f'meest tekort ({nl_num(diffs[unlucky], 1, sign=True)}). Op basis van kansen is '
            f'<b>{escape(config.NAME[best])}</b> tot nu toe de beste ploeg.')
    return f"""
<section id="xpts">
<h2>Verdiende punten</h2>
<p class="sub">Echte punten naast <b>xPts</b>: de punten die een ploeg gemiddeld zou halen met de kansen die ze kreeg en weggaf.</p>
{behind}
<div class="sortbar"><span>Sorteer op</span>
<button type="button" data-sort="stand" aria-pressed="true">Stand</button>
<button type="button" data-sort="xpts" aria-pressed="false">xPts</button>
<button type="button" data-sort="diff" aria-pressed="false">Verschil</button></div>
<table>
<thead><tr><th scope="col"><span title="Positie op de ranglijst">#</span></th><th scope="col" class="club">Club</th>
<th scope="col"><span title="Gespeelde wedstrijden">Wed</span></th><th scope="col"><span title="Punten">Ptn</span></th>
<th scope="col">xPts</th><th scope="col">Verschil</th></tr></thead>
<tbody>{''.join(rows)}</tbody>
</table>
<div class="key"><span><i class="sw"></i>meer punten dan de kansen waard waren</span>
<span><i class="sw n"></i>minder punten dan verdiend</span></div>
<p class="take">{take}</p>
</section>"""


def _points_section(ctx: dict, by_sim: list[str]) -> str:
    sim = ctx["sim"]
    axis_min = (min(sim.points_p10.values()) - 6) // 10 * 10
    axis_max = ((max(sim.points_p90.values()) + 5) // 10 + 1) * 10
    span = axis_max - axis_min

    def x(points: float) -> float:
        return (points - axis_min) / span * 100

    ticks = [t for t in range(0, axis_max + 1, 20) if axis_min < t < axis_max]
    axis = "".join(f'<span style="left:{x(t):.2f}%">{t}</span>' for t in ticks)
    lines = "".join(f'<i class="g" style="left:{x(t):.2f}%"></i>' for t in ticks)
    rows = []
    for k in by_sim:
        lo, hi, mean = sim.points_p10[k], sim.points_p90[k], sim.points_mean[k]
        title = (f"{config.NAME[k]}: gemiddeld {nl_num(mean)} punten; in 8 van de 10 nagespeelde "
                 f"seizoenen tussen {lo} en {hi}")
        rows.append(
            f'<tr title="{escape(title)}"><th scope="row" class="club">{club(k)}</th>'
            f'<td class="avg">{round(mean)}</td>'
            f'<td class="track"><div class="tr">{lines}'
            f'<i class="r" style="left:{x(lo):.2f}%;width:{x(hi) - x(lo):.2f}%"></i>'
            f'<i class="d" style="left:{x(mean):.2f}%"></i>'
            f'<span class="lo" style="right:{100 - x(lo):.2f}%">{lo}</span>'
            f'<span class="hi" style="left:{x(hi):.2f}%">{hi}</span></div></td></tr>')
    return f"""
<section id="eindstand">
<h2>Hoeveel punten aan het eind?</h2>
<p class="sub">De rest van het seizoen is {nl_int(sim.n_sims)} keer nagespeeld. Per club: het gemiddelde eindtotaal en de marge waarbinnen 8 van de 10 nagespeelde seizoenen eindigden.</p>
<table class="pts">
<thead><tr><th scope="col" class="club">Club</th><th scope="col"><span title="Gemiddeld eindtotaal">Gem.</span></th>
<th scope="col" class="track"><div class="axis">{axis}</div></th></tr></thead>
<tbody>{''.join(rows)}</tbody>
</table>
<div class="key"><span><i class="sw d"></i>gemiddeld eindtotaal</span>
<span><i class="sw r"></i>marge: 8 van de 10 keer tussen deze twee getallen</span></div>
</section>"""


def _odds_section(ctx: dict, by_sim: list[str]) -> str:
    sim = ctx["sim"]
    rows = []
    for k in by_sim:
        cells = []
        for i, (key, positions, label, long_label) in enumerate(config.OUTCOMES):
            p = model.outcome_probability(sim, k, positions)
            sep = " sep" if key == "rel_po" else ""
            cells.append(f'<td class="{heat(p)}{sep}" title="{escape(config.NAME[k])} · {escape(long_label)}: '
                         f'{exact(p)}">{pct(p)}</td>')
        rows.append(f'<tr><th scope="row" class="club">{escape(config.SHORT[k])}</th>{"".join(cells)}</tr>')
    head = "".join(
        f'<th scope="col" class="{"sep" if key == "rel_po" else ""}">{escape(label)}</th>'
        for key, _, label, _ in config.OUTCOMES)
    return f"""
<section id="kansen">
<h2>Kans op titel, Europa en degradatie</h2>
<p class="sub">In hoeveel procent van de nagespeelde seizoenen eindigde een club op deze plek? Hoe donkerder het vak, hoe groter de kans.</p>
<table class="odds">
<colgroup><col style="width:30%"><col span="6"></colgroup>
<thead><tr class="grp"><th class="gap"></th><th colspan="4" scope="colgroup">Bovenin</th>
<th colspan="2" scope="colgroup" class="sep">Onderin</th></tr>
<tr><th scope="col" class="club">Club</th>{head}</tr></thead>
<tbody>{''.join(rows)}</tbody>
</table>
<ul class="legend">
<li><b>1e</b>: kampioen, en rechtstreeks naar de Champions League.</li>
<li><b>2e</b>: derde voorronde van de Champions League.</li>
<li><b>3e</b>: tweede voorronde van de Europa League.</li>
<li><b>4–7</b>: play-offs om één ticket voor de voorronde van de Conference League.</li>
<li><b>16e</b>: play-offs tegen degradatie. <b>17–18</b>: rechtstreeks degraderen.</li>
<li>De play-offs zelf zijn niet nagespeeld: je ziet de kans om ze te halen, niet om ze te winnen.</li>
</ul>
</section>"""


def _grid_section(ctx: dict, by_sim: list[str]) -> str:
    sim = ctx["sim"]
    zone_starts = {2, 4, 8, 16, 17}      # wider divider before these positions
    zone_row = ('<th class="club"></th><th>kamp.</th><th class="z" colspan="2">voorr.</th>'
                '<th class="z" colspan="4">play-offs Europa</th><th class="z gap" colspan="8"></th>'
                '<th class="z" colspan="1">p-o</th><th class="z" colspan="2">degr.</th>')
    head = "".join(f'<th scope="col" class="{"z" if p in zone_starts else ""}">{p}</th>'
                   for p in range(1, config.N_TEAMS + 1))
    rows = []
    for k in by_sim:
        cells = []
        for p in range(1, config.N_TEAMS + 1):
            prob = sim.position_prob[k][p - 1]
            z = " z" if p in zone_starts else ""
            text = "" if prob <= 0 else pct(prob, "")
            cells.append(f'<td class="{heat(prob)}{z}" title="{escape(config.NAME[k])} wordt {p}e: '
                         f'{exact(prob)}">{text}</td>')
        rows.append(f'<tr><th scope="row" class="club">{escape(config.SHORT[k])}</th>{"".join(cells)}</tr>')
    scale = "".join(f'<i class="h{level}"></i>' for level in range(8))
    return f"""
<section id="posities">
<h2>Alle eindposities</h2>
<p class="sub">Kans in procenten dat een club op plek 1 tot en met 18 eindigt. Elke rij en elke kolom telt op tot 100.</p>
<div class="scroll" tabindex="0" role="region" aria-label="Kans per eindpositie, horizontaal te scrollen">
<table class="grid">
<thead><tr class="zone">{zone_row}</tr><tr><th scope="col" class="club">Eindpositie</th>{head}</tr></thead>
<tbody>{''.join(rows)}</tbody>
</table>
</div>
<p class="hint">Veeg opzij voor alle 18 posities. Leeg vak: kwam in geen enkele simulatie voor. &lt;1: minder dan een half procent.</p>
<div class="scale"><span>kleine kans</span>{scale}<span>grote kans</span></div>
</section>"""


def _explain_section(ctx: dict) -> str:
    sim, ratings = ctx["sim"], ctx["ratings"]
    promoted = ", ".join(config.NAME[k] for k in ctx["promoted"])
    home_edge = (ratings.home_rate / ratings.away_rate - 1) * 100
    prior = int(ratings.prior_matches)
    return f"""
<section id="uitleg">
<h2>Hoe het werkt</h2>
<details>
<summary>Van xG naar verdiende punten</summary>
<p>Voor elke gespeelde wedstrijd nemen we de xG van beide ploegen. Daarmee berekenen we hoe vaak zo'n wedstrijd in winst, gelijkspel of verlies eindigt, als beide ploegen los van elkaar scoren rond hun xG (een Poisson-verdeling). De verwachte punten zijn dan 3 × de kans op winst + 1 × de kans op gelijkspel. Alle wedstrijden opgeteld geeft de xPts.</p>
<p>Voorbeeld: een ploeg met 2,0 xG tegen 1,0 xG wint ongeveer 6 van de 10 keer en speelt 2 van de 10 keer gelijk: zo'n 2,0 verwachte punten.</p>
</details>
<details>
<summary>Hoe sterk is elke ploeg?</summary>
<p>Per ploeg schatten we een aanvalssterkte (hoeveel xG ze maakt) en een verdedigingssterkte (hoeveel xG ze weggeeft), gecorrigeerd voor de tegenstanders en voor thuisvoordeel. Thuisploegen maken dit seizoen ongeveer {round(home_edge)}% meer xG dan uitploegen.</p>
<p>Na ongeveer {round(len(ctx['matches']) * 2 / config.N_TEAMS)} wedstrijden zit daar nog veel toeval in. Daarom krijgt elke ploeg {prior} denkbeeldige wedstrijden mee op haar niveau van vorig seizoen. Hoe meer er gespeeld is, hoe minder die meetellen. De promovendi ({escape(promoted)}) hebben geen Eredivisie-cijfers van vorig seizoen; zij starten op het gemiddelde niveau van de promovendi van 2025/26.</p>
</details>
<details>
<summary>Het naspelen van het seizoen</summary>
<p>De {len(sim.remaining)} resterende wedstrijden zijn {nl_int(sim.n_sims)} keer nagespeeld. In elke wedstrijd worden de doelpunten geloot op basis van de sterkte van beide ploegen en het thuisvoordeel. Daarna maken we de eindstand op volgens de KNVB-regels: punten, doelsaldo, doelpunten voor en dan het onderlinge resultaat. Is het dan nog gelijk, dan loten we (in het echt volgt waar nodig een beslissingswedstrijd).</p>
<p>Een uitslag waarvan de xG nog niet bekend is, telt wel mee voor de stand, maar nog niet voor de sterkte van de ploegen.</p>
<p>De loting gebruikt een vast startgetal: dezelfde gegevens geven altijd dezelfde uitkomsten.</p>
</details>
<details>
<summary>Wat het model niet weet</summary>
<ul>
<li>Blessures, schorsingen, transfers, trainerswissels en vorm van de laatste weken.</li>
<li>Of een ploeg structureel beter afmaakt of een uitzonderlijke keeper heeft: xG kijkt alleen naar de kwaliteit van de kansen.</li>
<li>Wie de KNVB Beker wint. De bekerwinnaar krijgt een eigen Europees ticket; eindigt die in de top 7, dan doet ook de nummer 8 mee aan de play-offs.</li>
<li>De uitkomst van de play-offs: die zijn niet nagespeeld.</li>
</ul>
<p>Lees de percentages dus als een onderbouwde inschatting, niet als zekerheid. Iets met 10% kans gebeurt gewoon één op de tien keer.</p>
</details>
</section>"""


DAYS = ["maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag"]
GOAL_TEXT = {"title": "kampioen wordt", "top3": "in de top 3 eindigt",
             "top7": "in de top 7 eindigt", "bottom3": "op plek 16–18 eindigt"}


def nl_range(first: date, last: date) -> str:
    if first == last:
        return nl_date(first)
    if (first.month, first.year) == (last.month, last.year):
        return f"{first.day}–{last.day} {MONTHS[last.month - 1]} {last.year}"
    return f"{first.day} {MONTHS[first.month - 1]} – {nl_date(last)}"


def ordinal(n: int) -> str:
    return f"{n}e"


def _document(title: str, description: str, body: str, script: str = "", path: str = "") -> str:
    tail = f"<script>{script}</script>\n" if script else ""
    return f"""<!doctype html>
<html lang="nl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}">
<meta name="robots" content="noindex">
<meta property="og:type" content="website">
<meta property="og:url" content="{config.SITE_URL}{path}">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(description)}">
<style>{CSS}</style>
</head>
<body>
<main>
{body}
</main>
{tail}</body>
</html>
"""


def _stamp(ctx: dict) -> str:
    """Which matches the numbers are based on; shared by both pages."""
    with_xg, extra = len(ctx["matches"]), len(ctx["extra_results"])
    played = with_xg + extra
    if extra:
        stamp = (f'<p class="stamp">Uitslagen t/m <b>{nl_date(ctx["results_date"])}</b> · {played} van '
                 f'{config.TOTAL_MATCHES} wedstrijden gespeeld</p>'
                 f'<p class="pending">Van de laatste {extra} {"wedstrijd is" if extra == 1 else "wedstrijden zijn"} '
                 f'de xG-cijfers nog niet gepubliceerd. De sterkte van de ploegen en de verdiende punten '
                 f'lopen daarom t/m {nl_date(ctx["xg_date"])}; de stand en alle kansen tellen elke uitslag mee.</p>')
    else:
        stamp = (f'<p class="stamp">Bijgewerkt t/m de wedstrijden van <b>{nl_date(ctx["xg_date"])}</b> · '
                 f'{played} van {config.TOTAL_MATCHES} wedstrijden gespeeld</p>')
    if ctx["unlisted"]:
        n = ctx["unlisted"]
        stamp += (f'<p class="pending">Er {"is" if n == 1 else "zijn"} nog {n} '
                  f'{"wedstrijd" if n == 1 else "wedstrijden"} gespeeld waarvan de uitslag nog niet bij '
                  f'de bron staat; die {"telt" if n == 1 else "tellen"} mee bij de volgende update.</p>')
    return stamp


def _sources(ctx: dict) -> str:
    return f"""<footer>
<p><b>Uitslagen t/m {nl_date(ctx["results_date"])}, xG t/m {nl_date(ctx["xg_date"])}</b>; opgehaald op {nl_date(ctx["fetch_date"])}. Deze pagina wordt wekelijks bijgewerkt.</p>
<p>Bronnen:</p>
<ul>
<li>Uitslagen en xG per wedstrijd: <a href="{config.FD_PAGE}">football-data.co.uk</a>.</li>
<li>xG van vorig seizoen (startniveau van de ploegen): <a href="{config.FC_TABLE_PREV_URL}">Eredivisie xG table 2025/26, Football Charts</a>.</li>
<li>Regels voor Europese tickets, play-offs en de eindstand: <a href="{config.KNVB_RULES_URL}">KNVB-reglementen 2026/'27</a>.</li>
<li>Speeldata, uitslagen waarvan de xG nog ontbreekt en controle van de stand: <a href="{config.WIKI_PAGE}">Wikipedia, 2026–27 Eredivisie</a> (CC BY-SA 4.0).</li>
</ul>
<p>Een hobbyproject. Geen wedadvies. Niet verbonden aan de Eredivisie, de KNVB of een club.</p>
</footer>"""


def render(ctx: dict) -> str:
    sim = ctx["sim"]
    order = model.rank_current(ctx["table_xg"])
    by_sim = sorted(config.TEAM_KEYS, key=lambda k: -sim.points_mean[k])
    upcoming = ctx["upcoming"]
    if upcoming:
        n = len(upcoming)
        teaser = (f'De {n} wedstrijden van {nl_range(upcoming[0][0], upcoming[-1][0])}' if n > 1
                  else f'De wedstrijd van {nl_date(upcoming[0][0])}')
    else:
        teaser = "Wat het model van de volgende speelronde verwacht"
    description = (f"Verwachte punten (xPts) en kansen op titel, Europees voetbal en degradatie. "
                   f"Uitslagen t/m {nl_date(ctx['results_date'])}.")
    body = f"""<header>
<p class="kicker">Eredivisie {config.SEASON}</p>
<h1>Verdiend of geluk?</h1>
<p class="lede">Welke clubs staan terecht waar ze staan, en hoe loopt het seizoen waarschijnlijk af? Berekend met de kansen uit elke wedstrijd, niet alleen de uitslagen.</p>
{_stamp(ctx)}
</header>
<a class="cta" href="wedstrijden.html"><span>Komende wedstrijden<small>{teaser}: kansen en wat er op het spel staat</small></span><span class="arrow" aria-hidden="true">→</span></a>
<nav aria-label="Onderdelen"><a href="#xpts">Verdiende punten</a><a href="#eindstand">Eindtotaal</a><a href="#kansen">Kansen</a><a href="#posities">Alle posities</a><a href="#uitleg">Uitleg</a></nav>
<section aria-labelledby="kort">
<h2 id="kort">In het kort</h2>
<dl class="short">
<dt>xG: verwachte doelpunten</dt>
<dd>Elk schot krijgt een kans om erin te gaan: een strafschop ongeveer 0,8, een schot van ver vaak maar 0,03. Tel de schoten van een ploeg op en je weet hoeveel doelpunten haar kansen waard waren.</dd>
<dt>xPts: verdiende punten</dt>
<dd>Het aantal punten dat een ploeg gemiddeld zou pakken met de kansen uit haar wedstrijden. Meer echte punten dan xPts? Dan zat het mee, of er is heel goed afgemaakt. Minder? Dan zat het tegen.</dd>
<dt>Zo lees je de kansen</dt>
<dd>De rest van het seizoen is {nl_int(sim.n_sims)} keer nagespeeld op de computer. "25%" betekent: het gebeurde in 1 op de 4 nagespeelde seizoenen. Het is een inschatting, geen voorspelling.</dd>
</dl>
</section>
{_xpts_section(ctx, order)}
{_points_section(ctx, by_sim)}
{_odds_section(ctx, by_sim)}
{_grid_section(ctx, by_sim)}
{_explain_section(ctx)}
{_sources(ctx)}"""
    return _document(f"Eredivisie {config.SEASON}: verdiend of geluk?", description, body, JS)


# --- The preview page -----------------------------------------------------------

def _match_card(ctx: dict, home: str, away: str, position: dict[str, int],
                attack_rank: dict[str, int], defence_rank: dict[str, int]) -> tuple[str, float]:
    ratings, sim, table = ctx["ratings"], ctx["sim"], ctx["table_now"]
    home_rate, away_rate = ratings.expected_goals(home, away)
    p_home, p_draw, p_away = model.outcome_probabilities(home_rate, away_rate)
    scores = " · ".join(f"{h}–{a} ({pct(p)})" for h, a, p in model.likely_scores(home_rate, away_rate))
    stakes = model.match_stakes(sim, home, away)

    def meta(k: str) -> str:
        return (f'{ordinal(position[k])} · {table[k]["points"]} punten<br>'
                f'aanval {ordinal(attack_rank[k])}<br>verdediging {ordinal(defence_rank[k])}')

    rows, weight = [], 0.0
    for k in (home, away):
        stake = stakes[k]
        if stake is None:
            continue
        weight += stake["swing"]
        cells = "".join(f'<td>{pct(stake[r]) if stake[r] is not None else "–"}</td>'
                        for r in ("win", "draw", "loss"))
        rows.append(f'<tr><th scope="row" class="what"><b>{escape(config.SHORT[k])}</b> '
                    f'{GOAL_TEXT[stake["goal"]]}</th>{cells}</tr>')
    stake_table = ""
    if rows:
        stake_table = (f'<table class="stk"><caption>Op het spel</caption>'
                       f'<thead><tr><th scope="col" class="what">Kans dat…</th><th scope="col">bij winst</th>'
                       f'<th scope="col">gelijk</th><th scope="col">verlies</th></tr></thead>'
                       f'<tbody>{"".join(rows)}</tbody></table>')
    label = (f"{config.NAME[home]} wint {exact(p_home)}, gelijkspel {exact(p_draw)}, "
             f"{config.NAME[away]} wint {exact(p_away)}")
    card = f"""
<section class="match">
<div class="teams">
<div class="t">{escape(config.NAME[home])}</div><div class="t a">{escape(config.NAME[away])}</div>
<div class="m">{meta(home)}</div><div class="m a">{meta(away)}</div>
</div>
<div class="wdl"><div><b>{pct(p_home)}</b>{escape(config.SHORT[home])} wint</div>
<div class="c"><b>{pct(p_draw)}</b>gelijk</div>
<div class="a"><b>{pct(p_away)}</b>{escape(config.SHORT[away])} wint</div></div>
<div class="bar3" role="img" aria-label="{escape(label)}" title="{escape(label)}"><i class="bh" style="flex:{p_home:.4f}"></i><i class="bd" style="flex:{p_draw:.4f}"></i><i class="ba" style="flex:{p_away:.4f}"></i></div>
<dl class="facts">
<div><dt>Verwachte doelpunten</dt><dd>{nl_num(home_rate)} – {nl_num(away_rate)}</dd></div>
<div><dt>Waarschijnlijkste uitslagen</dt><dd>{scores}</dd></div>
</dl>
{stake_table}
</section>"""
    return card, weight


def render_matches(ctx: dict) -> str:
    ratings, sim, upcoming = ctx["ratings"], ctx["sim"], ctx["upcoming"]
    order = model.rank_current(ctx["table_now"])
    position = {k: i + 1 for i, k in enumerate(order)}
    attack_rank = {k: i + 1 for i, k in enumerate(sorted(config.TEAM_KEYS, key=lambda k: -ratings.attack[k]))}
    defence_rank = {k: i + 1 for i, k in enumerate(sorted(config.TEAM_KEYS, key=lambda k: ratings.defence[k]))}

    cards, weights, current_day = [], {}, None
    for day, home, away in upcoming:
        if day != current_day:
            cards.append(f'<h2 class="day">{DAYS[day.weekday()]} {day.day} {MONTHS[day.month - 1]}</h2>')
            current_day = day
        card, weight = _match_card(ctx, home, away, position, attack_rank, defence_rank)
        cards.append(card)
        weights[(home, away)] = weight

    if upcoming:
        when = nl_range(upcoming[0][0], upcoming[-1][0])
        lede = (f"Wat het model verwacht van de {len(upcoming)} wedstrijden van {when}, en wat elke "
                f"uitslag betekent voor de rest van het seizoen.")
        top_home, top_away = max(weights, key=weights.get)
        highlight = (f'<p class="take">Volgens het model staat er het meest op het spel bij '
                     f'<b>{escape(config.NAME[top_home])} – {escape(config.NAME[top_away])}</b>.</p>')
        description = f"Kansen en verwachte doelpunten voor de wedstrijden van {when}."
    else:
        lede = "Zodra de speeldata van de volgende wedstrijden bekend zijn, staat hier de vooruitblik."
        highlight, description = "", "Vooruitblik op de komende wedstrijden."
        cards.append('<section><p>Er zijn nog geen speeldata bekend voor de komende wedstrijden.</p></section>')

    body = f"""<header>
<p class="kicker">Eredivisie {config.SEASON}</p>
<h1>Komende wedstrijden</h1>
<p class="lede">{lede}</p>
{_stamp(ctx)}
</header>
<a class="back" href="./">← Naar de stand, xPts en seizoenskansen</a>
<section aria-labelledby="lezen">
<h2 id="lezen">Zo lees je dit</h2>
<dl class="short">
<dt>De balk</dt>
<dd>De kans op winst voor de thuisploeg, een gelijkspel of winst voor de uitploeg. Die volgt uit de sterkte van beide ploegen (hun xG voor en tegen dit seizoen) en het thuisvoordeel.</dd>
<dt>Aanval en verdediging</dt>
<dd>De plek van de ploeg tussen de 18 clubs volgens het model: "aanval 2e" maakt op één na de meeste kansen, "verdediging 1e" geeft de minste weg.</dd>
<dt>Op het spel</dt>
<dd>Hoe de kans op het seizoensdoel van een ploeg verschuift met de uitslag, geteld in de {nl_int(sim.n_sims)} nagespeelde seizoenen.</dd>
</dl>
<div class="key"><span><i class="sw bh"></i>thuisploeg wint</span><span><i class="sw bd"></i>gelijkspel</span><span><i class="sw ba"></i>uitploeg wint</span></div>
{highlight}
<p class="sub" style="margin-bottom:0">Het model weet niets van blessures, schorsingen of vorm. Lees het als een onderbouwde inschatting.</p>
</section>
{''.join(cards)}
<a class="back" href="./">← Naar de stand, xPts en seizoenskansen</a>
{_sources(ctx)}"""
    return _document(f"Eredivisie {config.SEASON}: komende wedstrijden", description, body,
                     path="wedstrijden.html")
