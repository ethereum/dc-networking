#!/usr/bin/env python3
"""Scratch (report repo/results/pq-gasper-batch-iwant.md): markdown tables built from the analysis outputs in .amp-out/
(pq1600-RUN.txt, batchiwant-RUN.txt, holdsplit-RUN.txt, holdstats-*.txt, pq1600split-access-RUN.txt, pq1600cpu-RUN.txt),
so that no number is copied by hand. Runs without outputs are left out.
usage: python3 -I .amp-out/scratch/bi-report/tables.py > .amp-out/scratch/bi-report/tables.md"""
import os
import re

O = "/home/yann/p2p-ministry-gossip2000/.amp-out"
PR = re.compile(r"(.+) (PASS|FAIL) \(worst ([\d.]+) %, (\d+) of (\d+)\)")


def cname(c):
    m = re.fullmatch(r"(\d+)x(\d+)(.*)", c)
    return f"{m.group(1)}/{m.group(2)}{m.group(3)}" if m else c.replace("EIP-7870 ", "")


def read(prefix, run):
    for d in (O, f"{O}/scratch/cf3"):
        f = f"{d}/{prefix}-{run}.txt"
        if os.path.exists(f):
            return open(f).read()
    return None


def passrule(t):
    m = re.search(r"pass rule \(>= 99 % in every slot from 2, slots (\d+)-(\d+)\): (.*)", t)
    out = {}
    for part in m.group(3).split("; "):
        mm = PR.match(part.strip())
        out[cname(mm.group(1))] = dict(v=mm.group(2), worst=float(mm.group(3)), inc=int(mm.group(4)),
                                       tot=int(mm.group(5)))
    return out


def pq(run):
    t = read("pq1600", run)
    if t is None:
        return None
    r = passrule(t)
    for b in re.split(r"\n(?=  \S[^\n]*\(\d+ hosts\): complete)", t)[1:]:
        h = re.match(r"  (.+?) \((\d+) hosts\): complete ([\d.]+) % of \d+ node-slots; signatures missing at 8 s "
                     r"([\d.]+) % \(([\d.]+) per node-slot of (\d+)\), at 9 s ([\d.]+) %", b)
        d = r.setdefault(cname(h.group(1)), {})
        d.update(hosts=int(h.group(2)), mean=float(h.group(3)), miss8=float(h.group(4)), missn=float(h.group(5)),
                 need=int(h.group(6)), miss9=float(h.group(7)))
        x = re.search(r"last needed signature arrived p50/p90/p99 ([\d.]+), ([\d.]+), ([\d.]+) s", b)
        d["last"] = tuple(map(float, x.groups()))
        x = re.search(r"late first deliveries .*?: mean ([\d.]+), max slot ([\d.]+); first half ([\d.]+) vs second "
                      r"half ([\d.]+)", b)
        d["late"] = tuple(map(float, x.groups()))
        x = re.search(r"upload handed to TCP.*?4-8 s mean ([\d.]+), busiest node ([\d.]+).*?4-5 s mean ([\d.]+)", b)
        d["up"] = (float(x.group(1)), float(x.group(3)), float(x.group(2)))
        x = re.search(r"download % of cap: 4-8 s mean ([\d.]+), 4-5 s mean ([\d.]+)", b)
        d["down"] = tuple(map(float, x.groups()))
        x = re.search(r"PQ sends queued per node-slot \(4-16 s\) (\d+), of which dropped after 1 s in the queue (\d+) "
                      r"\((\d+) %\); PQ copies received (\d+) per node-slot \(([\d.]+) per needed message\), "
                      r"IWANT-requested ([\d.]+)", b)
        d.update(queued=int(x.group(1)), dropped=int(x.group(2)), droppct=int(x.group(3)), copies=float(x.group(5)),
                 iwant=float(x.group(6)))
        x = re.search(r"signatures held \(% of needed, mean over node-slots\) at 5, 6, 7, 8, 9, 10, 12 s: ([\d., ]+)", b)
        d["held"] = tuple(float(v) for v in x.group(1).strip().split(", "))
    return r


BIK = ["iwant", "rpcs", "rereq", "p7", "copies", "pulls", "retries", "unfinished", "answered", "broken", "parks",
       "parkoff"]


def bi(run):
    t = read("batchiwant", run)
    if t is None:
        return None
    r = {}
    sec = t.split("# PQ topic, per node-slot over 4-16 s")[1].split("\n\n")[0]
    for line in sec.splitlines()[2:]:
        m = re.match(r"  (.+?) \((\d+)\)\s+([-\d.\s]+)$", line)
        if m:
            r[cname(m.group(1))] = dict(zip(BIK, (float(v) for v in m.group(3).split())))
    for m in re.finditer(r"^  (.+?) \((\d+)\)\s+parked mean ([\d.]+), p50 ([\d.]+), p90 ([\d.]+), max (\d+); "
                         r"connections mean ([\d.]+); parked / connections mean (\d+) %", t, re.M):
        r.setdefault(cname(m.group(1)), {}).update(pk=float(m.group(3)), pk90=float(m.group(5)), pkpct=int(m.group(8)))
    m = re.search(r"PQ messages published in a batch: (\d+) of (\d+) \(([\d.]+) %\)", t)
    r["_pqb"] = (int(m.group(1)), int(m.group(2)), float(m.group(3))) if m else None
    m = re.search(r"last column's first arrival at any node: p50 (\d+), p90 (\d+), max (\d+)", t)
    r["_lastcol"] = tuple(map(int, m.groups())) if m else None
    for m in re.finditer(r"^  (?:EIP-7870 )?(\S+(?: Gbit)?)\s+all custody columns held p50/p90/p99 (\d+) / (\d+) / "
                         r"(\d+)", t, re.M):
        r.setdefault(m.group(1), {})["cols"] = tuple(map(int, m.groups()[1:]))
    for m in re.finditer(r"^  (?:EIP-7870 )?(\S+(?: Gbit)?)\s+block p50/p90/p99 (\d+) / (\d+) / (\d+) .*?aggregate "
                         r"p50/p90/p99 (\d+) / (\d+) / (\d+)", t, re.M):
        r.setdefault(m.group(1), {}).update(blk=tuple(map(int, m.groups()[1:4])), agg=tuple(map(int, m.groups()[4:7])))
    return r


LOAD = [  # (configuration, variant, run)
    ("400", "baseline", "Q2048x20-m400-s1"),
    ("400", "IWANT+BP", "Q2048x20-m400-bpdi-s1"),
    ("400", "IWANT+BP+hold", "Q2048x20-m400-bpdi-hold-s1"),
    ("400, seed 2", "baseline", "Q2048x20-m400-s2"),
    ("400, seed 2", "IWANT+BP+hold", "Q2048x20-m400-bpdi-hold-s2"),
    ("600", "baseline", "Q2048x20-m600-s1"),
    ("600", "IWANT+BP+hold", "Q2048x20-m600-bpdi-hold-s1"),
    ("800", "baseline", "Q2048x20-m800-s1"),
    ("800", "IWANT+BP+hold", "Q2048x20-m800-bpdi-hold-s1"),
    ("1,600 (slots 2–14)", "baseline", "Q2048x20-m1600-s1"),
    ("1,600 (slots 2–14)", "IWANT+BP", "Q2048x20-m1600-bpdi-s1-s2to14"),
]
LINK = [
    ("1000/100, usual loss", "baseline", "S2048x20-h1000x100-s1"),
    ("1000/100, usual loss", "IWANT+BP", "S2048x20-h1000x100-bpdi-s1"),
    ("1000/100, usual loss", "IWANT+BP+hold", "S2048x20-h1000x100-bpdi-hold-s1"),
    ("1000/100, usual loss", "IWANT+hold (control)", "S2048x20-h1000x100-di-hold-s1"),
    ("1000/200, a fifth of the loss", "baseline", "S2048x20-h1000x200-al02-s1"),
    ("1000/200, a fifth of the loss", "IWANT+BP+hold", "S2048x20-h1000x200-al02-bpdi-hold-s1"),
    ("1000/50, loss off", "baseline", "S2048x20-h1000x50-al0-s1"),
    ("1000/50, loss off", "IWANT+BP", "S2048x20-h1000x50-al0-bpdi-s1"),
    ("1000/50, loss off", "IWANT+BP+hold", "S2048x20-h1000x50-al0-bpdi-hold-s1"),
    ("1000/25, loss off", "IWANT+BP+hold", "S2048x20-h1000x25-al0-bpdi-hold-s1"),
    ("100/100, loss off", "baseline", "S2048x20-h100x100-al0-s1"),
    ("100/100, loss off", "baseline, seed 2", "S2048x20-h100x100-al0-s2"),
    ("100/100, loss off", "IWANT+BP+hold", "S2048x20-h100x100-al0-bpdi-hold-s1"),
    ("50/100, loss off", "baseline", "S2048x20-h50x100-al0-s1"),
    ("50/100, loss off", "IWANT+BP+hold", "S2048x20-h50x100-al0-bpdi-hold-s1"),
]


def classes(r):
    cs = [c for c in r if not c.startswith("_") and "hosts" in r[c]]
    return [c for c in cs if c != "1 Gbit"] + [c for c in cs if c == "1 Gbit"]


def verdict(d):
    s = f"{d['worst']:.2f} % ({d['inc']} of {d['tot']:,})"
    return s + (", **pass**" if d["v"] == "PASS" else ", fail")


def delivery(group, title):
    print(f"\n{title}\n")
    print("| Configuration | Variant | Class (hosts) | Complete at 8.0 s: worst slot (incomplete of online) | Mean "
          "complete | Signatures missed at 8.0 / 9.0 s | Last needed signature p50 / p90 / p99 | Late first "
          "deliveries per node-slot, first / second half |")
    print("|---|---|---|---|---|---|---|---|")
    for cfg, var, run in group:
        r = pq(run)
        if r is None:
            continue
        for c in classes(r):
            d = r[c]
            print(f"| {cfg} | {var} | {c} ({d['hosts']:,}) | {verdict(d)} | {d['mean']:.2f} % | {d['miss8']:.3f} / "
                  f"{d['miss9']:.3f} % | {d['last'][0]:.2f} / {d['last'][1]:.2f} / {d['last'][2]:.2f} s | "
                  f"{d['late'][2]:.2f} / {d['late'][3]:.2f} |")


def traffic(group, title):
    print(f"\n{title}\n")
    print("| Configuration | Variant | Class | Upload, % of uplink: 4–8 s / 4–5 s | Download, % of downlink: 4–8 s / "
          "4–5 s | Held at 5 / 6 s | Copies received per needed message | IWANT ids per node-slot | PQ sends "
          "dropped after 1 s per node-slot (% of queued) |")
    print("|---|---|---|---|---|---|---|---|---|")
    for cfg, var, run in group:
        r = pq(run)
        if r is None:
            continue
        for c in classes(r):
            d = r[c]
            print(f"| {cfg} | {var} | {c} | {d['up'][0]:.1f} / {d['up'][1]:.1f} % | {d['down'][0]:.1f} / "
                  f"{d['down'][1]:.1f} % | {d['held'][0]:.1f} / {d['held'][1]:.1f} % | {d['copies']:.2f} | "
                  f"{d['iwant']:.0f} | {d['dropped']:,} ({d['droppct']} %) |")


def pulls(group, title):
    print(f"\n{title}\n")
    print("| Configuration | Variant | Class | Pulls started | Retries | Answered by an asked peer | Asks broken "
          "(no delivery at 400 ms) | Pulls ended without the message | Parks | Offers from parked peers ignored | "
          "Peers parked at 4.0 s: mean / p90 (% of connections) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for cfg, var, run in group:
        if var.startswith("baseline"):
            continue
        r = bi(run)
        if r is None:
            continue
        cs = [c for c in r if not c.startswith("_") and "pulls" in r[c]]
        for c in [c for c in cs if c != "1 Gbit"] + [c for c in cs if c == "1 Gbit"]:
            d = r[c]
            print(f"| {cfg} | {var} | {c} | {d['pulls']:.0f} | {d['retries']:.0f} | {d['answered']:.1f} | "
                  f"{d['broken']:.0f} | {d['unfinished']:.1f} | {d['parks']:.1f} | {d['parkoff']:,.0f} | "
                  f"{d['pk']:.1f} / {d['pk90']:.0f} ({d['pkpct']} %) |")


def splits(group, title):
    print(f"\n{title}\n")
    print("| Configuration | Variant | Subgroup: complete at 8.0 s, worst slot (incomplete of online) |")
    print("|---|---|---|")
    for cfg, var, run in group:
        parts = []
        for prefix in ("pq1600split-access", "pq1600cpu"):
            t = read(prefix, run)
            if t is None:
                continue
            for c, d in passrule(t).items():
                if c == "1 Gbit":
                    continue
                lab = c.replace("-access=", " ").replace("-slowcpu", " slow CPU")
                if prefix == "pq1600cpu" and "slow CPU" not in lab:
                    lab += " fast CPU"
                if not lab.startswith(("50/15", "50/25")):
                    lab = lab.split(" ", 1)[1]
                parts.append(f"{lab} {d['worst']:.2f} % ({d['inc']} of {d['tot']}){' pass' if d['v'] == 'PASS' else ''}")
        if parts:
            print(f"| {cfg} | {var} | {'; '.join(parts)} |")


HCFG = {"Q2048x20-m400-bpdi-hold-s1": "400", "Q2048x20-m400-bpdi-hold-s2": "400, seed 2",
        "Q2048x20-m600-bpdi-hold-s1": "600", "Q2048x20-m800-bpdi-hold-s1": "800",
        "S2048x20-h1000x100-bpdi-hold-s1": "1000/100, usual loss", "S2048x20-h1000x100-di-hold-s1": "1000/100, usual loss",
        "S2048x20-h1000x200-al02-bpdi-hold-s1": "1000/200, a fifth of the loss", "S2048x20-h1000x50-al0-bpdi-hold-s1":
        "1000/50, loss off", "S2048x20-h100x100-al0-bpdi-hold-s1": "100/100, loss off",
        "S2048x20-h50x100-al0-bpdi-hold-s1": "50/100, loss off"}


def holdsplit():
    print("\nMessages missed at 8.0 s, split by the publisher's bundles in the slot\n")
    print("| Configuration | Class | Comparison run | Publishers with one bundle: comparison → hold | Publishers with two "
          "or more bundles: comparison → hold |")
    print("|---|---|---|---|---|")
    for hold, cfg in HCFG.items():
        t = read("holdsplit", hold)
        if t is None:
            continue
        secs = []
        for sec in t.split("== ")[1:]:
            srun = sec.splitlines()[0].split(" ")[0]
            rows = {}
            for m in re.finditer(r"^  (.+?)\s+(1 bundle|2\+ bundles)\s+messages missed ([\d.]+) %", sec, re.M):
                rows.setdefault(cname(m.group(1).strip()), {})[m.group(2)] = float(m.group(3))
            secs.append((srun, rows))
        hrun, hrows = secs[-1]
        cls = [c for c in hrows if c != "1 Gbit"] + ["1 Gbit"]
        if "-di-hold" in hold:
            for c in cls:
                print(f"| {cfg} | {c} | none (control: hold without BP) | {hrows[c]['1 bundle']:.3f} % | "
                      f"{hrows[c]['2+ bundles']:.3f} % |")
            continue
        for srun, rows in secs[:-1]:
            lab = "IWANT+BP, no hold" if "-bpdi-" in srun else "baseline"
            for c in cls:
                print(f"| {cfg} | {c} | {lab} | {rows[c]['1 bundle']:.3f} → {hrows[c]['1 bundle']:.3f} % | "
                      f"{rows[c]['2+ bundles']:.3f} → {hrows[c]['2+ bundles']:.3f} % |")


def columns():
    print("\nBatch publish without the hold: columns, blocks and aggregates (ms after publish; .amp-out/batchiwant-RUN.txt)\n")
    print("| Run | PQ messages in a batch | Last column's first arrival p50 / p90 / max | Class | All custody columns "
          "held p50 / p90 / p99 | Block p50 / p90 / p99 | Aggregate p50 / p90 / p99 |")
    print("|---|---|---|---|---|---|---|")
    for run in ["Q2048x20-m400-s1", "Q2048x20-m400-bpdi-s1", "Q2048x20-m400-bpdi-hold-s1", "Q2048x20-m1600-s1",
                "Q2048x20-m1600-bpdi-s1-s2to14", "S2048x20-h1000x100-di-hold-s1", "S2048x20-h1000x100-bpdi-hold-s1",
                "Q2048x20-m400-s2", "Q2048x20-m400-bpdi-hold-s2"]:
        r = bi(run)
        if r is None:
            continue
        pqb = r["_pqb"]
        lc = r["_lastcol"]
        first = True
        for c in [c for c in r if not c.startswith("_") and "cols" in r[c]]:
            d = r[c]
            pqs = f"{pqb[0]:,} of {pqb[1]:,}" if pqb else "no batch publish"
            lead = (f"| {run} | {pqs} | {lc[0]} / {lc[1]} / {lc[2]} |" if first else "| | | |")
            first = False
            print(f"{lead} {c} | {' / '.join(map(str, d['cols']))} | {' / '.join(map(str, d['blk']))} | "
                  f"{' / '.join(map(str, d['agg']))} |")


def holdstats():
    print("\nWhat the hold does to the schedule\n")
    print("| Signatures per subnet per slot | Messages per slot | Publishers per slot (EIP-7870 nodes among them) | "
          "Publishers with two or more bundles (EIP-7870 nodes) | Their share of the slot's messages / signatures | "
          "Batches over slots 2–19 by size | Delay the hold adds per signature: mean over all / mean for those "
          "publishers / max | Signatures delayed |")
    print("|---|---|---|---|---|---|---|---|")
    for load, name in (("400", "m400-s1"), ("400, seed 2", "Q2048x20-m400-bpdi-hold-s2"), ("600", "m600-s1"),
                       ("800", "m800-s1"), ("1,600", "m1600-s1")):
        t = read("holdstats", name)
        g = lambda rx: re.search(rx, t).groups()
        mps = g(r"messages per slot ([\d.]+) with the hold")[0]
        pub, pube = g(r"publishers\s+([\d.]+) \(min \d+, max \d+\); EIP-7870 nodes among them ([\d.]+)")
        two, twoe = g(r"publishers with two or more bundles\s+([\d.]+) \(min \d+, max \d+\); EIP-7870 nodes among "
                      r"them ([\d.]+)")
        msh = g(r"their messages .*?= ([\d.]+) %")[0]
        ssh = g(r"their signatures .*?= ([\d.]+) %")[0]
        sizes = "; ".join(f"{m.group(1)}: {m.group(2)}" for m in re.finditer(r"^\s+(\S+) bundles:\s+(\d+) batches", t,
                                                                         re.M))
        dm, dp90, dmax, dsh = g(r"per signature, all: mean (\d+), p50 \d+, p90 (\d+), max (\d+); share delayed "
                                r"([\d.]+) %")
        bm = g(r"per signature of publishers with two or more bundles: mean (\d+)")[0]
        print(f"| {load} | {mps} | {pub} ({pube}) | {two} ({twoe}) | {msh} / {ssh} % | {sizes} | {dm} / {bm} / "
              f"{dmax} ms | {dsh} % |")


def smoke():
    print("\nSmoke tests, 64 hosts x 6 slots, 1,600 signatures per subnet per slot, slots 2-5\n")
    print("| Run | Binary and changes | 50/15: mean complete / signatures missed at 8.0 s | 50/25 | 1 Gbit | IWANT ids "
          "per node-slot, 50/15 / 50/25 / 1 Gbit | PQ messages in a batch |")
    print("|---|---|---|---|---|---|---|")
    for run, lab in [("T6-cf2-s1", "cf2 (baseline)"), ("T6b-cf3-s1", "cf3, both off"), ("T6b-cf3di-s1", "cf3, IWANT"),
                     ("T6b-cf3bp-s1", "cf3, BP"), ("T6b-cf3bpdi-s1", "cf3, IWANT+BP"),
                     ("T6b-cf3bpdi-hold-s1", "cf3, IWANT+BP+hold")]:
        r = pq(run)
        b = bi(run) or {}
        cells = [f"{r[c]['mean']:.1f} / {r[c]['miss8']:.2f} %" for c in ("50/15", "50/25", "1 Gbit")]
        iw = " / ".join(f"{r[c]['iwant']:.0f}" for c in ("50/15", "50/25", "1 Gbit"))
        pqb = b.get("_pqb")
        print(f"| {run} | {lab} | {' | '.join(cells)} | {iw} | {f'{pqb[0]} of {pqb[1]}' if pqb else '–'} |")


HEAD = [
    ("400 signatures, EIP-7870 50/15 and 50/25, usual access loss", "Q2048x20-m400-s1", "Q2048x20-m400-bpdi-s1",
     "Q2048x20-m400-bpdi-hold-s1"),
    ("400 signatures, seed 2", "Q2048x20-m400-s2", None, "Q2048x20-m400-bpdi-hold-s2"),
    ("600 signatures, 50/15 and 50/25, usual access loss", "Q2048x20-m600-s1", None, "Q2048x20-m600-bpdi-hold-s1"),
    ("800 signatures, 50/15 and 50/25, usual access loss", "Q2048x20-m800-s1", None, "Q2048x20-m800-bpdi-hold-s1"),
    ("1,600 signatures, 50/15 and 50/25, usual access loss (slots 2–14)", "Q2048x20-m1600-s1",
     "Q2048x20-m1600-bpdi-s1-s2to14", None),
    ("1,600 signatures, every EIP-7870 node on 1000/100, usual access loss", "S2048x20-h1000x100-s1",
     "S2048x20-h1000x100-bpdi-s1", "S2048x20-h1000x100-bpdi-hold-s1"),
    ("1,600, 1000/200, a fifth of the access loss", "S2048x20-h1000x200-al02-s1", None,
     "S2048x20-h1000x200-al02-bpdi-hold-s1"),
    ("1,600, 1000/50, access loss off", "S2048x20-h1000x50-al0-s1", "S2048x20-h1000x50-al0-bpdi-s1",
     "S2048x20-h1000x50-al0-bpdi-hold-s1"),
    ("1,600, 1000/25, access loss off", None, None, "S2048x20-h1000x25-al0-bpdi-hold-s1"),
    ("1,600, 100/100, access loss off", "S2048x20-h100x100-al0-s1", None, "S2048x20-h100x100-al0-bpdi-hold-s1"),
    ("1,600, 50/100, access loss off", "S2048x20-h50x100-al0-s1", None, "S2048x20-h50x100-al0-bpdi-hold-s1"),
]
PENDING = {"Q2048x20-m400-s2", "Q2048x20-m400-bpdi-hold-s2"}


def headline():
    print("| Configuration (every node needs all signatures at 8.0 s) | EIP-7870 class | Baseline (cf2) | IWANT+BP | "
          "IWANT+BP+hold |")
    print("|---|---|---|---|---|")
    for cfg, *runs in HEAD:
        rs = [pq(r) if r else None for r in runs]
        if not any(rs):
            cells = ["running" if run in PENDING else "not run" for run in runs]
            print(f"| {cfg} | 50/15, 50/25 | {' | '.join(cells)} |")
            continue
        cls = next(classes(r) for r in rs if r)
        for i, c in enumerate(c for c in cls if c != "1 Gbit"):
            cells = []
            for run, r in zip(runs, rs):
                if r is None:
                    cells.append("running" if run in PENDING else "not run")
                    continue
                d = r[c]
                v = "**pass**" if d["v"] == "PASS" else "fail"
                cells.append(f"{v}: {d['worst']:.2f} % ({d['inc']} of {d['tot']:,}); {d['miss8']:.3f} %")
            print(f"| {cfg if i == 0 else ''} | {c} | {' | '.join(cells)} |")


import contextlib
import io
import sys

TABLES = [("headline", headline), ("smoke", smoke), ("load-delivery", lambda: delivery(LOAD, "x")), ("load-traffic", lambda: traffic(LOAD, "x")),
          ("load-pulls", lambda: pulls(LOAD, "x")), ("load-subgroups", lambda: splits(LOAD, "x")),
          ("link-delivery", lambda: delivery(LINK, "x")), ("link-traffic", lambda: traffic(LINK, "x")),
          ("link-pulls", lambda: pulls(LINK, "x")), ("link-subgroups", lambda: splits(LINK, "x")),
          ("holdsplit", holdsplit), ("columns", columns), ("holdstats", holdstats)]
out = {}
for name, fn in TABLES:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn()
    lines = buf.getvalue().strip("\n").splitlines()
    out[name] = "\n".join(lines[lines.index(next(x for x in lines if x.startswith("|"))):])
if len(sys.argv) == 3:
    t = open(sys.argv[1]).read()
    for name, tab in out.items():
        t = t.replace("{{table:" + name + "}}", tab)
    bp, nobp = [], []
    for f in sorted(os.listdir(O)):
        m = re.fullmatch(r"batchiwant-([QS]2048x20-.*)\.txt", f)
        if not m or m.group(1).endswith("-s2to14"):
            continue
        r = bi(m.group(1))
        (bp if r["_pqb"] else nobp).append((r["_lastcol"][0], m.group(1)))
    lc = (f"{min(bp)[0]}–{max(bp)[0]} ms in the {len(bp)} runs with batch publish (median "
          f"{sorted(bp)[len(bp) // 2][0]} ms; highest: {max(bp)[1]}) against "
          f"{', '.join(str(v) for v, _ in sorted(nobp))} ms in the {len(nobp)} runs without it "
          f"({', '.join(n for _, n in sorted(nobp))}).")
    t = t.replace("{{lastcol}}", lc).replace("{{now}}", __import__("time").strftime("%H:%M"))
    sf = f"{O}/scratch/bi-report/seed2.md"
    t = t.replace("{{seed2}}", open(sf).read().strip() if os.path.exists(sf) else "*Running when this draft was written.*")
    left = re.findall(r"\{\{[^}]*\}\}", t)
    assert not left, left
    open(sys.argv[2], "w").write(t)
else:
    for name, tab in out.items():
        print(f"\n@@ {name}\n{tab}")
