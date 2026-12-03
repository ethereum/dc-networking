#!/usr/bin/env python3
"""Charts for the posts in the parent folder.

Run from anywhere: python3 generate_charts.py  ->  the SVGs next to this script: single-subnet.svg and uplink.svg for
../pq-gasper-on-gossipsub.md, subnet-link-limits.svg for ../pq-gasper-subnet-specs.md, and multi-subnet-floods.svg for
../pq-gasper-multi-subnet-aggregation.md. validator-distribution.svg
is for ../pq-gasper-simulated-network.md; validator-links-loss.svg and network-shapes.svg are for
../pq-gasper-which-nodes.md. validator-links.svg and stake-vs-nodes.svg are for that post's long version,
research/pq-gasper/gossipsub/results/pq-gasper-which-nodes.md, which embeds network-shapes.svg too.

Each SVG holds a light and a dark palette and switches with prefers-color-scheme, so a plain Markdown image works on
GitHub and on HackMD; without CSS it falls back to the light palette. Palette from
research/clients/silver/generate_figures.py. Data of the first two charts: the "Load" table of
research/pq-gasper/gossipsub/results/pq-gasper-one-subnet.md (2,048 nodes, one seed per load; the 1,600 run covers
slots 2-14). The third chart's data is described at LINK_LIMITS, and the fourth's at FLOOD_LOSSES.

"With the changes" in the first and third chart: the runs with disciplined IWANT and batch publishing, from the
"Result" table of research/pq-gasper/gossipsub/results/pq-gasper-batch-iwant.md (its IWANT+BP+hold column where a
run exists, else IWANT+BP).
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

# label, link and node count, colour, then for gossipsub today and with the two changes: largest load passed and the
# next load tested, which failed (None: the largest load tested passed). Today's attesters passed 400 with seed 1 and
# failed it with seed 2. With the changes, 400 passed with both seeds, 600 and 800 have one run each (bundles held for
# the batch), and the 1,600 run (no bundles held, slots 2-14) has 1 Gbit nodes at 99.05 %, 98.92 % today.
STATES = ["today", "with the changes"]
CLASSES = [
    ("EIP-7870 full nodes", "50/15 Mbit/s · 330 nodes", "s1", [(300, 400), (400, 600)]),
    ("EIP-7870 attesters", "50/25 Mbit/s · 976 nodes", "s2", [(400, 600), (600, 800)]),
    ("1 Gbit nodes", "1 Gbit/s · 742 nodes", "s3", [(800, 1600), (1600, None)]),
]

# label, link, upload handed to TCP 4-8 s into the slot (% of the uplink, all traffic) at each load, passed, colour
UPLINK = [
    ("EIP-7870 full nodes", "50/15 Mbit/s", [33.9, 45.9, 55.9, 71.6, 84.3, 114.9], [1, 1, 0, 0, 0, 0], "s1"),
    ("EIP-7870 attesters", "50/25 Mbit/s", [22.6, 31.1, 38.5, 50.1, 59.1, 85.1], [1, 1, 1, 0, 0, 0], "s2"),
]

# One subnet at 1,600 signatures per subnet per slot on 2,048 nodes: a run per link of the EIP-7870 nodes, grouped by
# the packet loss kept on their access lines (per direction). A row is that link (down/up, Mbit/s), a note for the
# label, and two lists of runs, for gossipsub today and with the two changes: per run (seed), the EIP-7870 nodes
# incomplete at 8.0 s in the worst slot and the EIP-7870 nodes online in that slot. Source: the "pass rule" line of
# research/pq-gasper/gossipsub/p2psims/analysis/out/pq1600-<RUN>.txt, slots 2-19. The 50/15 and 50/25 rows are the two
# EIP-7870 classes of Q2048x20-m1600-s1 and Q2048x20-m1600-bpdi-s1 (slots 2-14; the latter without held bundles); the
# other runs with the changes are the S2048x20-...-bpdi-hold-s1 ones. Rows are listed worst first.
PASS_BAR = 1.0  # % of a class's online nodes that may be incomplete in a slot
LINK_LIMITS = [
    ("Usual packet loss, 0.05–0.25 %", [
        ("50/15", "earlier post", [(253, 330)], [(280, 330)]),
        ("50/25", "earlier post", [(455, 974)], [(361, 972)]),
        ("1,000/200", "", [(288, 1302)], []),
        ("1,000/100", "", [(275, 1299)], [(117, 1303)]),
    ]),
    ("A fifth of it, 0.01–0.05 %", [
        ("1,000/200", "", [(63, 1301)], [(8, 1302)]),
    ]),
    ("Loss-free access lines", [
        ("50/100", "", [(289, 1303)], [(30, 1304)]),
        ("1,000/25", "", [], [(242, 1302)]),
        ("1,000/50", "", [(50, 1302)], [(3, 1302)]),
        ("100/100", "two seeds today", [(11, 1302), (8, 1319)], [(3, 1302)]),
        ("1,000/75", "", [(8, 1302)], []),
        ("1,000/100", "", [(4, 1302)], []),
    ]),
]


# Where the validators are in the simulated network of 2,048 nodes (seed 1): share of the nodes and share of the
# 126,255 validators, in %, by link class and by validators on the node. Source: tables 2 and 3 of
# research/pq-gasper/gossipsub/p2psims/analysis/out/validator-distribution.txt.
VALIDATORS = [
    ("By link", [
        ("1 Gbit, more than 8 validators", "415 nodes", 20.3, 96.8),
        ("1 Gbit, 8 or fewer", "327 nodes", 16.0, 0.7),
        ("EIP-7870 attesters, 50/25", "976 nodes", 47.7, 2.5),
        ("EIP-7870 full nodes, 50/15", "330 nodes", 16.1, 0.0),
    ]),
    ("By validators on the node", [
        ("None", "409 nodes", 20.0, 0.0),
        ("1", "292", 14.3, 0.2),
        ("2–3", "447", 21.8, 0.8),
        ("4–8", "485", 23.7, 2.1),
        ("9–16", "136", 6.6, 1.3),
        ("17–64", "103", 5.0, 2.5),
        ("65–256", "84", 4.1, 9.5),
        ("257–1,024", "65", 3.2, 25.2),
        ("Over 1,024", "27", 1.3, 58.4),
    ]),
]


# Bandwidth per validator (gen_config --validator-links) against the posts' network, one PQ Gasper subnet of 1,600
# signatures per slot on 2,048 nodes, seed 1. Per validator class: label, link under the rule (down/up, Mbit/s) and
# node count, then % of the class's nodes holding every signature at 8.0 s in the worst slot: on today's links and with
# bandwidth per validator. "Today's links" is the class's nodes on their EIP-7870 link (50/15 or 50/25; the random
# fifth on 1 Gbit is left out) and, above 8 validators, on 1 Gbit. Source: the "pass rule" line of
# research/pq-gasper/gossipsub/p2psims/analysis/out/pq1600vclass-<RUN>.txt: Q2048x20-m1600-s1-slots2-13 and
# Q2048x20-m1600-vlinks-s1 (gossipsub today, slots 2-13), Q2048x20-m1600-bpdi-s1-slots2-14 and
# Q2048x20-m1600-vlinks-bpdi-hold-s1 (with the changes, slots 2-14; the first without held bundles).
VLINK_CLASSES = [("0 validators", "50/15 · 409 nodes"), ("1", "50/25 · 292"), ("2", "100/50 · 271"),
                 ("3", "150/75 · 176"), ("4–8", "200/100 to 400/200 · 485"),
                 ("9–39", "450/225 to 1,000/975 · 218"), ("40 or more", "1,000/1,000 · 197")]
VLINKS = [
    ("Gossipsub today", [(23.33, 18.14), (54.81, 48.45), (51.12, 70.11), (51.66, 72.16), (48.75, 76.76),
                         (98.17, 97.25), (98.98, 99.49)]),
    ("With disciplined IWANT and batch publishing", [(15.15, 10.02), (59.24, 57.73), (60.54, 83.03), (61.59, 83.52),
                                                     (61.28, 87.34), (99.08, 98.62), (99.49, 99.49)]),
    # Q2048x20-m1600-vlinks-al0-bpdi-hold-s1, slots 2-19; no run has today's links on loss-free lines at this load
    ("With the changes, on loss-free lines", [(None, 29.10), (None, 65.64), (None, 98.15), (None, 100.0),
                                             (None, 99.38), (None, 99.08), (None, 99.49)]),
]
# For the short post: the two runs with bandwidth per validator and the two changes, the usual packet loss on
# access lines (the second group above, slots 2-14) against loss-free access lines (the third, slots 2-19).
VLINKS_LOSS = [("With disciplined IWANT and batch publishing",
                [(lossy, free) for (_, lossy), (_, free) in zip(VLINKS[1][1], VLINKS[2][1])])]

# Runs in which all nodes are in the subnet: the 40 runs of 2,048 nodes that have data, the two 1,024-node runs on
# the earlier posts' links and the three 512-node runs at 1,600 signatures. The ten 1,024-node runs of the link
# study (S1024x20-...) and Q512x20-m400-s1 have no rq4 output and are not here. Per run: name, nodes, signatures
# per subnet per slot, slots analysed, then in % as mean and worst slot: nodes holding every signature at 8.0 s;
# validators on such nodes; nodes with more than 8 validators holding every signature; and last the mean share of
# 1 Gbit nodes in a 1 Gbit node's mesh. Source: research/pq-gasper/gossipsub/p2psims/analysis/out/rq4-existing.txt
# and rq4-<RUN>.txt for the four vlinks runs and the three 512-node runs (analysis/rq4.py). Runs with "bpdi" or
# "-di-" in the name have disciplined IWANT. The two runs in which only 1 Gbit nodes are in the subnet (fanout)
# are left out.
RQ4_RUNS = [
    ("Q512x20-m1600-s1", 512, 1600, "2-19", 68.7, 64.12, 98.99, 98.83, 100.0, 100.0, 54.09),
    ("S512x20-h100x100-al0-s1", 512, 1600, "2-19", 99.88, 99.41, 100.0, 99.99, 100.0, 100.0, 43.25),
    ("S512x20-h1000x50-al0-s1", 512, 1600, "2-19", 99.41, 98.04, 99.99, 99.88, 100.0, 100.0, 43.55),
    ("Q2048x20-m1600-vlinks-al0-bpdi-hold-s1", 2048, 1600, "2-19", 89.03, 80.6, 99.89, 99.6, 99.83, 99.28, 12.93),
    ("Q2048x20-m600-vlinks-bpdi-hold-s1", 2048, 600, "2-19", 99.31, 99.02, 99.98, 99.97, 100.0, 100.0, 11.03),
    ("Q1024x20-m1600-fs75-s1", 1024, 1600, "2-19", 91.35, 89.32, 99.79, 99.71, 99.97, 99.5, 84.77),
    ("Q1024x20-m1600-s1", 1024, 1600, "2-19", 68.77, 65.2, 99.21, 98.25, 99.89, 99.01, 55.31),
    ("Q2048x20-m1600-bpdi-s1", 2048, 1600, "2-16", 73.8, 68.4, 99.21, 98.92, 99.69, 99.28, 55.52),
    ("Q2048x20-m1600-fs75-s1", 2048, 1600, "2-19", 90.41, 89.31, 99.68, 99.64, 99.95, 99.76, 84.91),
    ("Q2048x20-m1600-s1", 2048, 1600, "2-14", 67.22, 65.15, 98.45, 97.14, 99.46, 98.79, 54.2),
    ("Q2048x20-m1600-vlinks-bpdi-hold-s1", 2048, 1600, "2-14", 73.56, 70.44, 99.59, 99.5, 99.7, 99.28, 14.49),
    ("Q2048x20-m1600-vlinks-s1", 2048, 1600, "2-13", 67.36, 65.35, 99.07, 98.8, 99.5, 98.31, 16.54),
    ("Q2048x20-m200-s1", 2048, 200, "2-19", 100.0, 100.0, 100.0, 100.0, 100.0, 100.0, 39.78),
    ("Q2048x20-m300-att-s1", 2048, 300, "2-19", 99.9, 99.8, 100.0, 99.99, 100.0, 100.0, 43.74),
    ("Q2048x20-m300-s1", 2048, 300, "2-19", 99.93, 99.8, 100.0, 100.0, 100.0, 100.0, 40.75),
    ("Q2048x20-m400-bpdi-hold-s1", 2048, 400, "2-19", 99.93, 99.8, 100.0, 99.99, 100.0, 100.0, 42.38),
    ("Q2048x20-m400-bpdi-hold-s2", 2048, 400, "2-19", 99.94, 99.85, 100.0, 99.99, 100.0, 100.0, 43.58),
    ("Q2048x20-m400-bpdi-s1", 2048, 400, "2-19", 99.95, 99.9, 100.0, 100.0, 100.0, 100.0, 42.31),
    ("Q2048x20-m400-clean-s1", 2048, 400, "2-19", 99.99, 99.9, 100.0, 100.0, 100.0, 100.0, 48.74),
    ("Q2048x20-m400-s1", 2048, 400, "2-19", 99.68, 99.46, 99.99, 99.98, 100.0, 100.0, 42.73),
    ("Q2048x20-m400-s2", 2048, 400, "2-19", 99.54, 99.31, 99.98, 99.95, 100.0, 100.0, 43.36),
    ("Q2048x20-m400-ssr0-s1", 2048, 400, "2-19", 99.83, 99.66, 99.99, 99.98, 100.0, 100.0, 43.94),
    ("Q2048x20-m600-bpdi-hold-s1", 2048, 600, "2-19", 99.63, 99.36, 99.99, 99.98, 100.0, 100.0, 47.34),
    ("Q2048x20-m600-s1", 2048, 600, "2-19", 97.64, 96.77, 99.84, 98.31, 99.97, 99.76, 47.82),
    ("Q2048x20-m800-bpdi-hold-s1", 2048, 800, "2-19", 98.5, 97.7, 99.97, 99.95, 100.0, 100.0, 49.93),
    ("Q2048x20-m800-s1", 2048, 800, "2-19", 93.61, 92.32, 99.81, 99.75, 99.95, 99.52, 50.53),
    ("S2048x20-h1000x100-al0-s1", 2048, 1600, "2-19", 99.87, 99.8, 99.99, 99.97, 99.97, 99.76, 37.82),
    ("S2048x20-h1000x100-bpdi-hold-s1", 2048, 1600, "2-19", 95.32, 94.18, 99.8, 99.68, 99.73, 99.52, 44.91),
    ("S2048x20-h1000x100-bpdi-s1", 2048, 1600, "2-19", 95.99, 94.81, 99.85, 99.81, 99.97, 99.76, 44.74),
    ("S2048x20-h1000x100-di-hold-s1", 2048, 1600, "2-19", 95.5, 94.37, 99.77, 99.61, 99.56, 99.28, 43.69),
    ("S2048x20-h1000x100-s1", 2048, 1600, "2-19", 87.57, 86.43, 99.5, 99.27, 99.79, 99.28, 44.1),
    ("S2048x20-h1000x200-al02-bpdi-hold-s1", 2048, 1600, "2-19", 99.69, 99.56, 99.95, 99.63, 99.83, 99.28, 37.49),
    ("S2048x20-h1000x200-al02-s1", 2048, 1600, "2-19", 97.62, 96.91, 99.91, 99.87, 99.93, 99.76, 37.22),
    ("S2048x20-h1000x200-s1", 2048, 1600, "2-19", 88.04, 85.85, 99.53, 99.45, 99.96, 99.76, 43.65),
    ("S2048x20-h1000x25-al0-bpdi-hold-s1", 2048, 1600, "2-19", 93.29, 87.95, 99.71, 99.37, 99.81, 99.28, 49.47),
    ("S2048x20-h1000x50-al0-bpdi-hold-s1", 2048, 1600, "2-19", 99.9, 99.76, 99.99, 99.98, 99.92, 99.76, 43.42),
    ("S2048x20-h1000x50-al0-bpdi-s1", 2048, 1600, "2-19", 99.9, 99.8, 99.99, 99.99, 99.93, 99.76, 43.82),
    ("S2048x20-h1000x50-al0-s1", 2048, 1600, "2-19", 99.33, 97.45, 99.97, 99.91, 99.92, 99.76, 43.41),
    ("S2048x20-h1000x75-al0-s1", 2048, 1600, "2-19", 99.87, 99.56, 99.99, 99.92, 99.99, 99.76, 39.89),
    ("S2048x20-h100x100-al0-bpdi-hold-s1", 2048, 1600, "2-19", 99.92, 99.8, 99.98, 99.66, 99.93, 99.76, 42.17),
    ("S2048x20-h100x100-al0-s1", 2048, 1600, "2-19", 99.78, 99.46, 99.99, 99.96, 99.99, 99.76, 42.43),
    ("S2048x20-h100x100-al0-s2", 2048, 1600, "2-19", 99.75, 99.46, 99.92, 98.96, 99.76, 99.49, 44.02),
    ("S2048x20-h100x100-al0-v2000-s1", 2048, 1600, "2-19", 99.9, 99.71, 100.0, 99.99, 100.0, 100.0, 40.06),
    ("S2048x20-h50x100-al0-bpdi-hold-s1", 2048, 1600, "2-19", 99.12, 98.43, 99.97, 99.94, 99.92, 99.76, 53.99),
    ("S2048x20-h50x100-al0-s1", 2048, 1600, "2-19", 91.22, 85.85, 99.63, 99.37, 99.84, 99.52, 52.46),
]

# Network shapes at 1,600 signatures per slot, by the share of nodes with 1 Gbit of upload: label, note, run.
SHAPES = [
    ("Gossipsub today", [
        ("80 % of nodes on 1 Gbit", "1,640 of 2,048", "Q2048x20-m1600-fs75-s1"),
        ("80 %, on 1,024 nodes", "818 of 1,024", "Q1024x20-m1600-fs75-s1"),
        ("36 %, the posts' network", "742 of 2,048", "Q2048x20-m1600-s1"),
        ("36 %, on 1,024 nodes", "366 of 1,024", "Q1024x20-m1600-s1"),
        ("36 %, on 512 nodes", "182 of 512", "Q512x20-m1600-s1"),
        ("10 %, bandwidth per validator", "197 of 2,048", "Q2048x20-m1600-vlinks-s1"),
    ]),
    ("With disciplined IWANT and batch publishing", [
        ("36 %, the posts' network", "742 of 2,048", "Q2048x20-m1600-bpdi-s1"),
        ("10 %, bandwidth per validator", "197 of 2,048", "Q2048x20-m1600-vlinks-bpdi-hold-s1"),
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
    x0, x1 = 300, 610            # plot, 0 to 1,600 signatures per subnet per slot
    col_pass, col_fail = 676, 736  # right edges of the two number columns
    head, top, step, bar = 36, 78, 66, 15  # header baseline, first class's centre, class spacing, bar height
    axis_y = top + step * (len(CLASSES) - 1) + 40

    def x(v):
        return x0 + (x1 - x0) * v / GASPER

    body = [text(x1 - 8, head, "One PQ Gasper subnet", 12, "ink2", anchor="end"),
            text(col_pass, head, "passed", 12, "ink2", anchor="end"),
            text(col_fail, head, "failed", 12, "muted", anchor="end")]
    body += [line(x(v), head + 12, x(v), axis_y, "grid") for v in (400, 800, 1200)]
    body.append(line(x1, head - 12, x1, axis_y, "ink2", 1.5, "4 3"))
    for i, (name, sub, c, states) in enumerate(CLASSES):
        cy = top + step * i
        body += [text(24, cy - 2, name, 14, "ink", 600), text(24, cy + 15, sub, 12, "ink2")]
        for j, (ok, bad) in enumerate(states):
            by = cy - bar - 2 if j == 0 else cy + 2   # today's bar above, the changes' bar below
            mid = by + bar / 2 + 4.5
            body.append(text(x0 - 10, mid, STATES[j], 12, "ink2" if j else "muted", anchor="end"))
            if bad:
                body.append(f'<rect x="{x(ok):g}" y="{by:g}" width="{x(bad) - x(ok):g}" height="{bar}" '
                            f'fill-opacity="0.2" stroke-width="1.25" stroke-dasharray="3 2" {paint(c, c)}/>')
            op = "" if j else ' fill-opacity="0.45"'
            body += [
                f'<rect x="{x0}" y="{by:g}" width="{x(ok) - x0:g}" height="{bar}"{op} {paint(c)}/>',
                text(col_pass, mid, f"{ok:,}", 14, "ink" if j else "ink2", 600 if j else 400, "end"),
                text(col_fail, mid, f"{bad:,}" if bad else "–", 14, "muted", anchor="end"),
            ]
    body.append(line(x0, axis_y, x1, axis_y, "axis"))
    body += [text(x(v), axis_y + 18, f"{v:,}", 12, "muted", anchor="start" if v == 0 else "middle")
             for v in (0, 400, 800, 1200, 1600)]
    body.append(text(x0, axis_y + 40, "Signatures per subnet per slot", 12.5, "ink2"))

    def said(ok, bad):
        return f"passed {ok:,}" + (f", failed {bad:,}" if bad else ", the largest load")

    desc = ("Horizontal bars, signatures per subnet per slot, against the 1,600 of one PQ Gasper subnet, for gossipsub "
            "today and with disciplined IWANT and batch publishing. "
            + "; ".join(f"{n} ({s}): " + ", ".join(f"{STATES[j]} {said(*st)}" for j, st in enumerate(states))
                        for n, s, _, states in CLASSES) + ".")
    return svg(axis_y + 58, "Largest load each class passed and the next load tested, today and with the two changes",
               desc, body)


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
    return svg(y0 + 58, "EIP-7870 nodes fail once their mean upload reaches about half the uplink", desc, body)


def subnet_link_limits():
    x0, x1 = 240, 590            # plot, 0.1 % to 100 % of the EIP-7870 nodes on a log scale
    col_today, col_new = 664, 736  # right edges of the two number columns
    head, legend, row, gap = 34, 58, 26, 10  # header and legend baselines, row height, space between groups

    def x(v):
        return x0 + (x1 - x0) * math.log10(v / 0.1) / 3

    def share(seed):
        bad, online = seed
        return 100 * bad / online

    def pct(v):
        return f"{v:.2g} %"

    def dot(cx, cy, colour, ok):
        return (f'<circle cx="{cx:.1f}" cy="{cy:g}" r="5.5" {paint(colour)}/>' if ok else
                f'<circle cx="{cx:.1f}" cy="{cy:g}" r="4.75" stroke-width="2" {paint("surface", colour)}/>')

    rule = x(PASS_BAR)
    body = [
        text(24, head, "Link of EIP-7870 nodes, down/up in Mbit/s", 12, "ink2"),
        text(col_today, head, "today", 12, "ink2", anchor="end"),
        text(col_new, head, "changes", 12, "s1", 600, "end"),
        dot(30, legend - 4, "ink2", True), text(42, legend, "gossipsub today", 12.5, "ink2"),
        dot(160, legend - 4, "s1", True),
        text(172, legend, "with disciplined IWANT and batch publishing", 12.5, "ink2"),
        dot(506, legend - 4, "ink2", True), text(518, legend, "passed", 12.5, "ink2"),
        dot(580, legend - 4, "ink2", False), text(592, legend, "failed", 12.5, "ink2"),
    ]
    rows, y = [], legend + 14
    plot_top = y
    for label, runs in LINK_LIMITS:
        body.append(text(24, y + 18, label, 12.5, "ink2"))
        y += row
        for run in runs:
            rows.append((y + row / 2, *run))
            y += row
        y += gap
    axis_y = y - gap + 4
    body += [line(x(v), plot_top, x(v), axis_y, "grid") for v in (0.1, 10, 100)]
    body += [line(x0, cy, x1, cy, "grid") for cy, *_ in rows]
    body.append(line(rule, plot_top - 4, rule, axis_y, "ink2", 1.5, "4 3"))
    body.append(text(rule + 6, plot_top + 8, "1 % allowed", 11.5, "muted"))
    for cy, link, note, today, new in rows:
        worst = [max(map(share, runs)) if runs else None for runs in (today, new)]
        ok = (worst[0] if worst[1] is None else worst[1]) <= PASS_BAR  # the changes' result where there is one
        bold = ' font-weight="600"' if ok else ""
        sub = f'<tspan dx="8" font-size="12" font-weight="400" {paint("ink2")}>{escape(note)}</tspan>' if note else ""
        body.append(f'<text x="24" y="{cy + 5:g}" font-size="14"{bold} {paint("ink" if ok else "ink2")}>'
                    f'{escape(link)}{sub}</text>')
        for runs, colour in ((today, "ink2"), (new, "s1")):
            body += [dot(x(share(r)), cy, colour, share(r) <= PASS_BAR) for r in runs]
        for v, col, colour in ((worst[0], col_today, "ink2"), (worst[1], col_new, "ink")):
            passed = v is not None and v <= PASS_BAR
            body.append(text(col, cy + 5, "–" if v is None else pct(v), 14, colour if v is not None else "muted",
                             600 if passed else 400, "end"))
    body.append(line(x0, axis_y, x1, axis_y, "axis"))
    body += [text(x(v), axis_y + 18, f"{v:g} %", 12, "muted", anchor="middle") for v in (0.1, 1, 10, 100)]
    body.append(text(x0, axis_y + 40, "EIP-7870 nodes incomplete at 8.0 s in the run's worst slot, log scale", 12.5,
                     "ink2"))

    def said(link, today, new):
        parts = [name + " " + " and ".join(pct(share(r)) for r in runs)
                 for name, runs in (("today", today), ("with the changes", new)) if runs]
        return f"{link} " + ", ".join(parts)

    desc = ("Dots on a log scale from 0.1 to 100 %: the EIP-7870 nodes that miss at least one of a slot's 1,600 "
            "signatures at 8.0 s, in each run's worst slot, by their link (down/up, Mbit/s) and by packet loss on "
            "their access line, for gossipsub today and with disciplined IWANT and batch publishing. A run passes "
            f"with at most {PASS_BAR:g} %. "
            + " ".join(f"{label}: " + "; ".join(said(link, today, new) for link, _, today, new in runs) + "."
                       for label, runs in LINK_LIMITS))
    return svg(axis_y + 58, "EIP-7870 nodes incomplete in each run's worst slot, by their link and access-line loss, "
               "today and with the two changes", desc, body)


def validator_distribution():
    x0, x1 = 336, 596            # plot, 0 to 100 % of the nodes or of the validators
    col_n, col_v = 656, 736      # right edges of the two number columns
    head, row, gap, bar = 36, 34, 12, 9  # header baseline, row height, space between groups, bar height

    def x(v):
        return x0 + (x1 - x0) * v / 100

    def pct(v):
        return f"{v:.1f} %"

    body = [
        f'<rect x="24" y="{head - 10}" width="12" height="{bar}" {paint("s3")}/>',
        text(42, head, "share of the nodes", 12.5, "ink2"),
        f'<rect x="170" y="{head - 10}" width="12" height="{bar}" {paint("s1")}/>',
        text(188, head, "share of the validators", 12.5, "ink2"),
        text(col_n, head, "nodes", 12, "ink2", anchor="end"),
        text(col_v, head, "validators", 12, "s1", 600, "end"),
    ]
    rows, y = [], head + 12
    for label, items in VALIDATORS:
        body.append(text(24, y + 18, label, 12.5, "ink2"))
        y += 26
        for item in items:
            rows.append((y + row / 2, *item))
            y += row
        y += gap
    axis_y = y - gap + 2
    body += [line(x(v), head + 12, x(v), axis_y, "grid") for v in (25, 50, 75, 100)]
    for cy, name, sub, nodes, vals in rows:
        tail = f'<tspan dx="8" font-size="12" {paint("ink2")}>{escape(sub)}</tspan>'
        body += [
            f'<text x="24" y="{cy + 5:g}" font-size="14" {paint("ink")}>{escape(name)}{tail}</text>',
            f'<rect x="{x0}" y="{cy - bar - 1:g}" width="{max(x(nodes) - x0, 1):g}" height="{bar}" {paint("s3")}/>',
            f'<rect x="{x0}" y="{cy + 1:g}" width="{max(x(vals) - x0, 1):g}" height="{bar}" {paint("s1")}/>',
            text(col_n, cy + 5, pct(nodes), 14, "ink2", anchor="end"),
            text(col_v, cy + 5, pct(vals), 14, "ink", 600, "end"),
        ]
    body.append(line(x0, head + 12, x0, axis_y, "axis"))
    body.append(line(x0, axis_y, x1, axis_y, "axis"))
    body += [text(x(v), axis_y + 18, f"{v} %", 12, "muted", anchor="start" if v == 0 else "middle")
             for v in (0, 25, 50, 75, 100)]
    desc = ("Paired horizontal bars: share of the 2,048 nodes and share of the 126,255 validators. "
            + " ".join(f"{label}: " + "; ".join(f"{n} ({sub}): {pct(a)} of the nodes, {pct(b)} of the validators"
                                                 for n, sub, a, b in items) + "." for label, items in VALIDATORS))
    return svg(axis_y + 36, "Share of the nodes and of the validators, by link and by validators on the node", desc,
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


def validator_dots(groups, series, heads, title, lead):
    """Dot rows by validators on the node. groups: per group its label and one pair of values per class of
    VLINK_CLASSES, the first drawn in grey and the second in blue; None leaves a dot out. series: the two legend
    labels, each with the x of its dot. heads: the heads of the two number columns. lead opens the description."""
    x0, x1 = 316, 566            # plot, 0 to 100 % of the class's nodes
    col_a, col_b = 636, 736      # right edges of the two number columns
    head, legend, row, gap = 34, 58, 26, 10  # header and legend baselines, row height, space between groups
    bar = 99.0                   # % of a class's nodes that must hold every signature

    def x(v):
        return x0 + (x1 - x0) * v / 100

    def dot(cx, cy, colour, ok):
        return (f'<circle cx="{cx:.1f}" cy="{cy:g}" r="5.5" {paint(colour)}/>' if ok else
                f'<circle cx="{cx:.1f}" cy="{cy:g}" r="4.75" stroke-width="2" {paint("surface", colour)}/>')

    def pct(v):
        return f"{v + 1e-9:.1f} %"  # halves round up, as in the text

    body = [
        text(24, head, "Validators on the node, with its link per validator (down/up, Mbit/s)", 12, "ink2"),
        text(col_a, head, heads[0], 12, "ink2", anchor="end"),
        text(col_b, head, heads[1], 12, "s1", 600, "end"),
    ]
    for (label, lx), colour in zip(series, ("ink2", "s1")):
        body += [dot(lx, legend - 4, colour, True), text(lx + 12, legend, label, 12.5, "ink2")]
    body += [dot(506, legend - 4, "ink2", True), text(518, legend, "passed", 12.5, "ink2"),
             dot(580, legend - 4, "ink2", False), text(592, legend, "failed", 12.5, "ink2")]
    rows, y = [], legend + 14
    plot_top = y
    for label, values in groups:
        body.append(text(24, y + 18, label, 12.5, "ink2"))
        y += row
        for (name, sub), pair in zip(VLINK_CLASSES, values):
            rows.append((y + row / 2, name, sub, pair))
            y += row
        y += gap
    axis_y = y - gap + 4
    body += [line(x(v), plot_top, x(v), axis_y, "grid") for v in (0, 25, 50, 75)]
    body += [line(x0, cy, x1, cy, "grid") for cy, *_ in rows]
    body.append(line(x(bar), plot_top - 4, x(bar), axis_y, "ink2", 1.5, "4 3"))
    body.append(text(x(bar) - 6, plot_top + 8, "99 % to pass", 11.5, "muted", anchor="end"))
    for cy, name, sub, (a, b) in rows:
        tail = f'<tspan dx="8" font-size="12" {paint("ink2")}>{escape(sub)}</tspan>'
        body.append(f'<text x="24" y="{cy + 5:g}" font-size="14" {paint("ink")}>{escape(name)}{tail}</text>')
        if a is None:   # no run for the grey series in this group
            body.append(text(col_a, cy + 5, "–", 14, "muted", anchor="end"))
        else:
            body += [dot(x(a), cy, "ink2", a >= bar),
                     text(col_a, cy + 5, pct(a), 14, "ink2", 600 if a >= bar else 400, "end")]
        body += [dot(x(b), cy, "s1", b >= bar),
                 text(col_b, cy + 5, pct(b), 14, "ink", 600 if b >= bar else 400, "end")]
    body.append(line(x0, axis_y, x1, axis_y, "axis"))
    body += [text(x(v), axis_y + 18, f"{v} %", 12, "muted", anchor="start" if v == 0 else "middle")
             for v in (0, 25, 50, 75, 100)]
    body.append(text(x0, axis_y + 40, "Nodes of the class holding every signature at 8.0 s, worst slot", 12.5, "ink2"))
    desc = (lead + " A class passes with at least 99 %. "
            + " ".join(f"{label}: " + "; ".join(
                f"{name} ({sub}): " + (f"{pct(a)} {heads[0]}, " if a is not None else "") + f"{pct(b)} {heads[1]}"
                for (name, sub), (a, b) in zip(VLINK_CLASSES, values)) + "." for label, values in groups))
    return svg(axis_y + 58, title, desc, body)


def validator_links():
    return validator_dots(
        VLINKS, [("today's links", 30), ("EIP-7870 bandwidth per validator", 140)], ("today", "per validator"),
        "Nodes holding every signature, by validators on the node: today's links and EIP-7870 bandwidth per validator",
        "Dots from 0 to 100 %: the nodes of each validator class that hold every one of a slot's 1,600 signatures at "
        "8.0 s, in the run's worst slot, on today's links and with EIP-7870 bandwidth per validator.")


def validator_links_loss():
    return validator_dots(
        VLINKS_LOSS, [("usual packet loss, 0.05–0.25 %", 30), ("loss-free access lines", 270)],
        ("usual loss", "loss-free"),
        "Nodes holding every signature with EIP-7870 bandwidth per validator, by validators on the node: access "
        "lines with the usual packet loss and loss-free access lines",
        "Dots from 0 to 100 %: the nodes of each validator class that hold every one of a slot's 1,600 signatures at "
        "8.0 s, in the run's worst slot, with EIP-7870 bandwidth per validator, on access lines with the usual "
        "packet loss and on loss-free access lines.")


def network_shapes():
    x0, x1 = 338, 518            # plot, 0 to 100 %
    col_n, col_v, col_b = 580, 654, 736  # right edges of the three number columns
    head, row, gap, bar = 52, 34, 12, 9  # header baseline, row height, space between groups, bar height
    runs = {r[0]: r for r in RQ4_RUNS}

    def x(v):
        return x0 + (x1 - x0) * v / 100

    body = [
        f'<rect x="24" y="16" width="12" height="{bar}" {paint("s3")}/>',
        text(42, 26, "nodes holding every signature at 8.0 s", 12.5, "ink2"),
        f'<rect x="300" y="16" width="12" height="{bar}" {paint("s1")}/>',
        text(318, 26, "validators on such nodes", 12.5, "ink2"),
        text(col_b, 26, "large nodes: more than 8 validators", 12, "muted", anchor="end"),
        text(24, head, "Nodes with 1 Gbit of upload", 12, "ink2"),
        text(col_n, head, "nodes", 12, "ink2", anchor="end"),
        text(col_v, head, "validators", 12, "s1", 600, "end"),
        text(col_b, head, "large nodes", 12, "ink2", anchor="end"),
    ]
    rows, y = [], head + 10
    for label, items in SHAPES:
        body.append(text(24, y + 18, label, 12.5, "ink2"))
        y += 26
        for name, sub, run in items:
            rows.append((y + row / 2, name, sub, runs[run]))
            y += row
        y += gap
    axis_y = y - gap + 2
    body += [line(x(v), head + 10, x(v), axis_y, "grid") for v in (25, 50, 75, 100)]
    for cy, name, sub, r in rows:
        nodes, vals, big = r[4], r[6], r[8]
        tail = f'<tspan dx="8" font-size="12" {paint("ink2")}>{escape(sub)}</tspan>'
        body += [
            f'<text x="24" y="{cy + 5:g}" font-size="14" {paint("ink")}>{escape(name)}{tail}</text>',
            f'<rect x="{x0}" y="{cy - bar - 1:g}" width="{x(nodes) - x0:g}" height="{bar}" {paint("s3")}/>',
            f'<rect x="{x0}" y="{cy + 1:g}" width="{x(vals) - x0:g}" height="{bar}" {paint("s1")}/>',
            text(col_n, cy + 5, f"{nodes:.1f} %", 14, "ink2", anchor="end"),
            text(col_v, cy + 5, f"{vals:.1f} %", 14, "ink", 600, "end"),
            text(col_b, cy + 5, f"{big:.1f} %", 14, "ink2", anchor="end"),
        ]
    body.append(line(x0, head + 10, x0, axis_y, "axis"))
    body.append(line(x0, axis_y, x1, axis_y, "axis"))
    body += [text(x(v), axis_y + 18, f"{v} %", 12, "muted", anchor="start" if v == 0 else "middle")
             for v in (0, 50, 100)]
    desc = ("Paired horizontal bars for networks that differ in the share of nodes with 1 Gbit of upload, one subnet "
            "of 1,600 signatures per slot: the nodes that hold every signature at 8.0 s and the validators on such "
            "nodes, as means over the slots, with the same for nodes with more than 8 validators. "
            + " ".join(f"{label}: " + "; ".join(
                f"{name} ({sub}): {runs[run][4]:.1f} % of nodes, {runs[run][6]:.1f} % of validators, "
                f"{runs[run][8]:.1f} % of large nodes" for name, sub, run in items) + "." for label, items in SHAPES))
    return svg(axis_y + 36, "Nodes holding every signature and validators on such nodes, by the share of nodes on "
               "1 Gbit", desc, body)


def stake_vs_nodes():
    x0, x1, y0, y1 = 76, 456, 356, 52   # plot box; both axes run from 60 to 100 %
    lo, hi = 60, 100

    def x(v):
        return x0 + (x1 - x0) * (v - lo) / (hi - lo)

    def y(v):
        return y0 + (y1 - y0) * (v - lo) / (hi - lo)

    def changed(name):
        return "bpdi" in name or "-di-" in name

    today = [r for r in RQ4_RUNS if not changed(r[0])]
    new = [r for r in RQ4_RUNS if changed(r[0])]
    body = [text(24, 30, "Validators on nodes holding every signature at 8.0 s", 13, "ink2")]
    body += [line(x(v), y0, x(v), y1, "grid") for v in (70, 80, 90, 100)]
    body += [line(x0, y(v), x1, y(v), "grid") for v in (70, 80, 90, 100)]
    body += [line(x0, y0, x1, y0, "axis"), line(x0, y0, x0, y1, "axis"),
             line(x(lo), y(lo), x(hi), y(hi), "muted", 1.5, "4 3")]
    body += [text(x(v), y0 + 18, f"{v} %", 12, "muted", anchor="middle") for v in (60, 70, 80, 90, 100)]
    body += [text(x0 - 8, y(v) + 4, f"{v} %", 12, "muted", anchor="end") for v in (60, 70, 80, 90, 100)]
    body.append(text((x0 + x1) / 2, y0 + 40, "Nodes holding every signature at 8.0 s", 12.5, "ink2", anchor="middle"))
    body.append(f'<text x="{x(81):.1f}" y="{y(81) + 22:.1f}" font-size="12" {paint("muted")} '
                f'transform="rotate(-38.7 {x(81):.1f} {y(81) + 22:.1f})">if every node held as many validators</text>')
    for runs, colour in ((today, "ink2"), (new, "s1")):
        body += [f'<circle cx="{x(r[4]):.1f}" cy="{y(r[6]):.1f}" r="5" fill-opacity="0.55" {paint(colour)}/>'
                 for r in runs]
    lx = 492
    body += [
        f'<circle cx="{lx}" cy="74" r="5" fill-opacity="0.55" {paint("ink2")}/>',
        text(lx + 12, 78, f"gossipsub today, {len(today)} runs", 12.5, "ink2"),
        f'<circle cx="{lx}" cy="98" r="5" fill-opacity="0.55" {paint("s1")}/>',
        text(lx + 12, 102, f"with disciplined IWANT, {len(new)} runs", 12.5, "ink2"),
        text(lx - 6, 142, "Nodes holding every signature:", 12.5, "ink2"),
        text(lx - 6, 160, f"{min(r[4] for r in RQ4_RUNS):.0f} to {max(r[4] for r in RQ4_RUNS):.0f} %", 15, "ink", 600),
        text(lx - 6, 192, "Validators on such nodes:", 12.5, "ink2"),
        text(lx - 6, 210, f"{min(r[6] for r in RQ4_RUNS):.1f} to {max(r[6] for r in RQ4_RUNS):.0f} %", 15, "ink", 600),
        text(lx - 6, 246, "One dot per run, means over", 12, "muted"),
        text(lx - 6, 262, "the run's slots.", 12, "muted"),
    ]
    desc = (f"Scatter of {len(RQ4_RUNS)} runs, both axes from 60 to 100 %: the share of nodes that hold every "
            "signature at 8.0 s against the share of validators on such nodes, as means over each run's slots. "
            f"Nodes range from {min(r[4] for r in RQ4_RUNS):.1f} to {max(r[4] for r in RQ4_RUNS):.1f} %, validators "
            f"from {min(r[6] for r in RQ4_RUNS):.2f} to {max(r[6] for r in RQ4_RUNS):.2f} %. Every dot lies above "
            "the diagonal on which validators would be spread evenly over nodes. "
            + "; ".join(f"{r[0]}: {r[4]:.1f} % of nodes, {r[6]:.2f} % of validators"
                        for r in sorted(RQ4_RUNS, key=lambda r: r[4])[:8]) + ".")
    return svg(y0 + 58, "Validators on nodes holding every signature against nodes holding every signature, per run",
               desc, body)


def main():
    for name, build in (("single-subnet", single_subnet), ("uplink", uplink),
                        ("subnet-link-limits", subnet_link_limits), ("multi-subnet-floods", flood_losses),
                        ("validator-distribution", validator_distribution),
                        ("validator-links", validator_links), ("validator-links-loss", validator_links_loss),
                        ("network-shapes", network_shapes),
                        ("stake-vs-nodes", stake_vs_nodes)):
        (OUT / f"{name}.svg").write_text(build())
        print("wrote", OUT / f"{name}.svg")


if __name__ == "__main__":
    main()
