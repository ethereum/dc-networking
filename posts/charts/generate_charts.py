#!/usr/bin/env python3
"""Charts for the posts in the parent folder.

Run from anywhere: python3 generate_charts.py  ->  the SVGs next to this script: single-subnet.svg and uplink.svg for
../pq-gasper-on-gossipsub.md, subnet-link-limits.svg for ../pq-gasper-subnet-specs.md, and multi-subnet-floods.svg for
../pq-gasper-multi-subnet-aggregation.md.

Each SVG holds a light and a dark palette and switches with prefers-color-scheme, so a plain Markdown image works on
GitHub and on HackMD; without CSS it falls back to the light palette. Palette from
research/clients/silver/generate_figures.py. Data of the first two charts: the "Load" table of
research/pq-gasper/gossipsub/results/pq-gasper-one-subnet.md (2,048 nodes, one seed per load; the 1,600 run covers
slots 2-14). The third chart's data is described at LINK_LIMITS, and the fourth's at FLOOD_LOSSES.
"""

import math
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent
FONT = "system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
WIDTH = 760

LIGHT = dict(surface="#fcfcfb", ink="#0b0b0b", ink2="#52514e", muted="#898781", grid="#e1e0d9",
             axis="#c3c2b7", border="rgba(11,11,11,0.10)", s1="#2a78d6", s2="#eb6834", s3="#9e9d95")
DARK = dict(surface="#1a1a19", ink="#f0efec", ink2="#c3c2b7", muted="#898781", grid="#2c2c2a",
            axis="#383835", border="rgba(255,255,255,0.10)", s1="#3987e5", s2="#d95926", s3="#77766f")

GASPER = 1600  # signatures per subnet per slot: ~25,000 per slot at 800k validators, over 16 subnets
LOADS = [200, 300, 400, 600, 800, 1600]

# label, link and node count, largest load passed, next load tested (failed), colour
CLASSES = [
    ("Home, no validators", "50/15 Mbit/s · 330 nodes", 300, 400, "s1"),
    ("Home stakers", "50/25 Mbit/s · 976 nodes", 400, 600, "s2"),
    ("1 Gbit nodes", "1 Gbit/s · 742 nodes", 800, 1600, "s3"),
]

# label, link, upload handed to TCP 4-8 s into the slot (% of the uplink, all traffic) at each load, passed, colour
UPLINK = [
    ("Home, no validators", "50/15 Mbit/s", [33.9, 45.9, 55.9, 71.6, 84.3, 114.9], [1, 1, 0, 0, 0, 0], "s1"),
    ("Home stakers", "50/25 Mbit/s", [22.6, 31.1, 38.5, 50.1, 59.1, 85.1], [1, 1, 1, 0, 0, 0], "s2"),
]

# One subnet at 1,600 signatures per subnet per slot on 2,048 nodes: a run per home link, grouped by the packet loss
# kept on the home access lines (per direction). A run is its home link (down/up, Mbit/s), a note for the label, and
# for each seed the home nodes incomplete at 8.0 s in the worst slot and the home nodes online in that slot. Source:
# the "pass rule" line of research/pq-gasper/gossipsub/p2psims/analysis/out/pq1600-<RUN>.txt, slots 2-19. The 50/15
# and 50/25 rows are the two home classes of Q2048x20-m1600-s1, the run of the gossipsub post (slots 2-14). Rows are
# listed worst first.
PASS_BAR = 1.0  # % of a class's online nodes that may be incomplete in a slot
LINK_LIMITS = [
    ("Usual packet loss, 0.05–0.25 %", [
        ("50/15", "earlier post", [(253, 330)]),
        ("50/25", "earlier post", [(455, 974)]),
        ("1,000/200", "", [(288, 1302)]),
        ("1,000/100", "", [(275, 1299)]),
    ]),
    ("A fifth of it, 0.01–0.05 %", [
        ("1,000/200", "", [(63, 1301)]),
    ]),
    ("Loss-free home lines", [
        ("50/100", "", [(289, 1303)]),
        ("1,000/50", "", [(50, 1302)]),
        ("100/100", "two seeds", [(11, 1302), (8, 1319)]),
        ("1,000/75", "", [(8, 1302)]),
        ("1,000/100", "", [(4, 1302)]),
    ]),
]

# PQ Gasper's 64 aggregators per slot in three layouts: the share of a slot's votes, in %, that is in no proof when
# 4, 8, ... 60 of the 64 are flooded. Source: the table "Share of a slot's votes lost when f of its 64 aggregators are
# flooded" that research/pq-gasper/sim/multi_subnet_aggregation.py prints (800,000 validators, mean of 8 random
# slots; exact for the aligned layout, the best attack found for the woven ones). A layout is its name, a note for
# the legend with the floods at once that halt finality (the "Chosen faults" table of the same script), the shares,
# the colour, and whether its line is drawn as steps: the aligned layout loses a whole subnet at every fourth flood.
FLOODS = list(range(4, 64, 4))
FLOOD_LOSSES = [
    ("Aligned, 16 subnets", "the pq spec: 24 floods halt finality",
     [6.2, 12.5, 18.8, 25.0, 31.2, 37.5, 43.8, 50.0, 56.2, 62.5, 68.8, 75.0, 81.2, 87.5, 93.8], "s3", True),
    ("Woven, 64 subnets", "about 35 floods",
     [1.6, 4.7, 8.0, 11.7, 15.8, 20.3, 24.8, 30.3, 35.4, 41.2, 48.0, 55.7, 65.0, 74.4, 85.2], "s1", False),
    ("Woven, 256 subnets", "about 43 floods",
     [0.4, 1.6, 2.8, 4.7, 7.2, 9.9, 13.2, 17.4, 22.5, 28.6, 35.7, 44.0, 54.2, 65.8, 80.6], "s2", False),
]


def paint(fill=None, stroke=None):
    """Light colours as attributes, for renderers without CSS; the classes switch both palettes."""
    out, cls = [], []
    if fill:
        out.append(f'fill="{LIGHT[fill]}"')
        cls.append(f"f-{fill}")
    if stroke:
        out.append(f'stroke="{LIGHT[stroke]}"')
        cls.append(f"k-{stroke}")
    return " ".join(out + [f'class="{" ".join(cls)}"'])


def text(x, y, s, size=13, fill="ink", weight=400, anchor="start"):
    w = f' font-weight="{weight}"' if weight != 400 else ""
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}"{w}{a} {paint(fill)}>{escape(s)}</text>'


def line(x1, y1, x2, y2, stroke, width=1, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" stroke-width="{width}"{d} {paint(stroke=stroke)}/>'


def svg(height, title, desc, body):
    def rules(p):
        return "".join(f".f-{k}{{fill:{v}}}.k-{k}{{stroke:{v}}}" for k, v in p.items())

    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" height="{height}" '
        f'role="img" aria-labelledby="t d" font-family="{FONT}">',
        f'<title id="t">{escape(title)}</title>',
        f'<desc id="d">{escape(desc)}</desc>',
        f"<style>text{{font-variant-numeric:tabular-nums}}{rules(LIGHT)}"
        f"@media (prefers-color-scheme: dark){{{rules(DARK)}}}</style>",
        f'<rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{height - 1}" rx="12" {paint("surface", "border")}/>',
        *body,
        "</svg>",
        "",
    ])


def single_subnet():
    x0, x1 = 216, 600            # plot, 0 to 1,600 signatures per subnet per slot
    col_pass, col_fail = 672, 736  # right edges of the two number columns
    head, top, step = 36, 72, 52  # header baseline, first row's centre, row spacing
    axis_y = top + step * (len(CLASSES) - 1) + 34

    def x(v):
        return x0 + (x1 - x0) * v / GASPER

    body = [text(x1 - 8, head, "One PQ Gasper subnet", 12, "ink2", anchor="end"),
            text(col_pass, head, "passed", 12, "ink2", anchor="end"),
            text(col_fail, head, "failed", 12, "muted", anchor="end")]
    body += [line(x(v), head + 12, x(v), axis_y, "grid") for v in (400, 800, 1200)]
    body.append(line(x1, head - 12, x1, axis_y, "ink2", 1.5, "4 3"))
    for i, (name, sub, ok, bad, c) in enumerate(CLASSES):
        cy = top + step * i
        body += [
            text(24, cy - 2, name, 14, "ink", 600),
            text(24, cy + 15, sub, 12, "ink2"),
            f'<rect x="{x(ok):g}" y="{cy - 9}" width="{x(bad) - x(ok):g}" height="18" fill-opacity="0.2" '
            f'stroke-width="1.25" stroke-dasharray="3 2" {paint(c, c)}/>',
            f'<rect x="{x0}" y="{cy - 9}" width="{x(ok) - x0:g}" height="18" {paint(c)}/>',
            text(col_pass, cy + 5, f"{ok:,}", 14, "ink", 600, "end"),
            text(col_fail, cy + 5, f"{bad:,}", 14, "muted", anchor="end"),
        ]
    body.append(line(x0, axis_y, x1, axis_y, "axis"))
    body += [text(x(v), axis_y + 18, f"{v:,}", 12, "muted", anchor="start" if v == 0 else "middle")
             for v in (0, 400, 800, 1200, 1600)]
    body.append(text(x0, axis_y + 40, "Signatures per subnet per slot", 12.5, "ink2"))
    desc = ("Horizontal bars, signatures per subnet per slot, against the 1,600 of one PQ Gasper subnet. "
            + "; ".join(f"{n} ({s}): passed {ok:,}, failed {bad:,}" for n, s, ok, bad, _ in CLASSES) + ".")
    return svg(axis_y + 58, "Largest load each class passed, and the next load tested, which failed", desc, body)


def uplink():
    x0, x1, y_top, y0, vmax = 64, 556, 64, 286, 125  # plot box; y axis 0 to 125 % of the uplink

    def x(v):
        return x0 + (x1 - x0) * v / GASPER

    def y(v):
        return y0 - (y0 - y_top) * v / vmax

    lx = 604
    body = [
        text(24, 34, "Upload 4–8 s into the slot, as a share of the uplink", 13, "ink2"),
        f'<circle cx="{lx}" cy="30" r="5" {paint("ink2")}/>',
        text(lx + 11, 34, "passed", 12.5, "ink2"),
        f'<circle cx="{lx + 74}" cy="30" r="4.25" stroke-width="1.75" {paint("surface", "ink2")}/>',
        text(lx + 85, 34, "failed", 12.5, "ink2"),
        line(x0, y0, x1, y0, "axis"),
    ]
    for v, note in ((50, "half the uplink"), (100, "full uplink")):
        body += [line(x0, y(v), x1, y(v), "muted", 1, "4 3"), text(x0 + 6, y(v) - 7, note, 12, "muted")]
    body += [text(x0 - 8, y(v) + 4, f"{v} %", 12, "muted", anchor="end") for v in (0, 50, 100)]
    body += [text(x(v), y0 + 18, f"{v:,}", 12, "muted", anchor="middle") for v in (0, 400, 800, 1200, 1600)]
    body.append(text((x0 + x1) / 2, y0 + 40, "Signatures per subnet per slot", 12.5, "ink2", anchor="middle"))
    for name, sub, up, ok, c in UPLINK:
        pts = " ".join(f"{x(n):g},{y(u):g}" for n, u in zip(LOADS, up))
        body.append(f'<polyline points="{pts}" fill="none" stroke-width="2.5" stroke-linejoin="round" '
                    f'{paint(stroke=c)}/>')
        for n, u, p in zip(LOADS, up, ok):
            body.append(f'<circle cx="{x(n):g}" cy="{y(u):g}" r="5" {paint(c)}/>' if p else
                        f'<circle cx="{x(n):g}" cy="{y(u):g}" r="4.25" stroke-width="2" {paint("surface", c)}/>')
        body += [text(x1 + 14, y(up[-1]) + 1, name, 13, c, 600), text(x1 + 14, y(up[-1]) + 17, sub, 12, "ink2")]
    desc = ("Lines of mean upload 4–8 s into the slot, as a share of the uplink, against signatures per subnet per slot "
            f"({', '.join(f'{n:,}' for n in LOADS)}). "
            + "; ".join(f"{n} ({s}): " + ", ".join(f"{u:g} %" for u in up)
                        + f", passed up to {LOADS[ok.index(0) - 1]:,}" for n, s, up, ok, _ in UPLINK) + ".")
    return svg(y0 + 58, "Home nodes fail once their mean upload reaches about half the uplink", desc, body)


def subnet_link_limits():
    x0, x1 = 240, 640           # plot, 0.1 % to 100 % of the home nodes on a log scale
    col = 736                   # right edge of the number column
    head, row, gap = 36, 26, 10  # header baseline, row height, space between groups

    def x(v):
        return x0 + (x1 - x0) * math.log10(v / 0.1) / 3

    def share(seed):
        bad, online = seed
        return 100 * bad / online

    def pct(v):
        return f"{v:.2g} %"

    rule = x(PASS_BAR)
    body = [
        text(24, head, "Home link, down/up in Mbit/s", 12, "ink2"),
        text(rule - 24, head, "passed", 12.5, "ink2", anchor="end"),
        f'<circle cx="{rule - 12:g}" cy="{head - 4}" r="5" {paint("s1")}/>',
        f'<circle cx="{rule + 12:g}" cy="{head - 4}" r="4.25" stroke-width="1.75" {paint("surface", "ink2")}/>',
        text(rule + 24, head, "failed", 12.5, "ink2"),
        text(col, head, "incomplete", 12, "ink2", anchor="end"),
    ]
    rows, y = [], head + 12
    for label, runs in LINK_LIMITS:
        body.append(text(24, y + 18, label, 12.5, "ink2"))
        y += row
        for run in runs:
            rows.append((y + row / 2, *run))
            y += row
        y += gap
    axis_y = y - gap + 4
    body += [line(x(v), head + 12, x(v), axis_y, "grid") for v in (0.1, 10, 100)]
    body += [line(x0, cy, x1, cy, "grid") for cy, *_ in rows]
    body.append(line(rule, head - 16, rule, axis_y, "ink2", 1.5, "4 3"))
    for cy, link, note, seeds in rows:
        ok = max(map(share, seeds)) <= PASS_BAR
        bold = ' font-weight="600"' if ok else ""
        sub = f'<tspan dx="8" font-size="12" font-weight="400" {paint("ink2")}>{escape(note)}</tspan>' if note else ""
        body.append(f'<text x="24" y="{cy + 5:g}" font-size="14"{bold} {paint("ink" if ok else "ink2")}>'
                    f'{escape(link)}{sub}</text>')
        for seed in seeds:
            body.append(f'<circle cx="{x(share(seed)):.1f}" cy="{cy:g}" r="5.5" {paint("s1")}/>'
                        if share(seed) <= PASS_BAR else
                        f'<circle cx="{x(share(seed)):.1f}" cy="{cy:g}" r="4.75" stroke-width="2" '
                        f'{paint("surface", "ink2")}/>')
        body.append(text(col, cy + 5, pct(max(map(share, seeds))), 14, "ink" if ok else "ink2", 600 if ok else 400,
                         "end"))
    body.append(line(x0, axis_y, x1, axis_y, "axis"))
    body += [text(x(v), axis_y + 18, f"{v:g} %", 12, "muted", anchor="middle") for v in (0.1, 1, 10, 100)]
    body.append(text(x0, axis_y + 40, "Home nodes incomplete at 8.0 s in the run's worst slot, log scale", 12.5,
                     "ink2"))
    desc = ("Dots on a log scale from 0.1 to 100 %: the home nodes that miss at least one of a slot's 1,600 "
            "signatures at 8.0 s, in each run's worst slot, by home link (down/up, Mbit/s) and by packet loss on the "
            f"home access line. A run passes with at most {PASS_BAR:g} %. "
            + " ".join(f"{label}: " + ", ".join(f"{link} " + " and ".join(pct(share(s)) for s in seeds)
                                                 for link, _, seeds in runs) + "." for label, runs in LINK_LIMITS))
    return svg(axis_y + 58, "Home nodes incomplete in each run's worst slot, by home link and access-line loss", desc,
               body)


def flood_losses():
    x0, x1, y_top, y0, total = 64, 720, 60, 330, 64  # plot box; x axis 0 to 64 aggregators, y axis 0 to 100 %

    def x(v):
        return x0 + (x1 - x0) * v / total

    def y(v):
        return y0 - (y0 - y_top) * v / 100

    third = 100 / 3
    body = [text(24, 34, "Votes of a slot left without a proof", 13, "ink2")]
    body += [line(x0, y(v), x1, y(v), "grid") for v in (25, 50, 75, 100)]
    body += [line(x0, y(third), x1, y(third), "muted", 1, "4 3"),
             text(x1 - 6, y(third) + 16, "a third: finality halts", 12, "muted", anchor="end"),
             line(x0, y0, x1, y0, "axis")]
    body += [text(x0 - 8, y(v) + 4, f"{v} %", 12, "muted", anchor="end") for v in (0, 25, 50, 75, 100)]
    body += [text(x(v), y0 + 18, f"{v}", 12, "muted", anchor="middle") for v in (0, 16, 32, 48, 64)]
    body.append(text((x0 + x1) / 2, y0 + 40, "Aggregators of the slot flooded at once, of 64", 12.5, "ink2",
                     anchor="middle"))
    for i, (name, note, lost, c, steps) in enumerate(FLOOD_LOSSES):
        points = [(0, 0.0)] + list(zip(FLOODS, lost)) + [(total, 100.0)]
        if steps:
            points = [points[0]] + [p for (_, before), (f, after) in zip(points, points[1:])
                                    for p in ((f, before), (f, after))]
        pts = " ".join(f"{x(f):g},{y(v):.1f}" for f, v in points)
        body.append(f'<polyline points="{pts}" fill="none" stroke-width="2.5" stroke-linejoin="round" '
                    f'{paint(stroke=c)}/>')
        ly = y_top + 22 + 40 * i
        body += [line(x0 + 20, ly - 5, x0 + 48, ly - 5, c, 2.5), text(x0 + 58, ly, name, 13, "ink", 600),
                 text(x0 + 58, ly + 16, note, 12, "ink2")]
    desc = ("Lines of the share of a slot's votes left without a proof, against the number of the slot's 64 "
            "aggregators that are flooded at once, with a dashed line at a third of the votes, where finality halts. "
            + " ".join(f"{name} ({note}): " + ", ".join(f"{v:g} % at {f}" for f, v in zip(FLOODS, lost)
                                                        if f % 8 == 0) + "."
                       for name, note, lost, _, _ in FLOOD_LOSSES))
    return svg(y0 + 58, "Votes lost by the number of aggregators flooded, in three layouts of 64 aggregators", desc,
               body)


def main():
    for name, build in (("single-subnet", single_subnet), ("uplink", uplink),
                        ("subnet-link-limits", subnet_link_limits), ("multi-subnet-floods", flood_losses)):
        (OUT / f"{name}.svg").write_text(build())
        print("wrote", OUT / f"{name}.svg")


if __name__ == "__main__":
    main()
