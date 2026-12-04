---
title: "Strawman part C: rewards, proposer fairness and timing games"
date: 2026-12-03
provenance: agent
---

> **Provenance: agent.** An agent wrote this on 2026-12-03 for the parent agent, which is putting together Yann's strawman for PQ-DC networking from five parts. Part C tests three of Yann's claims from his write-up of 2026-12-03 ([`research/strawman/write-up-as-sent.md`](../write-up-as-sent.md), word for word as he sent it, items 4 and 5) and proposes inclusion and reward rules. Nobody has reviewed it. The model, the readings of Yann's text and of the spec, and all of the arithmetic are the agent's.
>
> **Numbers.** Every number below that is not a quote is printed by [`rewards.py`](../sim/rewards.py), whose output is in [`results/rewards.txt`](../results/rewards.txt). "out §N" points to a section of that output. "Section N" points to a section of this report.
>
> **Sources.** The repo is at `5d02de4`. The reference spec is ethereum/consensus-specs, branch `pq`, at `c8608e5`. It is cited as `eip8453/<file>.md L<a>–L<b>`, from the read-only checkout `/home/user/workspace/refs/cs-c8608e5`. The bid statistics are the 7 days to 2026-11-18, taken from [`builder_rewards.py`](../../pq-gasper/builders/sim/builder_rewards.py), which got them from the relay data APIs. The meeting notes are Gemini summaries.

> **Where it sits.** Part C, rewards and timing games, of the five analyses behind [the strawman](../README.md). It was moved here on 2026-12-03 from the agent's working folder. Its links and file names were updated, and nothing else was changed.

# Part C: rewards, proposer fairness and timing games

## Verdicts

| Claim (Yann, 2026-12-03) | Verdict |
|---|---|
| Item 4, bullet 1: "We want to make slots arbitrarily shorter. Attestations make up a large part of revenue (see builder post). Hence alternating slots that can contain 1 with slots that can contain 2 subrounds might be unfortunate." | **The premise holds. The conclusion holds for single proposals but is modest over a year. It argues about the reward rule, not about subround timing.** FG inclusion is 40.5 % of a PQ-DC proposal's revenue at the mean winning bid and 52.8 % at the median, and 60 % of its consensus part. A 1-or-2 alternation makes the low slot earn 24 % less than the high one (6 s slots, 4 s subrounds). Over a year it raises a home staker's CV only from 0.512 to 0.540, because the proposer lottery dominates. When slots are shorter than subrounds the effect is large: 25–67 % of proposals earn no FG reward, and the CV grows by a factor of 1.15–1.73. In every case an equal per-slot quota in the reward function removes it (out §2, out §3). |
| Item 4, bullet 4: "Shorter subrounds, means more continuous broadcasting / less timing games?" | **Not by itself.** If a proposer earns for whatever has completed when it builds, delaying the block pays 3.28 mETH/s for any subround length, 1.25× the mean MEV accrual. Shorter subrounds only make that gain smoother. If rewards are assigned by the schedule, nothing is gained by delaying, whatever the subround length. What remains is waiting for the rest of one's own reserved votes, which depends on the margin before the proposal and not on subround length. The rule removes the timing game. Subround length does not (section 5). |
| Item 5: "Only subrounds that fully completed before the end of a slot are up for rewards by the proposer. This makes sure as many attestations as possible are included - and optimistic progress is not at the detriment of fairness." | **Right in spirit, and it is the spec's own rule generalised. As written, it creates the alternation that bullet 1 objects to.** It has to be read on the protocol schedule; any reading based on what the proposer observed is uncheckable and reopens timing games and vote steering. Its two promises hold only with three additions: a designated reward slot, early inclusion credited to that slot's proposer, and decay counted from that slot (section 4). Add the cap per proposal from `design/incentives.md` and you get the quota rule recommended in section 6. |

## 1. The revenue premise

The builders post says of PQ Gasper: "Including one slot's votes pays the proposer 0.051 ETH: 0.0131 for head votes, 0.0131 for source and 0.0244 for target." (`posts/pq-gasper-builders.md` L20). The script reproduces this as 0.0506 ETH (out §1a). The reference spec pays the proposer in two ways:

- **FG inclusion.** The proposer of the slot after a voting slot is paid for that slot's duties: "An attester can earn up to `FG_ATTESTER_WEIGHT / WEIGHT_DENOMINATOR` of its base reward per duty when its attestation is included promptly, in the slot after its voting slot. That slot's proposer can earn `FG_PROPOSER_WEIGHT / WEIGHT_DENOMINATOR` of the same base reward." (`eip8453/beacon-chain.md` L190–L193). Here `FG_PROPOSER_WEIGHT` = 3 (L426) and `ROUND_REWARD_FACTOR` = 16 (L541), with one duty per validator per 8-slot round. A duty has a target part and, while a justification is pending, a finality part, each paid separately (L194–L196).
- **Head-vote inclusion.** One reward per seat, `total_base_rewards * HEAD_VOTE_WEIGHT // (WEIGHT_DENOMINATOR * SLOTS_PER_ROUND * HEAD_VOTE_COMMITTEE_SIZE)` (L2433–L2436), with 512 seats expected.

| Per slot, 12 s slots, 44.2 M ETH staked (out §1a, §1b) | PQ Gasper (builders post) | PQ-DC reference spec |
|---|---|---|
| Vote inclusion paid to the proposer | 0.0506 ETH | FG 0.0394 net (2 parts) or 0.0197 (target part only); head 0.0262 |
| Consensus total | 0.0506 | 0.0656 |
| FG share of the consensus part | n/a | **60.0 %** (42.9 % with the target part only) |
| Share of a proposal at the median bid, 0.0089 ETH | 85.0 % | FG **52.8 %**; FG + head 88.1 % |
| Share of a proposal at the mean bid, 0.0316 ETH | 61.6 % | FG **40.5 %**; FG + head 67.5 % |

- **"A large part" holds under PQ-DC.** FG inclusion alone is 4.4× the median bid and 1.2× the mean bid (out §1b).
- **It does not depend on the round length if issuance does not.** Per slot, the FG and head rewards both scale with `ROUND_REWARD_FACTOR / SLOTS_PER_ROUND`, so their ratio is 60/40 for any round length. With 32-slot rounds and `ROUND_REWARD_FACTOR` kept at 16, per-slot FG falls 4× to 0.0098 ETH, which is 20.5 % of a proposal at the mean bid. Scaling the factor to 64 keeps today's numbers (out §1d).
- **Slot length matters only through MEV.** If issuance per second is kept, the FG share stays 40.5 % when MEV scales with slot length. If MEV scales with its square root, the share is 35.7 % at 6 s and 32.7 % at 4 s (out §1e).
- **The fixed penalty doubles the proposer's exposure.** `settle_fg_slot` charges the assigned proposer for every duty, so its FG net is (2p − 1) of the maximum when it includes a share p of the duties. That is 90 % at p = 0.95, 80 % at p = 0.9, and −0.0394 ETH for a missed block (out §1c; `eip8453/beacon-chain.md` L1943–L1944 and L1974–L1984). Any rule that puts more duties on some slots than others puts more penalty on them as well.

## 2. Per-slot FG revenue for O0–O5

Model (out §2): one slot's mean FG budget is V(s) = 0.0394 ETH × s/12 (issuance per second kept), and subrounds carry stake in proportion to their cadence. **R5** is item 5 read on the schedule: a subround's prompt reward goes to the first slot that starts at or after the subround's nominal completion. **Q** is the quota rule of section 6.

| Option | Slot | Subrounds per slot | R5 per-slot FG, ETH (min–max) | R5 CV | Slots with no FG | Q CV |
|---|---|---|---|---|---|---|
| O0 all at once, 8-slot round | 12 s | 0.125 | 0–0.3149 | 2.646 | 87.5 % | 0 |
| O0 all at once, 32-slot round | 12 s | 0.031 | 0–1.2597 | 5.568 | 96.9 % | 0 |
| O1 subround = slot (spec) | 12 s / 6 s | 1 | 0.0394 / 0.0197 | 0 | 0 | 0 |
| O2, k = 2 (12 s) or k = 3 (4 s) | | 1 | constant | 0 | 0 | 0 |
| O3, m = 3 (Q19's free-running 4 s clock) | 12 s | 3 | 0.0394 | 0 | 0 | 0 |
| O3 as Q17 (23 units in a slot-aligned round) | 12 s | 2.875 | 0.0274–0.0411 | 0.115 | 0 | 0 |
| O4, c = 4 s | 10 s | 2.5 | 0.0262–0.0394 | 0.200 | 0 | 0 |
| O4, c = 4 s | 8 s | 2 | 0.0262 | 0 | 0 | 0 |
| O4, c = 4 s | 6 s | 1.5 | 0.0131–0.0262 | 0.333 | 0 | 0 |
| O4, c = 4 s | 5 s | 1.25 | 0.0131–0.0262 | 0.346 | 0 | 0 |
| O4, c = 4 s | 3 s | 0.75 | 0–0.0131 | 0.577 | 25 % | 0 |
| O4, c = 4 s | 2 s | 0.5 | 0–0.0131 | 1.000 | 50 % | 0 |
| O4, c = 6 s (1.5 slots per subround) | 4 s | 0.667 | 0–0.0197 | 0.707 | 33 % | 0.011 |
| O4, c = 12 s (today's slot, frozen) | 8 / 6 / 4 s | 0.667 / 0.5 / 0.333 | 0–0.0394 | 0.707 / 1.000 / 1.414 | 33 / 50 / 67 % | ≤ 0.022 |
| O5 subround = 2 slots, every 2 slots | 12 s | 0.5 | 0–0.0787 | 1.000 | 50 % | 0 |

- **R5 is even only when a whole number of subrounds completes in every slot.** That means s/c is an integer: O1, O2 and O3, and O4 when s/c is an integer. A subround that spans a whole number of slots but does not start every slot alternates between slots with and without FG reward (O5; O4 with c = 12 s at 6 s slots).
- **Q17 and Q19.** The Q17 row matches Q17's "2 vs 3" Problem 1, which was "accepted for now", with "it could be evened out in the reward function later" (`research/fg/pipelined-units/README.md` L118–L120). Q19 removed it by moving the clock: "Q17's 2-vs-3 unevenness ("Problem 1": 12.5 % of blocks carry two) disappears." (`research/fg/free-running-committees/README.md` L126).
- **A whole proposal is still uneven under R5.** With FG, head and the mean bid together, the low slot earns 24 % less than the high one at 6 s with 4 s subrounds, 51 % less at 4 s with 6 s subrounds, 58 % less under O5, and 96 % less under O0 with 32-slot rounds (out §2).

## 3. Yearly spread: one validator vs 10,000

A 32 ETH validator proposes 1.90 times a year at 12 s, 3.81 at 6 s and 5.71 at 4 s (stake-weighted selection, 44.2 M ETH). Its mean yearly FG inclusion revenue is 0.0749 ETH in every case. For comparison it earns 0.6496 ETH as an attester, 0.0500 ETH for head-vote inclusion and 0.0602 ETH from mean bids (out §3).

| Case | Proposals per year | P(no FG revenue) | P5–P95, ETH | CV, 1 validator | CV factor from the per-slot spread | CV, 10,000 validators |
|---|---|---|---|---|---|---|
| O1, 12 s | 1.90 | 14.9 % | 0–0.1575 | 0.725 | 1.000 | 0.0072 |
| O1 (or Q), 6 s | 3.81 | 2.2 % | 0.0197–0.1378 | 0.512 | 1.000 | 0.0051 |
| O4 c = 4, 10 s | 2.28 | 10.2 % | 0–0.1706 | 0.675 | 1.020 | 0.0067 |
| O4 c = 4, 6 s | 3.81 | 2.2 % | 0.0131–0.1443 | 0.540 | 1.054 | 0.0054 |
| O4 c = 6, 4 s | 5.71 | 2.2 % | 0.0197–0.1378 | 0.512 | 1.225 | 0.0051 |
| O4 c = 12, 4 s | 5.71 | 14.9 % | 0–0.1575 | 0.725 | 1.732 | 0.0072 |
| Q, 4 s | 5.71 | 0.3 % | 0.0262–0.1312 | 0.418 | 1.000 | 0.0042 |
| O5, 12 s | 1.90 | 38.6 % | 0–0.2362 | 1.025 | 1.414 | 0.0102 |
| O0, 8-slot round | 1.90 | 78.8 % | 0–0.3149 | 2.050 | 2.828 | 0.0205 |
| O0, 32-slot round | 1.90 | 94.2 % | 0–1.2597 | 4.100 | 5.657 | 0.0410 |

- **The lottery dominates; the alternation multiplies it.** The per-slot spread multiplies the CV of the proposer lottery by √(1 + CV²): 1.054 for a 1-or-2 alternation, more for the rest. For the operator with 10,000 validators everything averages out (P5–P95 within ±1.2 % of the mean under O1, and ±6.7 % even under O0 with 32-slot rounds).
- **Under R5, shorter slots smooth nothing once they are shorter than the subrounds.** With 12 s subrounds and 4 s slots, the home staker gets exactly today's 12 s lottery: P(no FG revenue in a year) 14.9 %, CV 0.725. Under Q it is 0.3 % and 0.418. R5 draws one reward per subround; Q draws one per slot.
- **MEV is noisier than the 1-or-2 alternation.** Since |mean − median| ≤ sd, the sd of a proposal's bid is at least 0.0227 ETH (CV ≥ 0.72) at 12 s. At 6 s the 1-or-2 alternation adds an sd of 0.0066 ETH per proposal, against a bid sd of at least 0.0114 (out §3).

## 4. Item 5 stated precisely, and tested

**Reading S (schedule), the one to keep.** Subround j has a nominal includable time e_j: its start, plus its vote window, plus its aggregation, all protocol constants. It has "fully completed before the end of a slot" when e_j is no later than the start of slot k (the end of slot k − 1). Its prompt reward, and its penalty, belong to the proposer of k(j), the first slot whose start is at or after e_j + δ. Nobody observes this: every node computes it from genesis time, the slot duration and the subround clock. The chain checks it with integer arithmetic on slot and subround numbers. For O1 it is exactly the spec's rule, "in the slot after its voting slot" (`eip8453/beacon-chain.md` L191–L192). The spec already separates progress from pay for early inclusion: "A vote included in its own voting slot only records activity for that slot." (L1796–L1797).

**Reading O (observation), to reject.** Here "completed" means the proposer held the full aggregate when it built its block. The chain cannot check this: it sees what a block contains, not when an aggregate existed. In practice it degrades to "the block that includes the votes gets paid", which has no reserved proposer.

| Property, with its tag | Reading S as written (R5) | With the section 6 rules |
|---|---|---|
| Fair rewards for proposers (`human`, `properties/README.md` L141–L143) | Equal in expectation; per proposal, CV 0.12–0.35 for non-integer 1 < ρ < 3 and 0.58–1.41 for ρ < 1 (ρ = subrounds per slot). Reading O fails it outright (section 5, steering) | Even (CV ≤ 0.022) |
| Fair rewards for validators, "which unit you vote in" (`human`, L138–L139) | Margins to the reward slot differ by unit, from 0 to 8 s (out §4b). Zero-margin units miss prompt inclusion more often; only rotation evens this out (Q19) | Every unit gets at least δ |
| Uses the whole round (`human`, L145–L147) | Unaffected for 8-slot rounds. Fails for 32-slot rounds: `FG_REWARD_WINDOW` = 16 covers half a round (out §1d) | Window ≥ round length + quota lag |
| Fairness: "as long as one aggregator is honest, all attestations that were on time are included" (`human`, `aggregation-broadcast.md` L215) | Not touched: a reward rule acts after delivery. Under reading O an aggregator moves the reward by timing its proof | Not touched |
| No timing games: "no incentive for timing games (ideal)" (`human`, L372) | No game over who gets which reward. Waiting for one's own reserved votes still pays where the margin is 0 (section 5) | Removed down to stragglers |
| Incentive compatibility (`human-inspired`, L365–L367) | Aggregators are still unpaid. No aggregator can move a reward from one proposer to another | Same |
| Fair to proposers (`human`, L385–L387) | The penalty makes FG net (2p − 1) of the maximum (out §1c). A 2-subround slot doubles both what is at stake and the merging work | Even exposure |
| Fair inclusion and rewards (`human-inspired`, L396–L398) | Same expected pay per proposal. Delay differs by unit through the margin | Same pay, delay at least δ |
| `incentives.md`: "at most one vote per epoch" (L17) | The spec pays once per round, four times per epoch at 8-slot rounds. 32-slot rounds would agree with it | n/a |
| `incentives.md`: "capped per proposal … one proposal pays for at most about V/S votes" (L18–L20) | Broken: a 2-subround slot pays 2 units, an O0 slot pays R | Q is that cap, with the excess carried to the next slot |
| Spec: prompt inclusion, decay over `FG_REWARD_WINDOW`, penalty "At the end of the first inclusion slot" (L198–L203) | Correct for O1 only. For O2–O5 and O0, "first inclusion slot" must become the reward slot k(j) | Anchored at k(j) |

Item 5's two promises:

- **"As many attestations as possible are included."** The rule adds no inclusion. It pays once a subround is complete, so a proposer gains nothing from a partial aggregate. That needs a reserved proposer (section 5). Inclusion itself is still decided by the margin and by late rewards.
- **"Optimistic progress is not at the detriment of fairness."** This holds only if early inclusion changes neither who is paid nor how much. Under the spec, a vote that is in a block before its first inclusion slot is not paid until some block includes it again. Under O2, O4, O5 and O0 that gap grows. Hence rule R4 in section 6.

## 5. Timing games, by option

Amounts are per vote part (target or finality), in units of the duty's base reward b.

| Game | O0 | O1 | O2 | O3 | O4 | O5 | Size |
|---|---|---|---|---|---|---|---|
| A proposer delays its block to catch one more subround | reading O only | O only | O only | O only | O only | O only | 3.28 mETH/s at any subround length, the per-second proposer FG issuance. One 4 s subround is a jump of 0.0131 ETH, a 1 s subround 0.0033 ETH (out §4a) |
| An aggregator or proposer shifts a subround's completion across a slot boundary | reading O only | same | same | same | same | same | Under S a late proof moves nothing. It costs the reserved proposer 0.094 b and the attester 0.094 b, and gives the next includer 0.047 b (out §4c) |
| A proposer waits for its own reserved votes (cells: share of a slot's reserved stake due right at the proposal under R5) | 100 % | 100 % | 100 % | 33 % (Q17 35 %) | 20–50 % | 100 % | 7.9e-4 ETH per 1 % of a slot's votes at 12 s (out §1f, §4b). A margin δ removes it |
| Validators delay their votes | no gain anywhere | | | | | | An FG vote names no head (`eip8453/beacon-chain.md` L602–L617). One slot late costs 0.094 b of the 0.375 b prompt net (out §4c) |
| An operator steers its votes into its own blocks (Conclusion 1) | with a reserved proposer: loses at every delay | | | | | | −0.047 b at d = 1, falling to −0.748 b at d = 15, and negative at every d from 1 to 15 (out §4c). Without one it gains: α(2 − α) of all FG proposer revenue, 1.90× its share at α = 0.10 (out §4d) |
| Grinding for, or attacking, high-value slots | R5: one slot in R | none | none | none | non-integer ρ | every other slot | Q removes the differences in slot value |

- **Bullet 4 does not hold, for the reasons in the verdicts.** Shorter subrounds help only in one narrow sense: under reading S with a zero margin, a smaller share of a slot's reserved stake falls due right at the proposal (33 % for O3 against 100 % for O1). A margin δ achieves the same for every option.
- **The spec's late-reward curve is what stops steering.** It pays a late includer 0.5, 0.26 and 0.15 of the prompt gross at 1, 2 and 3 slots (out §1f), always less than the attester loses by the delay. If a late proposer were instead paid 1/8 of what the attester gets (the prompt ratio), steering would still lose, but only 0.012 b at d = 1, and the victim would lose 8× what the operator does (out §4c, variant). Do not raise it.

## 6. Recommended inclusion and reward rules

- **R1, rewards from the schedule only.** A committee's prompt reward and its penalty belong to a reward slot that is computed from protocol constants. Nothing depends on when a block was published or what a proposer saw. This removes every game over who gets which reward (section 5).
- **R2, an equal quota per slot.** Order committees by nominal completion and number them g. The reward slot is k(g) = L + ⌊(g + φ)/M⌋, where M = committees per round × slot length / round length. L and φ are constants fixed once (the script searches for them) so that every k(g) is at or after completion + δ, with the least extra wait. This is `incentives.md`'s cap per proposal with the excess carried forward in order.
  - Per-slot CV ≤ 0.022 in every case computed, and 0 where M is an integer.
  - The reward slot comes at most 1–2 slots after R5's, or R − 1 for O0 (out §5).
  - It is unchanged from today's rule for O1, O2, O3, and for O4 when s/c is an integer.
  - Count committees rather than stake, so that the formula stays integer arithmetic. Per-slot stake then varies a little with consolidation.
- **R3, a margin δ.** δ is the time an aggregate needs to reach any proposer. With δ = 2 s, every committee's reward slot starts at least 2 s after its completion in every case computed (out §5).
- **R4, the spec's clock anchored at k(g).**
  - "Prompt" means on chain by the end of k(g). The penalty is charged at the end of k(g). Decay counts from k(g).
  - A vote that is in a block before k(g) (fast path, optimistic progress) counts toward quorums at once and is credited to k(g)'s proposer and to the attester at the prompt rate. It does not need to be included again.
  - The includer of such a vote gets nothing, so nobody is paid to delay a block in order to catch fresh votes.
- **R5, keep the reserved proposer and the spec's late curve.** Do not pay late inclusion closer to the attester's rate (section 5).
- **R6, a window that covers the round.** Use `FG_REWARD_WINDOW` ≥ round length + L. 16 slots is enough for 8-slot rounds. 32-slot rounds need at least 32 + L, plus `ROUND_REWARD_FACTOR` = 64 to keep per-slot revenue (out §1d).
- **R7, O0 needs R2.** Without it, the one proposer after each burst takes 0.3149 ETH (8-slot rounds) or 1.2597 ETH (32-slot rounds), and 94.2 % of home stakers earn no FG inclusion revenue in a year (out §2, out §3).

With R1–R4, no profitable timing game was found in section 5. What is left is a proposer waiting for stragglers of its own quota, worth 7.9e-4 ETH per 1 % of a slot's votes at 12 s.

## 7. Issues in the intuitions, and inconsistencies with the property set

1. **The contradiction Yann noticed is real, and it lives in the reward rule.** Item 5 read literally produces the 1-or-2 alternation of item 4. The quota (R2) decouples reward slots from subround completions. After that, rewards no longer decide whether subrounds should match slots, and the decision can rest on networking (parts A and B). This is also what Q17 deferred ("it could be evened out in the reward function later").
2. **Shortening slots under a frozen subround does not spread rewards.** Under R5 the yearly lottery follows the subround count, not the slot count: 12 s subrounds at 4 s slots look the same as 12 s slots (out §3).
3. **Main idea 1, 32-slot rounds, against binding parameters.** `design/requirements.md` L36–L37 say "Budget: **8-slot rounds are OK** (~96 s at 12 s slots); **4-slot rounds are a stretch goal**", and "Changes to this file are decisions — date them" (L13–L14). The spec has `SLOTS_PER_ROUND` = 8 (`eip8453/beacon-chain.md` L479). On rewards:
   - `ROUND_REWARD_FACTOR` must become 64, or proposer FG falls to 0.0098 ETH per slot.
   - `FG_REWARD_WINDOW` = 16 would break "Uses the whole round".
   - On the plus side, 32-slot rounds would make the spec agree with `incentives.md`'s "at most one vote per epoch", which the 8-slot spec does not (that file's own open item asks how it fits rounds shorter than an epoch).
4. **Main idea 2 and item 5's "optimistic progress".** `aggregation-broadcast.md` L455 (agent text) has: "Where pay follows the slot of inclusion, a fast path raises a vote's pay when it brings a newly payable part of the vote into an earlier block, and a vote that cannot take it goes without that." R4 makes pay independent of the inclusion slot up to k(g). Without R4, the spec does not pay a vote included early until it is included again.
5. **Main idea 3b, "even use of ressources across the round".** Under R5 with non-integer ρ, block contents alternate along with rewards: with 6 s subrounds and 4 s slots, one block in three has no newly completed subround and the other two have one each, 1.5× the mean (out §2, per-slot pattern). Under Q, proposers are paid for equal shares.
6. **Item 6b, a deliberately tight bitfield cap.** Scattered late votes compress worst, so a tight cap works against "Uses the whole round" and makes the late rewards of R6 moot. This is for parts D and E to check.
7. **Earlier worries confirmed.** The Gemini notes record "Roberto Saltini warned that decoupling risks sacrificing proposer reward fairness" (`meetings/2026-10-26-breakout.md` L140), and that "subrounds help reduce proposal reward variance" and Yann's "worry about skewed rewards for large entities like Binance or Lido" (`meetings/2026-10-27.md` L90). The numbers agree: decoupling under R5 costs per-proposal fairness, and O0 without a quota is the extreme case. Large entities gain only if no proposer is reserved (section 5, α(2 − α)).

## 8. Open uncertainties

- **Bids.** The bid statistics cover one week, and only their median, p75, p90 and mean are known. How MEV per slot scales with slot length (a = 1 or 0.5) is assumed.
- **Steady state assumed.** The model assumes full participation and both parts of a duty present. With the target part only, FG is 42.9 % of the consensus part.
- **Cost of late aggregates.** The cost of merging one more late aggregate under PQ is not modelled. Whether 4.55e-05 ETH per 1 % of a slot's votes, at 8 slots late, pays for it is open (out §1f).
- **The proposer penalty.** It leaves marginal incentives unchanged, but it doubles the damage per vote a griefer withholds, and it costs 0.0394 ETH per missed block. Whether it should stay is not settled here.
- **Selection and votes.** Proposer selection is taken as proportional to stake. A PQ replacement for RANDAO may differ. Head votes are taken to be unaffected by the subround choice.
- **Delays are not costed.** The timing-game figures count gains only, not the cost of a late block (orphan risk).
- **The reading of item 5 is the agent's.** "Instead they are chosen such that" might instead mean that subround durations are chosen so that each completes inside a slot.

## Files

- [`rewards.md`](rewards.md): this report.
- [`sim/rewards.py`](../sim/rewards.py): the model. Stdlib only, deterministic, runs in about 2 s. `python3 rewards.py > ../results/rewards.txt`, run in `sim/`.
- [`results/rewards.txt`](../results/rewards.txt): its output, cited above as out §1–§5.
