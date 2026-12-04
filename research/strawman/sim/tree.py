"""Part D of the PQ-DC strawman: the aggregation tree. Stdlib only: python3 tree.py > ../results/tree.txt  (about a second)

Counts, bytes, proving time and DoS resilience for the two trees of Yann's write-up of 2026-12-03
("Suggested DC round structure", item 2), next to Weave draft v0 and the baselines, at 8- and
32-slot rounds and at V = 1,000,000 and 716,800. Every number in ../analysis/tree.md that is not a quote
is printed by this script or by final_aggregate.py.

Nothing is simulated or measured. Bytes are one copy of each message unless a line says copies.
Times are sums of benchmark figures and of the handover budget below. Resilience counts roles per
slot, one role per machine, against an adversary that knows who holds them (the "aggregators
known" regime of properties/aggregation-broadcast.md), without any fallback unless a row says so.

The readings of Yann's text that these rows encode are the agent's, and are stated in ../analysis/tree.md:
- Option 1: 64 vote subnets; per slot one publicly drawn aggregator for each subnet, 64 in all;
  each proves its subnet woven with 3 others along a line of a 4 x 4 x 4 grid (the "cube" layers
  of the dispersed note), so d = k = 4; all 64 publish on the topic every node joins; the
  proposer merges. Height 3 = votes, intermediate aggregates, the block's final aggregate.
- Option 2: 64 vote subnets, each with 16 leaf aggregators, the j-th of each in aggregation
  subnet j, so each of the 16 aggregation subnets carries one complete cover of the slot.
  A leaf proof is held at PQ Gasper's load (one PQ Gasper committee), so a leaf aggregator takes
  1 vote subnet at 8-slot rounds and 4 (a grid line) at 32-slot rounds. One publisher per
  aggregation subnet merges its cover; the global topic admits those 16 plus the proposers of
  the last 8 slots ("16 + 8"), one message each per slot. Height 4 = votes, leaf, aggregation
  subnet merge, final.
"""
import math
import os
import random
import sys
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "research", "pq-aggregation", "dispersed-assignment", "sim"))
from dispersal import attack, cube_layers, layers_guarantee, shuffled_layers, sliding_windows  # noqa: E402

KIB, MIB = 1024, 1024 * 1024

# ---- reference spec: ethereum/consensus-specs, pq branch at c8608e5, specs/_features/eip8453 (and pq/ for shared constants)
REF_SLOTS_PER_ROUND = 8            # beacon-chain.md L479
COMMITTEES_PER_ROUND = 2_048       # ATTESTATION_COMMITTEES_PER_ROUND, beacon-chain.md L480
MAX_VALIDATORS_PER_AGGREGATE = 131_072   # beacon-chain.md L481
MAX_ATTESTATIONS_PQ = 16           # pq/beacon-chain.md L467, asserted in eip8453/beacon-chain.md L2267
MAX_HEAD_VOTES = 8                 # beacon-chain.md L554: head vote proofs merged into the block's proof too
FG_REWARD_WINDOW = 16              # beacon-chain.md L449
SLOT = 12.0
VOTE_AT = 6.0                      # "at or after the support cutoff", half way through the slot
XMSS_SIGNATURE = 2_404
SINGLE_ATTESTATION = 8 + 8 + ((8 + 32) + 1 + (8 + 32)) + XMSS_SIGNATURE + 8   # as weave/budget.py: 2,509 B

# ---- PQ Gasper, baseline 1 (pq/beacon-chain.md at c8608e5): 16 committees per slot, 4 aggregators each, 32-slot epochs
GASPER_SLOTS, B1_SUBNETS, B1_K = 32, 16, 4

# ---- leanVM, research/pq/README.md: benchmarks.json at 035eff47a, read 2026-11-17
LEAF = 209 * KIB                   # one proof of 1,400 signatures
MERGED = 303 * KIB                 # recursion 16 -> 1
BENCH = 1_400
FANIN = 16
MACHINES = {                       # (prove 1,400 signatures, merge 16 -> 1), seconds
    "32-core EPYC 9355P": (0.36, 0.38),
    "8-core Ryzen 7 PRO 8700GE": (1.45, 1.52),
    # a staking machine its owner calls top of the line (discord F28, quoted in properties/aggregation-broadcast.md, Latency)
    "staking mini PC (upper figures)": (3.6, 4.0),
}
VERIFY = (0.010, 0.021)            # s per proof before forwarding (discord F22)
COPIES = 4.5                       # gossipsub copies per message (research/pq/README.md: 4-5; blob-propagation/arith.py: 4.5)

# ---- the agent's timeline budget, as Weave draft v0 uses it (not measured)
COLLECT = 1.8                      # s of collecting after the vote: the first of the pq spec's four tiers (specs 23)
HOP = 1.0                          # s for a level's proofs to reach the next level

# ---- the strawman
SUBNETS = 64                       # Yann: "Strawman: 64 subnets"
AGG_SUBNETS = 16                   # Option 2: "16 aggregation subnets"
PAST_PROPOSERS = 8                 # Option 2: "the 16 + 8 past proposers"
PUBLISHERS = 4                     # the agent's variant: publishers per aggregation subnet when k = 4
BETA = Fraction(1, 3)
BLOB = 4096 * 31                   # usable bytes of a 128 KiB blob at 31 bytes per field element
MAX_BLOBS = 21                     # per block on mainnet (BLOB_SCHEDULE, quoted in properties/aggregation-broadcast.md)


def more_than_a_third(n):
    return n // 3 + 1


def merges(children):
    """(merges, levels) to bring `children` proofs to one at FANIN children per merge (as weave/budget.py)."""
    count = levels = 0
    while children > 1:
        children = math.ceil(children / FANIN)
        count += children
        levels += 1
    return count, levels


def mib(b):
    return f"{b / MIB:.1f} MiB"


def mbit(b, copies=1.0):
    return b * copies * 8 / SLOT / 1e6


def retention(delay):
    """Share of a prompt attester payment kept at `delay` slots after the first inclusion slot, and the net
    share after the fixed penalty (prompt pays twice the penalty): eip8453/beacon-chain.md L1759-L1790."""
    if delay <= 0:
        return 1.0, 1.0
    if delay >= FG_REWARD_WINDOW:
        return 0.0, -1.0
    x = (delay - 1) / (FG_REWARD_WINDOW - 1)
    r = (7 / 8) * (23 / 24) ** (delay - 1) * (1 - x ** 3) ** 3
    return r, 2 * r - 1


def shape(V, R):
    votes = V // R
    return {
        "votes": votes,
        "per_subnet": votes / SUBNETS,
        "committees_per_slot": COMMITTEES_PER_ROUND // R,
        "committee": V / COMMITTEES_PER_ROUND,
        "pq_load": V / GASPER_SLOTS / B1_SUBNETS,   # one PQ Gasper committee at this V
    }


def designs(V, R):
    """Each design as the counts the tables need. Messages are (good case, worst case) on a topic."""
    s = shape(V, R)
    votes, pq = s["votes"], s["pq_load"]
    out = []
    # ---------------- Option 1: height 3, 64 woven aggregators on the global topic
    leaf = votes / SUBNETS * 4
    out.append(dict(
        name="Option 1 (d = k = 4, cube)", leaf_roles=64, leaf_sigs=leaf, proved=64 * leaf,
        merge_roles=0, merger_children=0, global_senders=64,
        global_msgs=(16, 64), global_size=LEAF, side_topics=None,
        proposer_children={"global topic": (16 + MAX_HEAD_VOTES, 64 + MAX_HEAD_VOTES)},
        levels_to_global=1))
    if R == REF_SLOTS_PER_ROUND:
        leaf1 = votes / SUBNETS
        out.append(dict(
            name="Option 1 at PQ Gasper's load (d = k = 1)", leaf_roles=64, leaf_sigs=leaf1, proved=64 * leaf1,
            merge_roles=0, merger_children=0, global_senders=64,
            global_msgs=(64, 64), global_size=LEAF, side_topics=None,
            proposer_children={"global topic": (64 + MAX_HEAD_VOTES, 64 + MAX_HEAD_VOTES)},
            levels_to_global=1))
    # ---------------- Option 2: height 4, 16 aggregation subnets, 16 + 8 senders on the global topic
    per_cover = round(votes / pq)          # leaf proofs in one complete cover at PQ Gasper's load: 64 at R = 8, 16 at R = 32
    d2 = SUBNETS // per_cover
    out.append(dict(
        name=f"Option 2 (16 aggregation subnets, d = {d2})", leaf_roles=AGG_SUBNETS * per_cover,
        leaf_sigs=votes / per_cover, proved=AGG_SUBNETS * votes,
        merge_roles=AGG_SUBNETS + PAST_PROPOSERS, merger_children=per_cover,
        global_senders=AGG_SUBNETS + PAST_PROPOSERS, global_msgs=(1, AGG_SUBNETS + PAST_PROPOSERS), global_size=MERGED,
        side_topics=(AGG_SUBNETS, per_cover, LEAF),
        proposer_children={"global topic": (1 + MAX_HEAD_VOTES, 1 + MAX_HEAD_VOTES),
                           "one aggregation subnet": (per_cover + MAX_HEAD_VOTES, per_cover + MAX_HEAD_VOTES),
                           "all 16 aggregation subnets": (AGG_SUBNETS * per_cover + MAX_HEAD_VOTES,) * 2},
        levels_to_global=2, d=d2))
    # ---------------- the agent's variant: Option 2's shape with k = 4, one aggregation subnet per leaf layer,
    # PUBLISHERS publishers per aggregation subnet, plus the 8 past proposers
    out.append(dict(
        name=f"Option 2 with k = 4 (4 aggregation subnets, d = {d2})", leaf_roles=4 * per_cover,
        leaf_sigs=votes / per_cover, proved=4 * votes,
        merge_roles=4 * PUBLISHERS + PAST_PROPOSERS, merger_children=per_cover,
        global_senders=4 * PUBLISHERS + PAST_PROPOSERS, global_msgs=(1, 4 * PUBLISHERS + PAST_PROPOSERS), global_size=MERGED,
        side_topics=(4, per_cover, LEAF),
        proposer_children={"global topic": (1 + MAX_HEAD_VOTES, 1 + MAX_HEAD_VOTES),
                           "one aggregation subnet": (per_cover + MAX_HEAD_VOTES, per_cover + MAX_HEAD_VOTES),
                           "all 4 aggregation subnets": (4 * per_cover + MAX_HEAD_VOTES,) * 2},
        levels_to_global=2, d=d2))
    # ---------------- Weave draft v0 (8-slot shape only: units of 4 committees on the reference's 16 subnets)
    if R == REF_SLOTS_PER_ROUND:
        units = s["committees_per_slot"] // 4
        out.append(dict(
            name="Weave draft v0", leaf_roles=4 * units, leaf_sigs=4 * s["committee"], proved=4 * votes,
            merge_roles=16, merger_children=(16, 64), global_senders=16,
            global_msgs=(4, 16), global_size=MERGED, side_topics=(16, (4, 16), LEAF),
            proposer_children={"global topic": (4 + MAX_HEAD_VOTES, 16 + MAX_HEAD_VOTES)},
            levels_to_global=2))
        cps = s["committees_per_slot"]
        out.append(dict(
            name="Baseline 1 carried over (upstream eip8453)", leaf_roles=4 * cps, leaf_sigs=s["committee"],
            proved=4 * votes, merge_roles=0, merger_children=0, global_senders=4 * cps,
            global_msgs=(cps, 4 * cps), global_size=LEAF, side_topics=None,
            proposer_children={"global topic": (cps + MAX_HEAD_VOTES, 4 * cps + MAX_HEAD_VOTES)},
            levels_to_global=1))
    else:
        gv = V // GASPER_SLOTS
        out.append(dict(
            name="Baseline 1, PQ Gasper", leaf_roles=B1_SUBNETS * B1_K, leaf_sigs=gv / B1_SUBNETS, proved=B1_K * gv,
            merge_roles=0, merger_children=0, global_senders=B1_SUBNETS * B1_K,
            global_msgs=(B1_SUBNETS, B1_SUBNETS * B1_K), global_size=LEAF, side_topics=None,
            proposer_children={"global topic": (B1_SUBNETS, B1_SUBNETS)},
            levels_to_global=1))
    return s, out


def prove_time(sigs, machine):
    return MACHINES[machine][0] * sigs / BENCH


def merge_time(children, machine):
    return merges(children)[0] * MACHINES[machine][1]


def ready(design, machine, proposer="global topic"):
    """Seconds from the start of the voting slot until the proposer has merged what it takes (good case)."""
    t = VOTE_AT + COLLECT + prove_time(design["leaf_sigs"], machine) + HOP
    if design["merge_roles"] and proposer == "global topic":
        children = design["merger_children"]
        children = children[0] if isinstance(children, tuple) else children
        t += merge_time(children, machine) + HOP
    return t + merge_time(design["proposer_children"][proposer][0], machine)


def section_shapes():
    print("# 1. Shape per slot (one subround per slot)")
    for V in (1_000_000, 716_800):
        for R in (8, 32):
            s = shape(V, R)
            print(f"V = {V:,}, {R}-slot rounds: {s['votes']:,} votes per slot, {s['per_subnet']:,.1f} per subnet of {SUBNETS}; "
                  f"{s['committees_per_slot']} committees of {s['committee']:.1f} per slot; one PQ Gasper committee at this V: "
                  f"{s['pq_load']:,.1f} signatures; the slot is {s['votes'] / (V / GASPER_SLOTS):.0f} x a PQ Gasper slot")
    print()


def section_designs():
    print("# 2. Counts, bytes and work per slot, by design (good case / worst case where two figures)")
    for V in (1_000_000, 716_800):
        for R in (8, 32):
            s, ds = designs(V, R)
            print(f"## V = {V:,}, {R}-slot rounds")
            for d in ds:
                good, worst = d["global_msgs"]
                gb, wb = good * d["global_size"], worst * d["global_size"]
                print(f"- {d['name']}: {d['leaf_roles']:,} leaf aggregators of {d['leaf_sigs']:,.0f} signatures "
                      f"({d['leaf_sigs'] / s['pq_load']:.2f} x PQ Gasper's load); {d['proved']:,.0f} signatures proved per slot "
                      f"({d['proved'] / s['votes']:.0f} per vote)")
                print(f"    topic every node joins: {d['global_senders']:,} senders admitted; {good} to {worst} messages, "
                      f"{mib(gb)} to {mib(wb)}; {mbit(gb):.1f} to {mbit(wb):.1f} Mbit/s per copy, "
                      f"{mbit(gb, COPIES):.1f} to {mbit(wb, COPIES):.1f} Mbit/s at {COPIES} copies; "
                      f"verify {good * VERIFY[0]:.2f} to {worst * VERIFY[1]:.2f} s")
                if d["side_topics"]:
                    n, per, size = d["side_topics"]
                    lo, hi = (per, per) if not isinstance(per, tuple) else per
                    print(f"    topics only some nodes join: {n} of them, {lo} to {hi} leaf proofs each per slot, "
                          f"{mib(lo * size)} to {mib(hi * size)} each ({mbit(lo * size):.1f} to {mbit(hi * size):.1f} Mbit/s per copy); "
                          f"all {n}: {mib(n * lo * size)} to {mib(n * hi * size)}")
                if d["merge_roles"]:
                    ch = d["merger_children"]
                    lo, hi = (ch, ch) if not isinstance(ch, tuple) else ch
                    print(f"    merge level: {d['merge_roles']} roles; a merger of a cover takes {lo} to {hi} proofs: "
                          f"{merges(lo)[0]} to {merges(hi)[0]} merge(s) in {merges(hi)[1]} level(s)")
                for kind, (lo, hi) in d["proposer_children"].items():
                    print(f"    proposer on {kind}: {lo} to {hi} proofs with the head votes, "
                          f"{merges(lo)[0]} to {merges(hi)[0]} merge(s) in {merges(lo)[1]} to {merges(hi)[1]} level(s)")
            votes_subnet = s["per_subnet"] * SINGLE_ATTESTATION
            print(f"  for scale: the votes of one of {SUBNETS} subnets are {mib(votes_subnet)} per slot "
                  f"({mbit(votes_subnet):.1f} Mbit/s per copy); a node on 2 subnets at {COPIES} copies: "
                  f"{mbit(2 * votes_subnet, COPIES):.1f} Mbit/s")
            print()


def section_time():
    print("# 3. Time: proving per level against the slot, and the first block that can include a slot's votes")
    print(f"vote at {VOTE_AT} s, collect {COLLECT} s, {HOP} s per handover, the proposer's merge before its slot starts")
    for d_ in (0, 1, 2, 3):
        r, net = retention(d_)
        print(f"reward kept by the attester when included {d_} slot(s) after the first inclusion slot (slot i+{d_ + 1}): "
              f"{r:.3f} gross, {net:.3f} net of the fixed penalty")
    for V in (1_000_000,):
        for R in (8, 32):
            s, ds = designs(V, R)
            print(f"## V = {V:,}, {R}-slot rounds")
            for d in ds:
                if d["name"].startswith("Baseline 1, PQ"):
                    note = " (PQ Gasper itself waits 2 slots: MIN_ATTESTATION_INCLUSION_DELAY_PQ)"
                else:
                    note = ""
                for m in MACHINES:
                    leaf_t = prove_time(d["leaf_sigs"], m)
                    parts = [f"leaf {leaf_t:.1f} s"]
                    if d["merge_roles"]:
                        ch = d["merger_children"]
                        lo, hi = (ch, ch) if not isinstance(ch, tuple) else ch
                        parts.append(f"merger {merge_time(lo, m):.1f} to {merge_time(hi, m):.1f} s")
                    kinds = []
                    for kind in d["proposer_children"]:
                        t = ready(d, m, kind)
                        n = math.ceil(t / SLOT)
                        own = merge_time(d["proposer_children"][kind][0], m)
                        kinds.append(f"{kind}: proposer's own merges {own:.1f} s, ready {t:.1f} s, block of slot i+{n}")
                    print(f"- {d['name']}, {m}: " + ", ".join(parts) + "; " + "; ".join(kinds) + note)
            print()


def section_resilience():
    print("# 4. DoS resilience: roles per slot to silence (aggregators known), and a vote without an honest path")
    rng = random.Random(20261203)
    x = more_than_a_third(SUBNETS)
    print(f"more than a third of a slot: {x} of {SUBNETS} subnets")
    cube = cube_layers(4)
    found, _ = attack(cube, SUBNETS, x, rng)
    print(f"Option 1, cube layers (d = k = 4, 64 roles): one vote 4; finality: attack found at {found} "
          f"(the dispersed note's exact value is 37; the pq spec's layout of the same 64 roles: {4 * (x // 4 + (1 if x % 4 else 0))})")
    ring = sliding_windows(SUBNETS, 2)
    found2, _ = attack(ring, SUBNETS, x, rng)
    print(f"Option 1 at 8-slot rounds and PQ Gasper's load: d = k = 1 gives one vote 1 and finality {x}; "
          f"d = k = 2 on a ring (2x the load) gives one vote 2 and finality: attack found at {found2}")
    # Option 2. Leaf level by proposer kind; the global path counted with the 16 + 8 senders.
    print(f"Option 2, a proposer on all 16 aggregation subnets: one vote 16; finality at 8-slot rounds (d = 1, 16 per subnet): {16 * x}")
    g16 = layers_guarantee(SUBNETS, 4, 16, x, Fraction(1, 10 ** 9))
    found16, _ = attack(shuffled_layers(SUBNETS, 4, 16, rng), SUBNETS, x, rng, restarts=4, steps=30_000)
    print(f"  at 32-slot rounds (d = 4, 16 shuffled layers, 256 roles): at least {g16} for all but 1e-9 of shuffles, attack found at {found16}")
    one_layer_32 = math.ceil(x / 4)
    print(f"Option 2, a proposer on one aggregation subnet: one vote 1; finality {x} at 8-slot rounds, {one_layer_32} at 32-slot rounds")
    # global-only proposer: path j = (leaf j of the vote's subnet, publisher j); past proposers read every aggregation subnet
    best = min(m + PAST_PROPOSERS + x * (AGG_SUBNETS - m) for m in range(AGG_SUBNETS + 1))
    best_no_pp = min(m + x * (AGG_SUBNETS - m) for m in range(AGG_SUBNETS + 1))
    print(f"Option 2, a proposer on the global topic only: one vote min(16 leaves, {AGG_SUBNETS + PAST_PROPOSERS} senders) = 16; "
          f"finality {best} (all {AGG_SUBNETS} publishers and {PAST_PROPOSERS} past proposers), or {best_no_pp} if no past proposer aggregates")
    # the variant with k = 4: path j = (leaf j of the vote's subnet, any of the PUBLISHERS publishers of layer j).
    # Silencing all publishers of m layers costs PUBLISHERS * m; the other 4 - m layers need their leaves cut:
    # 22 per layer at 8-slot rounds (d = 1), and at least ceil(22 / 4) = 6 lines per grid direction at 32-slot rounds.
    for R, per_layer in ((8, x), (32, math.ceil(x / 4))):
        with_pp = min(PUBLISHERS * m + PAST_PROPOSERS + per_layer * (4 - m) for m in range(5))
        without = min(PUBLISHERS * m + per_layer * (4 - m) for m in range(5))
        direct = 4 * x if R == 8 else found      # 32-slot rounds: Option 1's cube, the attack found above (exact: 37)
        print(f"Option 2 with k = 4, {R}-slot rounds: one vote 4; a proposer on the 4 aggregation subnets {direct}; "
              f"on one of them {per_layer}; on the global topic only at least {with_pp} "
              f"({4 * PUBLISHERS} publishers and {PAST_PROPOSERS} past proposers that read the aggregation subnets), {without} without them")
    b = BETA
    p_path = 1 - (1 - b) ** 2
    lost_global = b ** 16 + (p_path ** 16 - b ** 16) * b ** PAST_PROPOSERS
    p_path4 = 1 - (1 - b) * (1 - b ** PUBLISHERS)
    lost4 = b ** 4 + (p_path4 ** 4 - b ** 4) * b ** PAST_PROPOSERS
    print("a vote without an honest path, each role faulty with probability 1/3, independently:")
    for name, p in (
        ("k = 4 (Option 1, Weave leaves, baseline 1)", b ** 4),
        ("k = 1 (Option 1 at PQ Gasper's load, 8-slot rounds)", b),
        ("k = 2", b ** 2),
        ("Option 2, proposer on all 16 aggregation subnets", b ** 16),
        ("Option 2, proposer on one aggregation subnet", b),
        ("Option 2, global only, the 8 past proposers read everything", lost_global),
        ("Option 2, global only, no past proposer aggregates", p_path ** 16),
        ("Option 2 with k = 4, global only, past proposers read the aggregation subnets", lost4),
        ("Option 2 with k = 4, global only, no past proposer aggregates", p_path4 ** 4),
        ("Weave v0 on the merged path: 4 leaves or 4 mergers", 1 - (1 - b ** 4) * (1 - b ** 4)),
    ):
        print(f"  {name}: {float(p) * 100:.6f} %")
    print("from the repo, for comparison (not recomputed): baseline 1 one vote 4, finality 24; baseline 0 16 and 352; "
          "upstream carry-over 4 and 344; Weave v0 4, and 88 leaves or 12 mergers (weave/budget.py)")
    print()


def section_topics():
    print("# 5. What bounds each topic's load (item 4: voluntary aggregation and the 16 + 8 rule)")
    for V in (1_000_000,):
        for R in (8, 32):
            s, ds = designs(V, R)
            o2 = [d for d in ds if d["name"].startswith("Option 2")][0]
            n, per, size = o2["side_topics"]
            cap16 = 16 * KIB                     # Yann's "say 16kB" for an intermediate aggregate's data and bitfield
            print(f"V = {V:,}, {R}-slot rounds:")
            print(f"  Option 2 global topic, one message per sender and slot: {o2['global_senders']} x ({MERGED // KIB} KiB + 16 KiB) = "
                  f"{mib(o2['global_senders'] * (MERGED + cap16))}, verify at most {o2['global_senders'] * VERIFY[1]:.2f} s per node")
            print(f"  Option 2 aggregation subnet: {per} senders x ({LEAF // KIB} KiB + 16 KiB) = {mib(per * (LEAF + cap16))}")
            print(f"  Option 1 global topic: 64 x ({LEAF // KIB} KiB + 16 KiB) = {mib(64 * (LEAF + cap16))}")
            votes = s["votes"]
            print(f"  a sender set open to all, bounded by content only ('adds a new signer'): up to {votes:,} messages a slot, "
                  f"one per vote; verifying them takes {votes * VERIFY[0]:,.0f} to {votes * VERIFY[1]:,.0f} s of CPU per node and slot, "
                  f"against {SLOT:.0f} s; their proofs alone are {votes * LEAF / 2 ** 30:,.1f} GiB")
    print()


def section_blobs():
    print(f"# 6. 'Aggregators propagate blobs': proofs as blob data, {BLOB:,} usable bytes per blob, {MAX_BLOBS} blobs per block today")
    leaf, merged = math.ceil(LEAF / BLOB), math.ceil(MERGED / BLOB)
    print(f"a leaf proof takes {leaf} blobs, a merged proof {merged}")
    for V in (1_000_000,):
        for R in (8, 32):
            s, ds = designs(V, R)
            for d in ds:
                per = leaf if d["global_size"] == LEAF else merged
                good, worst = d["global_msgs"]
                print(f"  V = {V:,}, {R}-slot rounds, {d['name']}: the global topic's {good} to {worst} proofs are "
                      f"{good * per} to {worst * per} blobs per slot")
    print()


def section_places():
    """Attestations (of a block's 16) that one slot's votes of one vote value need under the reference's merge,
    which concatenates statements in order (eip8453/validator.md L298-L302), using weave/budget.py's places()."""
    sys.path.insert(0, os.path.join(REPO, "research", "pq-aggregation", "weave"))
    from budget import places  # noqa: E402
    print(f"# 7. Places in a block under the reference's in-order merge (a block has {MAX_ATTESTATIONS_PQ}); a merge that unites needs 1")
    # 32-slot rounds: a slot has 64 committees, one per subnet; Option 1's proofs are cube lines of committee indices
    cube = [list(line) for line in cube_layers(4)]
    for name, proofs in (("layer 1 (lines of consecutive committees)", cube[:16]), ("layer 2", cube[16:32]),
                         ("layer 3", cube[32:48]), ("layer 4", cube[48:])):
        print(f"  Option 1, 32-slot rounds, the 16 proofs of {name}: {places(proofs)}")
    print(f"  Option 1, 32-slot rounds, all 64 proofs: {places(cube)}")
    # 8-slot rounds: a slot has 256 committees on 64 subnets, 4 each; a leaf proves one subnet
    for name, subnet_of in (("subnet = index mod 64, as the reference maps (with 64 for 16)", lambda c: c % 64),
                            ("subnet = index // 4, a subnet's committees next to one another", lambda c: c // 4)):
        on = {}
        for c in range(256):
            on.setdefault(subnet_of(c), []).append(c)
        leaves = [on[s] for s in sorted(on)]
        print(f"  Option 2 shapes, 8-slot rounds, {name}: one layer's 64 leaf proofs need {places(leaves)}")
    print()


if __name__ == "__main__":
    section_shapes()
    section_designs()
    section_time()
    section_resilience()
    section_topics()
    section_blobs()
    section_places()
