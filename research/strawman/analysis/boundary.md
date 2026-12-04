---
title: "Strawman part B: the round boundary, height advancement and the fast path"
status: draft
date: 2026-12-03
provenance: agent
---

> **Provenance: agent.** Written 2026-12-03 by an agent: part B of five, at
> the request of the parent agent that integrates the PQ-DC networking strawman
> for Yann Vonlanthen. It tests three claims from Yann's write-up of 2026-12-03
> against the reference spec, and recommends what the strawman should say about
> rounds, heights and targets. No person has reviewed it. Readings of the spec
> are the agent's. Every figure that is not a quote is printed by
> [`boundary.py`](../sim/boundary.py) into [`results/boundary.md`](../results/boundary.md), and is
> cited here by its section there, as [§n].

**Sources, as read on 2026-12-03.**

- **Reference spec:** `ethereum/consensus-specs`, branch `pq`, commit
  `c8608e5`, `specs/_features/eip8453/`, cited as `eip8453/<file>.md L<a>–L<b>`.
  The PQ base it builds on is cited as `pq/beacon-chain.md` at the same commit.
- **Yann's write-up:**
  [`research/strawman/write-up-as-sent.md`](../write-up-as-sent.md), word for word as he sent it, cited as "write-up
  L<n>".
- **This repository:** at `5d02de4`.

> **Where it sits.** Part B, the round boundary and the fast path, of the five analyses behind [the strawman](../README.md). It was moved here on 2026-12-03 from the agent's working folder. Its links and file names were updated, and nothing else was changed.

## Verdicts

1. **Item 4, bullet 2 is not correct for the reference spec.** The bullet: "If
   subrounds match slot length, we cannot pipeline the first and last subround
   of the regular path - but only in the case where finality didn't advance
   before the end of the regular round" (write-up L52).
   - **Heights float in the reference spec.** A height opens at the block that
     includes its quorum, mid-round or not, and every cohort reads its target
     at its own support cutoff. So the first subround of a round reads the
     block that carries the last subround of the previous round, as any
     subround reads its predecessor's.
   - **With inclusion in the next slot no vote is stale,** at round
     boundaries or elsewhere [§2].
   - **The bullet is exactly right for the older round-freeze spec** (fradamt
     `5750e57`). The control run reproduces its threshold of 16/21 [§1].
   - **What is left is a cost at every height boundary,** set by the ratio of
     inclusion latency to subround cadence. It does not depend on whether
     subrounds match slots.
   - **The round boundary adds at most one slot per height,** through the
     committee rotation and only near 2/3 participation [§2b].
2. **Main idea 2 needs more than the target rule.** The idea: "consider the
   target based on the height finalized in the previous block" (write-up L8).
   - **The target rule is necessary, and the reference already has it.** It is
     the instant switch that Q19 credits to Mikhail.
   - **It is not sufficient.** To "move across heights faster" than about one
     height per round, validators must sign more than one FG vote per round.
     The reference allows one, because the XMSS leaf is per round.
   - **With one vote per round, a fast path cannot beat the regular path.** Even
     with 70 % of stake on it, heights stay at one per round: 8 or 32 slots
     [§6].
   - **What a fast path needs:** per-slot FG leaves (the PQ leaf layout has two
     free offsets per slot [§8]) and gossip rules for votes outside the
     committee's slot. A fast path that only carries the same votes faster
     needs neither, and gains at most one slot per height [§6a].
3. **Item 4, bullet 3 follows in one form and not the other.** The bullet:
   "perhaps we can lean into subround = 2*slot?" (write-up L53).
   - **Yes as O2:** a new subround every slot, each lasting 2 slots. If a fast
     path carries most of a cohort's votes into the next block, the extra slot
     per height of a 2-slot duration appears only when the fast path fails
     [§6a].
   - **No as O5:** a 2-slot cadence alternates blocks with and without a
     cohort. That is what bullet 1 calls "unfortunate", and it buys at most one
     slot per height [§3].
   - **The fast path is not the reason to lengthen subrounds; aggregation
     latency is.** Durations of 2 slots or more are needed anyway once
     aggregation takes longer than half a slot [§7].

Two inconsistencies, with numbers in [section 5](#5-time-to-justification-and-finality-and-the-32-slot-question):

- **32 against 8 slots.** Main idea 1 designs the regular path for 32-slot
  rounds. That is a change to `design/requirements.md` ("8-slot rounds are
  OK"). On its own it misses "about one epoch to finality" even at p = 0.95.
- **Rewards.** The reference pays a vote fully only "in the slot after its
  voting slot". Any subround that lasts longer than a slot needs that
  definition moved to the end of the subround.

## 1. What the reference spec fixes

| Question | Answer in the reference | Where |
|---|---|---|
| What the FG attestation carries | A height pair (`target`, `timeout`) and a finality pair, with no slot, block root or source | `eip8453/beacon-chain.md` L598–L617 |
| Where the target comes from, and when it is fixed | The validator obtains "`source` from `get_ac_frame(store)` at or after the support cutoff" (50 % of the slot), and takes `target` from the source's state. If the source itself opened the height, the target is the source block | `eip8453/validator.md` L381–L390; `eip8453/fork-choice/local-store.md` L71 |
| What the source is | "the FG confirmation node. It is the deepest viable effective live fast-lock node whose vote slot is at least the current slot minus two" | `eip8453/fork-choice.md` L24–L26 |
| When the vote is due | Not specified: "*TODO*: Specify the FG attestation deadline and source observation for each assigned slot and staggered committee schedule." | `eip8453/validator.md` L376–L377 |
| Where the finality pair comes from | From `entry_state`, the state after the target block. "The candidate finality pairs are read from `entry_state`, so they do not change while the source stays at the same height" | `eip8453/validator.md` L392–L401, L423–L432 |
| Any freeze at a round or slot deadline | None. Each duty reads the source at its own slot's support cutoff (the agent's reading; contrast the `5750e57` round freeze in `research/transitions/boundary-pipelining.md` L56–L61) | as above |
| What a timeout is | A target vote at a height where the validator already voted for another root (`timeout` is `previous_target is not None`). It comes from forks, not from a clock | `eip8453/validator.md` L443–L457 |
| One vote per height, or per round | Both. `get_height_vote` returns nothing for a target already voted at that height. A round's attestations share one XMSS leaf, so "a validator MUST NOT sign two different attestations in the same round". On gossip, "Each validator may propagate one attestation per round, in the slot of its attestation committee" | `eip8453/validator.md` L443–L457, L484–L497, L547–L550; `eip8453/p2p-interface.md` L967–L968 |
| What a quorum mid-round does | Height events run once per block, "after all of its attestations". A target quorum justifies the target and opens the next height in that block. "The block that moves the chain to a new height is the target of that height"; its root is filled in at the next `process_slot`. So the next height opens mid-round | `eip8453/beacon-chain.md` L2231–L2246, L2497–L2533, L2590–L2611, L1908–L1912 |
| Who votes for the new height, and when | Every cohort whose source already shows the new height. That starts with the cohort of the opening slot, if the opening block is fast-locked by its support cutoff, and continues slot by slot. A cohort that already voted for the old height in this round votes in its slot of the next round. A cohort that reads the old height again, having voted for it, "sends no new attestation" (the agent's reading of the rows above, and of `eip8453/validator.md` L372–L374) | — |
| The timeout path | "A quorum of target votes and timeouts also opens the next height, but only `TIMEOUT_DELAY_SLOTS` slots after the target", with `TIMEOUT_DELAY_SLOTS = SLOTS_PER_ROUND`. The same path advances a height whose target quorum may not justify because "the previous height is not justified or is already finalized" fails | `eip8453/beacon-chain.md` L155–L158, L448, L2488–L2491, L2526–L2531 |
| Good conditions | Votes for height h carry the finality pair for h−1. Finalization runs before the target check in the same block, so h−1 is finalized and h justified by the same block (the agent's reading of L2497–L2525) | `eip8453/beacon-chain.md` L2497–L2525 |
| Inclusion window | A live vote names the current target, or the previous target with a pending finality pair. "Any other attestation is valid only if it earns a reward or records activity for a duty in the reward window." One encoding per aggregate, laid out in the committees of the target's epoch | `eip8453/beacon-chain.md` L1101–L1111, L2305–L2310, L176–L183 |
| Aggregates across rounds | "For now, an aggregate covers one round, since its signers must share an XMSS leaf" | `eip8453/beacon-chain.md` L229–L231 |
| Reward timing | Full pay "when its attestation is included promptly, in the slot after its voting slot". Payments "decay with each slot of delay and reach zero after `FG_REWARD_WINDOW` slots" (16). The attester and the first inclusion slot's proposer pay a fixed penalty per duty. "A vote already rewarded for the same target or finality pair carries forward and earns the first-slot reward again each round" | `eip8453/beacon-chain.md` L190–L206, L449, L1757–L1789, L1947–L1984, L1989–L1991 |
| Which target a duty is for | A slot's duty row is opened at the start of the slot, before its block (`open_fg_duties` in `process_slots`), with the state's target then. So the cohort of the slot whose block opens a height votes for the new target against a row for the old one. Its pay then rests on the carry-forward (the agent's reading; for part C) | `eip8453/beacon-chain.md` L1902–L1903, L1994–L2016 |
| Committee rotation | Blocks of 256 committees swap slots between rounds; "Consecutive votes of a committee are `SLOTS_PER_ROUND - 1`, `SLOTS_PER_ROUND` or `SLOTS_PER_ROUND + 1` slots apart" | `eip8453/beacon-chain.md` L892–L917 |

## 2. Where a bubble arises, and how long it is

### The model

`boundary.py` encodes the rows above:

- **Reading:** a cohort reads its target from the latest block it can use as
  source.
- **Voting:** it votes unless it already voted for that height, and signs at
  most once per round.
- **Counting:** its votes count in the first block at or after the time they
  are includable, and a height advances once two thirds of all stake is
  included.
- **Participation:** p is spread evenly over cohorts.

It does not model forks, timeouts, gossip loss or per-validator offline sets.

**Checks.**

- **Control.** With the `5750e57` round freeze (target fixed at the round's
  first read, inclusion in slot k + 2), it reproduces
  `boundary-pipelining.md`: one height per round down to p = 16/21, then one
  per two rounds [§1].
- **Q19.** With Q19's free-running clock and explicit-time model it
  reproduces Q19's `check_frc.py`: 72 / 84 / 96 / 108 s per height at
  p = 1 / 0.9 / 0.8 / 0.67 [§3, last line].

### The formula

Let c be the cadence (time between subround starts), Q the number of cohorts a
quorum needs, ⌈(2/3)/p × cohorts per round⌉, and L the time from a cohort's read
to the first read that can see the block including it. Then (the agent's
arithmetic, matched by the simulation at p = 1 [§4]):

- **Stale cohorts per height** = ⌈L/c⌉ − 1. These cohorts vote for a height
  whose quorum is already cast. Their round's leaf is spent, so they cannot
  vote for the next height until their next round.
- **Time per height** = (Q + ⌈L/c⌉ − 1) × c, plus at most one slot near 2/3
  from the rotation (below).

The bubble therefore arises **at every height boundary** and is ⌈L/c⌉ − 1
cohorts long:

| Option | c | L | Stale cohorts per height |
|---|---|---|---|
| O1, subround = slot, d = 1 (the reference) | 1 slot | 1 slot (read at 50 %, included at the next slot start, seen at its support cutoff) | **0** |
| O2, cadence 1 slot, duration k slots (d = k) | 1 slot | k slots | **k − 1** |
| O5, cadence = duration = 2 slots | 2 slots | 2 slots | **0**, but Q moves in steps of 2 slots |
| O3 / O4, 4 s units | 4 s | 8 s of vote and aggregation, plus the wait for the next block, which comes only at a slot start | 1–3 units: L − 1 for Q18's traced L = 3 / 2 / 4 units by in-slot offset (`research/fg/staggered-committees/README.md` L255; the subtraction is the agent's) |
| O0, one burst per round | 1 round | — | n/a: one height per round at best |

Note on d: d counts slots from the voting slot to the including block, so
"prompt" in the reference is d = 1.

**At the round boundary** the reference adds one effect, and only near 2/3:

- **The rotation's 9-slot gap.** Some committees wait R + 1 slots between
  votes, so some windows of R consecutive slots hold only R − 1 distinct
  committee blocks [§0].
- **When it costs a slot.** Below p = 2R/(3(R − 1)), a quorum needs all R
  blocks. That is 16/21 at R = 8 and 64/93 at R = 32 [§0]. A height that
  starts mid-round then takes R + 1 slots instead of R.
- **It corrects itself.** Heights drift back to round starts, where every
  window is complete.
- **Worst cases measured:** R = 8, from 2/3 to 0.75: 7 extra slots over 7
  heights. R = 32 at 0.67: one extra slot per height for all of the first 10
  heights. Fixed order costs nothing [§2b].
- **At p = 0.95** the round boundary costs nothing at either R [§2b].

### The compact table

Slots per height, under the reference rules [§2, §3]:

| Option | R = 8, p = 0.95 | R = 8, p = 0.67 | R = 32, p = 0.95 | R = 32, p = 0.67 | Stale cohorts per height |
|---|---|---|---|---|---|
| ideal, (2/3)/p of a round | 5.61 | 7.96 | 22.46 | 31.84 | — |
| O0 all at once | 8 | 8 | 32 | 32 | n/a |
| **O1 subround = slot, d = 1** | **6** | **8** (9 if mid-round) | **23** | **32** (33 if mid-round) | **0** |
| O2 cadence 1, duration 2 (d = 2) | 7 | 9.14 | 24 | 33.04 | 1 |
| O3 three per slot (block usable at 1 s / 6 s) | 7 / 7 | 9 / 9 | 24 / 24 | 33 / 33 | 1–3 units |
| O4 free-running 4 s (1 s / 6 s) | 7 / 7 | 9 / 9 | 23 / 24 | 33 / 33 | 1–3 units |
| O5 subround = 2 slots, cadence 2 | 6 | 8 | 24 | 32 | 0 |
| `5750e57` round freeze, d = 2 (control) | 8 | 16 | — | — | one round when p < 16/21 |

**Sensitivity.**

- **Missed blocks** (each missing with probability 0.05): about +0.05 slots per
  height for O1 and O2, and +0.10 for O5, whose cohorts are twice as large.
- **Late blocks** (no fast lock by the support cutoff in 21 % of slots, the
  reference's own figure at two thirds of stake voting, `eip8453/beacon-chain.md`
  L503–L505): O1 6.21, O2 7.20, O5 6.42 slots per height at R = 8 [§5].

## 3. Is bullet 2 correct?

**Not in the reference spec.**

- **The trace.** Take a height still open at the end of round r, the case the
  bullet names. The last cohort of round r votes at the support cutoff of the
  round's last slot. Its aggregate is included by the block of the first slot
  of round r + 1, which completes the quorum and opens the next height. The
  first cohort of round r + 1 reads its source at the support cutoff of that
  same slot, sees the new height and votes for it.
- **The boundary plays no part.** Nothing in that sequence uses the round
  boundary. Round numbers only pick the XMSS leaf and the committee's slot
  (`eip8453/beacon-chain.md` L863–L867, L902–L917).
- **The result:** O1 with d = 1 has no stale votes at any R and any p [§2].

**What the bubble depends on instead:**

1. **The target rule.** A round freeze, or voters who keep the old target for
   the rest of the round, turns a cost of one cohort into a cost of one round:
   16 slots per height instead of 8 below p = 16/21 [§1]. Q19 §5 measured the
   same for "sticky voters" (`research/fg/free-running-committees/README.md`
   L267–L274).
2. **Inclusion latency against cadence,** ⌈L/c⌉ − 1. This is the real lever.
   d = 2 costs one slot per height at either round length (from 6 to 7 at R = 8,
   from 23 to 24 at R = 32) [§9]. Requirements already assume d = 2: "The
   proposer merges published aggregates at slot *i+2*"
   (`design/requirements.md` L65–L66).
3. **One vote per height and one leaf per round.** This is why a stale cohort
   cannot correct itself within the round.
4. **The committee rotation,** and only near 2/3 (above).

**Which option minimizes it.**

- **O1 with d = 1** when aggregation fits half a slot.
- **O5** when aggregation takes 0.5 to 1.5 slots, at the price of uneven blocks.
- **Units shorter than a slot (O3, O4) never win on height latency,** because
  the state advances only in blocks. They are equal or one slot worse at every
  point of [§3]. This is Q19's own "Do not sell this on latency"
  (`research/fg/free-running-committees/README.md` L140–L145).

## 4. The fast path

### Reading of Mikhail's proposal (an assumption)

The repo has no write-up of the Cambridge discussion. Cambridge was the
mid-October milestone (`poc/poc.md` L14). The nearest record is Q19 §5. It
credits "Mikhail Kalinin: the instant height switch (1532, 1535, 1541)"
(`research/fg/free-running-committees/README.md` L18), and defines "floating
heights, instant switch (Mikhail)": the next target is the "block completing
the 2/3 quorum (entry)", and voters switch "at once; previous-target votes keep
credit" (L242).

**The reading used here:**

- **(i) Where a height opens.** A height opens at the block whose state shows
  the previous height's quorum. That is "the height finalized in the previous
  block".
- **(ii) Where the target comes from.** Every vote takes its target from the
  latest block it has, not from the start of a round.
- **(iii) When voters switch.** At once.
- **Why it matters.** This is what lets a fast path advance a height in the
  slot after a quorum lands.

**How the reference already does it.** It implements (i)–(iii) (section 1).
The reading can differ from it in three places:

- **Finalized against justified.** The reference opens a height on
  justification. In good conditions this is the same block, because h−1 is
  finalized as h is justified (section 1, "Good conditions"). The two differ
  when the previous height is justified but not finalized: the reference then
  makes the height wait (`eip8453/beacon-chain.md` L2488–L2491).
- **The previous block against the FG confirmation node.** The reference's
  source must be fast-locked, with a vote slot of at least the current slot
  minus two, and it is read at or after the support cutoff. If Mikhail means
  the previous block's state, readable at the start of the slot, then early
  votes in a slot (O3/O4 units, or a fast path voting at T = 0) become
  possible. That is a change to the source rule.
- **"Optimistic" as a quorum seen off chain.** It may mean that voters advance
  on a quorum they have seen on the network, before it is included. The
  reference does not do that, and `boundary-pipelining.md` argues that
  certificates are unsafe beyond exact-target justifications (L125–L139).

### Two kinds of fast path

Both satisfy "nodes should also go the regular way"
(`properties/aggregation-broadcast.md` L447) if the fast vote is also sent on
its subnet.

**A. The same votes, carried faster.** Voluntary aggregators put a cohort's
regular votes, with the same data, leaf and signature, into the next block.

- **No spec change in signatures.**
- **It removes the stale cohorts of a longer duration:**
  - On an O2 regular path (d = 2) with 80 % of each cohort's votes carried
    this way: 6 slots per height instead of 7 at R = 8, p = 0.95.
  - At R = 32, half of the votes suffice: 23 instead of 24 [§6a].
- **The limit:** at most ⌈L/c⌉ − 1 cohorts per height. It does not move heights
  "within a few slots" at R = 32.

**B. More votes.** Validators on the fast path vote on each height as it opens.

| What it needs | Why | Evidence |
|---|---|---|
| The instant switch (no round freeze, no sticky target) | Under a round freeze the fast path gives one height per round: 8 / 32 slots per height even with 70 % of stake on it | [§6], "round freeze" rows |
| More than one FG signature per round | With one leaf per round the same 70 % gives one height per round: 8 / 32 slots, slower than the regular path alone at p = 0.95 (6 / 23) | [§6], "one leaf per round" rows |
| A leaf for each fast vote | At 1 slot per height that is R signatures per validator per round [§8]. `XMSS_LEAVES_PER_SLOT` = 8 with offsets 0–5 in use, so 2 are free per slot (`pq/beacon-chain.md` L396–L416; `eip8453/beacon-chain.md` L455) | [§8] |
| Gossip rules for votes outside the committee's slot | Today one attestation per validator and round, in its committee's slot, and the round is fixed by the latest committee slot that started | `eip8453/p2p-interface.md` L233–L234, L967–L968 |
| Separate aggregates per leaf | An aggregate holds one leaf's signatures, so fast votes aggregate per slot, apart from the round's regular votes | `eip8453/beacon-chain.md` L229–L231; `eip8453/validator.md` L274–L276; `research/pq/README.md` L83 |
| A look at `TIMEOUT_DELAY_SLOTS` | It equals `SLOTS_PER_ROUND`, so with 32-slot rounds a split at one height waits 32 slots before timeouts count, however fast the fast path | `eip8453/beacon-chain.md` L448 [§8] |
| Rewards that pay votes on short heights | Duty rows hold the target at the start of the validator's own slot. A vote for a height that opens and closes between two of its duties matches no row (the agent's reading; for part C) | `eip8453/beacon-chain.md` L1994–L2016 |

**What it gains** [§6]: with 70 % of stake on path B and its aggregate
includable 4 s after the support cutoff, one slot per height and 2 slots
(24 s) from block to finality at any R. With 16 s, 2 slots per height and 4.5
slots (54 s). With half of the stake: 3 slots per height at R = 8 and 12 at
R = 32.

**Per option:**

- **The fast path is orthogonal to O1–O5,** with two exceptions:
  - O4's units have no slot-indexed leaf to sign with.
  - O0's single burst is path B with one leaf per round, so one height per
    round.
- **Path A pairs naturally with O2:** a robust 2-slot duration on the regular
  path, with d = 1 when the fast way works.

### Does bullet 3 follow?

**As O2, yes.** With path A, the extra slot per height of a 2-slot regular
duration is paid only when the fast path fails [§6a]:

- 7 slots instead of 6 at R = 8;
- 24 instead of 23 at R = 32, +4.3 % [§9].

**As O5, no.**

- **Uneven blocks.** A cadence of 2 slots leaves every other block without a
  cohort to include. That is the unevenness bullet 1 warns against ("alternating
  slots that can contain 1 with slots that can contain 2 subrounds might be
  unfortunate", write-up L51). It also cuts against "Fair rewards for
  proposers" (`human`, `properties/README.md` L141–L143).
- **A small gain.** It saves one slot per height at R = 8 for p ≥ 0.9 and none
  at R = 32, p = 0.95 [§3].

**The premise is not needed.** Durations longer than a slot follow from
aggregation latency alone:

- At 12 s slots with A = 8 s (Q17's 4 s + 4 s), k = 2.
- At 6 s slots, k = 2 for either A.
- At 4 s slots, k = 2–3; at 3 s slots, k = 3–4.
- Seconds per height stay within 72–84 s at a 96 s round and p = 0.95 for every
  slot length tried [§7].

**One condition.** Under the reference rewards, a vote included one slot after
"the slot after its voting slot" keeps 0.875 of the attester's and 0.5 of the
proposer's prompt reward [§9]. An O2 regular path therefore has to move the
first inclusion slot to the end of the subround. That is the direction of
Yann's item 5 (write-up L55), and is for part C.

## 5. Time to justification and finality, and the 32-slot question

The table gives the mean over blocks from birth to justified and to finalized
[§6]. A block is justified when the first target at or after it is justified,
and finalized one height later.

| R | p | Path | Slots per height | To justified (slots) | To finalized (slots) | To finalized (s) |
|---|---|---|---|---|---|---|
| 8 | 0.95 | regular O1 (d = 1) | 6 | 8.5 | 14.5 | 174 |
| 8 | 0.95 | regular O2 (d = 2) | 7 | 10.0 | 17.0 | 204 |
| 8 | 0.67 | regular O1 / O2 | 8 / 9.14 | 11.5 / 13.2 | 19.5 / 22.4 | 234 / 268 |
| 32 | 0.95 | regular O1 (d = 1) | 23 | 34.0 | 57.0 | 684 |
| 32 | 0.95 | regular O2 (d = 2) | 24 | 35.5 | 59.5 | 714 |
| 32 | 0.67 | regular O1 / O2 | 32 / 33.04 | 47.5 / 49.1 | 79.5 / 82.1 | 954 / 986 |
| 8 / 32 | any of these | + fast path B, f = 0.7, 4 s / 16 s | 1 / 2 | 1.0 / 2.5 | 2.0 / 4.5 | 24 / 54 |
| 8 / 32 | 0.95 | + fast path B, f = 1/2, 4 s | 3 / 12 | 4.0 / 17.5 | 7.0 / 29.5 | 84 / 354 |
| — | — | Gasper today (epoch processing) | — | — | 79.5 (64–95) | 954 |

**The inconsistency.** Main idea 1: "We design it with 32 slot rounds in mind"
(write-up L7). Against it:

- **`design/requirements.md` L36:** "8-slot rounds are OK", and "Changes to this
  file are decisions" (L13). A 32-slot regular path is such a change, and should
  be dated as one.
- **"Degrades gracefully"** (`human`, `properties/README.md` L150–L153). Its
  proposal is to "fall back to about one epoch to finality, much faster
  otherwise". The 32-slot regular path takes 57 slots, 1.78 epochs, at p = 0.95.
  At 2/3 it takes Gasper's 79.5 slots [§6].
  - The largest round that meets about one epoch is R = 16: 29.5 slots with
    d = 1, 32.0 with d = 2, at p = 0.95 [§6b].
  - R must divide `SLOTS_PER_EPOCH` (`eip8453/beacon-chain.md` L483–L484), so
    R = 16 is the only step between 8 and 32.
- **"Fast progress in good conditions"** (`human`, L165–L169). With 32-slot
  regular rounds it rests wholly on the fast path, which main idea 2 leaves
  "for future work". Without one, R = 32 finalizes 3.9 times later than R = 8:
  684 s against 174 s, which is only 28 % under Gasper [§9].
- **"Uses the whole round"** (`human`, L145–L146: "Votes that arrive late should
  still count and still pay until the round ends"). `FG_REWARD_WINDOW` = 16
  slots is half a 32-slot round [§8]. The window would have to grow with R.
- **"Enables a safety gadget"** (`human`, L170–L171). With floating heights each
  height carries only the quorum: 71 % of stake at R = 8 and 68 % at R = 32 at
  p = 0.95 [§2]. Whether a safety gadget can use votes spread over consecutive
  heights is for the consensus side.

## 6. Recommendation: what the strawman should say

**Rules for the strawman** (the agent's proposal):

1. **Heights float, and rounds are accounting.**
   - Keep the reference rule: a height opens at the block that includes its
     quorum, and every vote reads its target from its own source.
   - No round freeze and no round-aligned or sticky target. Either one brings
     back the bubble of bullet 2, and caps any fast path at one height per
     round.
   - Fairness comes from previous-target credit and carry-forward, as Q19
     recommends (`research/fg/free-running-committees/README.md` L291).
2. **Rounds stay slot-aligned, and subrounds start every slot.**
   - One cohort's subround starts in every slot, so every block closes exactly
     one subround. That keeps blocks even (bullet 1, Fair rewards for
     proposers).
   - It also keeps the reference's per-slot duty rows, per-round leaves and
     committee rotation.
   - A clock that drifts or is shorter than a slot gains no height latency
     [§3]. It also makes 8.7 % of blocks carry votes of two rounds, which
     cannot share an aggregate
     (`research/fg/free-running-committees/README.md` L145).
3. **Subround duration is k = ⌈(S/2 + A)/S⌉ slots,** where A is the time from a
   cohort's read until its aggregate is includable.
   - k = 1 at 12 s slots if A ≤ 6 s, which is tight: leanVM's leaf plus one
     recursion takes 0.75–2.97 s before propagation, `research/pq/README.md`
     L78. The Shadow run reported a final proof at 5.43 s,
     `meetings/2026-10-27.md` L114.
   - Otherwise k = 2, as requirements' i + 2 already has it.
   - State the cost: k − 1 slots per height, avoidable in good conditions by
     fast path A.
   - Key "prompt" pay to the first block after the subround ends.
4. **One target vote per height and one regular FG signature per round,** as in
   the reference.
   - A fast path of kind B, if it comes, gets its own per-slot leaf and
     signs at most one vote per height.
   - Its votes have the same data, are counted by the same
     `process_attestation`, and also go the regular way.
   - Name it now as the extension point, so that compatibility ("we will take
     care that this is compatible") has a concrete meaning.
5. **Round length is a parameter with targets.** With R = 8 the strawman meets
   requirements.md and "about one epoch to finality". R = 32 for the regular
   path is a change to requirements.md and misses that target unless a fast
   path ships with it. R = 16 meets it. If the regular path uses 32 slots, say
   so as a decision, and pair it with `FG_REWARD_WINDOW` ≥ `SLOTS_PER_ROUND`.

**Left to the spec authors:**

- `TIMEOUT_DELAY_SLOTS` when a fast path exists.
- The pay of the cohort whose own slot opens a height (its duty row names the
  old target).
- Whether early units may read a source before the support cutoff.
- Leaf allocation for fast votes.
- Whether to keep the rotation's 9-slot gap. A fixed order removes the
  near-2/3 round-boundary cost [§2b] but loses the slot rotation.
- Whether a vote may ever count for a later height.

## 7. Open uncertainties

- **The reading of Mikhail's proposal** (section 4) is the agent's. It rests on
  Q19's credit, not on a record of the Cambridge discussion. If "optimistic"
  means advancing on a network certificate, the safety objection in
  `boundary-pipelining.md` applies, and the fast-path figures change.
- **A, the aggregation latency, decides between k = 1 and k = 2 at 12 s slots.**
  The 5.43 s Shadow figure does not say from which moment it counts, or whether
  delivery to the proposer is in it.
- **What the model leaves out.** Participation is spread evenly over cohorts.
  There are no forks, timeouts, gossip loss or random offline sets. In Q19,
  random offline sets moved the p = 0.8 point by 4 s
  (`research/fg/free-running-committees/README.md` L144).
- **The voting deadline is a TODO in the reference** (`eip8453/validator.md`
  L376–L377). So is aggregation, beyond who aggregates.
- **At a height boundary, votes for the new target race the block that
  opened it.** Gossip forwards only votes for the current or previous target of
  the head state ("MAY be queued until the target block is retrieved",
  `eip8453/p2p-interface.md` L1035). Not modelled.
- **Fast path B with f ≥ 2/3 of stake aggregated within 4 s is optimistic** at
  10^6 validators. The figures are a bound, not a forecast.
- **Rewards beyond progress are part C's.** That covers item 5's rule and the
  duty row of the opening slot.

## Files

- [`boundary.md`](boundary.md): this note.
- [`sim/boundary.py`](../sim/boundary.py): the simulator and every figure, Python 3 stdlib.
  `python3 boundary.py > ../results/boundary.md`, run in `sim/`, takes about 15 s.
- [`results/boundary.md`](../results/boundary.md): its output, sections §0–§9.
- [`sim/check_quotes.py`](../sim/check_quotes.py): checks that the 39 quotes of this note
  appear word for word at the cited lines, next to the quotes of the strawman's
  README. Last run: all found.
