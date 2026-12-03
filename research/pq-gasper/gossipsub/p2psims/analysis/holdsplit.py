#!/usr/bin/env python3
"""PQ Gasper attestation batching (Nov 25): PQ misses at 8.0 s split by whether the message's publisher has two or more bundles in the slot (the
bundles --batch-hold turns into one batch) or one, per node class, slots 2..19. usage: python3 -I .amp-out/holdsplit.py RUN [RUN ...] (same schedule, e.g. a run and its --batch-hold twin)"""
import glob, json, os, sys
from collections import defaultdict
from multiprocessing import Pool

import numpy as np


def load(run):
    run = run if os.path.isdir(run) else f"runs/{run}"
    r = json.load(open(f"{run}/run.json"))
    return run, r, (r.get("sched") or json.load(open(f"{run}/sched.json")))


def per_file(args):
    f, = args
    out = []
    for line in open(f):
        if line.startswith('{"ev":"rx"'):
            e = json.loads(line)
            out.append((e["node"], e["slot"], e["r"]))
    return out


for run in sys.argv[1:]:
    d, r, sched = load(run)
    nodes = r["nodes"]
    t0, S = r.get("first_slot_s", 30.0), r["slots"]
    link = [nd["link"] for nd in nodes]
    off = [nd.get("offline", []) for nd in nodes]
    batched = []
    for s, msgs in enumerate(sched):
        cnt = defaultdict(int)
        for m in msgs:
            cnt[m[0]] += 1
        batched.append(np.array([cnt[m[0]] >= 2 for m in msgs]))
    files = glob.glob(f"{d}/shadow.data/hosts/*/wbsim.*.stdout")
    with Pool(8) as pool:
        res = pool.map(per_file, [(f,) for f in files], chunksize=16)
    acc = defaultdict(lambda: np.zeros(4))  # class, kind -> [missed msgs, msgs, missed sigs, sigs]
    for rows in res:
        for i, s, rx in rows:
            if not 2 <= s <= S - 1 or s >= len(sched):
                continue
            a = t0 + 12 * s
            if any(x < a + 8.0 and y > a for x, y in off[i]):
                continue
            msgs = sched[s]
            rx = np.array(rx[:len(msgs)])
            if len(rx) < len(msgs):
                continue
            pub = np.array([m[0] for m in msgs])
            sig = np.array([m[5] for m in msgs])
            dl = np.array([m[4] for m in msgs])
            miss = ((rx < 0) | (rx > dl)) & (pub != i)
            mine = pub == i
            cls = "1 Gbit" if link[i] == "cloud" else "EIP-7870 " + link[i].replace("x", "/")
            for kind, sel in (("2+ bundles", batched[s] & ~mine), ("1 bundle", ~batched[s] & ~mine)):
                acc[(cls, kind)] += [miss[sel].sum(), sel.sum(), (miss[sel] * sig[sel]).sum(), sig[sel].sum()]
    print(f"== {os.path.basename(d)} (batch hold {'on' if r.get('batch_hold') else 'off'}): PQ misses at 8.0 s by "
          f"publisher bundles per slot, slots 2-{S - 1}")
    for (cls, kind), v in sorted(acc.items()):
        print(f"  {cls:20s} {kind:11s} messages missed {100 * v[0] / v[1]:.3f} % of {int(v[1]):,}; signatures missed "
              f"{100 * v[2] / v[3]:.3f} % of {int(v[3]):,}")
