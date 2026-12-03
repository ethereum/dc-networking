#!/usr/bin/env python3
"""Scratch (Nov 27): one Markdown row per run from rq4 outputs, for the research-questions report.
usage: python3 -I .amp-out/scratch/rq/rq4table.py FILE [FILE ...]"""
import re, sys

for path in sys.argv[1:]:
    for block in re.split(r"^(?===)", open(path).read(), flags=re.M):
        if not block.startswith("=="):
            continue
        head = block.splitlines()[0]
        name = re.match(r"== (?:stopped-)?(\S+?)(?:-mem|-otheruser)?:", head).group(1)
        if not re.search(r"analysed slots (\d+-\d+)", head):
            print(f"<!-- {block.strip()[:300]} -->")
            continue
        sigs = re.search(r"([\d,]+) signatures per subnet per slot", head).group(1)
        slots = re.search(r"analysed slots (\d+-\d+)", head).group(1)
        hosts = re.search(r"== \S+ (\d+) hosts", head).group(1)
        vw = re.search(r"^  validator-weighted complete\s+worst\s+([\d.]+) %\s+mean\s+([\d.]+) %", block, re.M)
        nw = re.search(r"^  node-weighted complete\s+worst\s+([\d.]+) %\s+mean\s+([\d.]+) %", block, re.M)
        ws = re.search(r"worst slot (\d+) \(([\d.]+) %\): shortfall ([\d.]+) points, carried by (\d+) incomplete hosts "
                       r"with validators \(([\d,]+) validators\); largest ([\d,]+) validators \((\d+) % of the shortfall\)"
                       r"(?:; top: (n\d+) \((\S+)\))?", block)
        row = [name, hosts, sigs, slots, vw.group(1), vw.group(2), nw.group(1), nw.group(2)]
        if ws:
            row += [ws.group(1), ws.group(4), ws.group(5), f"{ws.group(6)} ({ws.group(9)}, {ws.group(7)} %)"]
        else:
            row += ["-", "0", "0", "-"]
        print("| " + " | ".join(row) + " |")
