#!/usr/bin/env python3
"""Part C of the PQ-DC networking strawman: what a proposer earns from FG inclusion, how evenly
it falls per slot under each subround option, and which timing games the reward rules leave.

Stdlib only, deterministic. Every number in ../analysis/rewards.md that is not a quote is printed here.
Run, from this folder:  python3 rewards.py > ../results/rewards.txt

Written by an agent (2026-12-03). The model and all arithmetic are the agent's.

Sources (read-only):
  [S] ethereum/consensus-specs, branch pq @ c8608e5, specs/_features/eip8453/beacon-chain.md:
      L190-L206 FG reward overview; L420-L433 HEAD_VOTE_WEIGHT 4, FG_ATTESTER_WEIGHT 24,
      FG_PROPOSER_WEIGHT 3; L449 FG_REWARD_WINDOW 16; L479-L480 SLOTS_PER_ROUND 8,
      ATTESTATION_COMMITTEES_PER_ROUND 2048; L490 HEAD_VOTE_COMMITTEE_SIZE 512;
      L541 ROUND_REWARD_FACTOR 16; L1752-L1755 get_round_base_reward_per_increment;
      L1767-L1789 get_fg_rewards (ported below as is); L1947-L1985 settle_fg_slot;
      L2400-L2443 process_head_vote_rewards. WEIGHT_DENOMINATOR = 64: specs/altair/beacon-chain.md L144.
  [B] research/pq-gasper/builders/sim/builder_rewards.py (this repo): the PQ Gasper reward method,
      44.2 M ETH active, 788,728 validators (epoch 489,939, 2026-11-18), and the winning-bid
      statistics of the 7 days before (relay data APIs).

Assumptions (the agent's):
  A1 full participation and a pending finality pair (2 FG components per duty) unless stated;
  A2 shorter slots keep issuance per second: per-slot rewards scale with the slot length;
  A3 MEV per slot scales with (s/12)**a, a in {1, 0.5};
  A4 proposer selection proportional to effective balance; a validator is 32 ETH;
  A5 an option's per-slot FG revenue is proportional to the stake whose prompt reward the slot's
     proposer holds; subrounds carry stake in proportion to their cadence.
"""
from fractions import Fraction as Fr
from math import isqrt, ceil, floor, sqrt, exp, lgamma, log, gcd

GWEI = 10**9
INC = 10**9                      # EFFECTIVE_BALANCE_INCREMENT
WD = 64                          # WEIGHT_DENOMINATOR (altair)
HEAD_W, ATT_W, PROP_W = 4, 24, 3 # [S] L424-L426
FG_REWARD_WINDOW = 16            # [S] L449
SPR = 8                          # SLOTS_PER_ROUND [S] L479
RRF = 16                         # ROUND_REWARD_FACTOR [S] L541
HV_SIZE = 512                    # HEAD_VOTE_COMMITTEE_SIZE [S] L490
T_ETH = 44_200_000               # [B]
N_VALS = 788_728                 # [B]
BID = {"median": 0.0089, "p75": 0.0146, "p90": 0.0288, "mean": 0.0316}  # [B], ETH per block
YEAR_S = 365.25 * 86400


def hdr(t):
    print()
    print("=" * 100)
    print(t)
    print("=" * 100)


# ---------------------------------------------------------------- spec port
def get_fg_rewards(base_reward, delay, timeout=False):
    """[S] L1767-L1789, ported line by line (Python ints for Uint256)."""
    if delay >= FG_REWARD_WINDOW:
        return 0, 0
    gross = base_reward * (1 if timeout else 2)
    attester = gross * ATT_W
    proposer = gross * PROP_W
    denominator = WD
    if delay > 0:
        elapsed = delay - 1
        span = FG_REWARD_WINDOW - 1
        taper = (span**3 - elapsed**3) ** 3
        retention_num = 7 * 23**elapsed
        retention_den = 8 * 24**elapsed
        halvings = 2**delay
        scale = 4 * span * halvings
        attester *= taper * retention_num * scale
        proposer *= taper * (4 * span * retention_den + elapsed * retention_num * halvings)
        denominator *= span**9 * retention_den * scale
    attester_reward = attester // denominator
    if attester_reward == 0:
        return 0, 0
    return attester_reward, (proposer + denominator - 1) // denominator


def base_per_inc(t_eth, rrf):
    """get_round_base_reward_per_increment [S] L1752-L1755: gwei per ETH of stake per round."""
    return INC * rrf // isqrt(t_eth * GWEI)


def dc_slot(t_eth=T_ETH, spr=SPR, rrf=RRF, comps=2, p=1.0):
    """Per-slot rewards under [S], in ETH, at participation p (share of a slot's duties included
    promptly; head seats included in the same share)."""
    b = base_per_inc(t_eth, rrf)
    duty_base = t_eth / spr * b                        # sum of base rewards of one slot's duties, gwei
    prop_gross = duty_base * 2 * PROP_W / WD * comps * p
    prop_pen = duty_base * PROP_W / WD * comps          # charged for every duty (settle_fg_slot)
    att_net = duty_base * ATT_W / WD * comps * (2 * p - 1)
    per_seat = b * t_eth * HEAD_W // (WD * spr * HV_SIZE)   # process_head_vote_rewards
    head = per_seat * HV_SIZE * p
    return dict(b=b, fg_net=(prop_gross - prop_pen) / GWEI, fg_gross=prop_gross / GWEI,
                fg_pen=prop_pen / GWEI, head=head / GWEI, att_fg=att_net / GWEI,
                att_head=head / GWEI, per_seat=per_seat)


# ================================================================ 1. revenue premise
hdr("1. REVENUE PREMISE: what share of a proposer's revenue is vote inclusion")

# 1a. PQ Gasper, the builders post's method [B]
b_ep = GWEI * 64 // isqrt(T_ETH * GWEI)
slot_inc = T_ETH / 32
pq_g = {k: slot_inc * b_ep * w / 448 / GWEI for k, w in (("head", 14), ("source", 14), ("target", 26))}
pq_g_total = sum(pq_g.values())
print(f"1a PQ Gasper (Altair weights, no sync committee), {T_ETH/1e6:.1f} M ETH, 12 s slots [B]:")
print(f"   one slot's votes pay the proposer {pq_g_total:.4f} ETH "
      f"(head {pq_g['head']:.4f}, source {pq_g['source']:.4f}, target {pq_g['target']:.4f})")
for k in ("median", "mean"):
    print(f"   share of a proposal's revenue with the {k} bid ({BID[k]} ETH): "
          f"{pq_g_total / (pq_g_total + BID[k]):.1%}")

# 1b. PQ-DC reference spec
r = dc_slot()
cl = r["fg_net"] + r["head"]
print(f"\n1b PQ-DC reference spec [S], SLOTS_PER_ROUND {SPR}, ROUND_REWARD_FACTOR {RRF}, 12 s slots:")
print(f"   base reward per increment per round      {r['b']} gwei")
print(f"   head-vote inclusion reward per seat      {r['per_seat']:,} gwei")
print(f"   proposer, FG inclusion (2 parts, net)    {r['fg_net']:.4f} ETH/slot "
      f"(gross {r['fg_gross']:.4f}, fixed penalty {r['fg_pen']:.4f})")
r1 = dc_slot(comps=1)
print(f"   proposer, FG inclusion (target only)     {r1['fg_net']:.4f} ETH/slot")
print(f"   proposer, head-vote inclusion, 512 seats {r['head']:.4f} ETH/slot")
print(f"   proposer, consensus total                {cl:.4f} ETH/slot")
print(f"   FG share of the consensus part           {r['fg_net'] / cl:.1%}  (target only: "
      f"{r1['fg_net'] / (r1['fg_net'] + r1['head']):.1%})")
for k in ("median", "mean"):
    tot = cl + BID[k]
    print(f"   with the {k:6s} bid {BID[k]}: FG {r['fg_net'] / tot:.1%} of the proposal, "
          f"FG + head {cl / tot:.1%}; FG alone = {r['fg_net'] / BID[k]:.1f}x the bid")
print(f"   share of winning bids below FG inclusion alone: not computable from [B] "
      f"(it gives the share below {pq_g_total:.4f} and {pq_g['head']:.4f} ETH only)")
iss_slot = r["fg_net"] + r["head"] + r["att_fg"] + r["att_head"]
print(f"   all FG + head issuance per slot          {iss_slot:.4f} ETH; proposer share "
      f"{cl / iss_slot:.1%} (= (6+4)/62)")
print(f"   attester APR, 32 ETH (FG + head)          "
      f"{(r['att_fg'] + r['att_head']) / T_ETH * (YEAR_S / 12) :.2%}")

# 1c. participation: the fixed penalty makes the proposer's FG net 2p - 1 of its maximum
print("\n1c proposer FG net per slot vs share p of the slot's duties it includes "
      "(penalty for every duty, settle_fg_slot):")
for p in (1.0, 0.99, 0.95, 0.9, 0.8, 0.5, 0.0):
    rp = dc_slot(p=p)
    print(f"   p = {p:4.2f}: {rp['fg_net']:+.4f} ETH = {rp['fg_net'] / r['fg_net']:+.0%} of the maximum")
print("   (a missed block: -{:.4f} ETH, the penalty on every duty with nothing against it)".format(r["fg_pen"]))

# 1d. round length
print("\n1d round length (per slot, 12 s slots):")
for spr, rrf, note in ((8, 16, "reference"), (32, 16, "RRF unchanged"), (32, 64, "RRF scaled to keep issuance")):
    x = dc_slot(spr=spr, rrf=rrf)
    c = x["fg_net"] + x["head"]
    print(f"   {spr:2d}-slot rounds, RRF {rrf:2d} ({note:28s}): FG {x['fg_net']:.4f}, head {x['head']:.4f}, "
          f"FG share of consensus {x['fg_net'] / c:.1%}, of consensus + mean bid {x['fg_net'] / (c + BID['mean']):.1%}")
print(f"   FG_REWARD_WINDOW {FG_REWARD_WINDOW} slots covers {FG_REWARD_WINDOW / 8:.1f} rounds of 8 slots, "
      f"{FG_REWARD_WINDOW / 32:.1f} of 32 slots")

# 1e. slot length (A2, A3)
print("\n1e slot length (issuance per second kept; MEV per slot ~ (s/12)^a):")
for s in (12, 8, 6, 4):
    f = s / 12
    fg, hd = r["fg_net"] * f, r["head"] * f
    row = f"   s = {s:2d} s: FG {fg:.4f} ETH/slot, head {hd:.4f};"
    for a in (1.0, 0.5):
        mev = BID["mean"] * f**a
        row += f" FG share with mean MEV, a={a}: {fg / (fg + hd + mev):.1%};"
    print(row)

# 1f. late inclusion under [S]
print("\n1f late inclusion [S] get_fg_rewards, fraction of the prompt gross (target vote, base 1e9 gwei):")
B0 = 10**9
a0, p0 = get_fg_rewards(B0, 0)
print(f"   prompt: attester gross {a0/B0:.4f} b, proposer gross {p0/B0:.5f} b; fixed penalty attester "
      f"{get_fg_rewards(B0,0,True)[0]/B0:.4f} b, proposer {get_fg_rewards(B0,0,True)[1]/B0:.5f} b")
print("   delay d   attester   proposer   proposer/attester (prompt ratio 0.125)")
for d in (1, 2, 3, 4, 6, 8, 10, 12, 14, 15, 16):
    a, p = get_fg_rewards(B0, d)
    print(f"   {d:7d}   {a/a0:8.4f}   {p/p0:8.4f}   {p/a if a else 0:8.3f}")
print("   what a late proposer earns for 1 % of one slot's duties (2 parts, 12 s slots):")
for d in (1, 2, 4, 8, 12):
    a, p = get_fg_rewards(B0, d)
    print(f"   d = {d:2d}: {r['fg_gross'] * 0.01 * p / p0:.2e} ETH (prompt gross {r['fg_gross'] * 0.01:.2e})")

# ================================================================ 2. per-slot spread
hdr("2. PER-SLOT FG INCLUSION REVENUE UNDER O0-O5 (R5 = item 5 read on the schedule; Q = recommended quota)")
K = 64   # committees per subround for the quota rule (e.g. subnet committees)


def lcm(a, b):
    return a * b // gcd(a, b)


class Option:
    """A subround schedule. Times in seconds; a subround's weight is the stake it carries, in seconds
    of issuance (A5), so that one slot's mean budget is s."""

    def __init__(self, label, opt, s, note, R=None, k=None, m=None, c=None, d=None):
        s = Fr(s)
        if opt == "O0":
            c, d = s * R, s                  # one burst per round of R slots, includable one slot later
        elif opt == "O1":
            c, d = s, s                      # reference: vote in slot i, prompt in slot i + 1
        elif opt == "O2":
            c, d = s, s * k
        elif opt == "O3":
            c, d = s / m, 2 * s / m          # Q17/Q19 shape: vote c, aggregate c
        elif opt in ("O4", "Q17"):
            c, d = Fr(c), Fr(d)
        elif opt == "O5":
            c, d = 2 * s, 2 * s
        self.label, self.opt, self.s, self.c, self.d, self.note = label, opt, s, c, d, note
        if opt == "Q17":                      # 23 units of 4 s + 4 s in a slot-aligned 8-slot round
            self.w, self.period, self.per_period = 8 * s / 23, 8, 23
        else:
            self.w, self.period, self.per_period = c, (c / s).numerator, (c / s).denominator

    def subrounds(self, n_periods):
        out = []
        for p in range(n_periods):
            t0 = p * self.period * self.s
            for u in range(self.per_period):
                start = t0 + (4 * u if self.opt == "Q17" else u * self.c)
                out.append((start + self.d, self.w))
        return out


def run(o, rule="R5", delta=0, n_periods=None):
    """Per-slot weight of prompt-reward rights. R5: a subround goes to the first slot that starts at or
    after its completion + delta. Q: K committees per subround, in completion order, fill an equal
    quota per slot: reward slot = L + floor((W + phi) / s), W the stake before the committee,
    with phi and L chosen so that no reward slot is earlier than completion + delta and the largest
    extra wait is smallest. Integer arithmetic after scaling by a common denominator."""
    s, delta = o.s, Fr(delta)
    if n_periods is None:
        n_periods = max(12, ceil(Fr(600) / o.period))
    subs = o.subrounds(n_periods)
    wk = o.w / K
    D = 1
    for q in (s, o.c, o.d, wk, delta, o.w, Fr(4)):
        D = lcm(D, q.denominator)
    S, DL = int(s * D), int(delta * D)
    lo = ceil(Fr(max(e for e, _ in subs[: o.per_period + 1]) + delta) / s) + 2 * o.period + 8
    lo = (lo // o.period + 1) * o.period
    hi = lo + o.period * ((n_periods * o.period - lo - 3 * o.period - 8) // o.period)
    counts, margins, extra, L = {}, [], 0, None
    if rule == "R5":
        for e, w in subs:
            E = int(e * D)
            k = -((-(E + DL)) // S)
            counts[k] = counts.get(k, 0) + 1
            if lo <= k < hi:
                margins.append(Fr(k * S - E, D))
        unit = o.w / s
    else:
        Wk = int(wk * D)
        comm = []
        g = 0
        for e, w in subs:
            E = int(e * D)
            kg = -((-(E + DL)) // S)
            for _ in range(K):
                comm.append((E, g * Wk, kg))
                g += 1
        G = o.per_period * K
        ref = comm[3 * G: 4 * G]
        best = None
        for phi in sorted({(-W) % S for _, W, _ in ref} | {0}):
            vals = [kg - (W + phi) // S for _, W, kg in ref]
            cand = (max(vals) - min(vals), max(vals), phi)
            if best is None or cand < best:
                best = cand
        extra, L, phi = best
        for E, W, kg in comm:
            k = L + (W + phi) // S
            counts[k] = counts.get(k, 0) + 1
            if lo <= k < hi:
                margins.append(Fr(k * S - E, D))
        unit = wk / s
    xs = [counts.get(i, 0) for i in range(lo, hi)]
    return xs, unit, margins, extra, L


def stats(xs, unit):
    n = len(xs)
    mu = Fr(sum(xs), n) * unit
    var = sum((x * unit - mu) ** 2 for x in xs) / n
    return float(mu), float(min(xs) * unit), float(max(xs) * unit), sqrt(float(var)) / float(mu), \
        sum(1 for x in xs if x == 0) / n


CASES = [
    Option("O0 R=8", "O0", 12, "all at once, 8-slot rounds", R=8),
    Option("O0 R=32", "O0", 12, "all at once, 32-slot rounds", R=32),
    Option("O1", "O1", 12, "reference spec: subround = slot"),
    Option("O1 6s", "O1", 6, "subround = slot at 6 s"),
    Option("O2 k=2", "O2", 12, "one per slot, lasts 2 slots", k=2),
    Option("O2 k=3 4s", "O2", 4, "one per slot, lasts 3 slots of 4 s", k=3),
    Option("O3 m=3", "O3", 12, "Q19 clock: 4 s units, 12 s slots", m=3),
    Option("Q17", "Q17", 12, "Q17: 23 units, slot-aligned round", c=4, d=8),
    Option("O4 c4 s10", "O4", 10, "4 s units, 10 s slots", c=4, d=8),
    Option("O4 c4 s8", "O4", 8, "4 s units, 8 s slots", c=4, d=8),
    Option("O4 c4 s6", "O4", 6, "4 s units, 6 s slots", c=4, d=8),
    Option("O4 c4 s5", "O4", 5, "4 s units, 5 s slots", c=4, d=8),
    Option("O4 c4 s4", "O4", 4, "4 s units, 4 s slots", c=4, d=8),
    Option("O4 c4 s3", "O4", 3, "4 s units, 3 s slots", c=4, d=8),
    Option("O4 c4 s2", "O4", 2, "4 s units, 2 s slots", c=4, d=8),
    Option("O4 c6 s4", "O4", 4, "6 s units, 4 s slots (1.5 slots per subround)", c=6, d=12),
    Option("O4 c12 s8", "O4", 8, "12 s units, 8 s slots (1.5 slots per subround)", c=12, d=24),
    Option("O4 c12 s6", "O4", 6, "12 s units, 6 s slots", c=12, d=24),
    Option("O4 c12 s4", "O4", 4, "12 s units, 4 s slots", c=12, d=24),
    Option("O5", "O5", 12, "subround = 2 slots, one every 2 slots"),
    Option("O5 6s", "O5", 6, "same at 6 s"),
]
BY = {o.label: o for o in CASES}

V12 = r["fg_net"]
print(f"Mean per-slot FG budget V(s) = {V12:.4f} ETH x s/12 (1b, A2). R5: Yann's item 5 read on the schedule (delta 0).")
print(f"Q: the quota rule of section 5 with delta 0 and {K} committees per subround.")
print(f"{'case':11s} {'s':>3s} {'subr/slot':>9s} | {'R5 min':>6s} {'R5 max':>6s} {'R5 CV':>6s} {'0-slots':>7s} "
      f"{'R5 ETH min-max':>15s} | {'Q CV':>6s} | note")
RES = {}
for o in CASES:
    xs, unit, mg, _, _ = run(o, "R5")
    mu, mn, mx, cv, z = stats(xs, unit)
    xq, uq, _, _, _ = run(o, "Q")
    _, _, _, cvq, _ = stats(xq, uq)
    V = V12 * float(o.s) / 12
    RES[o.label] = dict(xs=xs, unit=unit, cv=cv, margins=mg)
    print(f"{o.label:11s} {int(o.s):3d} {float(o.s / o.c) if o.opt != 'Q17' else 23 / 8:9.3f} | {mn/mu:6.3f} {mx/mu:6.3f} "
          f"{cv:6.3f} {z:7.1%} {V*mn/mu:7.4f}-{V*mx/mu:.4f} | {cvq:6.4f} | {o.note}")
print("R5 min/max: per-slot revenue over the mean; 0-slots: share of slots whose proposer holds no FG reward.")
for lbl in ("O4 c4 s6", "O4 c4 s10", "O4 c6 s4", "Q17"):
    xs, unit = RES[lbl]["xs"], RES[lbl]["unit"]
    print(f"   per-slot pattern {lbl:9s}: " + " ".join(f"{float(x * unit):.2f}" for x in xs[:16]) + " ...")
print("Whole proposal (FG + head + mean bid, A2/A3 with a = 1) in the lowest and the highest R5 slot:")
for lbl in ("Q17", "O4 c4 s10", "O4 c4 s6", "O4 c6 s4", "O5", "O0 R=32"):
    o, res = BY[lbl], RES[lbl]
    f = float(o.s) / 12
    mu, mn, mx, _, _ = stats(res["xs"], res["unit"])
    lo_t = V12 * f * mn / mu + r["head"] * f + BID["mean"] * f
    hi_t = V12 * f * mx / mu + r["head"] * f + BID["mean"] * f
    print(f"   {lbl:10s}: {lo_t:.4f} vs {hi_t:.4f} ETH; the low slot earns {1 - lo_t / hi_t:.0%} less "
          f"(FG alone: {1 - mn / mx:.0%} less)")

# ================================================================ 3. yearly spread
hdr("3. YEARLY FG INCLUSION REVENUE: 1 validator vs 10,000 (32 ETH each); proposer lottery vs per-slot spread")


def poisson_pmf(lam, nmax):
    return [exp(-lam + n * log(lam) - lgamma(n + 1)) for n in range(nmax + 1)]


def compound(lam, xdist):
    """Exact distribution of Y = X_1 + ... + X_N, N ~ Poisson(lam), X iid on the integers."""
    nmax = int(lam + 12 * sqrt(lam) + 30)
    pn = poisson_pmf(lam, nmax)
    total, sn = {0: pn[0]}, {0: 1.0}
    for n in range(1, nmax + 1):
        nxt = {}
        for y, py in sn.items():
            for x, px in xdist.items():
                nxt[y + x] = nxt.get(y + x, 0.0) + py * px
        sn = nxt
        for y, py in sn.items():
            total[y] = total.get(y, 0.0) + pn[n] * py
    return total


def quantile(dist, q):
    acc = 0.0
    for y in sorted(dist):
        acc += dist[y]
        if acc >= q - 1e-12:
            return y
    return max(dist)


print("lambda: proposals per year = slots per year x 32 ETH / 44.2 M ETH (A4). V(s) from 1b. R5 per-slot values.")
print(f"{'case':11s} {'s':>3s} {'CV/slot':>7s} | {'lam':>5s} {'P(0)':>6s} {'mean':>7s} {'P5':>7s} {'P50':>7s} "
      f"{'P95':>7s} {'CV':>6s} {'xCV':>6s} | {'lam 10k':>7s} {'CV 10k':>7s} {'P5-P95 10k (ETH)':>17s}")
YR = {}
for lbl in ("O1", "O1 6s", "O4 c4 s10", "O4 c4 s6", "O4 c4 s5", "O4 c4 s3", "O4 c6 s4", "O4 c12 s4",
            "O5", "O0 R=8", "O0 R=32"):
    o, res = BY[lbl], RES[lbl]
    s = float(o.s)
    lam = YEAR_S / s * 32 / T_ETH
    n = len(res["xs"])
    xd = {}
    for x in res["xs"]:
        xd[x] = xd.get(x, 0) + 1 / n
    dist = compound(lam, xd)
    mean_count = sum(res["xs"]) / n
    eth = V12 * s / 12 / mean_count                 # ETH per subround count, so that the mean slot pays V(s)
    mean = sum(y * p for y, p in dist.items()) * eth
    sd = sqrt(sum((y * eth - mean) ** 2 * p for y, p in dist.items()))
    cvx = res["cv"]
    lam_op = lam * 10_000
    cvo = sqrt((1 + cvx**2) / lam_op)
    mo = lam_op * V12 * s / 12
    YR[lbl] = dict(lam=lam, cv=sd / mean, p0=dist.get(0, 0))
    print(f"{lbl:11s} {int(s):3d} {cvx:7.3f} | {lam:5.2f} {dist.get(0, 0):6.1%} {mean:7.4f} {quantile(dist, .05)*eth:7.4f} "
          f"{quantile(dist, .5)*eth:7.4f} {quantile(dist, .95)*eth:7.4f} {sd/mean:6.3f} {sqrt(1 + cvx**2):6.3f} | "
          f"{lam_op:7.0f} {cvo:7.4f} {mo*(1-1.645*cvo):8.1f}-{mo*(1+1.645*cvo):.1f} (+-{1.645*cvo:.1%})")
for s in (12, 6, 4):
    lam = YEAR_S / s * 32 / T_ETH
    dist = compound(lam, {1: 1.0})
    eth = V12 * s / 12
    print(f"{'Q, any':11s} {s:3d} {0:7.3f} | {lam:5.2f} {dist.get(0, 0):6.1%} {lam * eth:7.4f} {quantile(dist, .05)*eth:7.4f} "
          f"{quantile(dist, .5)*eth:7.4f} {quantile(dist, .95)*eth:7.4f} {1 / sqrt(lam):6.3f} {1:6.3f} | "
          f"{lam * 1e4:7.0f} {1 / sqrt(lam * 1e4):7.4f}")
print("mean, P5, P50, P95 in ETH per year for one validator (exact compound Poisson); CV: its coefficient of")
print("variation; xCV = sqrt(1 + CV/slot^2), the factor by which the per-slot spread multiplies the CV of the")
print("proposer lottery alone. 10k: normal approximation (CV = sqrt((1 + CV/slot^2) / lambda)).")
lam12 = YEAR_S / 12 * 32 / T_ETH
att = (r["att_fg"] + r["att_head"]) / T_ETH * 32 * YEAR_S / 12
print(f"\nContext, one validator at 12 s: attester FG + head {att:.4f} ETH/yr; proposer FG {lam12 * V12:.4f}, "
      f"proposer head {lam12 * r['head']:.4f}, mean winning bid {lam12 * BID['mean']:.4f} ETH/yr")
sd_mev_lb = BID["mean"] - BID["median"]
print(f"MEV per proposal: |mean - median| <= sd, so sd >= {sd_mev_lb:.4f} ETH and CV >= {sd_mev_lb / BID['mean']:.2f} "
      f"at 12 s. At 6 s: sd of FG per proposal under the 1/2 alternation {RES['O4 c4 s6']['cv'] * V12 / 2:.4f} ETH, "
      f"MEV sd >= {sd_mev_lb / 2:.4f} (a = 1) or {sd_mev_lb * sqrt(.5):.4f} (a = 0.5)")

# ================================================================ 4. timing games
hdr("4. TIMING GAMES")
print("4a Reading O of item 5 (a proposer earns for what has completed when it builds): gain per second of delay")
for s in (12, 6, 4):
    V = V12 * s / 12
    print(f"   s = {s:2d} s: {V / s * 1000:.2f} mETH/s for any subround length; one subround is a jump of "
          f"{V * 4 / s:.4f} ETH at c = 4 s, {V * 1 / s:.4f} at c = 1 s; mean bid per second {BID['mean'] / 12 * 1000:.2f} "
          f"mETH/s (a = 1), so FG/MEV = {V / s / (BID['mean'] / 12):.2f}")
print("\n4b Reading S (schedule), delta 0: margin from a subround's completion to the start of its reward slot,")
print("   as a share of the reserved stake")
for lbl in ("O0 R=8", "O0 R=32", "O1", "O2 k=2", "O3 m=3", "Q17", "O4 c4 s10", "O4 c4 s6", "O4 c6 s4", "O5"):
    mg = RES[lbl]["margins"]
    n = len(mg)
    lt2 = sum(1 for x in mg if x < 2) / n
    lt4 = sum(1 for x in mg if x < 4) / n
    print(f"   {lbl:10s}: margin 0 s {sum(1 for x in mg if x == 0) / n:6.1%}, < 2 s {lt2:6.1%}, < 4 s {lt4:6.1%}, "
          f"range {float(min(mg)):4.1f}-{float(max(mg)):4.1f} s")

print("\n4c An operator keeps its validator's vote from the reserved proposer and includes it in its own block,")
print("   d slots after the first inclusion slot [S]. Per vote part, in base rewards b:")
A0, P0 = get_fg_rewards(B0, 0)
Ah, Ph = get_fg_rewards(B0, 0, True)
print(f"   prompt: attester {(A0 - Ah)/B0:+.4f} b net, reserved proposer {(P0 - Ph)/B0:+.4f} b net")
print("    d  attester change  own proposer gain  operator net  reserved proposer change  victim loss/operator loss")
for d in (1, 2, 3, 4, 8, 12, 15):
    a, p = get_fg_rewards(B0, d)
    att_chg = a - A0
    op = att_chg + p
    print(f"   {d:2d}  {att_chg/B0:+15.4f}  {p/B0:+17.5f}  {op/B0:+12.4f}  {-P0/B0:+24.4f}  {-P0/op:25.2f}")
nets = [(get_fg_rewards(B0, d)[0] - A0) + get_fg_rewards(B0, d)[1] for d in range(1, FG_REWARD_WINDOW)]
print(f"   operator net < 0 at every d in 1..{FG_REWARD_WINDOW - 1}: {all(x < 0 for x in nets)} "
      f"(largest {max(nets)/B0:+.4f} b)")
print("   Variant (not in [S]): a late proposer paid 1/8 of what the attester gets at that delay (the prompt ratio):")
for d in (1, 2, 4, 8):
    a, _ = get_fg_rewards(B0, d)
    p_alt = a * PROP_W / ATT_W
    op = (a - A0) + p_alt
    print(f"   {d:2d}  operator net {op/B0:+.4f} b, victim loss / operator loss {-P0/op:.1f}")
print("\n4d The same with no reserved proposer (the first block after completion takes the prompt reward, and no")
print("   decay until the round ends). An operator with stake share alpha keeps its votes for its own blocks:")
for al in (0.01, 0.05, 0.10, 0.20, 0.30):
    print(f"   alpha = {al:4.2f}: it earns {al * (2 - al):.4f} of all FG proposer revenue, {2 - al:.2f}x its share; "
          f"every other proposal earns {1 - al:.2f} of the even share")

# ================================================================ 5. the recommended rule
hdr("5. QUOTA RULE: each slot holds the prompt reward for an equal share of committees, in completion order")
print("   reward slot = L + floor((W + phi) / s); W = stake before the committee in completion order")
for lbl in ("O1", "Q17", "O4 c4 s10", "O4 c4 s6", "O4 c6 s4", "O4 c12 s4", "O5", "O0 R=8", "O0 R=32"):
    o = BY[lbl]
    for delta in (0, 2):
        xq, uq, mg, extra, L = run(o, "Q", delta=delta)
        mu, mn, mx, cvq, _ = stats(xq, uq)
        print(f"   {lbl:10s} delta {delta} s: per-slot CV {cvq:.4f} (min {mn/mu:.3f}, max {mx/mu:.3f} of "
              f"the mean); margin {float(min(mg)):5.1f}-{float(max(mg)):6.1f} s; reward slot up to {extra} slot(s) "
              f"after the R5 slot")
