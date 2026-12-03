"""PQ Gasper: multi-subnet aggregation, every setting side by side.

The pq spec's 64 aggregators per slot in three layouts, each without and with
voluntary additions:

  aligned, 16 subnets   the pq spec: the 4 aggregators of a subnet prove that subnet
  woven, 64 subnets     an aggregator proves 4 assigned subnets
  woven, 256 subnets    an aggregator proves 16 assigned subnets

Stdlib only, deterministic (fixed seed), about 2 minutes. Prints the numbers of
../multi-subnet-aggregation.md and of ../../../posts/pq-gasper-multi-subnet-aggregation.md
that the two notes' own scripts do not print.

Equal footing: in all three an aggregator is assigned 1/16 of a slot's votes, a vote
has 4 assigned aggregators, and a node that holds an aggregator's subnets relays 1/16
of all votes. A woven layout cuts the subnets into 16 groups in four independent ways
and puts one aggregator on every group of each cut (woven_aggregation.py).

Voluntary additions (voluntary_aggregation.py): every aggregator also proves subnets
outside its span, picked at random, up to a share of its assigned signatures. The
smallest addition is one subnet, so with 16 subnets nothing fits below 100 %.

Model, one slot. A subnet's votes get in if one aggregator that proves it is honest
and reachable. Faults are either random (each aggregator is faulty with probability
beta) or chosen by an attacker that floods the fewest aggregators it can. It either
knows every addition, and then floods everyone who would prove a subnet it wants, or
it cannot predict them, and then floods to halt finality in expectation.

The attacker's best choice is searched in two ways, and the better result counts:
over sets of subnets to empty (cheapest_attack of woven_aggregation.py), and over the
sets of aggregators it leaves standing, which is the same search with subnets and
aggregators swapped. Every count is therefore an attack found, an upper bound on what
the layout tolerates. Where every set can be tried, it is exact.
"""
import random
import sys
from math import comb
from pathlib import Path

from woven_aggregation import (PROOF_KIB, PROVE_1400_S, PROVING_WINDOW_S, SEED, SLOTS_PER_EPOCH, SWAPS_PER_SUBNET, V,
                               brute_force, cheapest_attack, cut_spans, finality_halt, mean, one_in, popcount,
                               proofs_sent, solve)

GROUPS = 16                    # groups per cut: an aggregator is assigned 1/16 of a slot's votes
CUTS = 4                       # assigned aggregators per vote: AGGREGATORS_PER_COMMITTEE
SETTINGS = (("aligned, 16 subnets", 16, True), ("woven, 64 subnets", 64, False), ("woven, 256 subnets", 256, False))
EXTRAS = (0.25, 0.5, 1.0)      # voluntary additions, as a share of an aggregator's assigned signatures
SLOTS_SEARCHED, SLOTS_SAMPLED = 8, 4_000
TRY_ALL = 50_000               # sets of subnets up to which every one is tried
LONGER = 4                     # how much longer the search runs where its effect is checked


# --- Layouts and additions ---------------------------------------------------------

def spans_of(rng, subnets, aligned=False, cuts=CUTS, groups=GROUPS):
    """One span per aggregator: `cuts` ways to cut the subnets into `groups` groups, with an aggregator on each group.
    Aligned: the same cut every time, so that the aggregators of a group prove the same subnets."""
    return cut_spans(rng, cuts, span=subnets // groups, same=aligned, subnets=subnets)


def additions(rng, spans, subnets, count):
    """For every aggregator, `count` subnets outside its span, picked at random."""
    if not count:
        return [()] * len(spans)
    every = set(range(subnets))
    return [tuple(rng.sample(sorted(every.difference(span)), count)) for span in spans]


def covers_of(spans, added=None):
    """For each aggregator, the subnets it proves, as a bit mask."""
    added = added or [()] * len(spans)
    return [sum(1 << subnet for subnet in set(span).union(more)) for span, more in zip(spans, added)]


def provers_of(covers, subnets):
    """For each subnet, the aggregators that prove it, as a bit mask."""
    return [sum(1 << aggregator for aggregator, cover in enumerate(covers) if cover >> subnet & 1)
            for subnet in range(subnets)]


def third(subnets):
    """Subnets to empty at once to halt finality: a third of an epoch's, in the slots that take the most."""
    return (subnets * SLOTS_PER_EPOCH // 3 + 1) // SLOTS_PER_EPOCH + 1


def need(subnets):
    """Subnets per slot, on average, whose loss halts finality."""
    return (subnets * SLOTS_PER_EPOCH // 3 + 1) / SLOTS_PER_EPOCH


# --- Random faults -------------------------------------------------------------------

def lost(beta, reach=0.0, per_vote=CUTS, aggregators=CUTS * GROUPS):
    """P(a vote has no honest aggregator): its assigned ones are faulty, and no honest one of the others added its
    subnet. `reach` is the probability that an aggregator adds a given subnet outside its span."""
    return beta ** per_vote * (1 - reach * (1 - beta)) ** (aggregators - per_vote)


def sampled(beta, subnets, aligned, count, slots=SLOTS_SAMPLED):
    """On random slots: the share of votes without an honest aggregator, the share of slots that lose votes, and the
    share of slots that lose 1/16 of their votes or more."""
    rng = random.Random(SEED)
    missing = hit = big = 0
    for _ in range(slots):
        spans = spans_of(rng, subnets, aligned)
        proven = 0
        for cover in covers_of(spans, additions(rng, spans, subnets, count)):
            if rng.random() >= beta:
                proven |= cover
        empty = subnets - popcount(proven)
        missing += empty
        hit += empty > 0
        big += GROUPS * empty >= subnets
    return missing / slots / subnets, hit / slots, big / slots


def mean_proofs_sent(subnets, aligned, beta=0.0, down=0, slots=SLOTS_SAMPLED):
    """Proofs sent per slot when a cut's aggregators take one turn together and skip a proof whose subnets earlier
    turns cover, if each aggregator is faulty with probability beta and `down` of the first turn fail."""
    rng = random.Random(SEED)
    total = 0
    for _ in range(slots):
        spans = spans_of(rng, subnets, aligned)
        faulty = {aggregator for aggregator in range(len(spans)) if rng.random() < beta} | set(range(down))
        total += proofs_sent(spans, faulty)
    return total / slots


def proving(signatures):
    """Fastest and slowest of leanVM's four benchmark machines, and how many of them stay within the spec's window."""
    times = [signatures * seconds / 1400 for seconds in PROVE_1400_S.values()]
    return min(times), max(times), sum(t <= PROVING_WINDOW_S for t in times)


# --- Chosen faults -------------------------------------------------------------------

def most_emptied(covers, subnets, floods, rng, effort=1):
    """Most subnets that `floods` flooded aggregators leave without a prover, by the attack found: the aggregators left
    standing that prove the fewest subnets between them."""
    left = len(covers) - floods
    if left <= 0:
        return subnets
    return subnets - cheapest_attack(covers, left, rng, steps=effort * SWAPS_PER_SUBNET * left)


def floods_to_empty(covers, subnets, m, rng, effort=1, try_all=TRY_ALL):
    """Fewest aggregators to flood so that m subnets have no prover left. Exact if every set of m subnets can be
    tried. Otherwise an attack found: by the search over sets of subnets, and then, unless m is small, by the search
    over sets of survivors with one flood fewer at a time, for as long as one of two tries succeeds. `effort`
    multiplies the length of every search."""
    provers = provers_of(covers, subnets)
    if comb(subnets, m) <= try_all:
        return brute_force(provers, m)
    floods = cheapest_attack(provers, m, rng, steps=effort * SWAPS_PER_SUBNET * m)
    if 8 * m > subnets:
        while floods > 1 and any(most_emptied(covers, subnets, floods - 1, rng, effort) >= m for _ in range(2)):
            floods -= 1
    return floods


def check_search(subnets=20, groups=5, draws=10):
    """Cases in which the search finds the exact number of floods that halt finality, on woven layouts small enough
    to try every set of subnets: 20 aggregators on 4 of 20 subnets each, with 0, 1, 2 and 4 subnets added."""
    rng = random.Random(SEED)
    same = cases = 0
    for count in (0, 1, 2, 4):
        for _ in range(draws):
            spans = spans_of(rng, subnets, groups=groups)
            covers = covers_of(spans, additions(rng, spans, subnets, count))
            exact = brute_force(provers_of(covers, subnets), third(subnets))
            found = floods_to_empty(covers, subnets, third(subnets), rng, try_all=0)
            assert found >= exact
            same += found == exact
            cases += 1
    return same, cases


def emptied_curve(covers, subnets, start, floor, rng):
    """most_emptied for every number of floods from `start`, which is known to empty `floor` subnets, to all the
    aggregators. Never decreasing."""
    curve, best = {}, floor
    for floods in range(start, len(covers) + 1):
        best = max(best, most_emptied(covers, subnets, floods, rng))
        curve[floods] = best
    return curve


def floods_unpredictable(curve, subnets, aggregators, reach):
    """Fewest floods at once that halt finality in expectation, if every aggregator left standing adds subnets that
    the attacker cannot predict: a given subnet outside its span with probability `reach`. `curve` is the emptied_curve
    of the assigned spans. An emptied subnet stays lost only if nobody left standing added it."""
    for floods in sorted(curve):
        if curve[floods] * (1 - reach) ** (aggregators - floods) >= need(subnets):
            return floods
    return aggregators


def chosen_faults(subnets, aligned, slots=SLOTS_SEARCHED):
    """Per level of voluntary additions (0 first): floods to lose 1/16 of a slot's votes if the attacker knows the
    additions, floods at once to halt finality if it knows them, and the same if it cannot predict them. Means over
    random slots. A level whose additions are no whole number of subnets is left out."""
    rng = random.Random(SEED)
    span = subnets // GROUPS
    levels = [0.0] + [extra for extra in EXTRAS if extra * span == int(extra * span)]
    found = {extra: ([], [], []) for extra in levels}
    for _ in range(slots):
        spans = spans_of(rng, subnets, aligned)
        assigned = covers_of(spans)
        halt = floods_to_empty(assigned, subnets, third(subnets), rng)
        curve = emptied_curve(assigned, subnets, halt, third(subnets), rng)
        for extra in levels:
            count = int(extra * span)
            covers = covers_of(spans, additions(rng, spans, subnets, count))
            sixteenth, known, blind = found[extra]
            sixteenth.append(floods_to_empty(covers, subnets, subnets // GROUPS, rng))
            known.append(floods_to_empty(covers, subnets, third(subnets), rng) if count else halt)
            blind.append(floods_unpredictable(curve, subnets, len(spans), count / (subnets - span)))
    return {extra: tuple(mean(values) for values in found[extra]) + (min(found[extra][1]), max(found[extra][1]))
            for extra in levels}


def flood_curve(subnets, aligned, floods, slots=SLOTS_SEARCHED):
    """Share of a slot's votes lost when `floods` of its aggregators are flooded, without additions: the most that
    either search finds at each number of floods, mean over random slots. The search over sets of subnets covers up
    to 24 emptied subnets, and the search over sets of survivors every number of floods from a quarter of the
    aggregators."""
    rng = random.Random(SEED)
    sizes = range(1, min(subnets, 24) + 1)
    shares = {f: [] for f in floods}
    for _ in range(slots):
        covers = covers_of(spans_of(rng, subnets, aligned))
        provers = provers_of(covers, subnets)
        cost = {m: brute_force(provers, m) if comb(subnets, m) <= TRY_ALL else cheapest_attack(provers, m, rng)
                for m in sizes}
        best = 0
        for f in sorted(floods):
            by_subnets = max((m for m in sizes if cost[m] <= f), default=0)
            by_survivors = most_emptied(covers, subnets, f, rng) if 4 * f >= len(covers) else 0
            best = max(best, by_subnets, by_survivors)
            shares[f].append(best / subnets)
    return {f: mean(values) for f, values in shares.items()}


def halting_floods(subnets, cuts=CUTS, groups=GROUPS, aligned=False, effort=1, slots=SLOTS_SEARCHED):
    """Per random slot, the floods at once that halt finality, without additions. Layouts and searches draw from
    separate generators, so that a longer search sees the same slots."""
    layouts, search = random.Random(SEED), random.Random(SEED + 1)
    return [floods_to_empty(covers_of(spans_of(layouts, subnets, aligned, cuts, groups)), subnets, third(subnets),
                            search, effort) for _ in range(slots)]


def fewer(label, subnets, cuts, groups, aligned=False):
    """One row for a layout with cuts * groups aggregators: what it assumes and what it takes to halt finality."""
    aggregators = cuts * groups
    at_once = halting_floods(subnets, cuts, groups, aligned)
    signatures = V / SLOTS_PER_EPOCH / groups
    fastest, slowest, _ = proving(signatures)
    whole_slots = -(-(subnets * SLOTS_PER_EPOCH // 3 + 1) // subnets)

    def loss(beta):
        return lost(beta, 0.0, cuts, aggregators)

    return (f"  {label:40s}{aggregators:>12d}{cuts:>10d}{signatures:>12,.0f}{f'{fastest:.1f}-{slowest:.1f} s':>13s}"
            f"{one_in(loss(1 / 3)):>12s}{solve(loss, 1e-4):>10.1%}{finality_halt(loss):>10.1%}"
            f"{mean(at_once):>10.1f}{f'{min(at_once)}-{max(at_once)}':>8s}{whole_slots * aggregators:>10,d}")


def grid_layouts():
    """The script of the note on dispersed aggregator assignment, for its grid layouts and its bounds."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pq-aggregation" / "dispersed-assignment" / "sim"))
    try:
        import dispersal
    except ImportError:
        return None
    return dispersal


def main():
    per_slot = V // SLOTS_PER_EPOCH
    third_faulty = 1 / 3
    aggregators = CUTS * GROUPS
    assigned = per_slot / GROUPS

    print(f"V = {V:,}: {per_slot:,} votes per slot; {aggregators} aggregators, each assigned {assigned:,.1f} signatures;"
          f" {CUTS} assigned aggregators per vote")
    print(f"  {'':22s}{'subnets x votes':>18s}{'subnets per aggregator':>24s}{'smallest addition':>36s}")
    for label, subnets, _ in SETTINGS:
        span = subnets // GROUPS
        fastest, slowest, within = proving(assigned * (1 + 1 / span))
        print(f"  {label:22s}{subnets:>8d} x {per_slot / subnets:7,.1f}{span:>24d}"
              f"{f'1 subnet = {1 / span:.2%} more, {fastest:.1f}-{slowest:.1f} s':>36s}")
    fastest, slowest, within = proving(assigned)
    print(f"  proving the assigned signatures: {fastest:.2f}-{slowest:.2f} s on leanVM's benchmark machines;"
          f" the spec allows {PROVING_WINDOW_S} s")

    print("\nRandom faults: each aggregator is faulty with probability beta. The same in every layout, since an addition"
          " of a share e reaches a given other subnet with probability e / 15")
    betas = (0.1, 0.2, third_faulty, 0.5)
    print(f"  {'additions':>10s}{'signatures':>12s}{'proving':>14s}{'machines in 2.4 s':>19s}{'aggregators per vote':>22s}"
          + "".join(f"{f'beta = {beta:.0%}':>16s}" for beta in betas) + f"{'99.99 % get in up to':>22s}{'withholding halts at':>22s}")
    for extra in (0.0,) + EXTRAS:
        reach = extra / (GROUPS - 1)
        fastest, slowest, within = proving(assigned * (1 + extra))

        def loss(beta):
            return lost(beta, reach)

        print(f"  {extra:>10.0%}{assigned * (1 + extra):>12,.0f}{f'{fastest:.1f}-{slowest:.1f} s':>14s}{within:>19d}"
              f"{CUTS + (aggregators - CUTS) * reach:>22.1f}" + "".join(f"{one_in(loss(beta)):>16s}" for beta in betas)
              + f"{solve(loss, 1e-4):>22.1%}{finality_halt(loss):>22.1%}")
    checks = []
    for label, subnets, aligned in SETTINGS:
        span = subnets // GROUPS
        for extra in EXTRAS:
            if extra * span == int(extra * span):
                count = int(extra * span)
                checks.append(f"{label} +{extra:.0%}: {sampled(0.6, subnets, aligned, count, 1_500)[0]:.4f}"
                              f" / {lost(0.6, count / (subnets - span)):.4f}")
    print("  check at beta = 0.6, sampled against the formula: " + "; ".join(checks))

    print(f"\nRandom faults without additions, at beta = 1/3 (sampled; a proof is {PROOF_KIB} KiB)")
    print(f"  {'':22s}{'votes lost':>12s}{'slots that lose votes':>23s}{'slots that lose 1/16 or more':>30s}"
          f"{'proofs sent: nothing fails':>28s}{'one of the first 16 fails':>27s}{'a third faulty':>26s}")
    for label, subnets, aligned in SETTINGS:
        share, hit, big = sampled(third_faulty, subnets, aligned, 0)
        sent = [mean_proofs_sent(subnets, aligned), mean_proofs_sent(subnets, aligned, down=1),
                mean_proofs_sent(subnets, aligned, third_faulty)]
        print(f"  {label:22s}{share:>12.2%}{hit:>23.1%}{big:>30.2%}{sent[0]:>28.1f}{sent[1]:>27.1f}"
              f"{f'{sent[2]:.1f} = {sent[2] * PROOF_KIB / 1024:.1f} MiB':>26s}")
    print(f"  check, aligned: a vote is lost with probability beta^4 = {lost(third_faulty):.2%}, and a slot loses votes with"
          f" probability 1 - (1 - beta^4)^16 = {1 - (1 - lost(third_faulty)) ** GROUPS:.1%}, always 1/16 of them or more;"
          f" all {aggregators} proofs are {aggregators * PROOF_KIB / 1024:.1f} MiB")

    print(f"\nChosen faults: aggregators of a slot to flood (mean of {SLOTS_SEARCHED} slots; attacks found, exact for 16 subnets)")
    same, cases = check_search()
    print(f"  the search finds the exact number that halts finality in {same} of {cases} small cases"
          " (20 aggregators on 4 of 20 subnets each, with 0 to 4 subnets added)")
    print(f"  {'':22s}{'additions':>10s}{'1/16 of a slot, known':>23s}{'halt finality at once, known':>30s}{'range':>8s}"
          f"{'if it cannot predict them':>27s}")
    for label, subnets, aligned in SETTINGS:
        for extra, (sixteenth, known, blind, low, high) in chosen_faults(subnets, aligned).items():
            print(f"  {label:22s}{extra:>10.0%}{sixteenth:>23.1f}{known:>30.1f}{f'{low}-{high}':>8s}{blind:>27.1f}")
    print(f"  all {aggregators} of a slot silence it in every layout, whatever is added:"
          f" {aggregators * -(-(16 * SLOTS_PER_EPOCH // 3 + 1) // 16)} floods per epoch halt finality")
    for label, subnets, aligned in SETTINGS[1:]:
        short, long = halting_floods(subnets), halting_floods(subnets, effort=LONGER)
        print(f"  {label}, halt finality at once, on the same {SLOTS_SEARCHED} slots: {mean(short):.1f} by this search and"
              f" {mean(long):.1f} by one {LONGER} times as long, which finds fewer in"
              f" {sum(b < a for a, b in zip(short, long))} slots and more in {sum(b > a for a, b in zip(short, long))}")

    print("\nShare of a slot's votes lost when f of its 64 aggregators are flooded, without additions")
    floods = tuple(range(4, aggregators, 4))
    print(f"  {'f':>22s}" + "".join(f"{f:>7d}" for f in floods) + f"{aggregators:>7d}")
    for label, subnets, aligned in SETTINGS:
        curve = flood_curve(subnets, aligned, floods)
        print(f"  {label:22s}" + "".join(f"{curve[f]:>7.1%}" for f in floods) + f"{1:>7.0%}")

    print("\nFewer aggregators, without additions")
    print(f"  {'':40s}{'aggregators':>12s}{'per vote':>10s}{'signatures':>12s}{'proving':>13s}{'lost at 1/3':>12s}"
          f"{'99.99 %':>10s}{'withhold':>10s}{'at once':>10s}{'range':>8s}{'per epoch':>10s}")
    for row in (("pq spec: aligned, 16 subnets", 16, 4, 16, True), ("64 woven, 64 subnets", 64, 4, 16, False),
                ("64 woven, 256 subnets", 256, 4, 16, False), ("48 aligned, 16 subnets", 16, 3, 16, True),
                ("48 woven, 64 subnets", 64, 3, 16, False), ("48 woven, 256 subnets", 256, 3, 16, False),
                ("32 woven, 64 subnets, 8 subnets each", 64, 4, 8, False),
                ("32 woven, 256 subnets, 32 subnets each", 256, 4, 8, False),
                ("32 woven, 64 subnets, 2 per vote", 64, 2, 16, False),
                ("32 woven, 256 subnets, 2 per vote", 256, 2, 16, False)):
        print(fewer(*row))
    print("  per epoch: floods that halt finality for an attacker that reaches every aggregator of a slot")

    dispersal = grid_layouts()
    if dispersal:
        print("\nWoven along a grid, and bounds: layouts and bounds of ../../pq-aggregation/dispersed-assignment/sim/dispersal.py")
        rng = random.Random(SEED)
        for label, subnets, spans, known in (
                ("64 subnets, the lines of 4 directions of a 4 x 4 x 4 grid", 64, dispersal.cube_layers(4), "exact there: 37"),
                ("64 subnets, the lines of 3 directions of that grid, 48 aggregators", 64, dispersal.cube_layers(3),
                 "exact there: 25"),
                ("256 subnets, the lines of 4 slopes of a 16 x 16 plane", 256, dispersal.rs_net(16, 16, 4),
                 f"at least {dispersal.net_guarantee(16, 4, third(256))} there, by Tanner's bound")):
            shared = max(len(set(a) & set(b)) for i, a in enumerate(spans) for b in spans[:i])
            found = floods_to_empty(covers_of(spans), subnets, third(subnets), rng, 2 * LONGER)
            print(f"  {label}: two aggregators share at most {shared} subnet; attack found at {found}; {known}")
        for subnets in (64, 256):
            span = subnets // GROUPS
            print(f"  {subnets} subnets, cuts drawn at random: at least"
                  f" {dispersal.layers_guarantee(subnets, span, CUTS, third(subnets), 1e-9)} for all but one draw in 10^9;"
                  f" no layout of {aggregators} aggregators with {CUTS} per vote takes more than"
                  f" {dispersal.ceiling_t(subnets, span, CUTS, third(subnets))}")


if __name__ == "__main__":
    main()
