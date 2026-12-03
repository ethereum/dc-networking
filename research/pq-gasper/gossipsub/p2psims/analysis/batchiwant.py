#!/usr/bin/env python3
"""PQ Gasper on one attestation subnet with batch publishing and disciplined IWANT (Nov 24, binary bin/cf3): what the
two changes did, per node class (EIP-7870 nodes by link, 1 Gbit nodes), over the analysed slots (default 2 .. the last
slot with receive reports). Means are per online node-slot (host online from the slot start to 16 s).
1. IWANT and pull counters (wbsim tick counters): deltas over 4-16 s of each slot for the PQ topic (as pq1600.py) and
   over 0-12 s for the data-column topics. IWANT ids sent, IWANT RPCs (all topics), requested ids also awaited from
   another peer (re-requests), broken scored promises (P7), copies received per first delivery; with disciplined
   IWANT also pulls started, retries (second and later asks for an id), pulls ended without the message, pulls
   answered by a peer that was asked, asks without a delivery at 400 ms, peers parked and ids offered by parked peers
   (ignored). IWANT RPCs, broken scored promises and parks are per node over all topics, counted in the PQ window;
   asks broken and parked offers count the PQ topic only.
2. Publish batches (pubbatch events: two or more of a node's publishes due at the same millisecond), by kind.
3. Data columns: per slot, the time from the columns' publish (block + 50 ms) until the last of the slot's columns
   first reaches a node other than its publisher (the publisher's first copy of every column plus one path), and per
   class the time until a node holds all its custody columns and the per-column arrival, p50/p90/p99.
4. With disciplined IWANT: peers parked at 4.0 s into each slot (parks counted in the 30 s before), per class.
5. Blocks and aggregates: arrival per class in ms after publish, p50/p90/p99, and missing ones (only the
   aggregates the run tracks, about a fifth, have receive reports).
usage: python3 -I .amp-out/batchiwant.py RUN [--slots A B]"""
import glob, json, os, re, sys
from collections import Counter, defaultdict
from multiprocessing import Pool
import numpy as np

sys.path.insert(0, "repo/sim")
import analyze  # noqa: E402

run = sys.argv[1] if os.path.isdir(sys.argv[1]) else f"runs/{sys.argv[1]}"
cfg = analyze.read_cfg(run)
nodes, t0, S, SL, OFF = cfg["nodes"], cfg["first_slot_s"], cfg["slots"], cfg["slot_s"], cfg["vote_offset_s"]
lo, hi = 2, S - 1
if "--slots" in sys.argv:
    j = sys.argv.index("--slots")
    lo, hi = int(sys.argv[j + 1]), int(sys.argv[j + 2])
link = [nd["link"] for nd in nodes]
CL = [c for c in ("50x15", "50x25", "cloud") if c in link] + sorted(set(link) - {"50x15", "50x25", "cloud"})
NAME = lambda c: "1 Gbit" if c == "cloud" else "EIP-7870 " + c.replace("x", "/")
off_iv = [nd.get("offline", []) for nd in nodes]
bg = json.load(open(f"{run}/bg.json")) if os.path.exists(f"{run}/bg.json") else []
KINDS = ["pq", "block", "col", "att", "agg", "sync", "syncc", "bad"]
COLS = {s: [(k, m[2], m[0], m[1]) for k, m in enumerate(msgs) if m[4] == 2] for s, msgs in enumerate(bg)}
CUST = [{t for t in nd["topics"] if 400 <= t < 528} for nd in nodes]
BLKAGG = {s: [(k, m[2], m[0], m[1], m[4]) for k, m in enumerate(msgs) if m[4] in (1, 4) and m[5]] for s, msgs in enumerate(bg)}
TOPS = [set(nd["topics"]) for nd in nodes]
PQK = ["topic_iwant_msgs", "pull_started", "pull_retries", "pull_unfinished", "pull_answered",
       "topic_msg_recv_counts_unfiltered", "topic_msg_recv_counts"]
NODEK = ["iwant_rpcs", "iwant_rerequests", "broken_promises", "pull_broken", "pull_parked", "pull_offers_parked"]
COLK = ["bg_col:" + k for k in PQK]
KEYS = ["t"] + PQK + NODEK + COLK + ["conns"]
RE = {k: re.compile(r'[{,]"%s":([0-9.]+)' % re.escape(k)) for k in KEYS}
NODE_RE = re.compile(r'"node":(\d+)')


def offline_between(i, a, b):
    return any(x < b and y > a for x, y in off_iv[i])


def one(f):
    ticks, pb, rxbg, node = [], [], {}, None
    for line in open(f):
        if '"ev":"tick"' in line:
            row = []
            for k in KEYS:
                m = RE[k].search(line)
                row.append(float(m.group(1)) if m else 0.0)
            ticks.append(row)
            if node is None:
                node = int(NODE_RE.search(line).group(1))
        elif line.startswith('{"ev":"pubbatch"'):
            e = json.loads(line)
            node = e["node"]
            pb.append((e["slot"], e["ms"], e["n"], e["kinds"]))
        elif line.startswith('{"ev":"rxbg"'):
            e = json.loads(line)
            node = e["node"]
            rxbg[e["slot"]] = dict((k, ms) for k, ms in e["r"])
    return node, np.array(sorted(ticks)) if ticks else None, pb, rxbg


def per_node(f):
    i, T, pb, rxbg = one(f)
    if i is None:
        return None
    out, first = [], {}
    for s in range(lo, hi + 1):
        a = t0 + SL * s
        if offline_between(i, a, a + 16.0):
            continue
        d = dict(s=s)
        if T is not None:
            def at(t):
                j = np.searchsorted(T[:, 0], t + 0.05) - 1
                return T[j, 1:] if j >= 0 and abs(T[j, 0] - t) <= 0.05 else None
            x0, x4, x12, x16 = at(a), at(a + OFF), at(a + 12.0), at(a + 16.0)

            def cum(t):  # counters at the last tick at or before t; they are 0 before the first tick
                j = np.searchsorted(T[:, 0], t + 0.05) - 1
                return T[j, 1:] if j >= 0 else np.zeros(T.shape[1] - 1)
            if x4 is not None:
                # a park lasts 30 s (extended by at most the 400 ms of asks made before it), so the parks counted in
                # the 30 s before 4.0 s are the peers parked then
                d["parked_now"] = (cum(a + OFF) - cum(a + OFF - 30.0))[KEYS.index("pull_parked") - 1]
                d["conns"] = x4[KEYS.index("conns") - 1]
            if x4 is not None and x16 is not None:
                dd = x16 - x4
                for k in PQK + NODEK:
                    d[k] = dd[KEYS.index(k) - 1]
            if x0 is not None and x12 is not None:
                dd = x12 - x0
                for k in COLK:
                    d[k] = dd[KEYS.index(k) - 1]
        r = rxbg.get(s, {})
        cols = COLS.get(s, [])
        for k, topic, pub, off in cols:
            if pub != i and k in r:
                first[(s, k)] = r[k] - off
        need = [(k, off) for k, topic, pub, off in cols if topic in CUST[i] and pub != i]
        if need and s in rxbg:
            got = [r[k] - off for k, off in need if k in r]
            d["col_lat"] = got
            d["col_all"] = max(got) if len(got) == len(need) else None
        if s in rxbg:
            ba = [(kind, r[k] - off if k in r else None) for k, topic, pub, off, kind in BLKAGG.get(s, [])
                  if pub != i and topic in TOPS[i]]
            d["blk"] = [v for kind, v in ba if kind == 1]
            d["agg"] = [v for kind, v in ba if kind == 4]
        out.append(d)
    return i, out, [x for x in pb if lo <= x[0] <= hi], first


files = glob.glob(f"{run}/shadow.data/hosts/*/wbsim.*.stdout")
with Pool(int(os.environ.get("POOL", "12"))) as pool:
    res = [x for x in pool.map(per_node, files, chunksize=8) if x]

rows = defaultdict(list)
batches, first = [], defaultdict(list)
for i, out, pb, fst in res:
    for d in out:
        rows[link[i]].append(d)
    batches += [(i,) + x for x in pb]
    for key, v in fst.items():
        first[key].append(v)
name = os.path.basename(run.rstrip("/"))
sched = cfg["sched"]
slots = list(range(lo, min(hi, S - 1) + 1))
pq_msgs = sum(len(sched[s]) for s in slots if s < len(sched))
print(f"== {name}: {len(nodes)} hosts ({', '.join(f'{NAME(c)} {link.count(c)}' for c in CL)}), slots {lo}-{hi}; "
      f"{cfg.get('msgs', 0):,} signatures per subnet per slot, every node needs all by 8.0 s")
gs = cfg.get("gs") or {}
print(f"   disciplined IWANT: {'on' if gs.get('iwant_disciplined') else 'off'}; batch publish: "
      f"{'on' if cfg.get('batch_publish') else 'off'}; batch hold: {'on' if cfg.get('batch_hold') else 'off'}; binary {os.path.basename(os.path.dirname(cfg.get('lever', '').split('--binary ')[-1].split()[0])) if '--binary' in cfg.get('lever', '') else '?'}")


def mean(c, k):
    v = [d[k] for d in rows[c] if k in d]
    return np.mean(v) if v else float("nan")


print("\n# PQ topic, per node-slot over 4-16 s (means over online node-slots)")
hdr = ["IWANT ids", "IWANT RPCs*", "re-requests", "P7 broken*", "copies/first", "pulls", "retries", "unfinished",
       "answered", "asks broken", "parked*", "parked offers"]
print(f"  {'class':20s} " + " ".join(f"{h:>13s}" for h in hdr))
for c in CL:
    cp = mean(c, "topic_msg_recv_counts_unfiltered") / max(mean(c, "topic_msg_recv_counts"), 1e-9)
    vals = [mean(c, "topic_iwant_msgs"), mean(c, "iwant_rpcs"), mean(c, "iwant_rerequests"), mean(c, "broken_promises"),
            cp, mean(c, "pull_started"), mean(c, "pull_retries"), mean(c, "pull_unfinished"), mean(c, "pull_answered"),
            mean(c, "pull_broken"), mean(c, "pull_parked"), mean(c, "pull_offers_parked")]
    print(f"  {NAME(c) + f' ({link.count(c)})':20s} " + " ".join(f"{v:13.2f}" for v in vals))
print("  (* per node over all topics, in the PQ window; pulls, retries, unfinished, answered, asks broken, parked and"
      " parked offers exist only with disciplined IWANT)")
if any("parked_now" in d and d["parked_now"] for c in CL for d in rows[c]):
    print("\n# Peers parked at 4.0 s into the slot (parks in the 30 s before; per node-slot), and connections then")
    for c in CL:
        p = np.array([d["parked_now"] for d in rows[c] if "parked_now" in d])
        cn = np.array([d["conns"] for d in rows[c] if "parked_now" in d])
        if len(p):
            print(f"  {NAME(c) + f' ({link.count(c)})':20s} parked mean {p.mean():.1f}, p50 {np.median(p):.0f}, p90 "
                  f"{np.percentile(p, 90):.0f}, max {p.max():.0f}; connections mean {cn.mean():.1f}; parked / "
                  f"connections mean {np.mean(p / np.maximum(cn, 1)) * 100:.0f} %")

print("\n# Data-column topics, per node-slot over 0-12 s")
hdr = ["IWANT ids", "copies/first", "pulls", "retries", "unfinished", "answered"]
print(f"  {'class':20s} " + " ".join(f"{h:>13s}" for h in hdr))
for c in CL:
    cp = mean(c, "bg_col:topic_msg_recv_counts_unfiltered") / max(mean(c, "bg_col:topic_msg_recv_counts"), 1e-9)
    vals = [mean(c, "bg_col:topic_iwant_msgs"), cp, mean(c, "bg_col:pull_started"), mean(c, "bg_col:pull_retries"),
            mean(c, "bg_col:pull_unfinished"), mean(c, "bg_col:pull_answered")]
    print(f"  {NAME(c) + f' ({link.count(c)})':20s} " + " ".join(f"{v:13.2f}" for v in vals))

print(f"\n# Publish batches in slots {lo}-{hi} (a node's publishes due at the same millisecond, handed over as one batch)")
if not batches:
    print("  none (batch publishing off, or no two publishes of a node ever fell on the same millisecond)")
else:
    sizes = np.array([b[3] for b in batches])
    print(f"  {len(batches)} batches ({len(batches) / len(slots):.1f} per slot), {sizes.sum()} messages; size 2: "
          f"{(sizes == 2).sum()}, 3-15: {((sizes > 2) & (sizes < 16)).sum()}, 16-127: {((sizes >= 16) & (sizes < 128)).sum()}, "
          f">= 128: {(sizes >= 128).sum()}")
    for kk, kn in enumerate(KINDS):
        with_k = [b for b in batches if b[4][kk]]
        if with_k:
            msgs = sum(b[4][kk] for b in with_k)
            print(f"  {kn:6s}: {len(with_k)} batches hold {msgs} {kn} messages ({msgs / len(with_k):.1f} per batch, "
                  f"max {max(b[4][kk] for b in with_k)})")
    pqb = sum(b[4][0] for b in batches)
    print(f"  PQ messages published in a batch: {pqb} of {pq_msgs} ({100 * pqb / max(pq_msgs, 1):.2f} %)")
    pqbl = [b for b in batches if b[4][0]]
    if pqbl:
        sz = Counter(b[4][0] for b in pqbl)
        print(f"  PQ batches: {len(pqbl)} ({len(pqbl) / len(slots):.1f} per slot); PQ messages per batch (count): "
              + ", ".join(f"{k} ({v})" for k, v in sorted(sz.items())) + "; publishers by class: "
              + ", ".join(f"{NAME(c)} {sum(link[b[0]] == c for b in pqbl)}" for c in CL))

col_slots = [s for s in slots if COLS.get(s)]
print(f"\n# Data columns ({len(col_slots)} of {len(slots)} analysed slots have blobs), times in ms after the columns' "
      f"publish (block + 50 ms)")
if col_slots:
    last = []
    for s in col_slots:
        v = [min(first[(s, k)]) for k, *_ in COLS[s] if first.get((s, k))]
        if v:
            last.append((s, max(v), len(v), len(COLS[s]), COLS[s][0][2], np.median(v)))
    if last:
        lf = np.array([x[1] for x in last])
        print(f"  last column's first arrival at any node: p50 {np.median(lf):.0f}, p90 {np.percentile(lf, 90):.0f}, "
              f"max {lf.max():.0f}; median column's first arrival p50 {np.median([x[5] for x in last]):.0f}")
        pubcls = defaultdict(list)
        for x in last:
            pubcls[link[x[4]]].append(x[1])
        print("  by publisher class: " + "; ".join(f"{NAME(c)} {len(v)} slots, p50 {np.median(v):.0f}"
                                                   for c, v in sorted(pubcls.items())))
        print("  per slot (slot: last first-arrival ms, columns that reached anyone / published, publisher class): " +
              ", ".join(f"{x[0]}: {x[1]:.0f} ({x[2]}/{x[3]}, {NAME(link[x[4]])})" for x in last))
    for c in CL:
        v = [d for d in rows[c] if "col_lat" in d]
        if not v:
            continue
        allt = np.array([d["col_all"] for d in v if d["col_all"] is not None])
        lat = np.concatenate([d["col_lat"] for d in v if d["col_lat"]]) if any(d["col_lat"] for d in v) else np.array([])
        miss = sum(d["col_all"] is None for d in v)
        print(f"  {NAME(c):20s} all custody columns held p50/p90/p99 {np.percentile(allt, 50):.0f} / "
              f"{np.percentile(allt, 90):.0f} / {np.percentile(allt, 99):.0f} ({miss} of {len(v)} node-slots miss one by "
              f"20 s); per-column arrival p50/p90 {np.percentile(lat, 50):.0f} / {np.percentile(lat, 90):.0f}")

print(f"\n# Blocks and tracked aggregates (about a fifth of all), times in ms after publish (slots {lo}-{hi}; a message "
      f"not reported by 20 s is missing)")
q = lambda v, p: np.percentile(v, p) if len(v) else float("nan")
for c in CL:
    v = [d for d in rows[c] if "blk" in d]
    blk = np.array([x for d in v for x in d["blk"] if x is not None])
    bmiss = sum(x is None for d in v for x in d["blk"])
    agg = np.array([x for d in v for x in d["agg"] if x is not None])
    amiss = sum(x is None for d in v for x in d["agg"])
    aall = np.array([max(d["agg"]) for d in v if d["agg"] and None not in d["agg"]])
    print(f"  {NAME(c):20s} block p50/p90/p99 {q(blk, 50):.0f} / {q(blk, 90):.0f} / {q(blk, 99):.0f} ({bmiss} of "
          f"{len(blk) + bmiss} missing); aggregate p50/p90/p99 {q(agg, 50):.0f} / {q(agg, 90):.0f} / {q(agg, 99):.0f} "
          f"({amiss} of {len(agg) + amiss} missing); all of a slot's aggregates held p50/p90 {q(aall, 50):.0f} / "
          f"{q(aall, 90):.0f} ({len(v) - len(aall)} of {len(v)} node-slots miss one)")
