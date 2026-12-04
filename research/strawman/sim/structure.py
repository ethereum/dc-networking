"""Slots vs subrounds in PQ decoupled consensus: the structure options O0-O5, their timing and load.

Part A of the strawman, 2026-12-03, written by an agent. Stdlib only:

    python3 structure.py        # prints every table and writes ../results/structure.md (about a second)

Every number in ../analysis/structure.md that is not a quote comes from this script. Nothing is simulated
on a network: times are sums of benchmark figures and of budgets named below, loads are
counts of votes and bytes. All of it is the agent's arithmetic.

Labels (shared by the five reports of the strawman):
  O0  all at once: every validator votes in one burst per round
  O1  subround = slot: one cohort per slot, aggregate in the block of the next slot (the reference)
  O2  slot cadence, k-slot duration: one cohort per slot, its aggregate in the block k slots later
  O3  several per slot: m cohorts per slot (Q17's 4 s + 4 s units)
  O4  free-running: a cohort every 4 s on its own clock (Q19), rewarded to the first block after it completes
  O5  subround = 2 slots, cadence 2 slots
  O2a O2 with k chosen for the slot length and machine class (the recommendation of ../analysis/structure.md);
      O2p is O2a with each cohort's sends paced over [50 %, 75 %) of its voting slot, O2h over [50 %, 100 %)
      (O2h only in the load table)
"""
import math
from pathlib import Path

# ---------------------------------------------------------------------------- inputs
V_CASES = [  # validators (signers)
    ("1M", 1_000_000),          # requirements.md: design for the 10^6 -> 10^4 trajectory
    ("716.8k", 716_800),        # leanVM's PQ Gasper workload, 32 slots x 16 subnets x 1,400 (research/pq/README.md L26)
    ("250k", 250_000),          # consolidated case, the agent's choice: analysis/structure.md, "Parameters"
]
SLOT_LENGTHS = [12, 8, 6, 4]    # s; Yann: "We want to make slots arbitrarily shorter"
ROUND_SLOTS = [8, 32]           # reference SLOTS_PER_ROUND = 8; Yann's main idea 1: "32 slot rounds in mind"
SUBNETS = 64                    # Yann's strawman
NODE_SUBNETS = 2                # a default node backs 2 of 64 subnets (properties/aggregation-broadcast.md, "Nodes on a subnet")
SIG = 2_404                     # leanXMSS signature, bytes (research/pq/README.md L22)
COPIES = 4.5                    # copies received per message, mid of "4-5" (research/pq/README.md L33)
BENCH = 1_400                   # signatures in one leanVM leaf proof (benchmarks.json @ 035eff47a)
LEAF_KIB, MERGED_KIB = 209, 303 # proof sizes, same commit (research/pq/README.md L27-L28)
# (leaf proof of <= 1,400 signatures, one 16 -> 1 merge), seconds
MACHINES = {
    "fast": (0.36, 0.38),       # 32-core EPYC 9355P, benchmarks.json @ 035eff47a (research/pq/README.md L27-L28)
    "slow": (1.45, 1.52),       # 8-core Ryzen 7 PRO 8700GE, same
    "staking": (3.63, 4.05),    # Core Ultra 7 155H at 4 threads (discord F28, research/pq-aggregation/background)
}
W = 4.0          # vote window: Q17's P1, "At least 4 s before aggregation" (tested, not assumed: section 7)
HOP = 1.0        # s for a proof to cross one topic level (Weave draft v0's HANDOVER, budget.py)
PROP = 1.5       # s over which one send reaches a subnet (26 Oct breakout: peak "between 500 ms and 1.5 s")
FANIN = 16       # proofs per merge (leanVM)
HEAD_PROOFS = 1  # head-vote proofs the proposer merges with the FG proofs
REPLICATION = 4  # aggregators per vote (reference AGGREGATORS_PER_COMMITTEE = 4)
VIS = 0.25       # a block is visible to votes cast >= 25 % into its slot (HEAD_VOTE_DUE_BPS = 2500)
C_FREE = 4.0     # O4 cadence, s (Q19)
BLOCK_FRAC = (0.0, 0.25, 0.50, 0.75, 1.0)  # AC phases: block | head votes | payload (PAYLOAD_DUE_BPS 50 %) | after view freeze
B_HOME, B_BIG = 50e6, 1e9                  # bit/s: EIP-7870's 50 Mbit/s, and a 1 Gbit/s node

OUT = []


def out(line=""):
    print(line)
    OUT.append(line)


def table(header, rows):
    out("| " + " | ".join(header) + " |")
    out("|" + "|".join("---" for _ in header) + "|")
    for r in rows:
        out("| " + " | ".join(str(x) for x in r) + " |")
    out()


def fmt(x, d=1):
    return f"{x:,.{d}f}"


# ---------------------------------------------------------------------------- aggregation pipeline
def pipeline(votes, machine):
    """Leaf proofs per subnet (<= BENCH each), merger levels, proofs that reach the proposer, and
    A = leaf + hop + levels x (merge + hop). A leaf of fewer than 1,400 signatures is not credited
    with a faster proof: leanVM's fixed costs at small sizes are not in the benchmark."""
    per_subnet = votes / SUBNETS
    leaves_per_subnet = max(1, math.ceil(per_subnet / BENCH))
    leaves = SUBNETS * leaves_per_subnet
    t_leaf, t_merge = MACHINES[machine]
    if LINEAR_LEAF:
        t_leaf *= min(1.0, per_subnet / leaves_per_subnet / BENCH)
    proofs, levels = math.ceil(leaves / FANIN), 1
    while proofs > FANIN:
        proofs, levels = math.ceil(proofs / FANIN), levels + 1
    a = t_leaf + HOP + levels * (t_merge + HOP)
    return dict(per_subnet=per_subnet, leaves_per_subnet=leaves_per_subnet, leaves=leaves,
                levels=levels, proofs=proofs, A=a)


def proposer_merge(proofs_in_block, machine):
    children = proofs_in_block + HEAD_PROOFS
    merges = max(1, math.ceil((children - 1) / (FANIN - 1)))
    return merges * MACHINES[machine][1]


# ---------------------------------------------------------------------------- schedules
LINEAR_LEAF = False  # True credits leaves under 1,400 signatures with a proportionally faster proof


def k_auto(L, machine, V, R, send_at=0.5, sigma=0.0):
    """Smallest k such that a cohort that starts sending at send_at*L and paces over sigma*L is
    includable, proposer merge done, by the start of slot s+k."""
    p = pipeline(V / R, machine)
    need = send_at * L + sigma * L + W + p["A"] + proposer_merge(p["proofs"], machine)
    return max(1, math.ceil(need / L - 1e-9))


def subrounds(opt, L, R, V, machine, rounds=3):
    """List of cohorts over `rounds` rounds: start (s), send spread (s), votes, designated block (slot
    index or None = first block after completion), slot of the cohort's own round start."""
    subs = []
    T = R * L
    if opt == "O0":
        for r in range(rounds):
            subs.append(dict(start=r * T + 0.5 * L, sigma=0.0, votes=V, block=None))
    elif opt in ("O1", "O1x0", "O2", "O2a", "O2p", "O2h"):
        sig = {"O2p": 0.25, "O2h": 0.5}.get(opt, 0.0) * L
        k = {"O1": 1, "O1x0": 1, "O2": 2}.get(opt) or k_auto(L, machine, V, R, sigma=sig / L)
        off = 0.0 if opt == "O1x0" else 0.5 * L
        for s in range(rounds * R):
            subs.append(dict(start=s * L + off, sigma=sig, votes=V / R, block=s + k))
    elif opt == "O5":
        for s in range(0, rounds * R, 2):
            subs.append(dict(start=s * L + 0.5 * L, sigma=0.0, votes=2 * V / R, block=s + 2))
    elif opt == "O3":
        m = max(1, round(L / 4.0))
        c = L / m
        starts = []
        for r in range(rounds):
            for s in range(R):
                for i in range(m):
                    t = r * T + s * L + i * c
                    if t + W + 4.0 <= (r + 1) * T + 1e-9:  # Q17: a unit must land inside its round
                        starts.append(t)
        n = len(starts) // rounds
        for t in starts:
            land = t + W + 4.0
            subs.append(dict(start=t, sigma=0.0, votes=V / n, block=math.ceil(land / L - 1e-9)))
    elif opt == "O4":
        per_round = R * L / C_FREE
        C = int(round(per_round)) - 1 if abs(per_round - round(per_round)) < 1e-9 and per_round >= 2 else max(1, math.floor(per_round))
        u = 0
        while u * C_FREE < rounds * T:
            subs.append(dict(start=u * C_FREE, sigma=0.0, votes=V / C, block=None, C=C))
            u += 1
    else:
        raise ValueError(opt)
    return subs


def evaluate(opt, L, R, V, machine):
    T = R * L
    subs = subrounds(opt, L, R, V, machine)
    p = pipeline(max(s["votes"] for s in subs), machine)
    # proposer merge, sized for the most cohorts a block can carry in this option
    per_block = 1 if opt in ("O0", "O1", "O1x0", "O2", "O2a", "O2p", "O2h", "O5") else math.ceil(L / (C_FREE if opt == "O4" else L / max(1, round(L / 4.0))))
    t_pm = proposer_merge(per_block * p["proofs"], machine)
    lo, hi = T, 2 * T  # cohorts that start in the middle round are the steady state
    blocks = {}
    feasible, v2inc, v2incl, blind, delays = True, [], [], [], []
    starts = sorted(s["start"] for s in subs)
    for s in subs:
        done = s["start"] + s["sigma"] + W + p["A"]           # includable at the proposer
        first = math.ceil((done + t_pm) / L - 1e-9)           # first block whose proposer can merge it
        b = s["block"] if s["block"] is not None else first
        if s["block"] is not None and first > s["block"]:
            feasible, b = False, first                        # it slips: the shape does not hold
        blocks[b] = blocks.get(b, 0) + 1
        delays.append(b - math.floor(s["start"] / L + 1e-9))
        if lo <= s["start"] < hi:
            v2inc.append(done - s["start"])
            v2incl.append(b * L - s["start"])
            seen = b * L + VIS * L                            # first vote time that can see the block
            blind.append(sum(1 for t in starts if s["start"] < t < seen))
    dmax = max(delays)
    first_b = round(T / L) + dmax                             # one full round of blocks, all fully fed
    counts = [blocks.get(b, 0) for b in range(first_b, first_b + R)]
    n_round = subs[0].get("C") or sum(1 for s in subs if lo <= s["start"] < hi)
    return dict(subs=subs, p=p, t_pm=t_pm, feasible=feasible, cmin=min(counts), cmax=max(counts),
                v2inc=(min(v2inc), max(v2inc)), v2incl=(min(v2incl), max(v2incl)), blind=max(blind),
                n_per_round=n_round, votes=max(s["votes"] for s in subs))


def load(opt, L, R, V, machine="slow", dt=0.05):
    """Network-wide vote arrivals per second over the middle round: each cohort's sends are uniform
    over [start, start + sigma], each send reaches its subnet uniformly over PROP seconds."""
    T = R * L
    subs = subrounds(opt, L, R, V, machine)
    n = int(round(3 * T / dt)) + int(PROP / dt) + 4
    diff = [0.0] * (n + 2)
    wp = max(1, int(round(PROP / dt)))
    for s in subs:
        ns = max(1, int(round(s["sigma"] / dt)))
        per = s["votes"] / ns / wp  # votes per bin per send-bin
        for i in range(ns):
            b0 = int(round(s["start"] / dt)) + i
            diff[b0] += per
            diff[b0 + wp] -= per
    rate, acc = [], 0.0
    for i in range(n):
        acc += diff[i]
        rate.append(acc / dt)  # votes per second
    i0, i1 = int(round(T / dt)), int(round(2 * T / dt))
    window = rate[i0:i1]
    peak, mean = max(window), sum(window) / len(window)
    shares = [0.0] * 4
    for j, r in enumerate(window):
        frac = ((i0 + j) * dt % L) / L
        q = min(3, int(frac / 0.25 + 1e-9))
        shares[q] += r
    tot = sum(shares)
    return dict(peak=peak, mean=mean, shares=[x / tot for x in shares])


def node_mbit(votes_per_s, copies=1.0):
    return votes_per_s * NODE_SUBNETS / SUBNETS * SIG * 8 / 1e6 * copies


OPTS = ["O0", "O1", "O1x0", "O2", "O3", "O4", "O5", "O2a", "O2p"]
NAMES = {
    "O0": "O0 all at once", "O1": "O1 subround = slot (ref.)", "O1x0": "O1, vote at slot start",
    "O2": "O2 k = 2 (requirements.md)", "O3": "O3 Q17 units", "O4": "O4 free-running 4 s",
    "O5": "O5 subround = 2 slots", "O2a": "O2a k for the slot (rec.)", "O2p": "O2p = O2a, paced 50-75 %", "O2h": "O2h = O2a, paced 50-100 %",
}


# ---------------------------------------------------------------------------- 0. checks against the repo
def checks():
    out("## 0. Checks against figures already in the repo")
    out()
    o3 = evaluate("O3", 12, 8, 1_000_000, "fast")  # fast machine: Q17's 4 s aggregation phase holds there
    o4 = evaluate("O4", 12, 8, 1_000_000, "fast")
    rows = [
        ("Q17: units per 8-slot round at 12 s", 23, o3["n_per_round"]),
        ("Q17: aggregates per block, min / max", "2 / 3", f"{o3['cmin']} / {o3['cmax']}"),
        ("Q19: units per round, free-running", 23, o4["n_per_round"]),
        ("Q19: committees per block, min / max", "3 / 3", f"{o4['cmin']} / {o4['cmax']}"),
        ("research/pq: signatures per slot, 716,800, 8-slot round", "89,600", fmt(716_800 / 8, 0)),
        ("research/pq: signatures per slot, 1M, 32-slot (Gasper)", "31,250", fmt(1_000_000 / 32, 0)),
    ]
    table(["check", "repo", "this script"], rows)
    assert o3["n_per_round"] == 23 and (o3["cmin"], o3["cmax"]) == (2, 3)
    assert o4["n_per_round"] == 23 and (o4["cmin"], o4["cmax"]) == (3, 3)


# ---------------------------------------------------------------------------- 1. votes per subround
def votes_table():
    out("## 1. Votes per subround and per subnet per subround")
    out()
    out("Votes per subround / per subnet per subround (64 subnets), at 12 s slots. O3 and O4 at other slot "
        "lengths are in section 2. 'leaves' = leaf proofs of <= 1,400 per subnet.")
    out()
    rows = []
    for R in ROUND_SLOTS:
        for name, V in V_CASES:
            row = [f"{name}, {R}-slot"]
            for opt in ["O0", "O1", "O3", "O4", "O5"]:
                e = evaluate(opt, 12, R, V, "slow")
                row.append(f"{fmt(e['votes'], 0)} / {fmt(e['votes'] / SUBNETS, 0)} ({e['p']['leaves_per_subnet']})")
            rows.append(row)
    table(["V, round", "O0", "O1 = O2 = R", "O3 (Q17)", "O4 (Q19)", "O5"], rows)
    out("Subrounds per round, 12 s slots: " + ", ".join(
        f"{R}-slot: O0 1, O1/O2 {R}, O3 {evaluate('O3', 12, R, 1e6, 'slow')['n_per_round']}, "
        f"O4 {evaluate('O4', 12, R, 1e6, 'slow')['n_per_round']}, O5 {R // 2}" for R in ROUND_SLOTS))
    out()


# ---------------------------------------------------------------------------- 2. completions per slot
def completions_table():
    out("## 2. Subround completions per slot (min / max), 8-slot and 32-slot rounds")
    out()
    out("Completions credited to a block: the designated block where the option has one, otherwise the "
        "first block that starts after the cohort completes and the proposer has merged (Yann's item 5). "
        "Slow benchmark machine, V = 1M. A cell is marked * when the option's own inclusion slot "
        "cannot be met and cohorts slip.")
    out()
    rows = []
    for R in ROUND_SLOTS:
        for opt in OPTS:
            row = [f"{NAMES[opt]}, {R}-slot"]
            for L in SLOT_LENGTHS:
                e = evaluate(opt, L, R, 1_000_000, "slow")
                row.append(f"{e['cmin']} / {e['cmax']}" + ("" if e["feasible"] else " *"))
            rows.append(row)
    table(["option"] + [f"{L} s" for L in SLOT_LENGTHS], rows)
    out("Free-running cadence c against slot length L (min / max completions per slot, 32-slot rounds):")
    out()
    rows = []
    global C_FREE
    keep = C_FREE
    for c in [3.0, 4.0, 6.0, 8.0, 12.0]:
        C_FREE = c
        row = [f"c = {c:g} s"]
        for L in SLOT_LENGTHS + [10, 5]:
            e = evaluate("O4", L, 32, 1_000_000, "fast")
            row.append(f"{e['cmin']} / {e['cmax']}")
        rows.append(row)
    C_FREE = keep
    table(["cadence"] + [f"{L} s" for L in SLOT_LENGTHS + [10, 5]], rows)


# ---------------------------------------------------------------------------- 3. load over time
def load_table():
    out("## 3. FG vote load over time: peak vs mean, and where it falls in the slot")
    out()
    out("Network-wide vote arrivals; per-node figures for a node on 2 of 64 subnets, one copy "
        f"(multiply by ~{COPIES} for received copies). Shares: FG vote bytes arriving in each quarter of "
        "the slot: [0, 25 %) block, [25, 50 %) head votes to the support cutoff, [50, 75 %) payload "
        "(Gloas PAYLOAD_DUE_BPS = 50 %), [75, 100 %) after the view freeze.")
    out()
    for R in ROUND_SLOTS:
        rows = []
        for opt in OPTS + ["O2h"]:
            for L in SLOT_LENGTHS:
                if opt in ("O1x0", "O2", "O2a") and L != 12:
                    continue  # same profile as O1 apart from the offset; 12 s shown
                ld = load(opt, L, R, 1_000_000)
                rows.append([NAMES[opt], f"{L}", fmt(ld["mean"], 0), fmt(ld["peak"], 0), fmt(ld["peak"] / ld["mean"], 1),
                             fmt(node_mbit(ld["mean"]), 2), fmt(node_mbit(ld["peak"]), 1),
                             " / ".join(f"{abs(100 * x):.0f}" for x in ld["shares"]),
                             f"{abs(100 * (ld['shares'][0] + ld['shares'][1])):.0f} %"])
        out(f"### {R}-slot rounds, V = 1M (votes/s scale linearly with V)")
        out()
        table(["option", "slot s", "mean votes/s", "peak votes/s", "peak/mean", "node mean Mbit/s",
               "node peak Mbit/s", "% in quarters", "in [0, 50 %)"], rows)


def mean_load_table():
    out("### Mean per-node vote download, independent of the option (Mbit/s, 2 of 64 subnets)")
    out()
    rows = []
    for name, V in V_CASES:
        for R in ROUND_SLOTS:
            row = [f"{name}, {R}-slot"]
            for L in SLOT_LENGTHS:
                m = V / (R * L)
                row.append(f"{fmt(node_mbit(m), 1)} ({fmt(node_mbit(m, COPIES), 0)})")
            rows.append(row)
    table(["V, round"] + [f"{L} s: 1 copy ({COPIES} copies)" for L in SLOT_LENGTHS], rows)


# ---------------------------------------------------------------------------- 4/5. timing
def timing_table():
    out("## 4. Time from a vote to its aggregate being includable, and to its inclusion")
    out()
    out(f"W = {W:g} s (P1), hop = {HOP:g} s per topic level, proposer merge before its slot. "
        "'incl.' = start of the slot whose block carries it, counted from the cohort's first send. "
        "* = the option's own inclusion slot is missed. V = 1M, 32-slot rounds.")
    out()
    for L in [12, 6, 4]:
        rows = []
        for opt in OPTS:
            row = [NAMES[opt]]
            for mach in MACHINES:
                e = evaluate(opt, L, 32, 1_000_000, mach)
                row.append(f"{fmt(e['v2inc'][1], 1)} / {fmt(e['v2incl'][0], 1)}–{fmt(e['v2incl'][1], 1)}"
                           + ("" if e["feasible"] else " *"))
            rows.append(row)
        out(f"### {L} s slots: includable / included (s)")
        out()
        table(["option"] + [f"{m}" for m in MACHINES], rows)
    out("Pipeline pieces (V = 1M, 12 s, 32-slot): " + "; ".join(
        f"{m}: A = {fmt(pipeline(1e6 / 32, m)['A'], 2)} s, proposer merge {fmt(proposer_merge(pipeline(1e6 / 32, m)['proofs'], m), 2)} s, "
        f"W + A + merge = {fmt(W + pipeline(1e6 / 32, m)['A'] + proposer_merge(pipeline(1e6 / 32, m)['proofs'], m), 2)} s"
        for m in MACHINES))
    out()
    e0 = {m: pipeline(1e6, m) for m in MACHINES}
    out("O0 at V = 1M: " + "; ".join(f"{m}: {e0[m]['leaves']} leaves, {e0[m]['levels']} merger levels, A = {fmt(e0[m]['A'], 2)} s"
                                     for m in MACHINES))
    out()


def shortest_slot():
    out("## 5. Shortest slot at which each option keeps its shape")
    out()
    out("Smallest slot length (0.1 s steps) at which every cohort meets the option's own inclusion slot "
        "(O1: next slot; O2/O5: two slots on; O3: Q17's landing at +8 s, i.e. A + proposer merge <= 4 s). "
        "O0 and O4 have no designated slot: they work at any slot length, see the notes. V = 1M.")
    out()
    rows = []
    for R in ROUND_SLOTS:
        for opt in ["O1", "O1x0", "O2", "O5", "O3"]:
            row = [f"{NAMES[opt]}, {R}-slot"]
            for mach in MACHINES:
                found = None
                for tenth in range(10, 401):
                    L = tenth / 10
                    if opt == "O3":
                        p = pipeline(1e6 / (R * L / (L / max(1, round(L / 4.0)))), mach)
                        ok = p["A"] + proposer_merge(3 * p["proofs"], mach) <= 4.0
                        found = "never (A + merge > 4 s)" if not ok else "any multiple of 4 s"
                        break
                    if evaluate(opt, L, R, 1e6, mach)["feasible"]:
                        found = f"{L:.1f} s"
                        break
                row.append(found or "> 40 s")
            rows.append(row)
    table(["option"] + list(MACHINES), rows)
    out("k for O2a and O2p: the block of slot s + k first fits a cohort that votes at the support cutoff "
        "of slot s (O2a: all at once; O2p: paced over [50 %, 75 %)). 'lin.' credits leaves under 1,400 "
        "signatures with a proportionally faster proof. 32-slot rounds.")
    out()
    global LINEAR_LEAF
    rows = []
    for name, V in [V_CASES[0], V_CASES[2]]:
        for mach in MACHINES:
            row = [f"{name}, {mach}"]
            for sig in (0.0, 0.25):
                for lin in (False, True):
                    LINEAR_LEAF = lin
                    row.append(" / ".join(str(k_auto(L, mach, V, 32, sigma=sig)) for L in SLOT_LENGTHS))
            LINEAR_LEAF = False
            rows.append(row)
    table(["V, machine", "O2a k at 12/8/6/4 s", "O2a, lin.", "O2p k", "O2p, lin."], rows)
    global W
    keep = W
    out("P1 relaxed: smallest slot for the reference's O1 and for O2 (k = 2) at vote windows W of 2, 3 and 4 s "
        "(V = 1M, 32-slot rounds):")
    out()
    rows = []
    for opt in ["O1", "O2"]:
        for mach in MACHINES:
            row = [f"{NAMES[opt]}, {mach}"]
            for w in (2.0, 3.0, 4.0):
                W = w
                found = next((t / 10 for t in range(10, 401) if evaluate(opt, t / 10, 32, 1e6, mach)["feasible"]), None)
                row.append(f"{found:.1f} s")
            rows.append(row)
    W = keep
    table(["option, machine", "W = 2 s", "W = 3 s", "W = 4 s"], rows)
    out("Largest W with which the reference's O1 (vote at the support cutoff, block of the next slot) still fits "
        "at 12 s, V = 1M, 32-slot: " + "; ".join(
            f"{m}: {fmt(0.5 * 12 - pipeline(1e6 / 32, m)['A'] - proposer_merge(pipeline(1e6 / 32, m)['proofs'], m), 2)} s"
            for m in MACHINES) + " (negative: no vote window fits)")
    out()
    out("Slack under O2a (s between the proposer's merge being done and its slot start), V = 1M, 32-slot: " + "; ".join(
        f"{mach}: " + ", ".join(
            f"{L} s: k={k_auto(L, mach, 1e6, 32)}, {fmt(k_auto(L, mach, 1e6, 32) * L - 0.5 * L - W - pipeline(1e6 / 32, mach)['A'] - proposer_merge(pipeline(1e6 / 32, mach)['proofs'], mach), 1)}"
            for L in SLOT_LENGTHS) for mach in MACHINES))
    out()
    out("Seconds from the cohort's send to the including slot under O2a, V = 1M, 32-slot: " + "; ".join(
        f"{mach}: " + ", ".join(f"{L} s -> {fmt(k_auto(L, mach, 1e6, 32) * L - 0.5 * L, 1)} s" for L in SLOT_LENGTHS)
        for mach in MACHINES))
    out()


def spec_table():
    out("## 10. What changes in the spec with the slot length (O2a, keeping a round of 384 s)")
    out()
    out("SLOTS_PER_ROUND that keeps 32 x 12 s = 384 s; committees per round at one per subnet and slot "
        "(64 per slot: the reference's 2,048 at 32 slots); FG_REWARD_WINDOW that keeps 16 x 12 s = 192 s; "
        "and k for the slow benchmark / staking machine.")
    out()
    rows = []
    for L in SLOT_LENGTHS:
        R = 384 / L
        rows.append([f"{L} s", fmt(R, 0), "yes" if 32 % R == 0 else "no", fmt(SUBNETS * R, 0),
                     fmt(192 / L, 0), f"{k_auto(L, 'slow', 1e6, R)} / {k_auto(L, 'staking', 1e6, R)}",
                     fmt(1e6 / R, 0)])
    table(["slot", "SLOTS_PER_ROUND", "divides SLOTS_PER_EPOCH = 32", "committees per round", "FG_REWARD_WINDOW",
           "k slow / staking", "votes per cohort at 1M"], rows)
    out("Yann's item 6 budget max(8 x 128 kB / subrounds per round, 16 kB) against one cohort's bitfield "
        "(one bit per validator of the cohort, uncompressed):")
    out()
    rows = []
    for name, V in V_CASES:
        for R, label, n in [(32, "O2a, 32-slot", 32), (8, "O2a, 8-slot", 8), (32, "O4, 32-slot", 95)]:
            budget = max(8 * 128 / n, 16)
            cohort = V / n / 8 / 1000
            rows.append([f"{name}, {label}", fmt(budget, 1), fmt(cohort, 2), fmt(budget / cohort, 1)])
    table(["V, structure", "budget kB", "kB per cohort", "cohorts per budget"], rows)


# ---------------------------------------------------------------------------- bullet 2: blind cohorts
def blind_table():
    out("## 6. Cohorts in flight at a height switch (Yann's item 4, bullet 2)")
    out()
    out("For the cohort whose aggregate completes a quorum: the later cohorts that start voting before its "
        "block is visible (25 % into the including slot) cannot switch to the new target. 'share' = their "
        "stake as a share of a round. Slow benchmark machine, V = 1M.")
    out()
    rows = []
    for L in [12, 6, 4]:
        for opt in OPTS:
            row = [f"{NAMES[opt]}, {L} s"]
            for R in ROUND_SLOTS:
                e = evaluate(opt, L, R, 1e6, "slow")
                share = e["blind"] / e["n_per_round"]
                secs = e["blind"] * (R * L / e["n_per_round"])
                row.append(f"{e['blind']} ({100 * share:.1f} %, {fmt(secs, 0)} s)" + ("" if e["feasible"] else " *"))
            rows.append(row)
    table(["option, slot", "8-slot round: cohorts (share, s)", "32-slot round: cohorts (share, s)"], rows)


# ---------------------------------------------------------------------------- proofs and aggregators
def proof_table():
    out("## 7. Proof traffic and aggregators against the cadence")
    out()
    out("One proof per subnet per cohort (split above 1,400 votes), mergers 16 -> 1, one copy, no "
        f"replication (x{REPLICATION} for the reference's aggregators per committee). Per node: its 2 subnets' "
        "leaf proofs plus every merged proof. 12 s slots, V = 1M and 250k.")
    out()
    rows = []
    for name, V in [V_CASES[0], V_CASES[2]]:
        for R in ROUND_SLOTS:
            for opt in ["O1", "O3", "O4", "O5"]:
                L = 12
                e = evaluate(opt, L, R, V, "slow")
                per_round = e["n_per_round"]
                per_s = per_round / (R * L)
                p = pipeline(e["votes"], "slow")
                node_proof = (NODE_SUBNETS * p["leaves_per_subnet"] * LEAF_KIB + p["proofs"] * MERGED_KIB) * 1024 * per_s
                node_vote = V / (R * L) * NODE_SUBNETS / SUBNETS * SIG
                rows.append([f"{name}, {R}-slot", NAMES[opt], fmt(per_s * L, 2), fmt(p["leaves"] * per_s * L, 0),
                             fmt(p["leaves"] * per_s * L * REPLICATION, 0), fmt(p["proofs"] * per_s * L, 1),
                             fmt(node_proof * 8 / 1e6, 2), fmt(node_vote * 8 / 1e6, 2), fmt(node_proof / node_vote, 2)])
    table(["V, round", "option", "cohorts/slot", "leaf proofs/slot", f"x{REPLICATION} aggregators", "global senders/slot",
           "node proof Mbit/s", "node vote Mbit/s", "proof/vote bytes"], rows)


# ---------------------------------------------------------------------------- P1 test
def p1_table():
    out("## 8. P1 tested: can a node take one cohort's subnet votes within 4 s?")
    out()
    out("Bytes a node on 2 of 64 subnets receives for one cohort, and the time to receive them at "
        f"50 Mbit/s and 1 Gbit/s with one copy and with {COPIES} copies. The cohort is sent at once "
        "(no pacing). 12 s slots; O1 = O2 = R per cohort.")
    out()
    rows = []
    for name, V in V_CASES:
        for R in ROUND_SLOTS:
            for opt in ["O0", "O1", "O3", "O5"]:
                e = evaluate(opt, 12, R, V, "slow")
                b = e["votes"] * NODE_SUBNETS / SUBNETS * SIG
                rows.append([f"{name}, {R}-slot", NAMES[opt], fmt(b / 1e6, 2),
                             fmt(b * 8 / B_HOME, 1), fmt(b * 8 * COPIES / B_HOME, 1),
                             fmt(b * 8 * COPIES / B_BIG, 2)])
    table(["V, round", "option", "MB per node", "s at 50 Mbit/s", f"s at 50 Mbit/s x{COPIES}", f"s at 1 Gbit/s x{COPIES}"], rows)
    cap = W * B_HOME / (8 * COPIES * SIG * NODE_SUBNETS)
    out(f"Largest cohort whose subnet votes a 50 Mbit/s node receives within W = {W:g} s at {COPIES} copies: "
        f"{fmt(cap, 0)} votes per subnet, {fmt(cap * SUBNETS, 0)} per cohort; at V = 1M that needs "
        f"{fmt(1e6 / (cap * SUBNETS), 1)} cohorts per round or more.")
    out()


# ---------------------------------------------------------------------------- rewards
def fg_rewards(delay, window=16):
    """Reference get_fg_rewards (eip8453/beacon-chain.md L1767-L1788 at c8608e5) as fractions of the
    prompt gross: (attester, proposer)."""
    if delay >= window:
        return 0.0, 0.0
    if delay == 0:
        return 1.0, 1.0
    x = (delay - 1) / (window - 1)
    taper = (1 - x ** 3) ** 3
    r = 7 / 8 * (23 / 24) ** (delay - 1)
    return taper * r, taper * (2 ** -delay + x * r / 4)


def rewards_table():
    out("## 9. What the reference's reward schedule does to a k-slot pipeline")
    out()
    out("Gross pay as a share of prompt pay (prompt = 2 x the penalty), and net per duty in units of the "
        "penalty, for a cohort whose aggregate first fits the block k slots after its voting slot. "
        "The proposer assigned to the slot after the voting slot pays the penalty; the including proposer "
        "is paid. Steady state, every cohort included at the first block it fits.")
    out()
    rows = []
    for k in [1, 2, 3, 4]:
        a, p = fg_rewards(k - 1)
        rows.append([k, f"{a:.3f}", f"{p:.3f}", f"{2 * a - 1:+.3f}", f"{2 * p - 1:+.3f}"])
    table(["k", "attester gross", "proposer gross", "attester net", "proposer net per block"], rows)
    fg = 0.0131 + 0.0244
    out(f"Builders post (Gasper, 12 s): a slot's source + target inclusion pays the proposer {fg:.4f} ETH, "
        f"{fg / 0.0089:.1f}x the median builder payment of 0.0089 ETH. A block with 1 completion where the mean is 1.5 "
        f"(O4 at 6 s) earns {100 * (1 / 1.5):.0f} % of the mean FG pay, one with 2 earns {100 * (2 / 1.5):.0f} %: a swing of "
        f"+-{fg / 3 / 0.0089:.1f} median builder payments at 12 s-equivalent pay. O5 alternates 0 % and 200 %.")
    out()


def main():
    out("---")
    out("title: Results of structure.py (strawman part A, slots vs subrounds)")
    out("provenance: agent")
    out("---")
    out()
    out("# Results of structure.py (part A, slots vs subrounds)")
    out()
    out("Generated by `python3 research/strawman/sim/structure.py`. The agent's arithmetic; inputs and their sources are at the top "
        "of the script.")
    out()
    checks()
    votes_table()
    completions_table()
    load_table()
    mean_load_table()
    timing_table()
    shortest_slot()
    blind_table()
    proof_table()
    p1_table()
    rewards_table()
    spec_table()
    Path(__file__).resolve().parent.parent.joinpath("results", "structure.md").write_text("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
