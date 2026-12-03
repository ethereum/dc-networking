#!/usr/bin/env python3
"""Research question 2 (Nov 26): EIP-7870 nodes only fan out, 1 Gbit nodes gossip (gen_config --pq-fast-only).
PQ Gasper one subnet, 1,600 signatures per subnet per slot unless the run says otherwise. The receivers judged here are
the 1 Gbit hosts (link "cloud") that subscribe to the PQ topic, online from the slot start to the deadline, with a
receive report; the publisher itself is left out. Works on baseline runs too (every host subscribed), for comparison.
Per publisher line (EIP-7870 publishers vs 1 Gbit publishers), over the analysed slots (2 .. the last slot with receive
reports from at least 90 % of those hosts):
  - signatures in messages that reach at least 99 % of the 1 Gbit hosts by the deadline (8.0 s), and the mean reach;
  - first copy: time from publish until the first 1 Gbit host holds the message, and until 50 % and 99 % hold it;
  - messages no 1 Gbit host ever received (by the end of the receive report, 20 s);
  - copies sent per own message: an unsubscribed publisher forwards no PQ message, so its PQ sends queued over 4-16 s
    of the slot (wbsim topic_msg_sent_counts, 3.5-16 s) divided by its messages of the slot are the fanout (or flood publish)
    peers it used; per client;
  - publish errors (wbsim publish_err events for PQ messages), by error.
usage: POOL=8 python3 -I .amp-out/rq2.py RUN"""
import glob, json, os, re, sys
from collections import Counter, defaultdict
from multiprocessing import Pool
import numpy as np

sys.path.insert(0, "repo/sim")
import analyze  # noqa: E402

run = sys.argv[1] if os.path.isdir(sys.argv[1]) else f"runs/{sys.argv[1]}"
cfg = analyze.read_cfg(run)
nodes, sched, t0, SL = cfg["nodes"], cfg["sched"], cfg["first_slot_s"], cfg["slot_s"]
N = len(nodes)
my_pq = [[t for t in nd["topics"] if t < 100] for nd in nodes]
CLOUD = np.array([nd["link"] == "cloud" for nd in nodes])
DC = np.array([nd["link"] == "cloud" or nd["link"].startswith("dc") for nd in nodes])
P = {}
for s, msgs in enumerate(sched):
    if msgs:
        x = np.array([[m[0], m[1], m[2], m[4], m[5]] for m in msgs], dtype=np.int64)
        P[s] = dict(pub=x[:, 0], off=x[:, 1], topic=x[:, 2], dl=x[:, 3], sigs=x[:, 4], dlmax=int(x[:, 3].max()))
RE_T = re.compile(r'[{,]"t":([0-9.]+)')
RE_S = re.compile(r'[{,]"topic_msg_sent_counts":([0-9.]+)')
RE_P = re.compile(r'[{,]"topic_msg_published":([0-9.]+)')


def per_node(f):
    rx, ticks, errs, node = {}, [], Counter(), None
    for line in open(f):
        if line.startswith('{"ev":"rx",'):
            e = json.loads(line)
            node = e["node"]
            rx[e["slot"]] = np.asarray(e["r"], dtype=np.int64)
        elif '"ev":"tick"' in line:
            m, q = RE_S.search(line), RE_P.search(line)
            ticks.append((float(RE_T.search(line).group(1)), float(m.group(1)) if m else 0.0, float(q.group(1)) if q else 0.0))
        elif '"ev":"publish_err"' in line:
            e = json.loads(line)
            node = e["node"]
            errs[(e["slot"], e["err"].split("(")[0])] += 1
    if node is None:
        return None
    i = node
    T = np.array(sorted(ticks)) if ticks else None
    sent = {}
    for s, p in P.items():
        a = t0 + SL * s
        if T is not None:
            def at(t):
                j = np.searchsorted(T[:, 0], t + 0.05) - 1
                return T[j, 1:] if j >= 0 and abs(T[j, 0] - t) <= 0.05 else None
            x4, x16 = at(a + 3.5), at(a + 16.0)  # from 3.5 s: a publish at 4.000 s can precede the 4.0 s tick
            if x4 is not None and x16 is not None:
                sent[s] = x16 - x4
    online = {s: not any(x < t0 + SL * s + p["dlmax"] / 1e3 and y > t0 + SL * s for x, y in nodes[i].get("offline", []))
              for s, p in P.items()}
    keep = {s: r for s, r in rx.items() if s in P and len(r) == len(P[s]["pub"])}
    return i, keep, sent, errs, online


files = glob.glob(f"{run}/shadow.data/hosts/*/wbsim.*.stdout")
with Pool(int(os.environ.get("POOL", "8"))) as pool:
    res = [x for x in pool.map(per_node, files, chunksize=16) if x]
by = {i: (rx, sent, errs, online) for i, rx, sent, errs, online in res}
recv = {s: [i for i in by if CLOUD[i] and my_pq[i] and by[i][3].get(s) and s in by[i][0]] for s in P}
nmax = max(len(v) for v in recv.values())
slots = [s for s in sorted(P) if 2 <= s <= cfg["slots"] - 1 and len(recv[s]) >= 0.9 * nmax]
name = os.path.basename(run.rstrip("/"))
nsub = sum(1 for t in my_pq if t)
print(f"== {name}: {N} hosts, {int(CLOUD.sum())} on 1 Gbit; {nsub} subscribe to the PQ topic; "
      f"{cfg.get('msgs', 0):,} signatures per subnet per slot; analysed slots {slots[0]}-{slots[-1]}; receivers judged: "
      f"online 1 Gbit subscribers ({min(len(recv[s]) for s in slots)}-{max(len(recv[s]) for s in slots)} per slot)")

M = defaultdict(list)  # line -> per message: [sigs, reach8, first ms, t50 ms, t99 ms, never]
for s in slots:
    J = np.array(recv[s])
    R = np.stack([by[i][0][s] for i in J])  # receivers x messages, ms after slot start (-1 = never)
    p = P[s]
    for k in range(len(p["pub"])):
        pub = p["pub"][k]
        sel = J != pub
        r = R[sel, k]
        got = r >= 0
        line = "data-centre" if DC[pub] else "EIP-7870"
        reach = ((r >= 0) & (r <= p["dl"][k])).mean()
        rs = np.sort(np.where(got, r, 10 ** 9))
        first = rs[0] - p["off"][k] if got.any() else np.nan
        q = lambda f: rs[min(len(rs) - 1, int(np.ceil(f * len(rs))) - 1)]
        t50 = q(0.5) - p["off"][k] if q(0.5) < 10 ** 9 else np.nan
        t99 = q(0.99) - p["off"][k] if q(0.99) < 10 ** 9 else np.nan
        M[line].append((p["sigs"][k], reach, first, t50, t99, not got.any()))
print(f"\n# Messages by publisher line, slots {slots[0]}-{slots[-1]} (reach = share of the judged 1 Gbit receivers "
      f"holding the message at its deadline, 8.0 s)")
for line in ("EIP-7870", "data-centre"):
    v = np.array(M.get(line, []), dtype=float)
    if not len(v):
        continue
    sg = v[:, 0]
    pct = lambda col, q: np.nanpercentile(v[:, col], q) / 1e3
    print(f"  {line} publishers: {len(v)} messages, {int(sg.sum()):,} signatures ({100 * sg.sum() / sum(int(P[s]['sigs'].sum()) for s in slots):.2f} % of the slots'); "
          f"signatures in messages reaching >= 99 % by 8.0 s {100 * sg[v[:, 1] >= 0.99].sum() / sg.sum():.2f} %, "
          f"all {100 * sg[v[:, 1] >= 1].sum() / sg.sum():.2f} %; mean reach {100 * (sg * v[:, 1]).sum() / sg.sum():.3f} %")
    print(f"    first copy at a 1 Gbit host after publish p50/p90/p99 {pct(2, 50):.3f} / {pct(2, 90):.3f} / {pct(2, 99):.3f} s; "
          f"50 % hold it p50/p90 {pct(3, 50):.3f} / {pct(3, 90):.3f} s; 99 % hold it p50/p90/p99 {pct(4, 50):.3f} / "
          f"{pct(4, 90):.3f} / {pct(4, 99):.3f} s (messages never reaching 99 %: {int(np.isnan(v[:, 4]).sum())}); "
          f"never received by any 1 Gbit host: {int(v[:, 5].sum())}")
# copies sent per own message, for publishers that do not subscribe (their PQ sends are their own messages only)
cp = defaultdict(list)
nunm = [0, 0]  # unsubscribed publisher-slots, of which not measured
for s in slots:
    p = P[s]
    for pub, n in Counter(p["pub"].tolist()).items():
        if pub in by and not my_pq[pub] and by[pub][3].get(s) and s in by[pub][1]:
            nunm[0] += 1
            sent_, published = by[pub][1][s]
            if published >= n:  # gossipsub's metrics counted this node's publishes on the PQ topic
                cp[nodes[pub].get("client", "?")].append(sent_ / n)
            else:
                nunm[1] += 1
if cp:
    allv = np.concatenate([np.array(v) for v in cp.values()])
    print(f"\n# Copies sent per own message by unsubscribed publishers (fanout or flood-publish peers), per publisher-slot: "
          f"mean {allv.mean():.1f}, p10/p50/p90 {', '.join(f'{np.percentile(allv, q):.0f}' for q in (10, 50, 90))}, "
          f"zero in {int((allv == 0).sum())} of {len(allv)}; not measured in {nunm[1]} of {nunm[0]} publisher-slots (libp2p-gossipsub "
          f"keeps metrics for at most 50 topics a node never joined, so on some unsubscribed nodes the PQ topic has no counters)")
    for c, v in sorted(cp.items(), key=lambda x: -len(x[1])):
        v = np.array(v)
        print(f"  {c:10s} {len(v):5d} publisher-slots: mean {v.mean():.1f}, p10/p50/p90 "
              f"{', '.join(f'{np.percentile(v, q):.0f}' for q in (10, 50, 90))}")
errs = Counter()
for i, (rx, sent, e, online) in by.items():
    for (s, kind), n in e.items():
        errs[("data-centre" if DC[i] else "EIP-7870", kind, "analysed" if s in slots else "other slots")] += n
print("\n# PQ publish errors: " + ("; ".join(f"{a} publishers, {b}, {c}: {n}" for (a, b, c), n in sorted(errs.items()))
                                  if errs else "none"))
