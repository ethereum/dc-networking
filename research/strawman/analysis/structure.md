---
title: "Strawman part A: slots vs subrounds, the structure options, timing and load"
date: 2026-12-03
provenance: agent
---

> **Provenance: agent.** Written 2026-12-03 by an agent, as part A of five, for the parent agent that integrates Yann's strawman for the networking of PQ decoupled consensus. Yann asked for a strawman that meets the property set, and to "call out issues in my intuitions, or inconsistencies with property set". No person has reviewed this file. Every number that is not a quote is printed by [`structure.py`](../sim/structure.py) into [`results/structure.md`](../results/structure.md) (section numbers "§n" below point there), and is the agent's arithmetic. The quotes are word for word from the files named next to them.

> **Where it sits.** Part A, slots against subrounds, of the five analyses behind [the strawman](../README.md). It was moved here on 2026-12-03 from the agent's working folder. Its links and file names were updated, and nothing else was changed.

# Slots vs subrounds

## In short

- **Recommendation: one cohort per slot, and a duration of k slots.** Every slot starts one subround: the reference's schedule of one block of committees per slot, and its send rule, "at or after the support cutoff". Its aggregate first counts in the block of slot s + k, not s + 1. At 12 s slots and 32-slot rounds, k = 2. This is requirements.md's "vote in slot *i*, aggregate in *i+1*, include in *i+2*". As slots get shorter, k grows: at 12/8/6/4 s, k is 2/2/3/4 on the slow benchmark machine and 2/3/4/5 on a staking machine (§5). That keeps the time from a vote to its block between 9 and 21 s by machine, and at 18 s on every machine at 12 s (§5). Every block then carries exactly one cohort at every slot length (§2).
- **Is item 4 a real contradiction?** Not between the bullets themselves. They mix two quantities. Bullets 1 and 4 are about **cadence**, how often a subround starts. Bullets 2 and 3 are about **duration**, how long one lasts until its aggregate is in a block. Only cadence decides how many subrounds a slot gets. Only duration decides how much PQ proving fits, and how many cohorts are still in flight when a height switches. With cadence = 1 slot and duration = k slots, bullets 1 and 3 and the load half of bullet 4 all hold. Bullet 2 is a cost of any pipeline, and it is smallest with slot cadence (§6).
- **The one real tension is item 5 with free-running subrounds.** "Only subrounds that fully completed before the end of a slot are up for rewards by the proposer" brings back the 1-or-2 blocks of bullet 1 wherever the cadence does not divide the slot. At a 4 s cadence that is 1/2 at 6 s and 2/3 at 10 s (§2). Under slot cadence, item 5 says that the first inclusion slot of cohort s is s + k, and every block gets one.
- **The reference cannot keep its own "prompt" slot under PQ.** It pays in full only "in the slot after its voting slot", for a vote cast "at or after the support cutoff". With P1's 4 s vote window, that shape needs slots of at least 14.3 s on the fastest benchmark machine, 21.0 s on the slow one and 35.5 s on a staking machine (§5). So at 12 s every cohort lands at s + 2. Under the reference's decay and penalty, the attester then nets 0.75 of a prompt vote, and the proposer nets **0 per block** instead of +1 (§9). The first inclusion slot has to move to s + k. That belongs to part C, and the structure depends on it.

## Parameters and what is assumed

| | Value | Source |
|---|---|---|
| V | 1,000,000; 716,800; 250,000 | 716,800 is leanVM's PQ Gasper workload, 32 × 16 × 1,400 ([`research/pq/README.md`](../../pq/README.md) L25–L26). The consolidated case, **250,000**, is the agent's choice, for two reasons. Practitioners name it as a cap: "a very generous cap such as 500k or 250k" (discord F38, quoted in [`properties/aggregation-broadcast.md`](../../../properties/aggregation-broadcast.md) L65). And at 8-slot rounds it puts 31,250 votes in a slot, which is PQ Gasper's slot at 1M (§0). So it is the point where the reference's 8-slot round carries no more per slot than the 32-slot round at 1M |
| Slot | 12, 8, 6, 4 s | Yann: "We want to make slots arbitrarily shorter" |
| Round | 8 and 32 slots | `SLOTS_PER_ROUND` = 8 (`eip8453/beacon-chain.md` L479 at `c8608e5`). Yann: "We design it with 32 slot rounds in mind" |
| Subnets | 64; a node backs 2 | Yann's strawman; [`properties/aggregation-broadcast.md`](../../../properties/aggregation-broadcast.md), "Nodes on a subnet" |
| Vote | leanXMSS 2,404 B; 4–5 copies received (4.5 used) | [`research/pq/README.md`](../../pq/README.md) L22, L33 |
| Leaf proof (1,400 sigs) / 16 → 1 merge | fast 0.36 / 0.38 s; slow 1.45 / 1.52 s; 209 / 303 KiB | leanVM `benchmarks.json` at `035eff47a`, read 2026-11-17: 32-core EPYC 9355P and 8-core Ryzen 7 PRO 8700GE ([`research/pq/README.md`](../../pq/README.md) L25–L28) |
| Staking machine | 3.63 / 4.05 s | Core Ultra 7 155H at 4 threads, discord F28 ([`eth-rnd-discord.md`](../../pq-aggregation/background/eth-rnd-discord.md) L239; L236: "it's taking 4 seconds with 4 dedicated cores") |
| Vote window W | 4 s | Q17's P1: "**At least 4 s before aggregation.** Every voter, wherever it sits on the globe, keeps the propagation budget it has today (geo-fairness)." ([`pipelined-units/README.md`](../../fg/pipelined-units/README.md) L32). Tested in §5 and §8 |
| AC deadlines | head votes due 25 %, support cutoff 50 %, view freeze 75 %; payload due 50 % | `eip8453/fork-choice/local-store.md` L70–L72; `specs/gloas/validator.md` L47 at `c8608e5` |

**The agent's model** (stated, not measured):
- **Aggregation tree.** One leaf proof per subnet and cohort, split above 1,400 votes. One merger level 16 → 1, two for O0. The proposer merges what it includes, plus one head-vote proof. A proof crosses a topic level in 1 s, Weave v0's hand-over budget. Part D owns the real tree.
- **Proving times.** A leaf under 1,400 signatures is not credited with a faster proof. §5 shows the variant that credits it.
- **Includable and included.** A cohort is includable at first send + send spread + W + leaf + hop + merge + hop. A block includes it if the proposer's merge is done by the block's slot start.
- **Sends.** Votes reach their subnet spread over 1.5 s after the send: "peak propagation occurring between 500 milliseconds and 1.5 seconds" ([26 Oct breakout](../../../meetings/2026-10-26-breakout.md) L130, Gemini's notes).
- **Units.** Loads count signature bytes only. Seconds are wall clock.

## The options, as cadence and duration

Cadence is how often a cohort starts. Duration is what the option's shape gives a cohort, from its first send to the block that is meant to carry it. The last column is what happens with PQ timing on the slow benchmark machine (§4). Figures are at 12 s slots, V = 1M and 32-slot rounds.

| | Cadence | Duration in the option's shape | Send → block, slow machine | Votes per cohort / per subnet |
|---|---|---|---|---|
| O0 all at once | 1 round | none set | 18 s | 1,000,000 / 15,625 |
| O1 subround = slot (reference) | 1 slot | 0.5 slot: support cutoff → next slot | 18 s: it slips a slot | 31,250 / 488 |
| O2 k = 2 (requirements.md) | 1 slot | 1.5 slots | 18 s | 31,250 / 488 |
| **O2a (recommended)** | **1 slot** | **k − 0.5 slots, k from the slot length** | **18 s** | **31,250 / 488** |
| O3 Q17 units | 4 s, 3 per slot | 8 s to landing, then the next block | 12–20 s: it slips | 10,526 / 164 |
| O4 Q19 free-running | 4 s, its own clock | W + A, then the next block | 12–20 s | 10,526 / 164 |
| O5 subround = 2 slots | 2 slots | 1.5 slots | 18 s | 62,500 / 977 |

O2p is O2a with each cohort's sends paced over [50 %, 75 %) of its slot.

## Comparison

V = 1M, 32-slot rounds. Slow benchmark machine unless a column says otherwise.

| Option | Completions per slot, min/max, at 12 / 8 / 6 / 4 s (§2) | Peak/mean vote load at 12 s (§3) | FG vote bytes in [0, 50 %) of the slot, 12 s (§3) | Shortest slot keeping the shape, fast / slow / staking (§5) | Cohorts in flight at a height switch, 12 s (§6) |
|---|---|---|---|---|---|
| O0 | 0/1 everywhere | 256 | 0 % | any slot; P1 fails on bandwidth (§8) | 0 |
| O1 (reference) | 1/1 when it holds; never holds at ≤ 12 s | 8.0 | 0 % | 14.3 / 21.0 / 35.5 s | 0 if it held; 1 as it slips |
| O2 (k = 2) | 1/1, while it holds | 8.0 | 0 % | 4.8 / 7.0 / 11.9 s | 1 (3.1 % of a round) |
| **O2a** | **1/1 at every slot length** | **8.0 (O2p: 4.0)** | **0 %** | **any: k = 2 / 2 / 3 / 4 at 12 / 8 / 6 / 4 s** | **1 (3.1 %)** |
| O3 (Q17) | 2/3, 1/2, 1/2, 0/1 | 2.7 | 67 % | fast machine only (A + merge ≤ 4 s) | 5 (5.3 %) |
| O4 (Q19) | 3/3, 2/2, **1/2**, 1/1 | 2.7 | 67 % | any; even only at multiples of 4 s | 5 (5.3 %) |
| O5 | 0/1 everywhere | 16.0 | 0 % | 4.8 / 7.0 / 11.9 s | 0 |

## Findings, question by question

### 1. Votes per subround and per subnet (§1)

- **The round length sets the cohort.** 8-slot rounds put 125,000 votes in a cohort at 1M, which is 1,953 per subnet and two leaf proofs each. 32-slot rounds put 31,250, which is 488 per subnet.
- **32 slots at 1M is PQ Gasper's slot.** 31,250 per slot (§0). At 716,800 it is 22,400 per slot, which is leanVM's benchmark workload, cut into 64 subnets of 350.
- **The 4 s grids cut cohorts to a third.** O3 and O4 have 10,526 votes per cohort, 164 per subnet, at 1M and 32-slot rounds. At 250k that falls to 41 per subnet.
- **O0 makes one cohort of everyone.** 15,625 votes per subnet at 1M: 768 leaf proofs and two merger levels (§4).

### 2. Completions per slot (§2)

- **Slot cadence: always one.** O1, O2 and O2a give 1/1 at 12, 8, 6 and 4 s, by construction.
- **O4, a free-running 4 s cadence:** 3/3 at 12 s, 2/2 at 8 s, **1/2 at 6 s**, 1/1 at 4 s. The cadence table in §2 generalises it. A slot gets ⌊L/c⌋ or ⌈L/c⌉, so it is even only when c divides L: 2/3 at 10 s, 1/2 at 5 s, and 0/1 once c > L.
- **O3, Q17:** 2/3 at 12 s. Its rule, "A unit must finish inside its round" ([Q17](../../fg/pipelined-units/README.md)), makes it 1/2 at 8 s and 0/1 at 4 s, both at the first slot of the round.
- **O5 and O0:** 0/1 at every slot length.

### 3. FG load over time, and the AC's slot (§3)

- **The mean does not depend on the option.** It is V / round seconds. At 1M a node on 2 subnets receives 1.6 Mbit/s at 32-slot rounds and 6.3 Mbit/s at 8-slot rounds, per copy, at 12 s. That is 7 and 28 Mbit/s at 4.5 copies. At 4 s slots with the same round in slots it is 21 and 85 Mbit/s.
- **The peak does.** Peak over mean, at 12 s and 32-slot rounds:
  - O0: 256, a 400 Mbit/s burst per node per copy, which no node takes. §8 drains it.
  - O1, O2 and O2a: 8.0.
  - O5: 16.0.
  - O3 and O4: 2.7.
  - O2p, paced over a quarter slot: 4.0. O2h, paced over half a slot: 2.0, at the cost of 12 % of the FG bytes spilling into the next block's quarter.
  
  So pacing the sends inside a slot-cadenced cohort gets most of what a 4 s cadence gets.
- **Where it lands in the slot, at 12 s.** O3 and O4 put **67–70 %** of FG vote bytes into [0, 50 %), the block and head votes up to the support cutoff. The +0 s unit votes while the block propagates.
  - O1, O2 and O2a send at the support cutoff and put 0 % there, and 100 % into [50 %, 75 %): the payload, at Gloas's `PAYLOAD_DUE_BPS` = 50 %.
  - O2p puts 76 % in the payload quarter and 24 % after the view freeze.
- **At 4 s slots nothing fits a quarter of the slot.** A quarter is 1 s, shorter than the 1.5 s a send takes to spread. O2p spills 7 % into the next block's quarter, and O3 and O4 put 100 % into [0, 50 %).
- **Who said what.** Roberto's concern in the [26 Oct breakout](../../../meetings/2026-10-26-breakout.md) L80 is goldfish (head) votes, which sit in [25 %, 50 %). The notes have both halves of the slot busy: "the second part of a slot is computationally heavy due to execution layer payload processing and propagation", and "the first part of the slot is crucial for payload and blob column propagation" (L116).
- **What the support cutoff buys.** It keeps FG votes off the fork-choice path of block → head votes, and leaves them on the payload. No quarter is empty.

### 4. From a vote to includable, and to inclusion (§4)

- **The pipeline after the votes.** Vote window, leaf proof, merges, hops and the proposer's merge come to 7.1 s on the fast machine, 10.5 s on the slow one and 17.7 s on the staking one, for one 32-slot cohort at 1M (§4, "Pipeline pieces").
- **That is a duration in seconds.** It does not shrink with the slot, and it barely depends on the cohort: a leaf proof is one step whatever its size up to 1,400.
- **Send to block, at 12 s.** O2a takes 18 s on all three machines. O4 takes 8–16 s on the fast machine and 12–20 s on the slow one, depending on where the unit falls. O0 takes 18 s on the fast and slow machines and 30 s on the staking one.
- **Shorter slots.** At 6 s and 4 s, O2a takes 9–21 s and 10–18 s, by machine.

### 5. Does it fit, and how short can the slot get (§5)

- **O1, the reference: no.** The vote is at 50 % and the block is at the next slot start, which leaves 0.5 L.
  - With W = 4 s it needs slots of 14.3 / 21.0 / 35.5 s.
  - With W = 2 s it still needs 10.3 / 17.0 / 31.5 s.
  - At 12 s the largest vote window that fits is 2.88 s on the fast machine. None fits on the slow or the staking machine.
- **O1 with the vote at the slot start:** 7.2 / 10.5 / 17.8 s, and all FG traffic falls on the block.
- **O2 and O5, k = 2:** 4.8 / 7.0 / 11.9 s. So requirements.md's *i+2* holds at 12 s on every machine, with 0.3 s of slack on the staking machine. It holds to 8 s only on benchmark machines.
- **O3, Q17's 4 s + 4 s:** holds only on the fast machine. On the slow one, A (4.97 s) alone is more than the 4 s phase, before the proposer's merge (1.52 s).
- **O0 and O4 have no designated slot,** so they "work" at every slot length. O4's shape is in seconds, and only its per-slot count changes.
- **O2a: k = ⌈(0.5 L + W + A + merge) / L⌉.**
  - 2 / 2 / 3 / 4 on the slow machine, 2 / 3 / 4 / 5 on the staking machine, at 12 / 8 / 6 / 4 s.
  - The same with leaves credited by size, but for one or two cells.
  - Pacing over [50 %, 75 %) costs one more slot in a few cells, among them 3 instead of 2 on the staking machine at 12 s.

**P1, tested** (§8):
- **The bandwidth side.** One cohort's subnet votes for a node on 2 subnets take:
  - 6.8 s at 50 Mbit/s with 4.5 copies at 1M and 8-slot rounds, which does not fit 4 s;
  - 1.7 s at 32-slot rounds;
  - 54 s for O0.
  
  A 50 Mbit/s node takes at most 1,155 votes per subnet in 4 s at 4.5 copies, so at 1M a round needs at least 13.5 cohorts.
- **Measurements in the repo point the same way.** With BLS votes "the 95th percentile takes 1,962 ms" ([`attestation-broadcast.md`](../../../properties/attestation-broadcast.md) L35, ethresear.ch 28). In the agent's PQ Shadow study, 1,560 votes per subnet left 16 % of the votes missing at a 4 s deadline ([`aggregation-broadcast.md`](../../../properties/aggregation-broadcast.md) L466).
- **Verdict.** P1's 4 s is a floor, not a comfortable budget, under PQ. It holds at 32-slot rounds at 1M, or at 8-slot rounds from about 250k. Relaxing it to 2 s would let the reference's O1 fit at 12 s on the fast machine only (it needs 10.3 s), and would lower O2's thresholds to 3.5 / 5.7 / 10.5 s (§5). Neither changes the recommendation.

### 6. What changes in the spec when the slot changes (§10)

- **O1 and O2.** The cadence follows the slot. O1's shape breaks below 14.3–35.5 s. O2's fixed *i+2* breaks below 4.8–11.9 s.
- **O2a.** The cadence follows the slot and the duration does not. Four things change:
  - a new constant, an FG inclusion delay of k slots;
  - the reward clock, so that `process_fg_rewards` and `settle_fg_slot` count from voting slot + k, which is part C. Today it is `delay = Slot(age - 1)` and `voting_slot = state.slot - 1`, `eip8453/beacon-chain.md` L1834 and L1950;
  - `SLOTS_PER_ROUND`, to keep the round's seconds: 32 / 48 / 64 / 96 for 384 s at 12 / 8 / 6 / 4 s;
  - `FG_REWARD_WINDOW`, to keep its seconds: 16 / 24 / 32 / 48.
  
  With one committee per subnet and slot, `ATTESTATION_COMMITTEES_PER_ROUND` = 64 × the round, which is the reference's 2,048 at 32 slots. Only 32 divides `SLOTS_PER_EPOCH` = 32, as the reference requires (L483). Shorter slots at a 384 s round need longer epochs too, or a round that halves in seconds, at 2× the per-second load (§3, mean table).
- **O3.** The number of units per slot changes, and the grid breaks where 4 s does not divide the slot. At 6 s that means 3 s units or 6 s ones.
- **O4.** Nothing changes in the unit clock. Which block a unit counts in changes, rounds straddle slots and epochs, and the unit count C must be coprime with the units per slot. That is Q19's §3 list.
- **O5.** As O2, with the 0/1 blocks kept.

## Yann's item 4, bullet by bullet

1. **"alternating slots that can contain 1 with slots that can contain 2 subrounds might be unfortunate". Holds.**
   - **Revenue.** Yann's builders post puts a slot's source and target inclusion at 0.0131 + 0.0244 ETH, from "Including one slot's votes pays the proposer 0.051 ETH: 0.0131 for head votes, 0.0131 for source and 0.0244 for target" ([`posts/pq-gasper-builders.md`](../../../posts/pq-gasper-builders.md) L20). That is 0.0375 ETH, 4.2× the median builder payment of 0.0089 ETH (L18).
   - **The swing.** A 1-or-2 block earns 67 % or 133 % of the mean FG pay, **±1.4 median builder payments**. O5 alternates 0 % and 200 % (§9).
   - **Where it happens.** O4 at 6 s, 10 s and 5 s, O5 always, and Q17 at the round start.
   - **Where it does not.** It is about cadence, and slot cadence never has it.
   - **Bearing on properties.** This is `human` "Fair rewards for proposers" ([properties](../../../properties/README.md) L141), and the reason Roberto "warned that decoupling risks sacrificing proposer reward fairness" ([26 Oct breakout](../../../meetings/2026-10-26-breakout.md) L140).
2. **"If subrounds match slot length, we cannot pipeline the first and last subround … only in the case where finality didn't advance". The cost is real; its cause is not matching.**
   - **What it is.** The cohorts that start before the quorum-completing aggregate is visible cannot switch target.
   - **What sets it.** The pipeline's depth in seconds, about 12–21 s, not whether cohorts match slots.
   - **The numbers at 12 s on the slow machine.** One cohort under O2 and O2a, 12.5 % of an 8-slot round and **3.1 %** of a 32-slot round. **Five** cohorts under O4, 21.7 % and 5.3 % (§6).
   - **Why O4 is worse.** O2a's cohort starts at the support cutoff, after the including block is visible (25 %). That quantisation saves a cohort that a 4 s grid loses.
   - **Only no pipelining removes it.** Cadence ≥ duration, as in O5 (0 cohorts), at the price of bullet 1.
   - **What helps.** Longer rounds dilute it, 4× from 8 to 32 slots. Their votes still pay: the reference says "A later proposer can still include the vote for payment even if the height advances or the checkpoint finalizes" (`eip8453/beacon-chain.md` L205–L206), so the cost is progress, not reward (Q19 §5 recommends the same, previous-target credit). Whether the round end is special at all depends on how targets are frozen at round starts, which is part B.
3. **"perhaps we can lean into subround = 2*slot?" Holds as a duration, fails as a cadence.**
   - **As a duration.** Two slots is what PQ needs at 12 s: O2 with k = 2 fits every machine at 12 s, and down to 7.0 s on the slow one.
   - **As a cadence (O5).** It doubles the cohort to 62,500 at 1M and 32-slot rounds. It doubles the peak over mean to 16 from 8. And it gives 0/1 blocks.
   - **So.** Subround = 2 slots in duration, with one starting every slot, is O2. That is what requirements.md already says.
   - **With the fast path.** A fast path through voluntary aggregation can then give the speed, while the regular path keeps its slack.
4. **"Shorter subrounds, means more continuous broadcasting / less timing games?" Half holds.**
   - **Continuous broadcasting.** A 4 s cadence lowers peak over mean from 8.0 to 2.7. Pacing a slot-cadenced cohort's sends gets 4.0 over a quarter slot.
   - **What a shorter cadence costs.** Proofs have a fixed size, so it triples them.
     - Leaf proofs per slot: 190 instead of 64, which is 760 aggregators instead of 256 at the reference's 4 per vote.
     - Proof bytes per node: 3.30 instead of 1.11 Mbit/s, which is **2.1×** the vote bytes instead of 0.71×, at 1M and 32-slot rounds. At 250k it is 8.4× (§7).
     - The 4 s grid also puts 67 % of the FG votes into the block and head-vote half of the slot.
   - **"Less timing games" does not follow.** If pay follows inclusion, a shorter cadence gives a proposer a gain at every c seconds of delay: 4 s instead of a slot. If pay follows item 5's schedule, as in O2a's s + k, no delay gains anything at any cadence. The property is `human` "no incentive for timing games (ideal)" ([`aggregation-broadcast.md`](../../../properties/aggregation-broadcast.md) L372). Item 5's schedule-based rule is what serves it, not the cadence.

## Recommendation for the strawman

**At 12 s slots:**
- **Round.** 32 slots, one cohort per slot, so 31,250 votes per cohort at 1M. Committees: one per subnet per slot, 64 per slot, the reference's 2,048 per round, on 64 subnets. The reference's rotation of slots between rounds is kept.
- **Sends.** At the support cutoff, which is the reference's rule. Pacing up to [50 %, 75 %) is a client knob that keeps the shape, and halves the peak to 4.0× the mean.
- **Window and inclusion.** W ≥ 4 s. The cohort is includable in the block of slot s + 2, and item 5 applies with first inclusion slot s + 2.
- **Slack.** Between the proposer's merge and its slot: 10.9 s on the fast machine, 7.5 s on the slow one, 0.3 s on the staking one (§5).
- **If aggregators and proposers run staking-class machines,** take k = 3 for slack, or let proposers rely on builders as Yann's `human` "Fair to proposers" allows.

**Scaling to shorter slots:**
- **What stays.** One cohort per slot, sends at the support cutoff, and k from the slot length: **k = 2–3 at 8 s, 3–4 at 6 s and 4–5 at 4 s** (slow benchmark / staking machine).
- **The round.** Keep it at 384 s: 64 slots at 6 s and 96 at 4 s, or 32 slots at 2× and 3× the per-second load.
- **The reward window.** `FG_REWARD_WINDOW` in seconds.
- **What it gives.** Send-to-block stays at 9–21 s at every slot length. Blocks stay 1/1 at every slot length.

**What it rests on:**
- **The first inclusion slot moves to s + k.** Without that, a k = 2 pipeline nets the proposer 0 per block under the reference's decay, because the proposer of s + 1 pays the penalty for duties it could not include. Part C.
- **A tree whose merges fit one merger level.** Part D.
- **8-slot rounds at 1M fail P1 on a 50 Mbit/s node,** at 6.8 s against 4 s. Main idea 1's 32 slots, or consolidation to about 250k at 8 slots, are what make P1 hold (§8).

## Inconsistencies with the property set and the binding files

1. **The reference's prompt slot against P1 and PQ** (above). Under the reference's decay and penalty a k = 2 pipeline nets the attester 0.75 of a prompt vote and the proposer 0 per block (§9). At k = 3 the proposer nets −0.47 per block. "A prompt target vote or finality pair pays each party twice its penalty" (`eip8453/beacon-chain.md` L201–L202). This collides with `human` "Fair rewards for proposers", and with Incentive compatibility, unless the first inclusion slot follows the structure.
2. **requirements.md's timing invariant against "arbitrarily shorter" slots.** The file reads "a subround's votes are **aggregated in the next slot**" (L40), and "The proposer merges published aggregates at slot *i+2*" (L65). That holds down to 7.0 s on the slow machine and 11.9 s on the staking one (§5). Below that it has to read *i+k*. The file says "Changes to this file are decisions", so the change needs Yann's date. Its "8-slot rounds are OK" also stands against main idea 1's 32-slot regular path, by the P1 numbers above.
3. **Main idea 1 against `FG_REWARD_WINDOW` = 16 and `human` "Uses the whole round"** ("Votes that arrive late should still count and still pay until the round ends", [properties](../../../properties/README.md) L145). With 32-slot rounds a vote from the round's first slot stops paying at slot 16 of the round's 32.
   - "Until the round ends" also gives the first cohort a window of R − k slots and the last almost none.
   - That clashes with `human` "Fair rewards for validators", "Rewards shouldn't depend on location or on which unit you vote in" (L138). A window that is the same for every vote is the reading that fits both. Part C.
4. **Item 5 against bullet 1,** whenever subrounds run on their own clock (above). Item 5 is consistent with bullet 1 only under slot cadence.
5. **Item 3b, "even use of ressources across the round"** holds across slots for slot cadence. Within the slot it does not: every cohort sends at the support cutoff, a peak 8× the mean. Pacing gives 4×.
   - Q17 and Q19 even out the slot but overlap the block (§3).
   - Barnabé's one-shot O0 is the opposite extreme: a peak of 256× the mean, and at 1M a burst that a node on 2 subnets drains in 54 s at 50 Mbit/s and in 2.70 s at 1 Gbit/s, at 4.5 copies (§8). A paced O0, "a whole round signed at once and sent slowly, by paced pull" ([Yann's deck](../../../personal/yann/2026-12-02-aggregation-strategy.html), slide "One-shot or continuous gossip"), is a different design: its votes reach aggregators over a round.
6. **Bullet 1's premise, "Attestations make up a large part of revenue".** It holds under the builders post's figures, 4.2× the median builder payment. Those are Gasper's. The reference's FG weights (`FG_ATTESTER_WEIGHT` 24, `FG_PROPOSER_WEIGHT` 3, L425–L426) were not converted to ETH here.
7. **Fair vote timing**, `human`: "A validator should not be forced to send at a bad time, e.g. right before a deadline" ([properties](../../../properties/README.md) L132).
   - Slot cadence gives every cohort the same in-slot moment, the support cutoff, 4 s or more before its aggregators' cutoff.
   - The 4 s grids give a third of the cohorts the +0 s moment, during block propagation, and need Q18 and Q19's rotation to be fair.

## Interactions with the other parts

- **B, the round boundary.** §6's in-flight cohorts are the size of the boundary problem: 1 cohort, 3.1 % of a 32-slot round, under O2a at 12 s. Whether the round end matters at all is B's question.
- **C, rewards.** The first inclusion slot at s + k (§9), the reward window in seconds, and item 5 as "first inclusion slot = s + k".
- **D, the tree.** The duration rests on one merger level and a 1 s hop. A second level adds a hop and a merge, 1 s plus 0.38–4.05 s by machine, which may raise k by one at short slots. Proof bytes overtake vote bytes at small cohorts: 2.84× at 250k with 32-slot rounds and one cohort per slot (O1 = O2a in §7). So at consolidated V, 64 subnets of leaf proofs are wasteful, and D may want fewer leaves per cohort.
- **E, the audit.** Items 1–7 above.

## Open

- **The 1 s hop and the single merger level are budgets, not measurements.** On a staking machine the slack at 12 s with k = 2 is 0.3 s, so a slower hop or a second level moves it to k = 3.
- **How the AC's payload window [50 %, 75 %) takes the FG burst** at the support cutoff: 12.5 Mbit/s per node per copy at its peak, times the copies received (§3). That needs a simulation with the payload and blobs. Prioritisation (26 Oct, Kamil's next step) is the complement.
- **Leaf proofs well under 1,400 signatures.** Their proving time is not in the benchmark, and §5's linear variant changes k in only a few cells.
- **Reward weights.** The swing in ETH under the reference's own weights was not computed.

## Files

- [`sim/structure.py`](../sim/structure.py): the model. Run `python3 structure.py`, standard library only, about a second. It checks itself against Q17, Q19 and research/pq (§0).
- [`results/structure.md`](../results/structure.md): every table it prints.
- Sources read: `ethereum/consensus-specs` `pq` at `c8608e5`, which branch tip `66f143e` does not change for eip8453 (as the task states). Also this repo at `5d02de4`, and Yann's write-up of 2026-12-03 ([`research/strawman/write-up-as-sent.md`](../write-up-as-sent.md), word for word as he sent it).
