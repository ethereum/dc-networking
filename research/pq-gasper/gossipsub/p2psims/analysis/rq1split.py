#!/usr/bin/env python3
"""Research question 1 (Nov 26): EIP-7870 classes of a gen_config --validator-links run split by access line, from
.amp-out/pq1600split-access-RUN.txt (pq1600.py with SPLIT=access; same rules: node-slots online from slot start to the
deadline, own signatures left out, analysed slots as printed there). Per class and access line: hosts, validators,
node-slots complete at 8.0 s in the worst slot and on average, signatures missing at 8 s (% of needed).
usage: python3 -I .amp-out/rq1split.py RUN [RUN ...]"""
import re, sys

VAL = {"50x15": "0", "50x25": "1", "100x50": "2", "150x75": "3", "v4-8": "4-8"}
for run in sys.argv[1:]:
    t = open(f".amp-out/pq1600split-access-{run}.txt").read()
    head = t.splitlines()[0]
    slots = re.search(r"analysed slots (\d+-\d+)", head).group(1)
    worst = {m.group(1): (float(m.group(3)), m.group(4)) for m in
             re.finditer(r"([\w.+-]+(?:-access=\w+)?) (PASS|FAIL) \(worst ([0-9.]+) %, (\d+ of \d+)\)", t)}
    rows = {m.group(1): m.groups()[1:] for m in re.finditer(
        r"^  (\S+) \((\d+) hosts, ([\d,]+) validators\): complete ([0-9.]+) % of \d+ node-slots; signatures missing at "
        r"8 s ([0-9.]+) %", t, re.M)}
    sigs = re.search(r"([\d,]+) signatures per subnet per slot", t).group(1)
    print(f"== {run}: slots {slots}; {sigs} signatures per subnet per slot, every node needs all by 8.0 s")
    print(f"  {'validators (link)':20s} {'access':7s} {'hosts':>5s} {'validators':>10s} {'worst slot':>18s} {'mean':>7s} "
          f"{'sigs missed':>11s}")
    for c in VAL:
        for acc in ("fiber", "cable", "dsl"):
            k = f"{c}-access={acc}"
            if k in rows:
                h, v, mean, miss = rows[k]
                w, wn = worst[k]
                print(f"  {VAL[c] + ' (' + c.replace('x', '/') + ')':20s} {acc:7s} {h:>5s} {v:>10s} {w:7.2f} % ({wn:>9s}) "
                      f"{float(mean):6.2f} % {float(miss):9.3f} %")
    print()
