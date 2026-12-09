"""Self-contained HTML dashboard: token savings, benchmark, and the Graphify map.

No external requests (works offline and on a projector). Charts are inline SVG.
The interactive knowledge graph is Graphify's own graph.html, embedded by
relative path (or copied next to the dashboard with --bundle).
"""
from __future__ import annotations

import html
import json
import shutil
from datetime import datetime
from pathlib import Path

from lyractx import __version__
from lyractx import ledger as _ledger
from lyractx.project import Project
from lyractx.tokens import method

e = html.escape


def n(x) -> str:
    try:
        return f"{int(x):,}"
    except Exception:
        return "-"


def _bars(items: list[tuple[str, int, str, str]], width: int = 980) -> str:
    """items: (label, value, css_class, note). Horizontal bars, longest = full bar width."""
    mx = max((v for _l, v, _c, _n in items), default=1) or 1
    row_h, gap, left, right = 30, 14, 200, 340
    h = len(items) * (row_h + gap)
    out = [f'<svg viewBox="0 0 {width} {h}" role="img" aria-label="Tokens per approach" class="chart">']
    for i, (lab, v, cls, note) in enumerate(items):
        y = i * (row_h + gap)
        w = max(3, (width - left - right) * v / mx)
        out.append(f'<text x="0" y="{y + 20}" class="lbl">{e(lab)}</text>')
        out.append(f'<rect x="{left}" y="{y}" width="{w:.1f}" height="{row_h}" rx="5" class="{cls}"/>')
        out.append(f'<text x="{left + w + 10:.1f}" y="{y + 20}" class="val"><tspan class="num">{n(v)}</tspan>'
                   f'{(" · " + e(note)) if note else ""}</text>')
    out.append("</svg>")
    return "".join(out)


def _lines(timeline: list[dict], width: int = 720, height: int = 260) -> str:
    if len(timeline) < 2:
        return '<p class="muted">Not enough calls yet to draw a curve. Use the tools (or run <code>lyractx bench</code>) and re-generate.</p>'
    pad_l, pad_r, pad_t, pad_b = 54, 14, 14, 34
    W, H = width - pad_l - pad_r, height - pad_t - pad_b
    mx = max(t["baseline"] for t in timeline) or 1
    k = len(timeline)

    def X(i):
        return pad_l + W * i / (k - 1)

    def Y(v):
        return pad_t + H * (1 - v / mx)

    base = " ".join(f"{X(i):.1f},{Y(t['baseline']):.1f}" for i, t in enumerate(timeline))
    ret = " ".join(f"{X(i):.1f},{Y(t['returned']):.1f}" for i, t in enumerate(timeline))
    area = base + " " + " ".join(f"{X(i):.1f},{Y(t['returned']):.1f}" for i, t in reversed(list(enumerate(timeline))))
    out = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="Cumulative tokens with and without lyractx" class="chart">']
    for frac in (0, 0.25, 0.5, 0.75, 1):
        y = pad_t + H * (1 - frac)
        out.append(f'<line x1="{pad_l}" x2="{width - pad_r}" y1="{y:.1f}" y2="{y:.1f}" class="grid"/>')
        out.append(f'<text x="{pad_l - 8}" y="{y + 4:.1f}" text-anchor="end" class="axis">{n(mx * frac)}</text>')
    out.append(f'<polygon points="{area}" class="area"/>')
    out.append(f'<polyline points="{base}" class="l-base" fill="none"/>')
    out.append(f'<polyline points="{ret}" class="l-ret" fill="none"/>')
    out.append(f'<text x="{pad_l}" y="{height - 8}" class="axis">call 1</text>')
    out.append(f'<text x="{width - pad_r}" y="{height - 8}" text-anchor="end" class="axis">call {k}</text>')
    out.append("</svg>")
    return "".join(out)


def _fmt_tok(v: float) -> str:
    return f"{v / 1e6:g}M" if v >= 1e6 else f"{v / 1e3:g}k" if v >= 1e3 else f"{v:g}"


def _percall(series: list[dict], width: int = 760, height: int = 330) -> str:
    """Paired bars per call on a log axis, so a 2% result is as visible as a 100% one, with the multiplier on top."""
    import math

    pts = [x for x in series if x["baseline"] > 0 and x["returned"] > 0]
    if not pts:
        return '<p class="muted">No calls recorded yet. Use the tools (or run <code>lyractx bench</code>) and re-generate.</p>'
    pl, pr, pt, pb = 52, 10, 22, 40
    W, H = width - pl - pr, height - pt - pb
    vals = [x["returned"] for x in pts] + [x["baseline"] for x in pts]
    lo, hi = 10 ** math.floor(math.log10(max(1, min(vals)))), 10 ** math.ceil(math.log10(max(vals)))
    if lo == hi:
        hi = lo * 10

    def Y(v):
        return pt + H * (1 - (math.log10(v) - math.log10(lo)) / (math.log10(hi) - math.log10(lo)))

    k = len(pts)
    slot = W / k
    bw = max(3.0, min(26.0, slot * 0.38))
    out = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="Tokens per call with and without lyractx, log scale" class="chart">']
    e10 = int(math.log10(lo))
    while 10 ** e10 <= hi:
        y = Y(10 ** e10)
        out.append(f'<line x1="{pl}" x2="{width - pr}" y1="{y:.1f}" y2="{y:.1f}" class="grid"/>'
                   f'<text x="{pl - 7}" y="{y + 4:.1f}" text-anchor="end" class="axis">{_fmt_tok(10 ** e10)}</text>')
        e10 += 1
    for i, x in enumerate(pts):
        cx = pl + slot * (i + 0.5)
        yb, yr = Y(x["baseline"]), Y(x["returned"])
        mult = x["baseline"] / x["returned"]
        tip = f'{x["tool"]}: {x["query"]} | baseline {x["baseline"]:,} vs lyractx {x["returned"]:,} tokens ({mult:.0f}x fewer)'
        out.append(f'<g><title>{e(tip)}</title><rect x="{cx - bw - 1:.1f}" y="{yb:.1f}" width="{bw:.1f}" height="{pt + H - yb:.1f}" class="b-grep" rx="2"/>'
                   f'<rect x="{cx + 1:.1f}" y="{yr:.1f}" width="{bw:.1f}" height="{pt + H - yr:.1f}" class="b-cg" rx="2"/>')
        if slot >= 34:
            out.append(f'<text x="{cx:.1f}" y="{yb - 5:.1f}" text-anchor="middle" class="num" style="font-size:12px">{mult:.0f}×</text>')
        out.append("</g>")
        if k <= 12 or i % max(1, k // 10) == 0:
            out.append(f'<text x="{cx:.1f}" y="{height - 22}" text-anchor="middle" class="axis">{e(x["tool"].replace("lyractx_", ""))}</text>'
                       f'<text x="{cx:.1f}" y="{height - 9}" text-anchor="middle" class="axis">#{i + 1}</text>')
    out.append("</svg>")
    return "".join(out)


def _saved_line(timeline: list[dict], width: int = 760, height: int = 300) -> str:
    """Cumulative tokens SAVED: one line that visibly climbs, instead of two lines where one hugs zero."""
    if len(timeline) < 2:
        return '<p class="muted">Not enough calls yet to draw a curve.</p>'
    pl, pr, pt, pb = 58, 70, 18, 34
    W, H = width - pl - pr, height - pt - pb
    sv = [t["baseline"] - t["returned"] for t in timeline]
    mx = max(sv) or 1
    k = len(sv)
    X = lambda i: pl + W * i / (k - 1)  # noqa: E731
    Y = lambda v: pt + H * (1 - v / mx)  # noqa: E731
    line = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(sv))
    out = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="Estimated cumulative context tokens avoided" class="chart">']
    for frac in (0, 0.25, 0.5, 0.75, 1):
        y = pt + H * (1 - frac)
        out.append(f'<line x1="{pl}" x2="{width - pr}" y1="{y:.1f}" y2="{y:.1f}" class="grid"/><text x="{pl - 7}" y="{y + 4:.1f}" text-anchor="end" class="axis">{n(mx * frac)}</text>')
    out.append(f'<polygon points="{pl},{pt + H} {line} {X(k - 1):.1f},{pt + H}" class="area" style="opacity:.28"/><polyline points="{line}" class="l-ret" fill="none"/>')
    out.append(f'<circle cx="{X(k - 1):.1f}" cy="{Y(sv[-1]):.1f}" r="4.5" fill="var(--cg)"/><text x="{X(k - 1) + 8:.1f}" y="{Y(sv[-1]) + 4:.1f}" class="num" style="font-size:13px">{n(sv[-1])}</text>')
    out.append(f'<text x="{pl}" y="{height - 8}" class="axis">call 1</text><text x="{X(k - 1):.1f}" y="{height - 8}" text-anchor="end" class="axis">call {k}</text></svg>')
    return "".join(out)


def _tradeoff(bench: dict, width: int = 760, height: int = 320) -> str:
    """Efficiency vs accuracy: tokens (log, left = cheaper) against tasks answered. Up and to the left wins."""
    import math

    t = bench["totals"]
    nt = max(1, t["tasks"])
    pts = [("lyractx", t["lyractx_tokens"], t["answered"] / nt, "var(--cg)", "answered with exact code"),
           ("grep + read", t["naive_tokens"], t["naive_answered"] / nt, "var(--grep)", "whole files"),
           ("Graphify + read", t["graphify_read_tokens"], t["graphify_answered"] / nt, "var(--gfyread)", "map, then whole files"),
           ("Graphify alone", t["graphify_tokens"], t["graphify_answered"] / nt, "var(--gfy)", "map only, no source code")]
    pts = [x for x in pts if x[1] > 0]
    if not pts:
        return '<p class="muted">Run <code>lyractx bench</code> to see this view.</p>'
    pl, pr, pt, pb = 52, 24, 26, 44
    W, H = width - pl - pr, height - pt - pb
    ymin = max(0.0, math.floor(min(x[2] for x in pts) * 10 - 2) / 10)  # zoom the accuracy axis; labelled on the chart
    lo = 10 ** math.floor(math.log10(min(x[1] for x in pts)))
    hi = 10 ** math.ceil(math.log10(max(x[1] for x in pts)))
    X = lambda v: pl + W * (math.log10(v) - math.log10(lo)) / max(1e-9, math.log10(hi) - math.log10(lo))  # noqa: E731
    Y = lambda a: pt + H * (1 - (a - ymin) / (1 - ymin))  # noqa: E731
    out = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="Tokens versus tasks answered" class="chart">']
    for a in [ymin + (1 - ymin) * f for f in (0, 0.25, 0.5, 0.75, 1)]:
        out.append(f'<line x1="{pl}" x2="{width - pr}" y1="{Y(a):.1f}" y2="{Y(a):.1f}" class="grid"/><text x="{pl - 7}" y="{Y(a) + 4:.1f}" text-anchor="end" class="axis">{a * 100:.0f}%</text>')
    if ymin > 0:
        out.append(f'<text x="{pl + 8}" y="{pt + H - 8}" class="axis">y axis: tasks answered, zoomed (starts at {ymin * 100:.0f}%, not 0)</text>')
    e10 = int(math.log10(lo))
    while 10 ** e10 <= hi:
        out.append(f'<text x="{X(10 ** e10):.1f}" y="{height - 24}" text-anchor="middle" class="axis">{_fmt_tok(10 ** e10)}</text>')
        e10 += 1
    out.append(f'<text x="{pl + W / 2:.0f}" y="{height - 6}" text-anchor="middle" class="axis">tokens put in context for the benchmark tasks (log scale, fewer is better →)</text>')
    pts.sort(key=lambda x: x[1])
    for i, (name, tok, acc, col, note) in enumerate(pts):
        x, y = X(tok), Y(acc)
        lvl = i % 2                       # stagger labels on two rows below the points so ties never overlap
        ly = y + 34 + lvl * 40
        anchor = "end" if x > pl + W * 0.72 else "start"
        dx = -6 if anchor == "end" else 6
        out.append(f'<g><title>{e(name)}: {tok:,} tokens, {acc * 100:.0f}% answered ({note})</title>'
                   f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{y + 8:.1f}" y2="{ly - 14:.1f}" stroke="{col}" stroke-width="1.5" stroke-dasharray="3 3"/>'
                   f'<circle cx="{x:.1f}" cy="{y:.1f}" r="8" fill="{col}"/>'
                   f'<text x="{x + dx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" class="lbl" style="font-size:13px;font-weight:600">{e(name)}</text>'
                   f'<text x="{x + dx:.1f}" y="{ly + 15:.1f}" text-anchor="{anchor}" class="axis">{tok:,} tokens · {acc * 100:.0f}% answered</text></g>')
    out.append("</svg>")
    return "".join(out)


def _chart_card(head: dict, head_label: str, bench: dict | None) -> str:
    ser = head.get("series") or []
    ratios = sorted(x["baseline"] / x["returned"] for x in ser if x["baseline"] > 0 and x["returned"] > 0)
    med = ratios[len(ratios) // 2] if ratios else 0
    tabs = [("pc", "Per call", _percall(ser),
             f'Each pair is one tool call: grey = modeled grep + read context, teal = what lyractx returned (log scale). '
             + (f'<b>Typical call: {med:.0f}× fewer tokens.</b>' if med else "")),
            ("sv", "Context tokens avoided", _saved_line(head["timeline"]), "Estimated running difference against the modeled baseline.")]
    if bench:
        t = bench["totals"]
        tabs.append(("ea", "Efficiency vs accuracy", _tradeoff(bench),
                     f'Same {t["tasks"]} questions, four approaches. <b>lyractx answered {t["answered"]}/{t["tasks"]} with exact source code using '
                     f'{100 - t["saved_pct"]:.0f}% of the tokens</b> of grep + read ({t["naive_answered"]}/{t["tasks"]}). "Answered" = expected symbol present; for lyractx its source code must be too. '
                     f'Graphify alone finds the symbol but returns no code.'))
    tabs.append(("cu", "Cumulative", _lines(head["timeline"]), "Both running totals on one linear axis; the lyractx line hugs zero because it is so small."))
    btns = "".join(f'<button type="button" class="tab{" on" if i == 0 else ""}" data-t="{k}">{e(lbl)}</button>' for i, (k, lbl, _, _) in enumerate(tabs))
    panels = "".join(f'<div class="tp" data-p="{k}"{"" if i == 0 else " hidden"}>{svg}<p class="sub" style="margin-top:6px">{cap}</p></div>'
                     for i, (k, _, svg, cap) in enumerate(tabs))
    legend = ('<div class="legend"><span><i class="dot" style="background:var(--grep)"></i>without lyractx (baseline)</span>'
              '<span><i class="dot" style="background:var(--cg)"></i>with lyractx</span></div>')
    return (f'<section class="card"><h2>Efficiency and accuracy</h2><div class="sub">{e(head_label)}</div>'
            f'<div class="tabs">{btns}</div>{panels}{legend}</section>')


def _kpi(label: str, value: str, sub: str = "", accent: bool = False) -> str:
    return (f'<div class="kpi{" accent" if accent else ""}"><div class="k-l">{e(label)}</div>'
            f'<div class="k-v">{value}</div><div class="k-s">{e(sub)}</div></div>')


TAB_JS = '''<script>document.querySelectorAll(".card").forEach(function(c){var b=c.querySelectorAll(".tab");b.forEach(function(x){x.onclick=function(){b.forEach(function(y){y.classList.toggle("on",y===x)});c.querySelectorAll(".tp").forEach(function(p){p.hidden=p.dataset.p!==x.dataset.t})}})})</script>'''


def _fold(fid: str, title: str, summary: str, body: str, open_: bool = False) -> str:
    return (f'<section class="card fold" id="{fid}"><details{" open" if open_ else ""}><summary><span class="ft">{e(title)}</span>'
            f'<span class="fs">{e(summary)}</span></summary><div class="fb">{body}</div></details></section>')


THEME_JS = """<script>(function(){var root=document.documentElement,b=document.getElementById("theme-toggle");if(!b)return;function apply(t){root.dataset.colorTheme=t;b.textContent=t==="light"?"Dark mode":"Light mode";b.setAttribute("aria-pressed",String(t==="light"));}var t="dark";try{if(localStorage.getItem("lyractx-report-theme")==="light")t="light";}catch(e){}apply(t);b.addEventListener("click",function(){var next=root.dataset.colorTheme==="light"?"dark":"light";apply(next);try{localStorage.setItem("lyractx-report-theme",next);}catch(e){}});})();</script>"""

CSS = """

:root{
  color-scheme:dark;
  --surface-1:#4c3d8f;--surface-2:#3a3f66;--surface-3:#1a1f3a;--surface-4:#151a30;--surface-5:#241f47;--surface-6:#4c3f8a;--surface-7:#2b2414;--surface-8:#6b5420;--surface-9:#171c38;--surface-10:#3f3a78;--surface-11:#161b33;--surface-12:#c4b5fd;--surface-13:#1a1f3a;--surface-14:#2c3358;--surface-15:#3d3f7a;--surface-16:#161a33;--surface-17:#1e2347;--surface-18:#c4b5fd;--surface-19:#151a35;--surface-20:#5a4fb0;--surface-21:#5b4bb8;--surface-22:#1c1a40;--surface-23:#151a30;--surface-24:#1f6f55;--surface-25:#112a2a;--surface-26:#7a6224;--surface-27:#2b2414;--surface-28:#0f1326;--surface-29:#5a5aa0;--surface-30:#221e4a;--surface-31:#0c1020;--surface-32:#0b0f1e;--surface-33:#4a4290;--surface-34:#1c1a40;
  --bg:#101426;--card:#161b33;--ink:#E2E8F0;--mut:#94A3B8;--line:#262c4a;--brand:#A78BFA;--brand2:#38BDF8;--grep:#64748b;--gfy:#38BDF8;--gfyread:#FBBF24;--cg:#A78BFA;--bad:#F87171;--ok:#34D399;--warn:#FBBF24;
  --font-ui:system-ui,-apple-system,'Segoe UI',Inter,Roboto,sans-serif;--font-mono:ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:60px}
body{
  margin:0;background:var(--bg);color:var(--ink);
  font:14px/1.6 var(--font-ui);
  -webkit-font-smoothing:antialiased;
}
::selection{background:var(--surface-1);color:#fff}
.wrap{max-width:1220px;margin:0 auto;padding:30px 24px 66px}
header{
  display:flex;align-items:flex-start;justify-content:space-between;flex-wrap:wrap;gap:18px;
  border-bottom:1px solid var(--line);margin-bottom:22px;padding-bottom:20px;
}
.brand{display:flex;align-items:center;gap:14px;min-width:0}
.logo{
  width:44px;height:44px;flex-shrink:0;border-radius:8px;border:1px solid var(--surface-2);
  background:var(--surface-3);display:grid;place-items:center;color:var(--brand);
}
h1{font-size:24px;line-height:1.25;margin:0 0 7px;letter-spacing:-.05em;font-weight:700}
h2{font-size:15px;line-height:1.4;margin:0 0 5px;font-weight:740;letter-spacing:-.02em}
.sub{color:var(--mut);font-size:12px;line-height:1.65}
.chips{display:flex;flex-wrap:wrap;gap:7px;align-items:center}
.chip{
  background:var(--surface-4);border:1px solid var(--line);color:var(--mut);
  border-radius:5px;padding:4px 9px;font-size:11.5px;white-space:normal
}
.chip b{color:var(--ink);font-weight:700}
.badge{
  display:inline-block;vertical-align:middle;margin-left:7px;
  background:var(--surface-5);border:1px solid var(--surface-6);border-radius:4px;
  color:var(--brand);padding:3px 7px;font-size:10px;letter-spacing:0;font-weight:650
}
.badge.warn{background:var(--surface-7);border-color:var(--surface-8);color:var(--warn)}
.grid4{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:11px;margin-bottom:14px}
.kpi{
  background:var(--card);border:1px solid var(--line);border-radius:7px;
  padding:17px 18px;min-width:0
}
.kpi.accent{background:var(--surface-9);border:1px solid var(--surface-10);color:var(--ink)}
.kpi.accent .k-l,.kpi.accent .k-s{color:var(--mut)}
.kpi.accent .k-v{color:var(--brand)}
.k-l{font-size:11px;color:var(--mut);font-weight:600;text-transform:uppercase;letter-spacing:.09em}
.k-v{font-size:32px;font-weight:780;line-height:1.25;margin:8px 0 6px;letter-spacing:-.07em;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
.k-s{font-size:11px;color:var(--mut);line-height:1.55}
.card{background:var(--card);border:1px solid var(--line);border-radius:7px;padding:19px 20px;margin-bottom:14px;min-width:0;overflow-x:auto}
.two{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
.chart{width:100%;height:auto;display:block;min-width:0}
.chart .lbl{font-size:13px;fill:var(--ink)}
.chart .val{font-size:12px;fill:var(--mut)}
.chart .num{fill:var(--ink);font-weight:700}
.chart .axis{font-size:10.5px;fill:var(--mut)}
.chart .grid{stroke:var(--line);stroke-width:1;stroke-dasharray:3 4}
.b-grep{fill:var(--grep)}.b-gfy{fill:var(--gfy)}
.b-gfyread{fill:var(--gfyread)}.b-cg{fill:var(--cg)}
.area{fill:var(--cg);opacity:.1}
.l-base{stroke:var(--grep);stroke-width:2}
.l-ret{stroke:var(--cg);stroke-width:2.5}
.legend{display:flex;gap:15px;flex-wrap:wrap;font-size:11.5px;color:var(--mut);margin-top:12px}
.dot{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:6px;vertical-align:0}
table{width:100%;border-collapse:collapse;font-size:12px}
th,td{padding:10px 9px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{color:var(--mut);font-weight:650;font-size:10px;text-transform:uppercase;letter-spacing:.08em}
td.r,th.r{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
tbody tr:hover{background:var(--surface-11)}
.ok{color:var(--ok);font-weight:700}.no{color:var(--bad);font-weight:700}
.muted{color:var(--mut)}
code,.k-v,td.r,.chip b{font-family:var(--font-mono)}
code{color:var(--surface-12);background:var(--surface-13);border:1px solid var(--surface-14);padding:1px 5px;border-radius:3px;font-size:12px;overflow-wrap:anywhere}
iframe{width:100%;height:550px;border:1px solid var(--line);border-radius:5px;background:var(--bg)}
.btn{display:inline-block;border:1px solid var(--surface-15);border-radius:5px;padding:6px 12px;font:inherit;font-size:12px;color:var(--brand);text-decoration:none;background:var(--surface-16)}
.btn:hover{background:var(--surface-17);border-color:var(--brand)}
a{color:var(--brand)}a:hover{color:var(--surface-18)}
details{margin-top:6px}summary{cursor:pointer;color:var(--brand);font-weight:650}
details>summary{list-style:none}details>summary::-webkit-details-marker{display:none}
.callout{border-left:3px solid var(--brand);background:var(--surface-19);padding:11px 13px;border-radius:0 4px 4px 0;font-size:12.5px}
.fold{padding:0}.fold>details{margin:0}
.fold>details>summary{display:flex;align-items:center;flex-wrap:wrap;gap:12px;padding:15px 19px;color:var(--ink)}
.fold>details>summary::after{content:"+ expand";margin-left:auto;color:var(--brand);font-size:11px;font-weight:650}
.fold>details[open]>summary::after{content:"− collapse"}
.ft{font-weight:740;font-size:14px}.fs{color:var(--mut);font-size:11.5px;font-weight:400}
.fb{padding:0 19px 18px}
.nav{
  position:sticky;top:0;z-index:5;display:flex;gap:7px;flex-wrap:wrap;
  padding:9px 0;margin:-9px 0 18px;background:var(--bg);
}
.nav a{
  border:1px solid var(--line);background:var(--card);border-radius:5px;
  padding:6px 10px;color:var(--mut);text-decoration:none;font-size:12px;
}
.nav a:hover{color:var(--brand);border-color:var(--surface-20)}
.nav a[aria-current=page]{color:var(--brand);border-color:var(--surface-21);background:var(--surface-22);font-weight:700}
.nav-icon{display:inline-block;width:20px;font-size:15px;color:var(--mut)}
.flow{display:flex;flex-wrap:wrap;align-items:center;gap:7px;margin:10px 0}
.flow .st{border:1px solid var(--line);border-radius:4px;padding:6px 10px;font-size:12px;background:var(--surface-23)}
.flow .st.g{border-color:var(--surface-24);background:var(--surface-25)}
.flow .st.w{border-color:var(--surface-26);background:var(--surface-27)}
.flow .ar{color:var(--mut)}
.tabs{display:flex;gap:5px;flex-wrap:wrap;margin:15px 0 12px}
.tab{
  border:1px solid var(--line);background:var(--surface-28);color:var(--mut);
  border-radius:4px;padding:6px 10px;font:inherit;font-size:11.5px;cursor:pointer
}
.tab:hover{border-color:var(--surface-29);color:var(--ink)}
.tab.on{background:var(--surface-30);border-color:var(--surface-21);color:var(--brand);font-weight:700}
.tp[hidden],.views>[hidden],details[hidden]{display:none!important}
footer{color:var(--mut);font-size:11.5px;margin-top:25px;border-top:1px solid var(--line);padding-top:16px}
.record-search{
  display:block;width:100%;padding:10px 12px;border:1px solid var(--line);
  border-radius:4px;background:var(--surface-31);color:var(--ink);font:inherit;margin:12px 0
}
.record-search::placeholder{color:var(--mut)}
.record-search:focus-visible,.tab:focus-visible,.nav a:focus-visible,.btn:focus-visible,summary:focus-visible{outline:2px solid var(--brand);outline-offset:3px}
.views #memory .grid4{grid-template-columns:repeat(2,minmax(0,1fr))}
.record{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px;padding:12px;background:var(--surface-32);border:1px solid var(--line);border-radius:4px}
@media(min-width:1100px){
  .wrap{max-width:1480px;padding-left:228px;position:relative}
  .nav{
    position:fixed;left:max(14px,calc((100vw - 1480px)/2 + 14px));top:24px;
    width:194px;display:flex;flex-direction:column;gap:4px;
    margin:0;padding:12px;background:var(--card);border:1px solid var(--line);border-radius:7px
  }
  .nav::before{content:"NAVIGATION";font-size:10px;letter-spacing:.14em;color:var(--mut);padding:4px 9px 9px}
  .nav a{border:1px solid transparent;border-radius:4px;padding:8px 9px;background:transparent}
  .nav a[aria-current=page]{border-color:var(--surface-33);background:var(--surface-34)}
}
@media(max-width:1099px){
  .two{grid-template-columns:1fr!important}
}
@media(max-width:720px){
  .wrap{padding:18px 12px 42px}
  header{gap:12px;padding-bottom:16px}
  h1{font-size:21px}
  .badge{margin-left:0;margin-top:7px}
  .grid4,.views #memory .grid4{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
  .kpi{padding:12px}
  .k-v{font-size:25px}
  .card{padding:14px}
  .nav{flex-wrap:nowrap;overflow-x:auto;padding-bottom:10px}
  .nav a{flex:none;white-space:nowrap}
  .nav-icon{width:auto;margin-right:5px}
  th,td{padding:8px 6px}
  iframe{height:410px}
}
@media(max-width:420px){.grid4,.views #memory .grid4{grid-template-columns:1fr}}
@media(min-width:721px){#top{grid-template-columns:repeat(auto-fit,minmax(230px,1fr))}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}

.theme-toggle{cursor:pointer;white-space:nowrap}
:root[data-color-theme="light"]{color-scheme:light;--bg:#f8fafc;--card:#ffffff;--ink:#0f172a;--mut:#475569;--line:#cbd5e1;--brand:#6d28d9;--brand2:#0369a1;--grep:#64748b;--gfy:#0369a1;--gfyread:#b45309;--cg:#6d28d9;--bad:#b91c1c;--ok:#047857;--warn:#92400e;--surface-1:#6d28d9;--surface-2:#c4b5fd;--surface-3:#f3efff;--surface-4:#f1f5f9;--surface-5:#ede9fe;--surface-6:#c4b5fd;--surface-7:#fffbeb;--surface-8:#d6b45e;--surface-9:#f5f3ff;--surface-10:#c4b5fd;--surface-11:#f1f5f9;--surface-12:#5b21b6;--surface-13:#f1f5f9;--surface-14:#cbd5e1;--surface-15:#c4b5fd;--surface-16:#f5f3ff;--surface-17:#ede9fe;--surface-18:#4c1d95;--surface-19:#f5f3ff;--surface-20:#8b5cf6;--surface-21:#a78bfa;--surface-22:#ede9fe;--surface-23:#f1f5f9;--surface-24:#6ee7b7;--surface-25:#ecfdf5;--surface-26:#e0b94f;--surface-27:#fffbeb;--surface-28:#f8fafc;--surface-29:#a78bfa;--surface-30:#ede9fe;--surface-31:#ffffff;--surface-32:#f8fafc;--surface-33:#a78bfa;--surface-34:#ede9fe;}
@media print{:root,:root[data-color-theme="dark"],:root[data-color-theme="light"]{color-scheme:light;--bg:#f8fafc;--card:#ffffff;--ink:#0f172a;--mut:#475569;--line:#cbd5e1;--brand:#6d28d9;--brand2:#0369a1;--grep:#64748b;--gfy:#0369a1;--gfyread:#b45309;--cg:#6d28d9;--bad:#b91c1c;--ok:#047857;--warn:#92400e;--surface-1:#6d28d9;--surface-2:#c4b5fd;--surface-3:#f3efff;--surface-4:#f1f5f9;--surface-5:#ede9fe;--surface-6:#c4b5fd;--surface-7:#fffbeb;--surface-8:#d6b45e;--surface-9:#f5f3ff;--surface-10:#c4b5fd;--surface-11:#f1f5f9;--surface-12:#5b21b6;--surface-13:#f1f5f9;--surface-14:#cbd5e1;--surface-15:#c4b5fd;--surface-16:#f5f3ff;--surface-17:#ede9fe;--surface-18:#4c1d95;--surface-19:#f5f3ff;--surface-20:#8b5cf6;--surface-21:#a78bfa;--surface-22:#ede9fe;--surface-23:#f1f5f9;--surface-24:#6ee7b7;--surface-25:#ecfdf5;--surface-26:#e0b94f;--surface-27:#fffbeb;--surface-28:#f8fafc;--surface-29:#a78bfa;--surface-30:#ede9fe;--surface-31:#ffffff;--surface-32:#f8fafc;--surface-33:#a78bfa;--surface-34:#ede9fe;} .nav,.theme-toggle{display:none}.wrap{max-width:100%;padding:0}.card,.kpi{break-inside:avoid}}
"""

def _usd(v: float) -> str:
    return f"-${abs(v):.4f}" if v < 0 else f"${v:.4f}"


def _load_ab(project: Project) -> dict | None:
    p = project.lyractx_dir / "ab.json"
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
    except Exception:
        return None


def _retrieval_card(project: Project) -> str:
    p = project.lyractx_dir / "retrieval.json"
    try:
        res = json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
    except Exception:
        res = None
    if not res:
        return ""
    t = res["totals"]
    rows = ""
    for r in res["tasks"]:
        k, h = r["keyword"], r["hybrid"]
        cell = lambda a: ('<span class="badge">found</span>' if a["hit"] else '<span class="badge warn">missed</span>')  # noqa: E731
        rows += (f"<tr><td>{e(r['question'][:80])}</td><td class='r'>{cell(k)}</td><td class='r'>{cell(h)}</td>"
                 f"<td class='r'>{k['tokens']:,} → {h['tokens']:,}</td></tr>")
    warn = ('<p class="sub" style="color:var(--bad)">Hybrid missed questions that keyword search found: do not ship this model or setting for this repo.</p>'
            if t["lost"] else "")
    body = (f'<p class="sub">Same questions asked of <code>lyractx_pack</code> twice: keyword only, then keyword + semantic ({e(str(res.get("model")))}). '
            f'Found means every expected symbol or string is in the result. Run <code>lyractx eval</code> to refresh.</p>'
            f'<div style="overflow:auto"><table><thead><tr><th>Question</th><th class="r">Keyword</th><th class="r">Hybrid</th><th class="r">Tokens returned</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div>{warn}')
    return _fold("retrieval", "Semantic search: keyword vs hybrid",
                 f"found {t['keyword_hits']}/{t['n']} → {t['hybrid_hits']}/{t['n']} · gained {t['gained']}, lost {t['lost']}", body, open_=True)


def _signed(v: float, digits: int = 4) -> str:
    return f"-${abs(v):.{digits}f}" if v < 0 else f"${v:.{digits}f}"


def _ab_card(project: Project) -> str:
    ab = _load_ab(project)
    if not ab:
        return ('<section class="card" id="ab"><h2>Measured A/B</h2><p class="sub">Not run yet. <code>lyractx ab --yes</code> answers your benchmark questions in '
                'headless Claude Code with and without lyractx and records the <b>real</b> tokens and cost the CLI reports. It spends real usage '
                '(capped; default $5), so it is never run automatically.</p></section>')
    t = ab["totals"]
    kp = "".join([
        _kpi("Measured cost saved" if t["cost_saved"] >= 0 else "Measured cost INCREASE", _signed(abs(t["cost_saved"])),
             f"${t['control_cost']:.4f} → ${t['treat_cost']:.4f} ({abs(t['cost_saved_pct'])}% {'less' if t['cost_saved'] >= 0 else 'more'})", accent=t["cost_saved"] >= 0),
        _kpi("Context tokens saved" if t["context_saved"] >= 0 else "Context tokens increase", n(abs(t["context_saved"])),
             f"{n(t['control_context'])} → {n(t['treat_context'])} ({abs(t['context_saved_pct'])}%)"),
        _kpi("Expected symbols found", f"{t['treat_hits']}/{t['hit_known']}", f"without lyractx {t['control_hits']}/{t['hit_known']}"),
        _kpi("Runs", n(ab["paired_tasks"] * ab["repeats"] * 2), f"{ab['repeats']} per task per arm · model {ab['model']}"),
    ])
    rows = ""
    for r in ab["tasks"]:
        c, g = r["control"], r["treat"]
        if not (c["runs"] and g["runs"]):
            continue
        sv = f"{100 * (c['cost'] - g['cost']) / c['cost']:.0f}%" if c["cost"] else "-"
        tv = lambda a, b: f"{a:g} → {b:g}" if (a or b) else "-"  # noqa: E731
        rows += (f"<tr><td>{e(r['question'][:60])}</td><td class='r'>${c['cost']:.4f}</td><td class='r'>${g['cost']:.4f}</td><td class='r'>{sv}</td>"
                 f"<td class='r'>{n(c['context'])} → {n(g['context'])}</td><td class='r'>{tv(c.get('turns', 0), g.get('turns', 0))}</td>"
                 f"<td class='r'>{n(c.get('cache_creation', 0))} → {n(g.get('cache_creation', 0))}</td><td class='r'>{n(c['output'])} → {n(g['output'])}</td>"
                 f"<td class='r'>{c['hits']}/{c['hit_known']} · {g['hits']}/{g['hit_known']}</td></tr>")
    note = (f"<p class='sub'>Real usage and cost reported by <code>claude -p --output-format json</code>, including caching and every turn. Medians over repeats. "
            f"Both arms read-only, same model and prompt, fresh session each run. “Found” only checks the expected symbols appear; the answers are saved in "
            f"<code>{e(str(ab['answers_dir']))}</code> so you can judge quality yourself. Run {e(ab['ts'])}"
            + (f"; <b>{e(ab['aborted'])}</b>" if ab.get("aborted") else "") + (f"; {ab['failed_runs']} failed run(s) excluded" if ab.get("failed_runs") else "") + ".</p>")
    return (f'<section class="card fold" id="ab"><details open><summary><span class="ft">Measured A/B (real runs)</span>'
            f'<span class="fs">cost ${t["control_cost"]:.2f} → ${t["treat_cost"]:.2f} · {abs(t["cost_saved_pct"])}% {"saved" if t["cost_saved"] >= 0 else "more"}</span></summary><div class="fb">'
            f'<div class="grid4" style="margin-top:6px">{kp}</div>'
            f'<div style="overflow:auto"><table><thead><tr><th>Question</th><th class="r">Without $</th><th class="r">With $</th><th class="r">Saved</th>'
            f'<th class="r">Context tokens</th><th class="r">Turns</th><th class="r">Cache-write tokens</th><th class="r">Output tokens</th><th class="r">Found</th></tr></thead><tbody>{rows}</tbody></table></div>'
            f'<p class="sub">Arrows read without → with lyractx. If cost is up while context is flat, look at turns, cache-write (billed at a premium for each fresh session) and output.</p>{note}</div></details></section>')


def _routing_card(project: Project, recs: list[dict], price: float) -> str:
    from lyractx import router, usage

    cfg = router.config(project)
    rs = router.summarize(recs, cfg)
    firsts = [r.get("ts") for r in recs if r.get("source") in ("agent", "cli") and r.get("ts")]
    u = usage.scan(project.root, cfg, since=min(firsts) if firsts else None)
    mod = lambda c, t: (cfg["models"].get(c) or {}).get(t) or "-"  # noqa: E731

    # ---- explainer (collapsed)
    flow = ('<div class="flow"><span class="st">Task typed in /lyractx</span><span class="ar">→</span><span class="st">lyractx_route scores it<br>(wording + graph size)</span>'
            '<span class="ar">→</span><span class="st g">light enough: the cheap model (e.g. Haiku) answers</span></div>'
            '<div class="flow"><span class="st">lyractx_route says it is too hard</span><span class="ar">→</span>'
            '<span class="st w">prints "Escalating to &lt;model&gt;…"</span><span class="ar">→</span>'
            '<span class="st w">a stronger-model subagent (Sonnet / Opus) does the work</span><span class="ar">→</span><span class="st g">same answer, no re-typing</span></div>')
    status_rows = "".join(f"<tr><td><code>{k}</code></td><td>{v}</td></tr>" for k, v in [
        ("routed", "the running tier matched the decision; savings are credited"),
        ("escalate", "the pinned light model was too weak, so the task was handed to a stronger one (or stopped, on clients that cannot hand off)"),
        ("session", "ran on the session's own model on purpose (/lyractx-deep); counted as a missed downgrade if a cheaper tier would do"),
        ("overpowered", "ran on a stronger tier than needed"),
        ("advisory", "decision only; nothing verified which model ran, so no savings are claimed")])
    client_rows = "".join(f"<tr><td>{c}</td><td>{h}</td><td>{v}</td></tr>" for c, h, v in [
        ("Claude Code", "<code>/lyractx</code> pinned to the light model; hard tasks hand off to a Sonnet/Opus subagent automatically", "transcripts (<code>lyractx usage</code>)"),
        ("Copilot (VS Code)", "<code>/lyractx</code> pinned only if <code>routing.models.copilot.light</code> is set; hard tasks need <code>/lyractx-deep</code>", "not available"),
        ("Codex", "<code>lyractx codex \"task\"</code> picks the tier and runs <code>codex exec -m &lt;model&gt;</code>; the prompt file alone is advisory", "launcher knows the model it passed")])
    tier_rows = "".join(f"<tr><td>{t}</td><td>{e(mod('claude', t))}</td><td>{e(mod('codex', t))}</td><td class='r'>${cfg['prices'][t][0]:g} / ${cfg['prices'][t][1]:g}</td></tr>" for t in router.TIERS)
    explain = _fold_inner("How routing works, statuses and client support",
        flow + '<h2 style="font-size:15px;margin-top:12px">Statuses</h2><table><tbody>' + status_rows + '</tbody></table>'
        '<h2 style="font-size:15px;margin-top:14px">Per client</h2><table><thead><tr><th>Client</th><th>How the model is switched</th><th>Verified by</th></tr></thead><tbody>' + client_rows + '</tbody></table>'
        '<h2 style="font-size:15px;margin-top:14px">Tiers, models and prices used for estimates</h2><table><thead><tr><th>Tier</th><th>Claude model</th><th>Codex model</th><th class="r">$ per M tokens (in / out)</th></tr></thead><tbody>'
        + tier_rows + '</tbody></table><p class="sub">Prices are editable placeholders (<code>routing.prices</code> in <code>.lyractx/config.json</code>). '
        'Routing estimates price differences, not measured cost savings; context reduction is modeled separately.</p>')

    if not rs["decisions"]:
        return ('<section class="card" id="routing"><h2>Model routing</h2><p class="sub">No routing decisions yet. Use <code>/lyractx</code> in your agent '
                '(or <code>lyractx route "your task"</code>) and this section fills in.</p>' + explain + '</section>')

    kp = "".join([
        _kpi("Routing decisions", n(rs["decisions"]), " · ".join(f"{k} {v}" for k, v in rs["by_tier"].items() if v) or "-"),
        _kpi("Ran on a cheaper model", n(rs["routed_cheaper"]), f"{n(rs['tokens_on_cheaper'])} tokens handled by the light tier"),
        _kpi("Est. dollars saved by routing", f"${rs['usd_saved']:.4f}", f"vs running everything on the {cfg['baseline_tier']} tier", accent=True),
        _kpi("Escalations", n(rs["escalations"]), f"{rs['handoffs']} handed to a stronger model automatically"),
    ])
    ev = router.events(recs, cfg, 8)
    erows = "".join(
        f"<tr><td class='muted'>{e(x['ts'][5:16].replace('T', ' '))}</td><td>{e(x['client'])}</td><td>{e(str(x['query'])[:55])}</td>"
        f"<td><span class='chip'>{e(x['tier'])}</span></td><td>{e(x['path'])}</td><td class='r'>{_usd(x['saved'])}</td></tr>" for x in ev)
    events = ('<h2 style="font-size:15px;margin-top:4px">What happened, task by task</h2><div style="overflow:auto"><table><thead><tr><th>Time</th><th>Client</th><th>Task</th>'
              f'<th>Router said</th><th>What actually happened</th><th class="r">Est. saved</th></tr></thead><tbody>{erows}</tbody></table></div>'
              f'<p class="sub">Not yet counted as saved: ${rs["usd_potential"]:.4f} from decisions nobody verified or that ran on the session model.</p>')
    meas = ""
    if u:
        mrows = "".join(f"<tr><td>{e('other (synthetic/unknown)' if k == 'other' else k)}</td><td class='r'>{n(v['messages'])}</td><td class='r'>{n(v['input'])}</td>"
                        f"<td class='r'>{n(v['output'])}</td><td class='r'>{n(v['cache_read'])}</td><td class='r'>${v['usd']:.2f}</td></tr>"
                        for k, v in sorted(u["families"].items(), key=lambda kv: -kv[1]["usd"]))
        span = f"since {e(str(u['since'])[:10])} (first lyractx call)" if u.get("since") else "all history in this project"
        meas = _fold_inner("Measured: which model actually answered (Claude Code transcripts)",
            f'<p class="sub">{span}. Cost = list-price equivalent for these tokens, <b>not your bill</b> (plans and caching change what you pay). '
            f'Cache-read tokens are billed at 10% of the input price in this estimate.</p>'
            f'<table><thead><tr><th>Model</th><th class="r">Replies</th><th class="r">Input</th><th class="r">Output</th><th class="r">Cache read</th>'
            f'<th class="r">≈ List-price cost</th></tr></thead><tbody>{mrows}</tbody></table>')
    return (f'<section class="card" id="routing"><h2>Model routing</h2><div class="sub">lyractx scores each task and steers it to the cheapest model tier that can do it. '
            f'Dollars are estimates; savings are counted only when the running model matched the decision.</div>'
            f'<div class="grid4" style="margin-top:12px">{kp}</div>{events}{explain}{meas}</section>')


def _fold_inner(title: str, body: str) -> str:
    return f'<details style="margin-top:12px"><summary>{e(title)}</summary><div style="margin-top:8px">{body}</div></details>'



def _memory_library(project, cfg, include_details):
    cfg = cfg if isinstance(cfg, dict) else {}
    if not include_details:
        return "<p>Private records omitted from bundle.</p>", "<p>Private skills omitted from bundle.</p>"
    if not (project.root / ".memory-engine" / "memory" / "memory.db").is_file():
        return "<p>No local memory database yet.</p>", "<p>No local skills yet.</p>"
    from lyractx.memory_client import MemoryClient, MemoryUnavailable, MemoryRequestError
    client = MemoryClient(project.root)
    try:
        stats = client.request("stats")
        records = client.request("list", limit=100)
        proposals = client.request("proposals")
        eligible = {p["id"] for p in client.request("approvedSkills", context=cfg.get("context", "project"))}
        def detail(title, record):
            fields = ("id", "type", "status", "context", "learning", "markdown", "createdAt", "updatedAt", "evidence", "verification", "memoryId", "sourceMemoryIds", "approval")
            def value(v):
                return e(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, indent=2))
            body = "".join('<dt>' + e(k) + '</dt><dd style="white-space:pre-wrap;overflow-wrap:anywhere">' + value(record[k]) + '</dd>' for k in fields if k in record)
            return '<details data-status="' + e(str(record.get("status", "")), quote=True) + '"><summary>' + e(title) + '</summary><div class="record"><dl>' + body + '</dl><details><summary>Raw record</summary><pre>' + value(record) + '</pre></details></div></details>'
        counts = '<div class="grid4">' + ''.join(_kpi(k.title(), n(stats.get(k, 0))) for k in ("candidate", "verified", "archived")) + '</div>'
        memory = counts + '<p class="sub">Latest 100 records at most; historical data is untrusted.</p>' + ''.join(detail(str(r.get("title", "")) + " · " + str(r.get("status", "")), r) for r in records)
        skills = '<div class="grid4">' + _kpi("Listed proposals", n(len(proposals))) + _kpi("Eligible in current context", n(len(eligible))) + '</div>'
        skills += '<p class="sub">Latest 100 proposals at most. Expand for Markdown, sources and approval evidence.</p>'
        for p in proposals:
            status = p.get("status", "")
            if status == "approved":
                status = "Eligible" if p.get("id") in eligible else "Not eligible in current context / snapshot"
            skills += detail(str(p.get("title", "")) + " · " + str(status), p)
        return memory, skills
    except (MemoryUnavailable, MemoryRequestError, TypeError, KeyError, ValueError, AttributeError):
        return "<p>Memory inventory unavailable.</p>", "<p>Skill inventory unavailable.</p>"


def _learning_qualification(project, include_details):
    if not include_details:
        return "<p>Private assessments omitted from bundle.</p>"
    if not (project.root / ".memory-engine" / "memory" / "memory.db").is_file():
        return "<p>No local assessments yet.</p>"
    from lyractx.memory_client import MemoryClient, MemoryUnavailable, MemoryRequestError
    try:
        rows = MemoryClient(project.root).request("assessments", limit=100)
        accepted = sum(r.get("decision") == "accepted" for r in rows)
        body = '<div class="grid4">' + _kpi("Recent assessments", n(len(rows))) + _kpi("Accepted", n(accepted)) + _kpi("Rejected", n(len(rows)-accepted)) + '</div>'
        body += '<p class="sub">Latest 100 assessments. Acceptance creates a candidate, not a verified memory.</p>'
        body += '<table><thead><tr><th>Time</th><th>Decision</th><th>Reason</th><th>Memory ID</th></tr></thead><tbody>'
        for r in rows:
            body += '<tr>' + ''.join('<td>' + e(str(r.get(k) or "—")) + '</td>' for k in ("created_at", "decision", "reason", "memory_id")) + '</tr>'
        return body + '</tbody></table>'
    except (MemoryUnavailable, MemoryRequestError, TypeError, ValueError, AttributeError):
        return "<p>Qualification history unavailable. Upgrade the local Memory Engine.</p>"


def _memory_evaluation(project):
    path = project.lyractx_dir / "memory-eval.jsonl"
    if not path.is_file():
        return '<p class="sub">No four-arm results yet. Place externally measured trials in <code>.lyractx/memory-eval.jsonl</code>. See docs/memory-evaluation.md.</p>'
    try:
        from lyractx.memory_eval import evaluate
        if path.stat().st_size > 10_000_000:
            raise ValueError("too large")
        report = evaluate([json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()])
    except (OSError, ValueError, KeyError, TypeError):
        return '<p>Invalid or incomplete matched evaluation results.</p>'
    arms = report["arms"]
    rows = ''.join(f'<tr><td>{e(k)}</td><td>{n(v["input_tokens"])}</td><td>{n(v["output_tokens"])}</td><td>{v["pass_rate"]:.1%}</td><td>{n(v["latency_ms"])}</td><td>{_usd(v["cost_usd"])}</td></tr>' for k,v in arms.items())
    delta = sum(arms["graph"][k] - arms["combined"][k] for k in ("input_tokens", "output_tokens"))
    return (f'<p class="sub">{n(report["matched_trials"])} matched trials · mean per run · externally supplied measurements</p>'
            + _kpi("Incremental memory token difference", n(delta), "Graph-only minus combined; negative means more tokens")
            + '<div style="overflow:auto"><table><thead><tr><th>Arm</th><th>Input</th><th>Output</th><th>Pass rate</th><th>Latency ms</th><th>Cost USD</th></tr></thead><tbody>'
            + rows + '</tbody></table></div><p class="sub">' + e(report["note"]) + '</p>')


def _memory_trace(recs, include_details):
    if not include_details:
        return '<p>Private retrieval traces omitted from bundle.</p>'
    rows = [r for r in recs if r.get("kind") == "memory" and r.get("source") in {"agent", "cli", "shell"}]
    if not rows:
        return '<p>No memory retrieval attempts recorded yet.</p>'
    result = []
    for r in reversed(rows[-100:]):
        title = str(r.get("ts", "")) + " · " + str(r.get("outcome", "")) + " · " + str(r.get("included", 0)) + " included"
        fields = {k: r[k] for k in ("session", "source", "context", "retrieved", "included", "skills_included", "tokens", "retrieved_ids", "included_ids", "skill_ids") if k in r}
        note = "" if "included_ids" in r else '<p class="sub">Historical aggregate only; record IDs were not logged.</p>'
        result.append('<details><summary>' + e(title) + '</summary>' + note + '<pre class="record">' + e(json.dumps(fields, ensure_ascii=False, indent=2)) + '</pre></details>')
    return '<p class="sub">Latest 100 retrieval attempts. Tokens are estimated context overhead, not savings.</p>' + "".join(result)


def _memory_curve(recs):
    days = {}
    for row in recs:
        if row.get("kind") != "memory" or row.get("source") not in {"agent", "cli", "shell"}:
            continue
        day = str(row.get("ts", ""))[:10]
        if len(day) == 10:
            days[day] = days.get(day, 0) + int(row.get("included", 0))
    points = sorted(days.items())[-30:]
    if not points:
        return '<p class="sub">No memory usage recorded yet.</p>'
    peak = max(1, max(v for _, v in points))
    coords = [(45 + 650*i/max(1,len(points)-1), 180-150*v/peak) for i,(_,v) in enumerate(points)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x,y in coords)
    grid = "".join(f'<line x1="45" x2="695" y1="{y}" y2="{y}" class="grid"/>' for y in (30,80,130,180))
    dots = "".join(f'<circle cx="{x}" cy="{y}" r="4" fill="var(--brand)"><title>{e(day)}: {v} inclusions</title></circle>' for (x,y),(day,v) in zip(coords,points))
    return ('<div class="card"><h2>Memory utilization over time</h2><p class="sub">Daily memory inclusions · latest 30 recorded days</p>'
            f'<svg class="chart" viewBox="0 0 740 215" role="img" aria-label="Daily memory inclusions">{grid}'
            f'<text x="4" y="34" class="axis">{peak}</text><text x="4" y="184" class="axis">0</text>'
            f'<polygon points="45,180 {line} {coords[-1][0]},180" class="area"/><polyline points="{line}" class="l-ret" fill="none"/>{dots}'
            f'<text x="45" y="205" class="axis">{e(points[0][0])}</text><text x="695" y="205" text-anchor="end" class="axis">{e(points[-1][0])}</text></svg></div>')


APP_JS = """<script>
(function(){
 const nav=document.querySelector('.nav'), main=document.querySelector('.views');
 if(!nav||!main)return;
 const groups={top:['top','method'],graph:['graph','retrieval'],project:['project'],tokens:['tokens','recent'],routing:['routing'],memory:['memory'],'memory-explorer':['memory-explorer'],'qualification':['qualification'],skills:['skills'],'memory-trace':['memory-trace'],benchmark:['benchmark'],evaluations:['evaluations','ab']};
 const links=Array.from(nav.querySelectorAll('a'));
 function show(){
  const hash=location.hash.slice(1)||'top';
  const key=Object.keys(groups).find(k=>groups[k].includes(hash))||'top';
  Array.from(main.children).forEach(el=>{el.hidden=!groups[key].includes(el.id);});
  links.forEach(a=>{if(a.hash==='#'+key)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');});
  window.scrollTo(0,0);
 }
 window.addEventListener('hashchange',show);show();
 ['memory-explorer','skills'].forEach(id=>{
  const panel=document.getElementById(id);if(!panel)return;
  const records=Array.from(panel.querySelectorAll('details')).filter(d=>d.querySelector('.record'));
  if(!records.length)return;
  const input=document.createElement('input');input.type='search';input.placeholder='Search '+(id==='memory-explorer'?'memories':'skills');input.setAttribute('aria-label',input.placeholder);input.className='record-search';
  const filter=document.createElement('select');filter.setAttribute('aria-label','Filter by status');
  ['','candidate','verified','archived','pending','proposed','approved','rejected'].forEach(v=>{const o=document.createElement('option');o.value=v;o.textContent=v||'All statuses';filter.append(o);});
  const count=document.createElement('p');count.className='sub';count.setAttribute('aria-live','polite');
  filter.className='record-search';
  records[0].before(input,filter,count);
  function apply(){const q=input.value.toLowerCase();let visible=0;records.forEach(d=>{d.hidden=!d.textContent.toLowerCase().includes(q)||(filter.value!==''&&d.dataset.status!==filter.value);if(!d.hidden)visible++;});count.textContent=visible+' of '+records.length+' records';}
  input.addEventListener('input',apply);filter.addEventListener('change',apply);apply();
 });
})();
</script>"""


def _project_intelligence(project, include_details):
    from lyractx.project_intelligence import discover
    profile = discover(project.root)
    counts = {}
    for entry in profile["entries"]:
        category = entry["category"]
        counts[category] = counts.get(category, 0) + 1
    body = "<p>Discovered project references (not validated knowledge or approved skills).</p>"
    body += "<p>" + e(" · ".join(f"{k}: {v}" for k,v in sorted(counts.items())) or "No documentation discovered") + "</p>"
    if include_details:
        body += "<table><thead><tr><th>Category</th><th>Repository path</th></tr></thead><tbody>"
        for entry in profile["entries"][:200]:
            body += "<tr><td>" + e(entry["category"]) + "</td><td>" + e(entry["path"]) + "</td></tr>"
        body += "</tbody></table><p>Showing up to 200 references.</p>"
    return body



def _context_card(live: dict) -> str:
    """Context engineering: only counts the ledger actually records."""
    if not live["calls"]:
        return ('<section class="card" id="context"><h2>Context Engineering</h2>'
                '<p class="sub">No context calls recorded yet. Packs, symbol reads and outlines appear here once an agent or the CLI uses them.</p></section>')
    t = live["by_tool"]
    def calls(name):
        return n(t.get(name, {}).get("calls", 0))
    return ('<section class="card" id="context"><h2>Context Engineering</h2>'
            '<p class="sub">Observed tool calls. Token figures are estimates against the grep-and-read baseline (see method).</p><div class="grid4">'
            + _kpi("Context packs generated", calls("pack"))
            + _kpi("Symbol-level reads", calls("symbol"), "one function or class instead of a whole file")
            + _kpi("Outline and find calls", n(t.get("outline", {}).get("calls", 0) + t.get("find", {}).get("calls", 0)))
            + _kpi("Context reuse", n(live["deduped"]), "repeat requests served as already delivered")
            + '</div><p class="sub">Relevance filtering is applied inside packs and is not reported as a separate metric.</p></section>')


def _decision_card(recs: list[dict]) -> str:
    rows = [r for r in recs if r.get("kind") == "context_route"]
    if not rows:
        return ('<section class="card" id="decision"><h2>Decision Intelligence <span class="badge warn">experimental</span></h2>'
                '<p class="sub">No decision-model runs recorded. The optional Laya advisor (<code>lyractx[decision]</code>, MCP tool <code>lyractx_context_route</code>) '
                'logs its decisions here. Confidence and avoided LLM calls are not measured by LyraCtx.</p></section>')
    by: dict[str, int] = {}
    for r in rows:
        by[r.get("strategy", "?")] = by.get(r.get("strategy", "?"), 0) + 1
    fallback = sum(1 for r in rows if r.get("reason") != "model_choice")
    lat = [int(r.get("latency_ms", 0)) for r in rows]
    mix = " · ".join(f"{e(k)} {v}" for k, v in sorted(by.items()))
    return ('<section class="card" id="decision"><h2>Decision Intelligence <span class="badge warn">experimental</span></h2>'
            '<p class="sub">Advice only; the agent decides. Confidence and avoided LLM calls are not measured.</p><div class="grid4">'
            + _kpi("Decisions", n(len(rows)), mix)
            + _kpi("Fallback to native", n(fallback), "model unavailable, abstained, invalid or budget too small")
            + _kpi("Model-chosen", n(len(rows) - fallback))
            + _kpi("Mean latency", f"{round(sum(lat) / len(lat))} ms" if lat else "—")
            + '</div></section>')


def build_html(project: Project, graph_href: str, include_details: bool = True) -> str:
    cfg = project.config()
    price = float(cfg.get("price_per_mtok", 3.0))
    recs = _ledger.Ledger(project.lyractx_dir).read()
    live = _ledger.summarize(recs, price, sources={"agent", "cli", "shell"})
    mem = _ledger.summarize_memory(recs, sources={"agent", "cli", "shell"})
    inventory, skills = _memory_library(project, cfg.get("memory"), include_details)
    memory_card = (
        '<section class="card" id="memory"><h2>Memory Intelligence</h2>'
        '<p class="sub">Observed retrieval and context overhead, not causal token savings.</p>'
        '<div class="grid4">'
        + _kpi("Retrieval attempts", n(mem["attempts"]), f'{mem["successful"]} successful')
        + _kpi("Packs with memory", n(mem["packs_with_memory"]))
        + _kpi("Memory inclusions", n(mem["included"]), f'{mem["retrieved"]} retrieved')
        + _kpi("Approved skill inclusions", n(mem["skills_included"]), f'{mem["packs_with_skills"]} packs')
        + _kpi("Context overhead", n(mem["tokens"]), "Additional estimated tokens")
        + '</div><p class="sub">'
        + f'Unavailable: {mem["unavailable"]} · Rejected: {mem["rejected"]}</p>' + _memory_curve(recs) + '</section>'
    )
    bench_s = _ledger.summarize(recs, price, sources={"bench"})
    bench = None
    bp = project.lyractx_dir / "bench.json"
    if bp.exists():
        try:
            bench = json.loads(bp.read_text(encoding="utf-8"))
        except Exception:
            bench = None
    stats = project.graph_stats() if project.has_graph() else {}
    top = project.top_symbols(8) if project.has_graph() else []

    # Never substitute synthetic benchmark results for observed usage.
    head = live
    head_label = "Observed usage (agents + CLI)" if live["calls"] else "No live usage recorded yet"
    head_cls = "" if live["calls"] else " warn"
    agent = _ledger.summarize(recs, price, sources={"agent"})
    manual = _ledger.summarize(recs, price, sources={"cli", "shell"})
    kpis = [
        _kpi("Estimated context tokens avoided", n(head["saved"]), f"{n(head['returned'])} delivered vs {n(head['baseline'])} estimated baseline", accent=bool(head["calls"])),
        _kpi("Estimated context reduction", f"{head['pct']}%" if head["baseline"] else "—", f"{head['ratio']}× fewer tokens" if head["ratio"] else "No comparable baseline"),
        _kpi("Estimated cost savings", f"${head['usd_saved']}" if head["calls"] else "—", "list-price estimate from the token estimate; not your bill"),
        _kpi("Measured LLM cost savings", "—", "See measured A/B evaluation; not inferred from retrieval"),
        _kpi("Optimization overhead", n(mem["tokens"]), "estimated tokens added by memory context (measured separately from savings)"),
        _kpi("Observed tool calls", n(head["calls"]), f"{agent['calls']} agent · {manual['calls']} CLI/shell"),
    ]
    ab = _load_ab(project)

    chips = []
    if stats:
        chips += [f'<span class="chip"><b>{n(stats["nodes"])}</b> nodes</span>', f'<span class="chip"><b>{n(stats["edges"])}</b> edges</span>',
                  f'<span class="chip"><b>{n(stats["communities"])}</b> communities</span>',
                  f'<span class="chip"><b>{n(stats["symbols"])}</b> code symbols</span>']
        if stats.get("built_at_commit"):
            chips.append(f'<span class="chip">commit <b>{e(str(stats["built_at_commit"])[:8])}</b></span>')

    sections = []
    bench_parts: list[str] = []
    if bench_s["calls"]:
        bench_parts.append('<h2>Benchmark estimates — not observed usage</h2><div class="grid4">' + _kpi("Estimated benchmark context tokens avoided", n(bench_s["saved"])) + _kpi("Benchmark context reduction", str(bench_s["pct"]) + "%") + _kpi("Benchmark tool calls", n(bench_s["calls"])) + "</div>")

    # --- approach comparison (benchmark)
    if bench:
        t = bench["totals"]
        items = [
            ("grep + read files", t["naive_tokens"], "b-grep", "no graph"),
            ("Graphify + read files", t["graphify_read_tokens"], "b-gfyread", "map, then read whole files"),
            ("Graphify query alone", t["graphify_tokens"], "b-gfy", "map only, no source code"),
            ("lyractx", t["lyractx_tokens"], "b-cg", f"{t['answered']}/{t['tasks']} retrieval checks passed"),
        ]
        bench_parts.append(
            f'<h2>Same questions, four approaches</h2>'
            f'<div class="sub">{t["tasks"]} tasks on this repo · tokens an agent would put in context · baseline: {e(bench["baseline_definition"])}</div>'
            f'<div style="margin-top:12px">{_bars(items)}</div>'
            f'<div class="callout" style="margin-top:12px"><b>{t["saved_pct"]}% fewer tokens</b> than grep + read, and '
            f'<b>{t["saved_vs_graphify_read_pct"]}% fewer</b> than using Graphify alone and then reading the files it points to. '
            f'Graphify\'s query is cheaper still, but it returns a map without source code, so the agent has to read files afterwards. '
            f'lyractx returns the exact code in the same step.</div>')

    # --- timeline + by tool
    tl_src = head["timeline"]
    by_tool = head["by_tool"]
    rows = "".join(
        f'<tr><td><code>{e(tool)}</code></td><td class="r">{n(v["calls"])}</td><td class="r">{n(v["returned"])}</td>'
        f'<td class="r">{n(v["baseline"])}</td><td class="r">{(100 * (v["baseline"] - v["returned"]) / v["baseline"]) if v["baseline"] else 0:.0f}%</td></tr>'
        for tool, v in sorted(by_tool.items(), key=lambda kv: -(kv[1]["baseline"] - kv[1]["returned"])))
    sections.append(
        f'<div id="tokens" class="two" style="grid-template-columns:1.5fr 1fr">{_chart_card(head, head_label, None)}'
        f'<section class="card"><h2>By tool</h2><div class="sub">estimated context reduction by tool</div>'
        f'<table style="margin-top:8px"><thead><tr><th>Tool</th><th class="r">Calls</th><th class="r">Returned</th><th class="r">Baseline</th><th class="r">Saved</th></tr></thead>'
        f'<tbody>{rows or "<tr><td colspan=5 class=muted>No calls recorded yet.</td></tr>"}</tbody></table>'
        f'<p class="sub" style="margin-top:10px">Hook activity: {e(", ".join(f"{k} ×{v}" for k, v in head["hooks"].items()) or "none yet")}</p></section></div>')

    # --- per task table
    if bench:
        trs = ""
        for r in bench["tasks"]:
            saved = f"{100 * (1 - r['lyractx_tokens'] / r['naive_tokens']):.0f}%" if r["naive_tokens"] and r["lyractx_tokens"] else "-"
            trs += (f'<tr><td>{e(r["question"])}</td><td><span class="chip">{e(r["type"])}</span></td><td class="r">{n(r["naive_tokens"])}</td>'
                    f'<td class="r">{n(r["graphify_read_tokens"])}</td><td class="r">{n(r["lyractx_tokens"])}</td><td class="r">{saved}</td>'
                    f'<td class="{"ok" if r["lyractx_hit"] else "no"}">{"✓" if r["lyractx_hit"] else "✗"}</td></tr>')
        bench_parts.append(
            f'<h2 style="margin-top:18px">Benchmark retrieval checks</h2><div class="sub">edit <code>.lyractx/tasks.json</code> to use your own questions · '
            f're-run <code>lyractx bench</code></div>'
            f'<div style="overflow:auto"><table style="margin-top:8px"><thead><tr><th>Question</th><th>Type</th><th class="r">grep + read</th>'
            f'<th class="r">Graphify + read</th><th class="r">lyractx</th><th class="r">Saved</th><th>OK</th></tr></thead><tbody>{trs}</tbody></table></div>')

    # --- recent calls
    if live["recent"]:
        trs = "".join(
            f'<tr><td><code>{e(r.get("tool", ""))}</code></td><td>{e(str(r.get("query", ""))[:90])}</td><td class="r">{n(r.get("returned"))}</td>'
            f'<td class="r">{n(r.get("baseline"))}</td><td class="r">{(100 * (1 - r.get("returned", 0) / r["baseline"])) if r.get("baseline") else 0:.0f}%</td></tr>'
            for r in live["recent"])
        sections.append(_fold("recent", "Recent live calls", f"last {len(live['recent'])} tool calls",
            f'<div style="overflow:auto"><table style="margin-top:8px"><thead><tr><th>Tool</th><th>Query</th>'
            f'<th class="r">Returned</th><th class="r">Baseline</th><th class="r">Saved</th></tr></thead><tbody>{trs}</tbody></table></div>'))

    # --- graph
    hub_rows = "".join(
        f'<tr><td><code>{e(str(t["label"]))}</code></td><td class="muted">{e(str(t["file"]))}:{t["line"]}</td><td class="r">{t["degree"]}</td></tr>' for t in top)
    langs = ", ".join(f"{e(k)} ×{n(v)}" for k, v in (stats.get("languages") or {}).items())
    graph_card = (
        f'<section class="card" id="graph"><div style="display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;align-items:center">'
        f'<div><h2>Repository Intelligence · Knowledge graph (Graphify)</h2><div class="sub">every node is a symbol; colours are detected communities; click and drag to explore</div></div>'
        f'<a class="btn" href="{e(graph_href)}" target="_blank" rel="noopener">Open full screen ↗</a></div>'
        f'<div style="margin-top:12px"><iframe src="{e(graph_href)}" title="Graphify knowledge graph" loading="lazy"></iframe></div>'
        f'<p class="sub">If the frame is blank, open it full screen. The graph file is <code>graphify-out/graph.html</code>.</p>'
        f'<div class="two" style="margin-top:8px"><div><h2 style="font-size:15px">Most connected symbols</h2><table><thead><tr><th>Symbol</th><th>Where</th><th class="r">Links</th></tr></thead>'
        f'<tbody>{hub_rows}</tbody></table></div>'
        f'<div><h2 style="font-size:15px">Index</h2><p class="sub">Languages: {langs or "-"}</p>'
        f'<p class="sub">Built by Graphify (tree-sitter AST, no LLM, nothing left this machine). Report: <code>graphify-out/GRAPH_REPORT.md</code></p></div></div></section>')
    if bench_parts:
        bt = bench["totals"] if bench else None
        summary = (f"{bt['tasks']} tasks · {bt['saved_pct']}% fewer tokens than grep + read · {bt['answered']}/{bt['tasks']} retrieval checks passed"
                   if bt else "Benchmark ledger only · no task report available")
        sections.append(_fold("benchmark", "Benchmark (offline, not live usage)",
                              summary, "".join(bench_parts), open_=True))
    else:
        sections.append('<section class="card" id="benchmark"><h2>Repository benchmark</h2><p class="sub">No benchmark report available. Run <code>lyractx bench</code> then <code>lyractx report --open</code>.</p></section>')
    sections.insert(1, _context_card(live))
    sections.insert(2, _routing_card(project, recs, price))
    sections.insert(3, _decision_card(recs))  # right after the tokens/by-tool row
    sections.insert(4, _ab_card(project))
    rc = _retrieval_card(project)
    nav_sem = '<a href="#retrieval">Semantic</a>' if rc else ""
    if rc:
        sections.insert(5, rc)
    sections.append(graph_card)
    sections.append('<section class="card" id="project"><h2>Project Intelligence</h2>' + _project_intelligence(project, include_details) + '</section>')
    sections.append(memory_card)
    sections.append('<section class="card" id="memory-trace"><h2>Retrieval Trace</h2>' + _memory_trace(recs, include_details) + '</section>')
    sections.append('<section class="card" id="memory-explorer"><h2>Memory Explorer</h2><p class="sub">Read-only local snapshot. Regenerate the report to refresh. Do not share private reports.</p>' + inventory + '</section>')
    sections.append('<section class="card" id="qualification"><h2>Learning Qualification</h2>' + _learning_qualification(project, include_details) + '</section>')
    sections.append('<section class="card" id="skills"><h2>Skills Library</h2>' + skills + '</section>')
    sections.append('<section class="card" id="evaluations"><h2>Memory effectiveness evaluation</h2>' + _memory_evaluation(project) + '</section>')

    sections.append(
        '<section class="card fold" id="method"><details><summary>How these numbers are measured</summary>'
        '<p><b>Baseline.</b> For each call, lyractx models one possible retrieval strategy: grep the question\'s terms and read the '
        'top 8 matching files in full (symbol reads are priced against reading the whole file). This is a hypothetical baseline, not a measured native agent run. It is narrower than '
        '"read the whole repo", the number Graphify\'s own benchmark compares against.</p>'
        f'<p><b>Tokens.</b> {e(method())}. Install <code>lyractx[accurate]</code> for exact cl100k counts; absolute numbers shift a little, ratios barely move.</p>'
        '<p><b>Not counted.</b> Savings are counted once per call. Actual agent behavior, caching, repeated context and output tokens may differ; '
        'this dashboard does not claim that. Shell-output savings (<code>lyractx run</code>) are exact: raw vs compressed.</p>'
        '<p><b>Quality.</b> A benchmark task counts as answered only if the expected symbol appears with its source code in the output.</p>'
        '</details></section>')

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>LyraCtx · Intelligence Report</title><style>{CSS}</style></head><body data-report-theme="terminal"><div class="wrap">'
            f'<header><div class="brand"><div class="logo" aria-hidden="true"><svg viewBox="0 0 64 64" width="30" height="30" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round"><path d="M12 16 L36 32"/><path d="M12 48 L36 32"/><path d="M12 32 H36"/><circle cx="46" cy="32" r="6" fill="#38BDF8" stroke="none"/></svg></div><div><h1>lyra<span style="color:var(--brand)">ctx</span> <span class="badge{head_cls}">{e(head_label)}</span></h1>'
            f'<div class="sub">{e(project.root.name)} · generated {now} · v{__version__}</div></div></div><div class="chips">{"".join(chips)}<button type="button" class="btn theme-toggle" id="theme-toggle" aria-pressed="false">Light mode</button></div></header>'
            f'<nav class="nav" aria-label="Dashboard sections"><a href="#top"><span class="nav-icon" aria-hidden="true">▦</span>Optimization Overview</a><a href="#graph"><span class="nav-icon" aria-hidden="true">◇</span>Repository Intelligence</a><a href="#context"><span class="nav-icon" aria-hidden="true">▣</span>Context Engineering</a><a href="#tokens"><span class="nav-icon" aria-hidden="true">▥</span>Token Analytics</a><a href="#routing"><span class="nav-icon" aria-hidden="true">⇄</span>Model Routing</a><a href="#decision"><span class="nav-icon" aria-hidden="true">◈</span>Decision Intelligence</a><a href="#memory"><span class="nav-icon" aria-hidden="true">◎</span>Memory Intelligence</a><a href="#memory-explorer"><span class="nav-icon" aria-hidden="true">⌕</span>Memory Explorer</a><a href="#project">Project Intelligence</a><a href="#qualification">Learning Qualification</a><a href="#memory-trace">Retrieval Trace</a><a href="#skills"><span class="nav-icon" aria-hidden="true">▤</span>Skills Library</a><a href="#benchmark"><span class="nav-icon" aria-hidden="true">▤</span>Benchmark</a><a href="#evaluations"><span class="nav-icon" aria-hidden="true">⚗</span>Evaluations</a></nav>'
            f'<main class="views"><div class="grid4" id="top">{"".join(kpis)}</div>{"".join(sections)}</main>'
            f'<footer>LyraCtx extends Graphify. The graph, communities and AST extraction are Graphify\'s; LyraCtx adds symbol-level retrieval, context packs, model routing, decision intelligence, memory integration, hooks, MCP and this accounting. Measured, estimated and overhead figures are labelled separately.'
            f'</footer></div>{TAB_JS}{APP_JS}{THEME_JS}</body></html>')


_VIS_VERSION = "9.1.6"
_VIS_URLS = [f"https://unpkg.com/vis-network@{_VIS_VERSION}/standalone/umd/vis-network.min.js"]
_VIS_TGZ = f"https://registry.npmjs.org/vis-network/-/vis-network-{_VIS_VERSION}.tgz"


def ensure_vis(project: Project) -> Path | None:
    """Cache vis-network locally so graph.html works offline (Graphify's graph.html loads it from a CDN)."""
    import io
    import tarfile
    import urllib.request

    dest = project.lyractx_dir / "vendor" / "vis-network.min.js"
    if dest.exists() and dest.stat().st_size > 100_000:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    for url in _VIS_URLS:
        try:
            data = urllib.request.urlopen(url, timeout=20).read()
            if len(data) > 100_000:
                dest.write_bytes(data)
                return dest
        except Exception:
            continue
    try:  # npm registry tarball (same file, different host)
        raw = urllib.request.urlopen(_VIS_TGZ, timeout=40).read()
        with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as tf:
            m = tf.extractfile("package/standalone/umd/vis-network.min.js")
            if m:
                dest.write_bytes(m.read())
                return dest
    except Exception:
        pass
    return None


def _offline_graph(project: Project, out_dir: Path) -> bool:
    """Write graph.html next to the dashboard with vis-network loaded locally. False if it had to keep the CDN."""
    import re

    if not project.graph_html.exists():
        return False
    src = project.graph_html.read_text(encoding="utf-8", errors="replace")
    vis = ensure_vis(project)
    if vis is None:
        (out_dir / "graph.html").write_text(src, encoding="utf-8")
        return False
    shutil.copy2(vis, out_dir / "vis-network.min.js")
    src = re.sub(r'<script src="https://unpkg\.com/vis-network[^>]*>\s*</script>',
                 '<script src="vis-network.min.js"></script>', src, count=1, flags=re.S)
    (out_dir / "graph.html").write_text(src, encoding="utf-8")
    return True


def write_dashboard(project: Project, bundle: str | None = None) -> Path:
    project.lyractx_dir.mkdir(parents=True, exist_ok=True)
    out_dir = Path(bundle).resolve() if bundle else project.lyractx_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    offline = _offline_graph(project, out_dir)
    if project.graph_html.exists() and not offline:
        import sys

        sys.stderr.write("[lyractx] note: could not cache vis-network; graph.html will need internet to render.\n")
    out = out_dir / "dashboard.html"
    out.write_text(build_html(project, "graph.html", include_details=bundle is None), encoding="utf-8")
    return out
