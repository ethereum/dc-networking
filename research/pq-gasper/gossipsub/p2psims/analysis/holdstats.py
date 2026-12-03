#!/usr/bin/env python3
"""PQ Gasper attestation batching with --batch-hold (Nov 25): what the hold does to a PQ schedule, from the generated
configs alone (no simulation). One subnet, N signatures per subnet per slot, every node needs all of them by 8.0 s;
bundles of up to 16 signatures per publisher (--batch 16). With --batch-hold a publisher's bundles of a slot all leave
when its last signature of the slot is ready, so with --batch-publish a publisher with two or more bundles hands them
to gossipsub as one batch. Per slot (over the analysed slots, default 2 .. last): publishers, publishers with two or
more bundles, the share of the slot's messages and signatures they hold, the batch sizes, how many of them are
EIP-7870 nodes (not on 1 Gbit), and how much later signatures leave than without the hold.
usage: python3 -I .amp-out/holdstats.py NOHOLD_RUN HOLD_RUN [--slots A B]"""
import json, os, sys
from collections import Counter, defaultdict
import numpy as np


def load(d):
    d = d if os.path.isdir(d) else f"runs/{d}"
    r = json.load(open(f"{d}/run.json"))
    return d, r, (r.get("sched") or json.load(open(f"{d}/sched.json")))


d0, r0, s0 = load(sys.argv[1])
d1, r1, s1 = load(sys.argv[2])
assert r1.get("batch_hold") and not r0.get("batch_hold"), "first run without --batch-hold, second with it"
link = [nd["link"] for nd in r1["nodes"]]
eip = lambda p: link[p] != "cloud"
lo, hi = 2, len(s1) - 1
if "--slots" in sys.argv:
    j = sys.argv.index("--slots")
    lo, hi = int(sys.argv[j + 1]), int(sys.argv[j + 2])
slots = range(lo, hi + 1)

rows, sizes, sizes_eip = [], Counter(), Counter()
delay_sig, delay_sig_b, delay_msg_b, same_ms_before = [], [], [], 0
for s in slots:
    by = defaultdict(list)
    for m in s1[s]:
        by[m[0]].append(m)
    assert all(len({m[1] for m in ms}) == 1 for ms in by.values()), "held bundles of a publisher share one ms"
    b = {p: ms for p, ms in by.items() if len(ms) >= 2}
    for p, ms in b.items():
        sizes[len(ms)] += 1
        if eip(p):
            sizes_eip[len(ms)] += 1
    nm, ns = len(s1[s]), sum(m[5] for m in s1[s])
    rows.append(dict(pubs=len(by), bp=len(b), bp_eip=sum(eip(p) for p in b), msgs=nm, sigs=ns,
                     bm=sum(len(ms) for ms in b.values()), bs=sum(m[5] for ms in b.values() for m in ms),
                     bm_eip=sum(len(ms) for p, ms in b.items() if eip(p)),
                     bs_eip=sum(m[5] for p, ms in b.items() if eip(p) for m in ms),
                     eip_pubs=sum(eip(p) for p in by), eip_msgs=sum(len(ms) for p, ms in by.items() if eip(p))))
    # the delay the hold adds, from the schedule without it: each bundle waits for its publisher's last bundle
    by0 = defaultdict(list)
    for m in s0[s]:
        by0[m[0]].append(m)
    for p, ms in by0.items():
        last = max(m[1] for m in ms)
        same_ms_before += sum(c for c in Counter(m[1] for m in ms).values() if c >= 2)
        for m in ms:
            delay_sig += [last - m[1]] * m[5]
            if len(ms) >= 2:
                delay_sig_b += [last - m[1]] * m[5]
                delay_msg_b.append(last - m[1])

R = {k: np.array([r[k] for r in rows], dtype=float) for k in rows[0]}
pct = lambda a, b: 100 * a.sum() / max(b.sum(), 1)
n_sig = r1.get("msgs", 0)
print(f"== {os.path.basename(d1)} vs {os.path.basename(d0)}: {len(link)} hosts ({sum(not eip(i) for i in range(len(link)))} "
      f"on 1 Gbit, {sum(eip(i) for i in range(len(link)))} EIP-7870 nodes), slots {lo}-{hi}; {n_sig:,} signatures per subnet "
      f"per slot in bundles of up to {r1.get('batch') or 16} per publisher, every node needs all of them by 8.0 s")
print(f"   messages per slot {R['msgs'].mean():.1f} with the hold, "
      f"{np.mean([len(s0[s]) for s in slots]):.1f} without; PQ messages lost to churn over the whole run "
      f"{r1.get('pq_lost_to_churn')} with the hold, {r0.get('pq_lost_to_churn')} without")
mm = lambda k: f"{R[k].mean():.1f} (min {R[k].min():.0f}, max {R[k].max():.0f})"
print(f"\n# Per slot (mean over slots, min-max)")
print(f"  publishers                              {mm('pubs')}; EIP-7870 nodes among them {mm('eip_pubs')}")
print(f"  publishers with two or more bundles     {mm('bp')}; EIP-7870 nodes among them {mm('bp_eip')}")
print(f"  their messages                          {mm('bm')} of {R['msgs'].mean():.1f} = {pct(R['bm'], R['msgs']):.1f} % "
      f"(EIP-7870 publishers {pct(R['bm_eip'], R['msgs']):.2f} %)")
print(f"  their signatures                        {mm('bs')} of {R['sigs'].mean():.0f} = {pct(R['bs'], R['sigs']):.1f} % "
      f"(EIP-7870 publishers {pct(R['bs_eip'], R['sigs']):.2f} %)")
print(f"  messages from EIP-7870 publishers       {pct(R['eip_msgs'], R['msgs']):.2f} % of all")
tot = sum(sizes.values())
print(f"\n# Batch sizes (bundles per batch), over slots {lo}-{hi}: {tot} batches holding {sum(k * v for k, v in sizes.items())} "
      f"messages; max {max(sizes) if sizes else 0}")
bands = [(2, 2), (3, 3), (4, 7), (8, 15), (16, 31), (32, 10**6)]
for a, b in bands:
    nb = sum(v for k, v in sizes.items() if a <= k <= b)
    nm = sum(k * v for k, v in sizes.items() if a <= k <= b)
    ne = sum(v for k, v in sizes_eip.items() if a <= k <= b)
    if nb:
        lab = f"{a}" if a == b else f"{a}-{b}" if b < 10**6 else f">= {a}"
        print(f"  {lab:>6} bundles: {nb:5d} batches ({100 * nb / tot:5.1f} %), {nm:6d} messages "
              f"({100 * nm / max(R['bm'].sum(), 1):5.1f} % of batched); EIP-7870 publishers {ne}")
ds, db, dm = map(np.array, (delay_sig, delay_sig_b, delay_msg_b))
print(f"\n# Delay the hold adds (ms; from the schedule without the hold, each bundle waits for its publisher's last)")
print(f"  per signature, all: mean {ds.mean():.0f}, p50 {np.median(ds):.0f}, p90 {np.percentile(ds, 90):.0f}, "
      f"max {ds.max():.0f}; share delayed {100 * (ds > 0).mean():.1f} %")
if len(db):
    print(f"  per signature of publishers with two or more bundles: mean {db.mean():.0f}, p50 {np.median(db):.0f}, "
          f"p90 {np.percentile(db, 90):.0f}; per bundle of those publishers: mean {dm.mean():.0f}")
print(f"  without the hold, bundles of one publisher that fell on the same ms (batched before): {same_ms_before} "
      f"in slots {lo}-{hi}")
