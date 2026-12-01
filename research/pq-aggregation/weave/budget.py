"""Shape, load and resilience arithmetic for Weave: draft-v0.md, and the figures README.md takes from it.

Stdlib only:  python3 budget.py   (a few seconds)

Every input is a parameter below, with its source. Nothing is simulated. Bytes are one copy of
each message. Times are sums of benchmark figures and of the budgets the draft sets. Resilience
counts roles per slot, one role per machine, against an adversary that knows who holds them.
"""
import itertools
import math
from fractions import Fraction

KIB, MIB = 1024, 1024 * 1024

# ---- the reference spec's shape: ethlabs-org/consensus-specs, pq-dc at 474a3a4 (specs/README.md)
V = 800_000                     # active validators, this repo's example
SLOTS_PER_ROUND = 8
COMMITTEES_PER_ROUND = 2_048    # ATTESTATION_COMMITTEES_PER_ROUND
SUBNETS = 16                    # ATTESTATION_SUBNET_COUNT_PQ
MAX_ATTESTATIONS = 16           # MAX_ATTESTATIONS_PQ, places per block
MAX_HEAD_VOTES = 8              # head vote aggregates per block
MAX_VALIDATORS_PER_AGGREGATE = 131_072   # counted over all members of an attestation's committees
SLOT = 12.0                     # seconds
VOTE_AT = 0.5 * SLOT            # SUPPORT_CUTOFF_BPS = 5000: a vote is made "at or after the support cutoff"
XMSS_SIGNATURE = 2_404          # XMSS_SIGNATURE_SIZE
# SingleAttestation: committee_index, attester_index, data (target, timeout, finality), signature, round
SINGLE_ATTESTATION = 8 + 8 + ((8 + 32) + 1 + (8 + 32)) + XMSS_SIGNATURE + 8

# ---- leanVM: benchmarks.json measured at be190e9, read at 20a75c1 on 2026-11-25 (as ../blob-propagation/arith.py)
BENCH_SIGNATURES = 1_400
LEAF_PROOF = 204 * KIB          # one proof of 1,400 signatures
MERGED_PROOF = 280 * KIB        # recursion 16 -> 1
PROVE = (0.695, 1.267)          # s for 1,400 signatures: fastest and slowest of four benchmark machines
MERGE = (0.648, 1.273)          # s for 16 -> 1, same machines
FANIN = 16                      # children of one merge
# a staking machine that its owner calls top of the line (discord F28 in ../background/eth-rnd-discord.md)
PROVE_STAKER = (1.8, 3.6)
MERGE_STAKER = (2.2, 4.0)
VERIFY = (0.010, 0.021)         # s to verify one proof (discord F22)

# ---- the draft's parameters
D = 4                           # committees in a unit: one leaf proof, the load of a pq aggregator
K = 4                           # leaf aggregators per unit, one per tier
DM = 4                          # subnets per merger, so that DM * (units per subnet) = FANIN
MERGERS = 16                    # per slot: 4 tiers of 4
# leaf tiers collect and prove as the pq spec's four aggregators do (specs 23 in ../background/consensus-specs.md)
COLLECT = (1.8, 2.4, 3.0, 3.6)  # s after the vote
PROVE_BUDGET = 2.4              # s
# merger tiers: the draft's own budget, not measured
HANDOVER = 1.0                  # s for the last leaf proofs to reach the mergers
MERGER_STEP = 1.2               # s between two merger tiers
MERGE_BUDGET = 2.4              # s
PROPOSER_NEEDS = 1.5            # s before its slot, to verify and merge

# ---- the two baselines (Yann, 2026-11-30), both with Gasper's 32 slots per epoch
GASPER_SLOTS = 32
B0_SUBNETS, B0_PER_COMMITTEE = 64, 16   # baseline 0, the current BLS aggregator protocol: a lottery that targets 16
B1_SUBNETS, B1_PER_COMMITTEE = 16, 4    # baseline 1, PQ Gasper: the pq spec's 4 aggregators on each of 16 subnets
B1_CUT = 64                             # baseline 1's votes cut into 64 subnets, with an aggregator on 4 of them


def mbit(nbytes):
    """Megabits per second when nbytes arrive evenly over one slot."""
    return nbytes * 8 / SLOT / 1e6


def merges(children):
    """(merges, levels) to bring `children` proofs down to one with FANIN children per merge."""
    count = levels = 0
    while children > 1:
        children = math.ceil(children / FANIN)
        count += children
        levels += 1
    return count, levels


# ---- resilience: the example of the formal note, 16 units and 16 roles, 4 roles per unit and 4 units per role
GF4 = [[0, 0, 0, 0], [0, 1, 2, 3], [0, 2, 3, 1], [0, 3, 1, 2]]


def redundant_cover(role):
    """Four groups of four units; the four roles of a group cover the same units."""
    return {u for u in range(16) if u // 4 == role // 4}


def grid_cover(role):
    """Role 4c + b covers a line of the c-th parallel class of the 4 x 4 grid (properties/formal/scripts/check_example.py)."""
    c, b = divmod(role, 4)
    line = set()
    for u in range(16):
        x, y = divmod(u, 4)
        if (x == b) if c == 3 else (y == (GF4[c][x] ^ b)):
            line.add(u)
    return line


def tolerance_of(covers):
    """tol[l]: the fewest silenced roles that leave at least l of the 16 units without a role, by enumeration.
    `covers` lists the set of units of each role, for up to about 16 roles."""
    roles = len(covers)
    needs = [0] * 16                      # for each unit, the bitmask of the roles that cover it
    for role, cover in enumerate(covers):
        for unit in cover:
            needs[unit] |= 1 << role
    most = [0] * (roles + 1)              # most[f]: most units lost with f silenced roles
    for mask in range(1 << roles):
        lost = sum(1 for unit in range(16) if needs[unit] & mask == needs[unit])
        f = bin(mask).count("1")
        if lost > most[f]:
            most[f] = lost
    for f in range(1, roles + 1):
        most[f] = max(most[f], most[f - 1])
    return [min(f for f in range(roles + 1) if most[f] >= l) for l in range(17)]


def tolerance(cover):
    """tolerance_of() for the example's 16 roles, given as a function from a role to its units."""
    return tolerance_of([cover(role) for role in range(16)])


def expected_loss_floor(aggregators, subnets, per_aggregator, silenced):
    """The least, over every way to put `aggregators` on at most `per_aggregator` of `subnets` subnets each, of the
    expected number of subnets left without an aggregator when `silenced` of them, picked at random, are silenced.
    So under any assignment some set of `silenced` aggregators leaves at least this many subnets without one.
    A subnet with r aggregators loses them all with probability C(A - r, f - r) / C(A, f). One more aggregator
    multiplies that by (f - r) / (A - r), which is below 1 and falls with r, so the probability falls with r and
    by less at every step. The sum over the subnets is then least when every aggregator has its full number of
    subnets and the subnets' counts differ by at most one."""
    low, extra = divmod(aggregators * per_aggregator, subnets)

    def lost(r):
        if r > silenced:
            return Fraction(0)
        return Fraction(math.comb(aggregators - r, silenced - r), math.comb(aggregators, silenced))

    return (subnets - extra) * lost(low) + extra * lost(low + 1)


def across(tol, copies, need):
    """Fewest silenced roles to lose at least `need` units over `copies` independent copies of a layout."""
    best = [0] + [math.inf] * need
    for _ in range(copies):
        nxt = list(best)
        for have in range(need + 1):
            if best[have] == math.inf:
                continue
            for l in range(1, 17):
                to = min(need, have + l)
                nxt[to] = min(nxt[to], best[have] + tol[l])
        best = nxt
    return best[need]


def more_than_a_third(units):
    return units // 3 + 1


def tolerance_with_places(cover, at_most):
    """As tolerance(), when a block has room for `at_most` of the 16 roles' proofs and its proposer takes the best."""
    sets = []
    for role in range(16):
        bits = 0
        for unit in cover(role):
            bits |= 1 << unit
        sets.append(bits)
    best = [0] * (1 << 16)                # best[mask]: most units a block can hold when the roles in mask are silent

    def rec(start, chosen, roles, covered):
        if chosen:
            free = ~roles & 0xFFFF        # every set of silenced roles that spares the chosen ones
            sub = free
            units = bin(covered).count("1")
            while True:
                if units > best[sub]:
                    best[sub] = units
                if sub == 0:
                    break
                sub = (sub - 1) & free
        if chosen == at_most:
            return
        for role in range(start, 16):
            rec(role + 1, chosen + 1, roles | 1 << role, covered | sets[role])

    rec(0, 0, 0, 0)
    most = [0] * 17
    for mask in range(1 << 16):
        f = bin(mask).count("1")
        most[f] = max(most[f], 16 - best[mask])
    for f in range(1, 17):
        most[f] = max(most[f], most[f - 1])
    return [min(f for f in range(17) if most[f] >= l) for l in range(17)]


def rising_runs(indices):
    """Pieces that a list of committee indices falls into when every piece has to rise."""
    return 1 + sum(1 for a, b in zip(indices, indices[1:]) if b < a)


def places(proofs):
    """Fewest attestations that can hold the given proofs of one vote value and round under the reference spec's
    proof functions. A proof is the list of committee indices whose statements it proves, in the proof's order.
    A block's proof is its proofs' lists one after another (stark_merge_proofs), and an attestation's statements
    go by rising committee index (get_attestation_statements), so the count is the number of rising runs in the
    best order of the proofs.
    - Proofs that each rise: the best order is known. It needs as many runs as the largest number of proofs whose
      index ranges share an index (an interval graph: no fewer can do, and first fit by lowest index reaches it).
    - Otherwise: every order of the proofs is tried, which is why at most 8 are taken."""
    if all(rising_runs(proof) == 1 for proof in proofs):
        ranges = [(proof[0], proof[-1]) for proof in proofs]
        return max(sum(1 for lo, hi in ranges if lo <= start <= hi) for start, _ in ranges)
    assert len(proofs) <= 8
    return min(rising_runs([index for proof in order for index in proof]) for order in itertools.permutations(proofs))


def slot_proofs(subnet_of, per_slot, size, quarters=None):
    """One slot's proofs as lists of committee indices. Leaf proofs hold `size` committees that follow one another
    on a subnet. With `quarters` (sets of subnets), the merged proof of each quarter instead: its leaves subnet by
    subnet, each subnet's by rising index. A merger gains nothing from another order of its leaves:
    - places() of the leaves alone is a floor for whatever is merged from them, and this order reaches it under
      the spec's subnets, and for rows when a subnet's committees are next to one another;
    - for the other tiers in that case, every quarter has a subnet in each row of the grid, so each merged proof
      holds indices from all four row ranges (0-63, 64-127, 128-191, 192-255), and four lists that each hold an
      index from every range cannot be put end to end in fewer than four rising runs, whatever their inner order."""
    on = {}
    for committee in range(per_slot):
        on.setdefault(subnet_of(committee), []).append(committee)
    if quarters is None:
        return [on[subnet][at:at + size] for subnet in sorted(on) for at in range(0, len(on[subnet]), size)]
    return [[committee for subnet in sorted(quarter) for committee in on[subnet]] for quarter in quarters]


def main():
    per_slot = COMMITTEES_PER_ROUND // SLOTS_PER_ROUND
    per_subnet = per_slot // SUBNETS
    committee = V / COMMITTEES_PER_ROUND
    units_per_subnet = per_subnet // D
    units = per_slot // D
    leaf_signatures = D * committee
    assert DM * units_per_subnet == FANIN and MERGERS % (SUBNETS // DM) == 0

    print(f"# Shape at {V:,} validators")
    print(f"committees: {per_slot} per slot, {per_subnet} per subnet and slot, of {committee:.0f} validators")
    print(f"votes: {V // SLOTS_PER_ROUND:,} per slot, {V // SLOTS_PER_ROUND // SUBNETS:,} per subnet and slot")
    print(f"a unit is {D} committees of one subnet: {math.floor(leaf_signatures + 0.5):,} signatures; "
          f"{units_per_subnet} units per subnet, {units} per slot")
    print(f"roles per slot: {units * K} leaf aggregators ({K} per unit, {per_subnet // D * K} per subnet), {MERGERS} mergers "
          f"({MERGERS * DM // SUBNETS} per subnet)")
    print(f"one quarter of a slot, {DM} subnets: {DM * per_subnet} committees, {DM * per_subnet * committee:,.0f} validators")

    print("\n# Bytes per slot, one copy of each message")
    votes = V // SLOTS_PER_ROUND // SUBNETS * SINGLE_ATTESTATION
    topic_good, topic_worst = units_per_subnet * LEAF_PROOF, units_per_subnet * K * LEAF_PROOF
    quarters = SUBNETS // DM
    global_good, global_worst = quarters * MERGED_PROOF, MERGERS * MERGED_PROOF
    print(f"a vote on the wire: {SINGLE_ATTESTATION:,} B")
    rows = [
        ("votes of one subnet", votes, votes),
        ("leaf proofs of one subnet", topic_good, topic_worst),
        ("merged proofs, global topic", global_good, global_worst),
    ]
    for name, good, worst in rows:
        print(f"{name}: {good / MIB:.1f} MiB ({mbit(good):.1f} Mbit/s), at most {worst / MIB:.1f} MiB ({mbit(worst):.1f} Mbit/s)")
    print("by kind of node, without and with every role publishing:")
    kinds = [
        ("every node: the global topic", global_good, global_worst),
        ("node on one vote subnet, with its leaf proofs", votes + topic_good, votes + topic_worst),
        (f"merger: leaf proofs of {DM} subnets, global topic", DM * topic_good + global_good, DM * topic_worst + global_worst),
        ("proposer that follows all 16 leaf-proof topics", SUBNETS * topic_good + global_good, SUBNETS * topic_worst + global_worst),
    ]
    for name, good, worst in kinds:
        print(f"  {name}: {good / MIB:.1f} MiB ({mbit(good):.1f} Mbit/s), at most {worst / MIB:.1f} MiB ({mbit(worst):.1f} Mbit/s)")
    print(f"leaf proofs per slot: {units} to {units * K}, {units * LEAF_PROOF / MIB:.1f} to {units * K * LEAF_PROOF / MIB:.1f} MiB over all subnets")
    print(f"on one subnet the votes are {votes / topic_good:.0f} times the leaf proofs")
    print(f"bits of one slot's attestation in a block: {V // SLOTS_PER_ROUND / 8 / KIB:.1f} KiB")

    print(f"\n# Places in a block: attestations that one slot's votes of one vote value need; a block has {MAX_ATTESTATIONS}")
    tiers = [("rows", 3), ("columns", 0), ("diagonals", 1), ("the other diagonals", 2)]   # parallel classes of grid_cover
    maps = [
        (f"subnet = index mod {SUBNETS}, as the spec has it", lambda committee: committee % SUBNETS),
        (f"subnet = index // {per_subnet}, a subnet's committees next to one another", lambda committee: committee // per_subnet % SUBNETS),
    ]
    for name, subnet_of in maps:
        leaves = places(slot_proofs(subnet_of, per_slot, D))
        merged = [places(slot_proofs(subnet_of, per_slot, D, [grid_cover(4 * c + b) for b in range(4)])) for _, c in tiers]
        print(f"the spec's merge, {name}: {leaves} for the {units} leaf proofs; for the four merged proofs of a tier: "
              + ", ".join(f"{count} ({tier})" for (tier, _), count in zip(tiers, merged)))
        single = places(slot_proofs(subnet_of, per_slot, 1))
        print(f"  for comparison, proofs of one committee each: {single}, from {per_slot} proofs")
    print(f"a merge that unites, as leanVM's: {math.ceil(per_slot * committee / MAX_VALIDATORS_PER_AGGREGATE)} for any of them, "
          f"because one slot's committees have {per_slot * committee:,.0f} members and an attestation holds {MAX_VALIDATORS_PER_AGGREGATE:,}")

    print("\n# Proving")
    scale = leaf_signatures / BENCH_SIGNATURES
    print(f"a leaf of {math.floor(leaf_signatures + 0.5):,} signatures, scaled from {BENCH_SIGNATURES:,}: "
          f"{PROVE[0] * scale:.2f} to {PROVE[1] * scale:.2f} s on the benchmark machines, "
          f"{PROVE_STAKER[0] * scale:.1f} to {PROVE_STAKER[1] * scale:.1f} s on the staking machine")
    print(f"a merge of {FANIN}: {MERGE[0]:.2f} to {MERGE[1]:.2f} s, and {MERGE_STAKER[0]:.1f} to {MERGE_STAKER[1]:.1f} s")
    for name, children in (
        (f"the proposer through mergers, {quarters} quarters and {MAX_HEAD_VOTES} head vote aggregates", quarters + MAX_HEAD_VOTES),
        (f"the proposer through mergers, all {MERGERS} merged proofs", MERGERS + MAX_HEAD_VOTES),
        (f"the proposer from the leaf-proof topics, {units} leaves", units + MAX_HEAD_VOTES),
        (f"the proposer from the leaf-proof topics, all {units * K} leaves when every tier publishes", units * K + MAX_HEAD_VOTES),
    ):
        count, levels = merges(children)
        print(f"{name}: {children} proofs, {count} merge(s) in {levels} level(s)")
    print(f"verifying: {VERIFY[0] * 1000:.0f} to {VERIFY[1] * 1000:.0f} ms per proof; a node on one leaf-proof topic verifies "
          f"{units_per_subnet} to {units_per_subnet * K} per slot, every node {quarters} to {MERGERS} merged proofs")
    # a merger that unites every leaf it holds (Yann, 2026-11-30: "merge everything that can be merged").
    # leanVM runs one aggregation at a time (crates/aggregation/src/node.rs at 0884f60), so its merges add up.
    # The last merge has fewer than FANIN children and is counted at the time of a full one.
    merger_units = units_per_subnet * DM
    all_merges, all_levels = merges(merger_units * K)
    print(f"a merger that unites every leaf: {merger_units} proofs when one leaf per unit is out and {merger_units * K} when all {K} tiers are, "
          f"so 1 to {all_merges} merge(s), in {all_levels} level(s) at most, one after another")
    print(f"  all {all_merges} merges: {all_merges * MERGE[0]:.1f} to {all_merges * MERGE[1]:.1f} s on the benchmark machines, "
          f"{all_merges * MERGE_STAKER[0]:.1f} to {all_merges * MERGE_STAKER[1]:.1f} s on the staking machine")
    # the lever that Yann's rule of 2026-11-25 rules out: a leaf that proves more than an aggregator of the pq spec
    subnet_scale = per_subnet * committee / BENCH_SIGNATURES
    print(f"a leaf of a whole subnet, {per_subnet * committee:,.0f} signatures, scaled from {BENCH_SIGNATURES:,}: "
          f"{PROVE[0] * subnet_scale:.1f} to {PROVE[1] * subnet_scale:.1f} s on the benchmark machines, "
          f"{PROVE_STAKER[0] * subnet_scale:.1f} to {PROVE_STAKER[1] * subnet_scale:.1f} s on the staking machine")
    # a backlog after missed blocks: quarters of several slots, one vote value and one round, with a merge that unites
    per_place = int(MAX_VALIDATORS_PER_AGGREGATE // committee) // (DM * per_subnet)
    for slots in (2, 5):
        count, levels = merges(slots * quarters + MAX_HEAD_VOTES)
        print(f"a backlog of {slots} slots, with a merge that unites: {slots * quarters} quarters in {math.ceil(slots * quarters / per_place)} places "
              f"({per_place} quarters fit one place of {MAX_VALIDATORS_PER_AGGREGATE:,} validators), "
              f"{slots * quarters + MAX_HEAD_VOTES} proofs, {count} merge(s) in {levels} level(s)")

    print("\n# Timeline of the votes of slot i, in seconds from its start")
    print(f"{VOTE_AT:.1f}  voters sign")
    cut = [VOTE_AT + c for c in COLLECT]
    out = [c + PROVE_BUDGET for c in cut]
    print("leaf tiers stop collecting at " + ", ".join(f"{t:.1f}" for t in cut) + " and publish by " + ", ".join(f"{t:.1f}" for t in out))
    start = [out[-1] + HANDOVER + MERGER_STEP * j for j in range(MERGERS // quarters)]
    done = [s + MERGE_BUDGET for s in start]
    print("merger tiers start at " + ", ".join(f"{t:.1f}" for t in start) + " and publish by " + ", ".join(f"{t:.1f}" for t in done))
    print(f"a proposer needs the proofs {PROPOSER_NEEDS:.1f} s before its slot, to verify and merge them")
    for later in (1, 2, 3):
        block = later * SLOT
        leaves = sum(1 for t in out if t <= block - PROPOSER_NEEDS)
        tiers = sum(1 for t in done if t <= block - PROPOSER_NEEDS)
        print(f"block of slot i+{later} at {block:.1f}: its proposer has to hold the proofs by {block - PROPOSER_NEEDS:.1f}; "
              f"{leaves} of {len(out)} leaf tiers and {tiers} of {len(done)} merger tiers are out by then")
    print(f"from the vote to the last merged proof: {done[-1] - VOTE_AT:.1f} s; to the block of slot i+2: {2 * SLOT - VOTE_AT:.1f} s")
    late = [s + all_merges * MERGE[1] for s in start]
    print(f"with all {K} leaf tiers out and {all_merges} merges, a merger on the slowest benchmark machine publishes by "
          + ", ".join(f"{t:.1f}" for t in late)
          + f": {sum(1 for t in late if t <= 2 * SLOT - PROPOSER_NEEDS)} of {len(late)} tiers before the proposer of slot i+2 has to hold the proofs")
    slow = [(s + all_merges * MERGE_STAKER[0], s + all_merges * MERGE_STAKER[1]) for s in start]
    print(f"  on the staking machine the first tier publishes by {slow[0][0]:.1f} to {slow[0][1]:.1f} and the last by "
          f"{slow[-1][0]:.1f} to {slow[-1][1]:.1f}; the proposer of slot i+3 has to hold the proofs by {3 * SLOT - PROPOSER_NEEDS:.1f}")
    window = 2 * SLOT - PROPOSER_NEEDS - VOTE_AT
    spent = (COLLECT[-1], PROVE_BUDGET, HANDOVER, done[-1] - start[0])
    print(f"between the vote and the proposer of slot i+2: {window:.1f} s. Spent: {spent[0]:.1f} collecting, {spent[1]:.1f} proving, "
          f"{spent[2]:.1f} handing over, {spent[3]:.1f} for the merger tiers. Left: {window - sum(spent):.1f}")

    print("\n# Resilience: silenced roles per slot that leave more than a third of the slot's votes without a proof")
    red, grid = tolerance(redundant_cover), tolerance(grid_cover)
    print("fewest silenced roles to lose l of 16 units, l = 1..16")
    print("  same units in every tier:", red[1:])
    print("  grid tiers:              ", grid[1:])
    need_committees = more_than_a_third(per_slot)
    need_subnets = more_than_a_third(SUBNETS)
    print(f"more than a third: {need_committees} of {per_slot} committees, or {need_subnets} of {SUBNETS} subnets")
    # leaf level: every subnet is a copy of the example, with committees as units and K = 4 aggregators on each
    assert K == 4 and D == 4 and per_subnet == 16
    leaf_red, leaf_grid = across(red, SUBNETS, need_committees), across(grid, SUBNETS, need_committees)
    print(f"leaf level, {units * K} aggregators: {leaf_red} with the same units in every tier, {leaf_grid} with grid tiers inside a subnet")
    for mergers in (16, 32, 64):
        r = mergers // 16
        print(f"merge level, {mergers} mergers: {r * red[need_subnets]} with the same quarters in every tier, {r * grid[need_subnets]} with grid tiers; "
              f"every role publishing puts {mergers * MERGED_PROOF / MIB:.1f} MiB on the global topic")
    room = MAX_ATTESTATIONS // DM         # with the spec's merge and subnets a merged proof of DM subnets takes DM places
    print(f"merge level, 16 mergers, when a block has room for {room} merged proofs, as with the spec's merge and subnets: "
          f"{tolerance_with_places(redundant_cover, room)[need_subnets]} with the same quarters in every tier, "
          f"{tolerance_with_places(grid_cover, room)[need_subnets]} with grid tiers")
    # a mix of both levels, for a proposer that depends on the mergers
    for name, tol_m in (("same quarters", red), ("grid tiers", grid)):
        best = min(
            tol_m[m] + across(red, SUBNETS - m, max(0, need_committees - per_subnet * m))
            for m in range(0, need_subnets + 1)
        )
        print(f"both levels at once, {MERGERS} mergers with {name}: {best}")
    print(f"one chosen vote: its {K} leaf aggregators, or the {MERGERS * DM // SUBNETS} mergers of its subnet on the merged path")
    print(f"a third of stake holds all {K} aggregators of a unit with probability {100 * (1 / 3) ** K:.1f} %")
    per_subnet_mergers = MERGERS * DM // SUBNETS
    print(f"a third of stake holds all {K} aggregators of a unit, or all {per_subnet_mergers} mergers of its subnet, "
          f"with probability {100 * (1 - (1 - (1 / 3) ** K) * (1 - (1 / 3) ** per_subnet_mergers)):.1f} %")
    print(f"for comparison, the pq spec in PQ Gasper: {more_than_a_third(16) * 4} of 64 aggregators")
    for name, tol in (("the same quarters in every tier", red), ("grid tiers", grid)):
        spare = tol[need_subnets] - 1         # the most silenced mergers that cannot take a third off the merged path
        lost = max(l for l in range(17) if tol[l] <= spare)
        print(f"any {MERGERS - spare} of the {MERGERS} merged proofs hold at least {SUBNETS - lost} of the {SUBNETS} subnets with {name}")

    print("\n# The two baselines (Yann, 2026-11-30), per slot")
    gasper_votes = V // GASPER_SLOTS
    for name, subnets, per_committee in (
        ("baseline 0, the current BLS aggregator protocol", B0_SUBNETS, B0_PER_COMMITTEE),
        ("baseline 1, PQ Gasper", B1_SUBNETS, B1_PER_COMMITTEE),
    ):
        lost = more_than_a_third(subnets)
        print(f"{name}: {gasper_votes:,} votes on {subnets} subnets, a committee of {math.floor(gasper_votes / subnets + 0.5):,} on each; "
              f"{per_committee} aggregators per committee, {subnets * per_committee:,} per slot; one chosen vote: {per_committee}; "
              f"finality: every aggregator of {lost} subnets, {lost * per_committee} "
              f"({100 * lost / subnets:.0f} % of them)")
    print(f"  baseline 1: a third of stake holds every aggregator of a committee with probability {100 * (1 / 3) ** B1_PER_COMMITTEE:.1f} %; "
          f"baseline 0's lottery gives uneven counts, which are not modelled here")
    # baseline 1's aggregators on decoupled consensus, as ethereum/consensus-specs has them on its pq branch since
    # 2026-11-29 (241e84f, specs/_features/eip8453): AGGREGATORS_PER_COMMITTEE for every attestation committee
    print(f"baseline 1's aggregators on PQ-DC, upstream: {V // SLOTS_PER_ROUND:,} votes on {SUBNETS} subnets; {B1_PER_COMMITTEE} aggregators "
          f"for each of {per_slot} committees of {committee:.0f}, {per_slot * B1_PER_COMMITTEE:,} per slot; one chosen vote: {B1_PER_COMMITTEE}; "
          f"finality: every aggregator of {need_committees} committees, {need_committees * B1_PER_COMMITTEE} "
          f"({100 * need_committees / per_slot:.0f} % of them)")
    times = (V // SLOTS_PER_ROUND) // gasper_votes
    print(f"Weave v0: {V // SLOTS_PER_ROUND:,} votes on {SUBNETS} subnets, {times} times a slot of PQ Gasper, so {units} proofs of "
          f"{math.floor(leaf_signatures + 0.5):,} signatures hold a slot once, against {B1_SUBNETS}; {units * K} leaf aggregators and {MERGERS} mergers, "
          f"{units * K + MERGERS} roles; one chosen vote: {K}; finality: {leaf_red} leaf aggregators ({100 * leaf_red / (units * K):.0f} % of them)")

    print("\n# How few aggregators match baseline 1")
    print("one chosen vote, and faulty aggregators: set by the aggregators per vote, under any layout (formal note)")
    for per_vote in (1, 2, 3, 4):
        # one subnet of the reference spec: 4 units of 4 committees, per_vote aggregators on each unit
        subnet = [set(range(4 * g, 4 * g + 4)) for g in range(4) for _ in range(per_vote)]
        print(f"  the reference spec's shape with {per_vote} per vote: {units * per_vote} leaf aggregators; one chosen vote: {per_vote}; "
              f"no honest aggregator with probability {100 * (1 / 3) ** per_vote:.1f} % at a third faulty; "
              f"finality: {across(tolerance_of(subnet), SUBNETS, need_committees)} at once")
    target = more_than_a_third(B1_SUBNETS) * B1_PER_COMMITTEE
    lost_needed = more_than_a_third(B1_CUT)
    # an average above lost_needed - 1 means that some set of target - 1 aggregators leaves lost_needed subnets or more
    fewest = min(a for a in range(target, B1_SUBNETS * B1_PER_COMMITTEE + 1)
                 if expected_loss_floor(a, B1_CUT, 4, target - 1) <= lost_needed - 1)
    print(f"finality in baseline 1's shape, its votes cut into {B1_CUT} subnets with an aggregator on 4: to take {target} at once, "
          f"no {target - 1} aggregators may leave {lost_needed} subnets without one")
    for a, reading in ((fewest - 1, f"so some {target - 1} leave {lost_needed} or more"), (fewest, "which rules nothing out")):
        print(f"  with {a} aggregators, {target - 1} picked at random leave {float(expected_loss_floor(a, B1_CUT, 4, target - 1)):.2f} "
              f"subnets without one on average, at the least, {reading}")
    print(f"  so no assignment of fewer than {fewest} aggregators matches; from the dispersed note, not recomputed here: "
          f"48 in three grid layers take 25, and 64 in four take 37")
    quarter_sets = [set(range(4 * g, 4 * g + 4)) for g in range(4)]
    classes = (3, 0, 1, 2)                # rows, columns and the two families of diagonals of grid_cover
    for count in (2, 3, 4):
        same = tolerance_of(quarter_sets * count)[need_subnets]
        woven = tolerance_of([grid_cover(4 * c + b) for c in classes[:count] for b in range(4)])[need_subnets]
        print(f"merge level, {4 * count} mergers in {count} tiers: {same} with the same quarters in every tier, {woven} with grid tiers")


if __name__ == "__main__":
    main()
