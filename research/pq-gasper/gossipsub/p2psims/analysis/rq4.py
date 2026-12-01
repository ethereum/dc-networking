#!/usr/bin/env python3
"""Research question 4 (Nov 26): can more low-bandwidth nodes halt the network? Per run and analysed slot, PQ Gasper
one subnet (1,600 signatures per subnet per slot unless the run says otherwise; every subscribed node needs every
signature of the slot by 8.0 s):
  vw     validator-weighted completeness: share of validators (on judged node-slots) whose host holds every signature
         of the slot at 8.0 s
  vw23   share of validators whose host holds at least 2/3 of the slot's signatures at 8.0 s
  vheld  validator-weighted mean share of the slot's signatures held at 8.0 s
  vwall  as vw, but over every validator of the run (hosts offline in the slot, or not subscribed, count as not holding)
  nw     node-weighted completeness (all judged node-slots)
  big    the same three for hosts with more than 8 validators
  mesh   PQ mesh at 3.95 s: share of a 1 Gbit host's mesh peers that are 1 Gbit hosts (mean over node-slots), and the
         same share for the meshes of hosts on other links
  worst slot (validator-weighted, and for hosts with > 8 validators): the incomplete hosts that hold validators, i.e.
         the hosts that carry the shortfall, with the validators and missing signatures of the largest ones
Rules as pq1600.py: a node-slot is judged if the host is online from the slot start to the deadline, has a receive
report for the slot and subscribes to the PQ topic; a node's own signatures are left out. Analysed slots: 2 to the
last slot with receive reports from at least 90 % of the judged hosts (stopped runs end early).
usage: POOL=8 python3 -I .amp-out/rq4.py RUN [RUN ...]   (prints one block per run)"""
import glob, json, os, sys
from multiprocessing import Pool
import numpy as np

sys.path.insert(0, "repo/sim")
import analyze  # noqa: E402

G = {}


def per_node(f):
    rx, mesh, node = {}, {}, None
    for line in open(f):
        if line.startswith('{"ev":"rx",'):
            e = json.loads(line)
            node = e["node"]
            rx[e["slot"]] = e["r"]
        elif '"ev":"mesh"' in line:
            e = json.loads(line)
            node = e["node"]
            mesh[e["slot"]] = [int(x) for x in e["mesh"].get("1", [])]
    if node is None:
        return None
    nodes, P, t0, SL = G["nodes"], G["P"], G["t0"], G["SL"]
    i = node
    out = {}
    for s, p in P.items():
        a = t0 + SL * s
        if any(x < a + p["dlmax"] / 1e3 and y > a for x, y in nodes[i].get("offline", [])):
            continue
        d = {}
        r = rx.get(s)
        if r is not None and len(r) == len(p["pub"]) and G["my_pq"][i]:
            r = np.asarray(r, dtype=np.int64)
            need = np.isin(p["topic"], G["my_pq"][i]) & (p["pub"] != i)
            ok = (r >= 0) & (r <= p["dl"])
            ns = int(p["sigs"][need].sum())
            d["held"] = int(p["sigs"][need & ok].sum()) / ns if ns else 1.0
            d["complete"] = not (need & ~ok).any()
            d["miss"] = int(p["sigs"][need & ~ok].sum())
        m = mesh.get(s)
        if m:
            d["mfast"] = sum(1 for j in m if nodes[j]["link"] == "cloud") / len(m)
        out[s] = d
    return i, out


def analyse(run):
    cfg = analyze.read_cfg(run)
    nodes, sched = cfg["nodes"], cfg["sched"]
    P = {}
    for s, msgs in enumerate(sched):
        if msgs:
            x = np.array([[m[0], m[1], m[2], m[4], m[5]] for m in msgs], dtype=np.int64)
            P[s] = dict(pub=x[:, 0], topic=x[:, 2], dl=x[:, 3], sigs=x[:, 4], dlmax=int(x[:, 3].max()))
    G.update(nodes=nodes, P=P, t0=cfg["first_slot_s"], SL=cfg["slot_s"],
             my_pq=[[t for t in nd["topics"] if t < 100] for nd in nodes])
    files = glob.glob(f"{run}/shadow.data/hosts/*/wbsim.*.stdout")
    with Pool(int(os.environ.get("POOL", "8"))) as pool:
        res = [x for x in pool.map(per_node, files, chunksize=16) if x]
    vc = np.array([nd["vcount"] for nd in nodes], dtype=float)
    big = vc > 8
    cloud = np.array([nd["link"] == "cloud" for nd in nodes])
    judged = {s: [(i, o[s]) for i, o in res if s in o and "complete" in o[s]] for s in P}
    nmax = max((len(v) for v in judged.values()), default=0)
    slots = [s for s in sorted(P) if 2 <= s <= cfg["slots"] - 1 and len(judged[s]) >= 0.9 * nmax]
    if slots and slots[-1] - slots[0] + 1 != len(slots):  # a gap: keep the leading run of slots
        slots = [s for k, s in enumerate(slots) if s == slots[0] + k]
    name = os.path.basename(run.rstrip("/"))
    sig = [int(sum(m[5] for m in sched[s])) for s in slots]
    nsub = sum(1 for t in G["my_pq"] if t)
    print(f"== {name}: {len(nodes)} hosts, {int(vc.sum()):,} validators ({int(vc[big].sum()):,} on {int(big.sum())} hosts "
          f"with > 8); {cfg.get('msgs', 0):,} signatures per subnet per slot ({min(sig) if sig else 0}-{max(sig) if sig else 0} "
          f"published after churn); {nsub} hosts subscribe and need all by 8.0 s; analysed slots "
          f"{slots[0] if slots else '-'}-{slots[-1] if slots else '-'}"
          + (f" (receive reports end at slot {max(s for s in P if len(judged[s]))})" if slots and slots[-1] < cfg['slots'] - 1 else ""))
    if not slots:
        return None
    rows = []
    for s in slots:
        j = judged[s]
        idx = np.array([i for i, _ in j])
        comp = np.array([d["complete"] for _, d in j])
        held = np.array([d["held"] for _, d in j])
        w = vc[idx]
        b = big[idx]
        row = dict(s=s,
                   vw=100 * (w * comp).sum() / w.sum(), vw23=100 * (w * (held >= 2 / 3)).sum() / w.sum(),
                   vheld=100 * (w * held).sum() / w.sum(), vwall=100 * (w * comp).sum() / vc.sum(),
                   nw=100 * comp.mean(),
                   bvw=100 * (w[b] * comp[b]).sum() / w[b].sum() if b.any() else np.nan,
                   bvw23=100 * (w[b] * (held[b] >= 2 / 3)).sum() / w[b].sum() if b.any() else np.nan,
                   bnw=100 * comp[b].mean() if b.any() else np.nan)
        mf = [(cloud[i], o[s]["mfast"]) for i, o in res if s in o and "mfast" in o[s]]
        row["mfast_cloud"] = 100 * np.mean([x for c, x in mf if c]) if any(c for c, _ in mf) else np.nan
        row["mfast_other"] = 100 * np.mean([x for c, x in mf if not c]) if any(not c for c, _ in mf) else np.nan
        rows.append(row)
    # who carries the shortfall in the worst slot
    def carriers(key, sel):
        r = min(rows, key=lambda x: (x[key] if np.isfinite(x[key]) else 1e9))
        s = r["s"]
        inc = sorted(((vc[i], i, d["miss"]) for i, d in judged[s] if not d["complete"] and vc[i] > 0 and sel(i)),
                     reverse=True)
        tot = sum(v for v, _, _ in inc)
        top = ", ".join(f"n{i} ({nodes[i]['link']}) {int(v):,} validators, {m} signatures missing" for v, i, m in inc[:3])
        print(f"  worst slot {s} ({r[key]:.2f} %): shortfall {100 - r[key]:.2f} points, carried by {len(inc)} incomplete hosts "
              f"with validators ({int(tot):,} validators); largest {int(inc[0][0]) if inc else 0:,} validators "
              f"({100 * inc[0][0] / tot if tot else 0:.0f} % of the shortfall); top: {top or '-'}")
        return s, len(inc), int(inc[0][0]) if inc else 0, int(tot)
    K = ["vw", "vw23", "vheld", "vwall", "nw", "bvw", "bvw23", "bnw", "mfast_cloud", "mfast_other"]
    LAB = {"vw": "validator-weighted complete", "vw23": "validators on hosts holding >= 2/3", "vheld":
           "validator-weighted signatures held", "vwall": "complete, % of all validators", "nw": "node-weighted complete",
           "bvw": "> 8 validators: validator-weighted complete", "bvw23": "> 8 validators: holding >= 2/3",
           "bnw": "> 8 validators: node-weighted complete", "mfast_cloud": "1 Gbit share of a 1 Gbit host's PQ mesh",
           "mfast_other": "1 Gbit share of other hosts' PQ mesh"}
    summ = {}
    for k in K:
        v = np.array([r[k] for r in rows], dtype=float)
        ok = np.isfinite(v)
        summ[k] = (v[ok].min() if ok.any() else np.nan, v[ok].mean() if ok.any() else np.nan)
        print(f"  {LAB[k]:45s} worst {summ[k][0]:6.2f} %  mean {summ[k][1]:6.2f} %  per slot "
              + " ".join("  -  " if not np.isfinite(r[k]) else f"{r[k]:5.1f}" for r in rows))
    print("  validator-weighted complete:")
    summ["carry"] = carriers("vw", lambda i: True)
    print("  > 8 validators, validator-weighted complete:")
    summ["bcarry"] = carriers("bvw", lambda i: big[i])
    return name, slots, summ


if __name__ == "__main__":
    out = []
    for a in sys.argv[1:]:
        run = a if os.path.isdir(a) else f"runs/{a}"
        r = analyse(run)
        if r:
            out.append(r)
        sys.stdout.flush()
    if len(out) > 1:
        print("\n# Summary: worst slot / mean over the analysed slots (%)")
        print(f"  {'run':42s} {'slots':7s} {'val-weighted':>13s} {'>=2/3 held':>11s} {'node-wtd':>11s} "
              f"{'>8 val-wtd':>11s} {'1G mesh 1G%':>11s}  worst val-weighted slot: hosts carrying it, largest host's validators")
        for name, slots, s in out:
            f = lambda k: f"{s[k][0]:5.1f}/{s[k][1]:5.1f}"
            c = s["carry"]
            print(f"  {name:42s} {slots[0]}-{slots[-1]:<5d} {f('vw'):>13s} {f('vw23'):>11s} {f('nw'):>11s} {f('bvw'):>11s} "
                  f"{s['mfast_cloud'][1]:11.1f}  slot {c[0]}: {c[1]} hosts, largest {c[2]:,} of {c[3]:,}")
