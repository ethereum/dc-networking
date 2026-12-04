#!/usr/bin/env python3
"""
Part B of the PQ-DC networking strawman: round boundary, height advancement,
fast path. Timing arithmetic for ../analysis/boundary.md.

provenance: agent. Written 2026-12-03 by an agent, at the request of the parent
agent integrating the strawman for Yann. No person has reviewed it.
Python 3 standard library only. Run, from this folder: python3 boundary.py > ../results/boundary.md

What it models (reference spec: ethereum/consensus-specs, branch pq, commit
c8608e5, specs/_features/eip8453/). Line numbers are at that commit.
- A height advances inside a block, once the included target votes reach two
  thirds of the total weight (beacon-chain.md L2497-L2533,
  process_height_events). The block that advances is the target of the next
  height (L2590-L2611 advance_height, L1928-L1929 process_slot).
- A cohort fixes its vote when it reads its source: at or after the support
  cutoff, 50 % of the slot (validator.md L381-L390; fork-choice.md L24-L38;
  fork-choice/local-store.md L71). It votes for the target of the state it
  sees.
- One target vote per height (validator.md L443-L457, get_height_vote), and
  one FG signature per round, because the XMSS leaf is per round
  (validator.md L113-L115, L484-L497, L547-L550).
- A vote counts when a block includes it (beacon-chain.md L2316-L2345). The
  first block that can include it is the first block at or after the time its
  aggregate is includable.
- Committees: blocks of ATTESTATION_COMMITTEES_PER_ROUND / SLOTS_PER_ROUND
  committees, rotated by compute_attestation_committee_slot
  (beacon-chain.md L902-L917), copied below.

What it does not model: forks, timeouts (which only arise from a vote for
another root at the same height, validator.md L452-L457), the
"height waits for its predecessor" branch (beacon-chain.md L2511-L2531), which
good conditions never reach because every vote for height h carries the
finality pair for h-1, gossip loss, and per-validator offline sets
(participation p is spread evenly over cohorts).

All numbers are the agent's arithmetic.
"""
from bisect import bisect_left
from fractions import Fraction as F
import math
import random

S12 = 12_000          # slot length in ms (requirements.md: 12 s slots)
TWO_THIRDS = F(2, 3)


# ---------------------------------------------------------------------------
# Reference committee rotation (beacon-chain.md L902-L917 at c8608e5)
# ---------------------------------------------------------------------------
def ref_position(rnd: int, block: int, R: int) -> int:
    period = 2 * R
    if block % 2 == 0:
        pos = (block + rnd) % period
    else:
        pos = (block + period - rnd % period) % period
    if pos >= R:
        pos = period - 1 - pos
    return pos


def slot_blocks(R, rounds=64):
    m = {}
    for rnd in range(rounds):
        for b in range(R):
            m[rnd * R + ref_position(rnd, b, R)] = b
    return m


def min_distinct_blocks(R: int, N: int, rounds: int = 64) -> int:
    """Fewest distinct committee blocks that vote in any N consecutive slots."""
    sb = slot_blocks(R, rounds)
    return min(len({sb[s] for s in range(start, start + N)})
               for start in range(R, (rounds - 2) * R))


def bad_windows(R: int, rounds: int = 16):
    """Window starts (position in round, round parity) where R consecutive
    slots hold fewer than R distinct blocks."""
    sb = slot_blocks(R, rounds)
    bad = set()
    for start in range(R, (rounds - 2) * R):
        if len({sb[s] for s in range(start, start + R)}) < R:
            bad.add((start % R, (start // R) % 2))
    return sorted(bad)


def gaps(R: int, rounds: int = 64):
    last, out = {}, set()
    for rnd in range(rounds):
        for b in range(R):
            s = rnd * R + ref_position(rnd, b, R)
            if b in last:
                out.add(s - last[b])
            last[b] = s
    return sorted(out)


# ---------------------------------------------------------------------------
# Schedules: lists of votes-to-be (read_ms, includable_ms, cohort, round,
# weight). The weight is the cohort's share of all stake.
# ---------------------------------------------------------------------------
def sched_slot(R, n_rounds, k=1, order="ref", read_off=None, S=S12):
    """O1 (k=1) and O2 (k>1): one cohort per slot, read at read_off into its
    slot (default: the support cutoff, S/2), includable at the start of slot
    + k."""
    if read_off is None:
        read_off = S // 2
    out = []
    for rnd in range(n_rounds):
        for b in range(R):
            pos = ref_position(rnd, b, R) if order == "ref" else b
            slot = rnd * R + pos
            out.append((slot * S + read_off, (slot + k) * S, b, rnd, F(1, R)))
    return out


def sched_slot_split(R, n_rounds, f_fast, k_fast=1, k_reg=2, S=S12):
    """A fast path that carries the same votes faster (voluntary aggregation,
    same signature and leaf): a share f_fast of each slot cohort's votes is
    includable k_fast slots after its slot, the rest k_reg slots after."""
    out = []
    for rnd in range(n_rounds):
        for b in range(R):
            slot = rnd * R + ref_position(rnd, b, R)
            read = slot * S + S // 2
            if f_fast > 0:
                out.append((read, (slot + k_fast) * S, (b, "fast"), rnd, F(1, R) * f_fast))
            if f_fast < 1:
                out.append((read, (slot + k_reg) * S, (b, "reg"), rnd, F(1, R) * (1 - f_fast)))
    return out


def sched_units(units_per_round, unit_ms, n_rounds, D_ms):
    """O3 / O4: a unit every unit_ms, cohort = unit mod units_per_round, read
    at the unit start, includable D_ms later. Slot-aligned rounds if
    units_per_round * unit_ms is a multiple of the slot (O3), else rounds
    drift across slots (O4, Q19's free-running clock)."""
    C = units_per_round
    return [(u * unit_ms, u * unit_ms + D_ms, u % C, u // C, F(1, C))
            for u in range(n_rounds * C)]


def sched_kslot(R, n_rounds, k=2, S=S12):
    """O5 generalised: a cohort every k slots (R/k cohorts), read at the
    support cutoff of its first slot, includable at the start of slot + k."""
    assert R % k == 0
    out = []
    for rnd in range(n_rounds):
        for j in range(R // k):
            slot = rnd * R + k * j
            out.append((slot * S + S // 2, (slot + k) * S, j, rnd, F(k, R)))
    return out


def sched_burst(R, n_rounds, agg_slots=2, S=S12):
    """O0: every validator votes once per round at the round's first slot;
    the whole set is includable agg_slots later."""
    return [(rnd * R * S + S // 2, (rnd * R + agg_slots) * S, 0, rnd, F(1))
            for rnd in range(n_rounds)]


# ---------------------------------------------------------------------------
# Simulator
# ---------------------------------------------------------------------------
def simulate(events, p, horizon_slots, S=S12, delta=None, rule="instant",
             fast=None, f=F(0), fast_leaf_per_round=False, R=None,
             missed=frozenset(), late=frozenset(), start_slot=0):
    """events: regular-path schedule. p: participation of regular-path stake.
    delta: ms after its slot start from which a block is usable as a source
      (default S/2, the support cutoff). Blocks in `late` are usable only one
      slot later (no fast lock by their own slot's support cutoff).
    rule: 'instant' = reference rules; 'freeze' = target fixed at the round's
      first read (the 5750e57 model of boundary-pipelining.md). For the fast
      path under 'freeze' the round is slot // R.
    fast: None or (read_off_ms, D_ms): a share f of all stake (assumed online)
      votes once per height on a separate way, read each slot at read_off_ms,
      includable D_ms later. The regular cohorts carry the other (1 - f).
      fast_leaf_per_round: fast voters may sign once per round (today's leaf).
    start_slot: the first height opens at this slot (phase of heights vs
      rounds). Cohorts reading before it do not vote.
    Returns dict: targets (slots of blocks that opened heights), stale, cast,
      skipped (weights)."""
    if delta is None:
        delta = S // 2
    events = sorted(events)
    height = 0
    part = F(0)
    hist = []
    vis_at = []
    voted = {}
    frozen = {}
    pending = []
    targets = []
    at_advance = []
    stale = cast = skipped = F(0)
    fast_voted, fast_round = 0, -1
    reg_scale = (1 - f) * p
    ei, n = 0, len(events)
    for k in range(horizon_slots):
        t0 = k * S
        if k == start_slot:
            height, part = 1, F(0)
            targets.append(k)
        elif k not in missed and height > 0:
            keep = []
            for (inc, h, w) in pending:
                if inc <= t0:
                    if h == height:
                        part += w
                    else:
                        stale += w
                else:
                    keep.append((inc, h, w))
            pending = keep
            if part >= TWO_THIRDS:
                at_advance.append(part)
                height += 1
                part = F(0)
                targets.append(k)
        hist.append(height)
        vis_at.append(t0 + delta + (S if k in late else 0))
        reads = []
        while ei < n and events[ei][0] < t0 + S:
            reads.append(("reg",) + events[ei])
            ei += 1
        if fast is not None and f > 0:
            reads.append(("fast", t0 + fast[0], t0 + fast[0] + fast[1], None, None, f))
        reads.sort(key=lambda r: r[1])
        for r in reads:
            kind, tau, inc = r[0], r[1], r[2]
            j = len(hist) - 1
            while j >= 0 and vis_at[j] > tau:
                j -= 1
            if j < 0 or hist[j] == 0:
                continue
            vis_h = hist[j]
            if kind == "fast":
                if rule == "freeze":
                    rnd = k // R
                    frozen.setdefault(("fast", rnd), vis_h)
                    vis_h = frozen[("fast", rnd)]
                if fast_voted == vis_h:
                    continue
                if fast_leaf_per_round and fast_round == k // R:
                    continue
                fast_voted, fast_round = vis_h, (k // R if R else -1)
                pending.append((inc, vis_h, f))
                cast += f
                continue
            _, _, _, c, rnd, w = r
            w_on = w * reg_scale
            if rule == "freeze":
                frozen.setdefault(rnd, vis_h)
                vis_h = frozen[rnd]
            if voted.get(c) != vis_h:
                voted[c] = vis_h
                pending.append((inc, vis_h, w_on))
                cast += w_on
            else:
                skipped += w_on
    return dict(targets=targets, stale=stale, cast=cast, skipped=skipped,
                at_advance=at_advance)


def summarise(res, warm, end):
    T = res["targets"]
    periods = [b - a for a, b in zip(T, T[1:]) if a >= warm and b <= end]
    if not periods:
        return None
    just, fin = [], []
    for b in range(warm, end):
        i = bisect_left(T, b)
        if i + 2 < len(T):
            just.append(T[i + 1] - b)
            fin.append(T[i + 2] - b)
    tot = res["cast"] + res["skipped"]
    aa = res["at_advance"][len(res["at_advance"]) // 8:]
    return dict(share=float(sum(aa) / len(aa)) if aa else 0.0,
                mean=sum(periods) / len(periods), lo=min(periods), hi=max(periods),
                just=sum(just) / len(just), fin=sum(fin) / len(fin),
                stale=float(res["stale"] / tot) if tot else 0.0,
                skipped=float(res["skipped"] / tot) if tot else 0.0)


def run(events, p, n_slots, **kw):
    res = simulate(events, p, n_slots, **kw)
    return summarise(res, warm=n_slots // 8, end=n_slots - 200)


def fmt(x, nd=1):
    return f"{x:.{nd}f}"


P_LIST = [F(1), F(95, 100), F(9, 10), F(85, 100), F(8, 10), F(16, 21),
          F(75, 100), F(7, 10), F(67, 100)]


def pstr(p):
    return "16/21" if p == F(16, 21) else f"{float(p):.2f}"


def nrounds(R):
    return max(40, 2400 // R)


# ---------------------------------------------------------------------------
def main():
    print("# boundary.py output\n")
    print("provenance: agent. Generated by boundary.py (Python 3 stdlib) on "
          "2026-12-03. All figures are the agent's arithmetic. Slots of 12 s "
          "unless a section says otherwise.\n")

    # 0. Committee rotation facts -------------------------------------------
    print("## 0. Reference committee rotation (compute_attestation_committee_slot)\n")
    for R in (8, 32):
        row = ", ".join(f"N={N}: {min_distinct_blocks(R, N)}"
                        for N in range(R - 2, R + 2))
        print(f"- R = {R}: gaps between a committee's consecutive votes "
              f"{gaps(R)} slots. Fewest distinct committee blocks (of {R}) in "
              f"any N consecutive slots: {row}. Starts of {R}-slot windows "
              f"missing a block, as (position in round, round parity): "
              f"{bad_windows(R)}.")
    for R in (8, 32):
        thr = F(2 * R, 3 * (R - 1))
        print(f"- R = {R}: R - 1 blocks reach the quorum iff p >= 2R/(3(R-1)) "
              f"= {thr} = {float(thr):.3f}; below that a quorum needs all R "
              f"blocks, so a window missing a block costs a slot.")
    print()

    # 1. Control ---------------------------------------------------------------
    print("## 1. Control: the 5750e57 round-freeze model of boundary-pipelining.md\n")
    print("Target frozen at the round's first read (slot 0, T = 4 s); cohort k "
          "reads at T = 4 s of slot k; included in slot k + 2; a block is "
          "usable 3 s after its slot start. boundary-pipelining.md finds one "
          "height per round for p >= 16/21 and one per two rounds below.\n")
    print("| p | slots/height (mean) |")
    print("|---|---|")
    R = 8
    for p in P_LIST:
        ev = sched_slot(R, 300, k=2, order="fixed", read_off=4000)
        s = run(ev, p, 300 * R, delta=3000, rule="freeze")
        print(f"| {pstr(p)} | {fmt(s['mean'], 2)} |")
    print()

    # 2. Reference rules, O1 / O2 ---------------------------------------------
    print("## 2. Reference rules (instant switch, one vote per height): slots "
          "per height, O1 and O2\n")
    print("Ideal = (2/3)/p of a round: the time for two thirds of the stake to "
          "vote at the round's rate, without quantisation or lag. Bubble = "
          "mean - ideal. Stale = share of duties whose vote lands after its "
          "height advanced. Skipped = share of duties with no vote, because the "
          "cohort already voted for the visible height (its leaf for the round "
          "goes unused). Stake counted per height = included target votes when the "
          "height advances, as a share of all stake. d = slots from the voting "
          "slot to the including block.\n")
    for R in (8, 32):
        nr = nrounds(R)
        print(f"### R = {R} slots per round\n")
        print("| p | ideal | O1 d=1 ref (lo-hi) | O1 d=1 fixed order | O2 d=2 ref "
              "(lo-hi) | O2 d=3 ref | stale / skipped O1 | stale / skipped O2 d=2 | "
              "stake counted per height, O1 |")
        print("|---|---|---|---|---|---|---|---|---|")
        for p in P_LIST:
            ideal = float(TWO_THIRDS / p) * R
            a = run(sched_slot(R, nr, 1, "ref"), p, nr * R)
            b = run(sched_slot(R, nr, 1, "fixed"), p, nr * R)
            c = run(sched_slot(R, nr, 2, "ref"), p, nr * R)
            d = run(sched_slot(R, nr, 3, "ref"), p, nr * R)
            print(f"| {pstr(p)} | {fmt(ideal, 2)} | {fmt(a['mean'], 2)} "
                  f"({a['lo']}-{a['hi']}) | {fmt(b['mean'], 2)} | "
                  f"{fmt(c['mean'], 2)} ({c['lo']}-{c['hi']}) | {fmt(d['mean'], 2)} | "
                  f"{fmt(100 * a['stale'])} / {fmt(100 * a['skipped'])} % | "
                  f"{fmt(100 * c['stale'])} / {fmt(100 * c['skipped'])} % | "
                  f"{fmt(100 * a['share'])} % |")
        print()

    # 2b. Phase sweep: heights that start mid-round ------------------------
    print("## 2b. Round boundary under the reference rotation: heights that "
          "start mid-round (O1, d = 1)\n")
    print("The first height opens at slot s0 (all positions of an even and an "
          "odd round). Shown: slots per height for the first 10 heights, "
          "worst start, and the extra slots summed over those heights against "
          "the steady state. Fixed order (no rotation) for comparison.\n")
    print("| R | p | rotation | steady slots/height | worst first-10 sequence | "
          "max extra slots (sum) | starts with extra |")
    print("|---|---|---|---|---|---|---|")
    for R in (8, 32):
        for p in (F(95, 100), F(75, 100), F(7, 10), F(67, 100)):
            for order in ("ref", "fixed"):
                nr = 40
                steady = run(sched_slot(R, nr, 1, order), p, nr * R)["mean"]
                worst, worst_seq, n_extra = 0, None, 0
                for s0 in range(2 * R, 4 * R):
                    res = simulate(sched_slot(R, nr, 1, order), p, nr * R, start_slot=s0)
                    T = res["targets"]
                    seq = [b - a for a, b in zip(T, T[1:])][:10]
                    extra = sum(seq) - steady * len(seq)
                    if extra > 1e-9:
                        n_extra += 1
                    if extra > worst:
                        worst, worst_seq = extra, seq
                print(f"| {R} | {pstr(p)} | {order} | {fmt(steady, 2)} | "
                      f"{worst_seq if worst_seq else '-'} | {fmt(worst, 0)} | "
                      f"{n_extra} of {2 * R} |")
    print()

    # 3. All options -----------------------------------------------------------
    print("## 3. Options O0-O5 under the reference rules: slots per height\n")
    print("O0: everyone at the round's first slot, includable 2 slots later. "
          "O1: cohort per slot, d = 1. O2: cohort per slot, d = 2 (duration 2 "
          "slots). O3: 3 units per slot (3R per round), fixed order, read at the "
          "unit start, includable 8 s later (Q17's 4 s + 4 s). O4: Q19's "
          "free-running 4 s clock with C = 3R - 1 cohorts, read at the unit "
          "start, includable 8 s later. O5: cohort every 2 slots, read at the "
          "support cutoff of its first slot, includable at the start of its "
          "third slot. For O3/O4, a block is usable as source 1 s after its "
          "slot start (Q19's explicit-time model, 'd1s') or 6 s after "
          "(the support cutoff, 'd6s').\n")
    for R in (8, 32):
        nr = nrounds(R)
        print(f"### R = {R}\n")
        print("| p | ideal (O4) | O0 | O1 | O2 | O3 d1s | O3 d6s | O4 d1s | "
              "O4 d6s | O5 |")
        print("|---|---|---|---|---|---|---|---|---|---|")
        for p in P_LIST:
            ideal = float(TWO_THIRDS / p) * R
            C = 3 * R - 1
            n4 = nr * R * 3 // C
            cells = [
                run(sched_burst(R, nr, 2), p, nr * R),
                run(sched_slot(R, nr, 1, "ref"), p, nr * R),
                run(sched_slot(R, nr, 2, "ref"), p, nr * R),
                run(sched_units(3 * R, 4000, nr, 8000), p, nr * R, delta=1000),
                run(sched_units(3 * R, 4000, nr, 8000), p, nr * R, delta=6000),
                run(sched_units(C, 4000, n4, 8000), p, nr * R, delta=1000),
                run(sched_units(C, 4000, n4, 8000), p, nr * R, delta=6000),
                run(sched_kslot(R, nr, 2), p, nr * R),
            ]
            ideal4 = float(TWO_THIRDS / p) * C * 4000 / S12
            print(f"| {pstr(p)} | {fmt(ideal, 2)} ({fmt(ideal4, 2)}) | " +
                  " | ".join(fmt(x['mean'], 2) for x in cells) + " |")
        print()
    print("Seconds per height for O4 d1s at R = 8, to compare with Q19's "
          "check_frc.py (72 / 84 / 96 / 108 s at p = 1 / 0.9 / 0.8 / 0.67 with "
          "offline stake spread evenly): " + ", ".join(
              f"p = {pstr(p)}: {fmt(12 * run(sched_units(23, 4000, 300 * 24 // 23, 8000), p, 2400, delta=1000)['mean'], 0)} s"
              for p in (F(1), F(9, 10), F(8, 10), F(67, 100))) + ".\n")

    # 4. Lag formula -----------------------------------------------------------
    print("## 4. The lag formula at p = 1, R = 8\n")
    print("Stale cohorts per height = ceil(L / c) - 1, with L the time from a "
          "cohort's read to the first read that sees the block including it, "
          "and c the cadence. Slots per height = (cohorts for a quorum + stale "
          "cohorts) x c.\n")
    print("| option | c (s) | L (s) | quorum cohorts | stale cohorts/height | "
          "predicted slots/height | simulated |")
    print("|---|---|---|---|---|---|---|")
    R, nr, p = 8, 300, F(1)
    for name, c, L, ev in (
        ("O1 d=1", 12, 12, sched_slot(R, nr, 1, "ref")),
        ("O2 d=2", 12, 24, sched_slot(R, nr, 2, "ref")),
        ("O2 d=3", 12, 36, sched_slot(R, nr, 3, "ref")),
        ("O5 (k=2)", 24, 24, sched_kslot(R, nr, 2)),
    ):
        per_round = R * 12 // c
        q = math.ceil(TWO_THIRDS / p * per_round)
        st = math.ceil(L / c) - 1
        s = run(ev, p, nr * R)
        print(f"| {name} | {c} | {L} | {q} | {st} | {fmt((q + st) * c / 12, 2)} "
              f"| {fmt(s['mean'], 2)} |")
    print()

    # 5. Missed and late blocks ---------------------------------------------
    print("## 5. Missed and late blocks (R = 8, p = 0.95, 20 seeds each)\n")
    print("Missed: each block missing with probability q. Late: each block "
          "usable as source only one slot after its own support cutoff (no "
          "fast lock in time) with probability q. The reference notes that at "
          "two thirds of stake voting the fast lock is reached in about 79 % "
          "of slots (beacon-chain.md L503-L505), so q = 0.21 is that case.\n")
    print("| q | missed: O1 d=1 | O2 d=2 | O5 | late: O1 d=1 | O2 d=2 | O5 |")
    print("|---|---|---|---|---|---|---|")
    R, nr, p = 8, 300, F(95, 100)
    for q in (0.0, 0.01, 0.05, 0.10, 0.21):
        cells = []
        for mode in ("missed", "late"):
            for ev_fn in (lambda: sched_slot(R, nr, 1, "ref"),
                          lambda: sched_slot(R, nr, 2, "ref"),
                          lambda: sched_kslot(R, nr, 2)):
                acc = []
                for seed in range(20):
                    rng = random.Random(seed)
                    sl = frozenset(k for k in range(nr * R) if rng.random() < q)
                    kw = {"missed": sl} if mode == "missed" else {"late": sl}
                    acc.append(run(ev_fn(), p, nr * R, **kw)["mean"])
                cells.append(sum(acc) / len(acc))
        print(f"| {q} | " + " | ".join(fmt(v, 2) for v in cells) + " |")
    print()

    # 6. Time to justification and finality -------------------------------
    print("## 6. Block birth to justified and to finalized (means over blocks)\n")
    print("A block is justified when the first target at or after it is "
          "justified, in the block that opens the next height, and finalized "
          "one height later, when the votes carrying its finality pair reach "
          "quorum (beacon-chain.md L2497-L2525). Fast path: a share f of all "
          "stake, online, votes once per height on a separate way, read at the "
          "support cutoff of each slot, includable 4 s later (next block) or "
          "16 s later (the block after); the rest votes on the regular path "
          "with participation p.\n")
    print("| R | p | path | slots/height | to justified (slots) | to finalized "
          "(slots) | to finalized (s) |")
    print("|---|---|---|---|---|---|---|")
    for R in (8, 32):
        nr = nrounds(R)
        for p in (F(95, 100), F(7, 10), F(67, 100)):
            rows = [
                ("regular O1 d=1", {}, lambda: sched_slot(R, nr, 1, "ref")),
                ("regular O2 d=2", {}, lambda: sched_slot(R, nr, 2, "ref")),
                ("O1 + fast f=1/3, 4 s", dict(fast=(6000, 4000), f=F(1, 3)),
                 lambda: sched_slot(R, nr, 1, "ref")),
                ("O1 + fast f=1/2, 4 s", dict(fast=(6000, 4000), f=F(1, 2)),
                 lambda: sched_slot(R, nr, 1, "ref")),
                ("O1 + fast f=0.7, 4 s", dict(fast=(6000, 4000), f=F(7, 10)),
                 lambda: sched_slot(R, nr, 1, "ref")),
                ("O2 + fast f=0.7, 16 s", dict(fast=(6000, 16000), f=F(7, 10)),
                 lambda: sched_slot(R, nr, 2, "ref")),
                ("O1 + fast f=0.7, 4 s, one leaf per round",
                 dict(fast=(6000, 4000), f=F(7, 10), fast_leaf_per_round=True, R=R),
                 lambda: sched_slot(R, nr, 1, "ref")),
                ("O1 + fast f=0.7, 4 s, round freeze",
                 dict(fast=(6000, 4000), f=F(7, 10), rule="freeze", R=R),
                 lambda: sched_slot(R, nr, 1, "ref")),
            ]
            for name, kw, ev in rows:
                s = run(ev(), p, nr * R, **kw)
                print(f"| {R} | {pstr(p)} | {name} | {fmt(s['mean'], 2)} | "
                      f"{fmt(s['just'], 1)} | {fmt(s['fin'], 1)} | "
                      f"{fmt(s['fin'] * 12, 0)} |")
    # Gasper reference: a block at offset b of epoch e is finalized when the
    # checkpoint it belongs to is finalized, processed at the start of epoch
    # e+2 (b = 0) or e+3 (b > 0).
    lags = [64 if b == 0 else 96 - b for b in range(32)]
    g = sum(lags) / 32
    print(f"| - | - | Gasper today (epoch processing, agent's arithmetic) | - | "
          f"- | {fmt(g, 1)} (min {min(lags)}, max {max(lags)}) | {fmt(g * 12, 0)} |")
    print()

    # 6a. Fast path that carries the same votes faster ---------------------
    print("## 6a. A fast path that only carries the same votes faster "
          "(regular path O2, d = 2; a share g of each cohort's votes reaches "
          "the next block by the fast way, d = 1)\n")
    print("No new signature: the vote, its leaf and its data are the regular "
          "ones, and it also goes the regular way. Slots per height.\n")
    print("| R | p | g = 0 | g = 0.5 | g = 0.8 | g = 1 | O1 d=1 for comparison |")
    print("|---|---|---|---|---|---|---|")
    for R in (8, 32):
        nr = nrounds(R)
        for p in (F(95, 100), F(7, 10)):
            cells = [run(sched_slot_split(R, nr, F(g)), p, nr * R)["mean"]
                     for g in ("0", "1/2", "4/5", "1")]
            ref1 = run(sched_slot(R, nr, 1, "ref"), p, nr * R)["mean"]
            print(f"| {R} | {pstr(p)} | " + " | ".join(fmt(c, 2) for c in cells)
                  + f" | {fmt(ref1, 2)} |")
    print()

    # 6b. Round length against "about one epoch to finality" ---------------
    print("## 6b. Round length against the fallback target \"about one epoch "
          "to finality\" (O1, d = 1 and d = 2; mean block to finalized, slots)\n")
    print("SLOTS_PER_EPOCH must be a multiple of SLOTS_PER_ROUND "
          "(beacon-chain.md L483-L484), so R is in {4, 8, 16, 32}.\n")
    print("| R | p = 0.95, d=1 | p = 0.95, d=2 | p = 0.67, d=1 | p = 0.67, d=2 |")
    print("|---|---|---|---|---|")
    for R in (4, 8, 16, 32):
        nr = nrounds(R)
        cells = [run(sched_slot(R, nr, k, "ref"), p, nr * R)["fin"]
                 for p in (F(95, 100), F(67, 100)) for k in (1, 2)]
        print(f"| {R} | " + " | ".join(fmt(c, 1) for c in cells) + " |")
    print()

    # 7. Shorter slots ---------------------------------------------------------
    print("## 7. Shorter slots at a fixed round duration\n")
    print("Seconds per height at a 96 s round (R = 96 s / S) and a 384 s round. "
          "A cohort reads at the support cutoff S/2 and its aggregate needs A s "
          "to become includable. Cadence-1-slot (O1/O2): duration k = "
          "ceil((S/2 + A)/S) slots. O5-k: a cohort every k slots, same k. "
          "O4: 4 s units, includable 8 s after the read, block usable 1 s "
          "after its slot start. A = 5.43 s is the final-proof time reported "
          "for Kamil Salakhiev's Shadow run (meetings/2026-10-27.md), "
          "A = 8 s is Q17's 4 s + 4 s.\n")
    print("| round | S (s) | A (s) | k | O1/O2 p=0.95 | O1/O2 p=0.67 | O5-k p=0.95 "
          "| O5-k p=0.67 | O4 p=0.95 | O4 p=0.67 |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for round_s in (96, 384):
        for S_s in (12, 6, 4, 3):
            R = round_s // S_s
            S = S_s * 1000
            for A in (5.43, 8.0):
                k = math.ceil((S / 2 + A * 1000) / S)
                nr = max(30, 3000 // R)
                cells = []
                for p in (F(95, 100), F(67, 100)):
                    cells.append(run(sched_slot(R, nr, k, "ref", S=S), p,
                                     nr * R, S=S)["mean"] * S_s)
                for p in (F(95, 100), F(67, 100)):
                    if R % k == 0:
                        cells.append(run(sched_kslot(R, nr, k, S=S), p, nr * R,
                                         S=S)["mean"] * S_s)
                    else:
                        cells.append(float("nan"))
                C = round_s // 4 - 1
                n4 = nr * R * S_s // (4 * C) + 1
                for p in (F(95, 100), F(67, 100)):
                    cells.append(run(sched_units(C, 4000, n4, 8000), p, nr * R,
                                     S=S, delta=1000)["mean"] * S_s)
                print(f"| {round_s} s | {S_s} | {A} | {k} | " +
                      " | ".join(fmt(c, 0) for c in cells) + " |")
    print()

    # 8. Constants -------------------------------------------------------------
    print("## 8. Constants read from the specs, and what they imply\n")
    for R in (8, 32):
        print(f"- R = {R}: TIMEOUT_DELAY_SLOTS = SLOTS_PER_ROUND = {R} slots "
              f"(eip8453/beacon-chain.md L448); FG_REWARD_WINDOW = 16 slots "
              f"(L449) = {16 / R:.2f} rounds.")
    used = [0, 1, 2, 3, 4, 5]
    print(f"- XMSS_LEAVES_PER_SLOT = 8 (pq/beacon-chain.md L399); offsets in "
          f"use: {used} (pq L412-L416 and eip8453 L455); free per slot: "
          f"{8 - len(used)}. FG attestations: one leaf per round "
          f"(eip8453/beacon-chain.md L863-L867).")
    for R in (8, 32):
        for per_h in (1, 2):
            print(f"- A fast path at {per_h} slot(s) per height signs "
                  f"{R // per_h} FG votes per validator per {R}-slot round, "
                  f"against 1 leaf per round today.")


    # 9. Derived figures quoted in analysis/boundary.md -------------------------------
    print("\n## 9. Derived figures quoted in analysis/boundary.md\n")
    o = {}
    for R in (8, 32):
        nr = nrounds(R)
        for k in (1, 2):
            o[(R, k)] = run(sched_slot(R, nr, k, "ref"), F(95, 100), nr * R)
    for R in (8, 32):
        print(f"- R = {R}, p = 0.95: O2 (d = 2) against O1 (d = 1): "
              f"{fmt(o[(R, 2)]['mean'], 0)} vs {fmt(o[(R, 1)]['mean'], 0)} slots per "
              f"height, +{fmt(100 * (o[(R, 2)]['mean'] / o[(R, 1)]['mean'] - 1), 1)} %.")
    lags = [64 if b == 0 else 96 - b for b in range(32)]
    g = sum(lags) / 32
    f32, f8 = o[(32, 1)]["fin"], o[(8, 1)]["fin"]
    print(f"- Block to finalized at p = 0.95, O1: R = 32 {fmt(f32, 1)} slots "
          f"({fmt(f32 * 12, 0)} s), R = 8 {fmt(f8, 1)} slots ({fmt(f8 * 12, 0)} s), "
          f"ratio {fmt(f32 / f8, 1)}; Gasper {fmt(g, 1)} slots; R = 32 is "
          f"{fmt(100 * (1 - f32 / g), 0)} % below Gasper; R = 32 takes "
          f"{fmt(f32 / 32, 2)} epochs of 32 slots.")

    # Reward retention of a vote included one slot after its first inclusion
    # slot, from get_fg_rewards (eip8453/beacon-chain.md L1767-L1788), copied.
    def get_fg_rewards(base_reward, delay, timeout=False, W=16, WD=64):
        if delay >= W:
            return 0, 0
        gross = base_reward * (1 if timeout else 2)
        attester, proposer, den = gross * 24, gross * 3, WD
        if delay > 0:
            el, span = delay - 1, W - 1
            taper = (span ** 3 - el ** 3) ** 3
            rn, rd = 7 * 23 ** el, 8 * 24 ** el
            halv = 2 ** delay
            scale = 4 * span * halv
            attester *= taper * rn * scale
            proposer *= taper * (4 * span * rd + el * rn * halv)
            den *= span ** 9 * rd * scale
        a = attester // den
        if a == 0:
            return 0, 0
        return a, (proposer + den - 1) // den
    base = 10 ** 9
    a0, p0 = get_fg_rewards(base, 0)
    a1, p1 = get_fg_rewards(base, 1)
    print(f"- get_fg_rewards (WEIGHT_DENOMINATOR = 64, altair/beacon-chain.md L144; the ratios do not depend on it): a vote included "
          f"one slot after its first inclusion slot keeps {a1 / a0:.3f} of the "
          f"attester's and {p1 / p0:.3f} of the proposer's prompt reward.")


if __name__ == "__main__":
    main()
