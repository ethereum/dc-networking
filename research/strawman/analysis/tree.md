---
title: "Strawman part D: the aggregation tree and the final aggregate"
date: 2026-12-03
provenance: agent
---

> **Provenance: agent.** Written 2026-12-03 by a subagent, as part D of five for the PQ-DC networking strawman that Yann asked for. He wanted it in writing and as a slide deck, and also asked to "call out issues in my intuitions, or inconsistencies with property set". It evaluates the two trees, the cap on the final aggregate, woven and voluntary aggregation, and blobs, from his write-up of 2026-12-03. No person has reviewed it. The readings of his text, every figure and the recommendation are the agent's. Quotes are word for word.
>
> **Sources.**
> - Yann's write-up: [`research/strawman/write-up-as-sent.md`](../write-up-as-sent.md), word for word as he sent it, cited as "write-up L*n*".
> - This repo at `5d02de4`.
> - The reference spec: `ethereum/consensus-specs`, `pq` branch at `c8608e5`, cited as `eip8453/<file>.md L<a>–L<b>`.
> - leanVM's numbers as `research/pq/README.md` gives them: `benchmarks.json` at `035eff47a`.
>
> **Numbers.** Every figure that is not a quote is printed by [`tree.py`](../sim/tree.py) or [`final_aggregate.py`](../sim/final_aggregate.py). Both are Python 3 stdlib and run in about 1 s. Their combined output is in [`results/tree.txt`](../results/tree.txt), and "§n" below names a section of it. The scripts import functions from `research/pq-aggregation/dispersed-assignment/sim/dispersal.py` and `research/pq-aggregation/weave/budget.py` without changing them. This is arithmetic, not simulation:
> - bytes are one copy unless copies are stated;
> - times are benchmark figures added up;
> - resilience counts roles per slot, with the aggregators known, unless "machines" is said.

> **Where it sits.** Part D, the aggregation tree and the final aggregate, of the five analyses behind [the strawman](../README.md). It was moved here on 2026-12-03 from the agent's working folder. Its links and file names were updated, and nothing else was changed.

# Part D: the aggregation tree and the final aggregate

## 1. Recommendation

**One sentence.** At 32-slot rounds take Option 1, plus a lightweight lane for the proposers of the last 8 slots. At 8-slot rounds take Option 2's shape with **4** aggregation subnets instead of 16. Keep the reference's limit of 16 vote values per block, and set the byte cap per *slot* rather than per *subround*.

| | 32-slot rounds (the design point) | 8-slot rounds (the later optimisation) |
|---|---|---|
| Tree | **Option 1, height 3.** 64 vote subnets. 64 publicly drawn aggregators per slot, each proving 4 subnets along a line of a 4 × 4 × 4 grid (4 layers, k = 4). The 64 proofs go on `attestation_aggregate`. The proposer merges what it holds | **Option 2's shape with k = 4, height 4.** 64 vote subnets. 4 leaf aggregators per subnet (one subnet each, so 256), layer *j* on aggregation subnet *j* (4 aggregation subnets, each a complete cover). 4 publishers per aggregation subnet each merge their layer's cover. The global topic admits those 16 and the proposers of the last 8 slots |
| Load per leaf proof | 1,953 signatures at 1,000,000 (1,400 at 716,800): one PQ Gasper committee (§2) | The same (§2) |
| Lane for slow proposers | The proposers of the last 8 slots may each publish one merged full-slot proof per slot, on a topic every node joins ([builders note](../../../posts/pq-gasper-builders.md) L51) | The "+ 8" of the 16 + 8 |
| Final aggregate | Entries (data, round, scope, compressed bits), with scope one of (subround, committee), (subround) or (round), as in write-up L57. **At most 16 vote values (data, round) per block**, as `MAX_ATTESTATIONS_PQ`. Data and bits capped at `max(8 · 2^20 bits / slots_per_round, 16 KiB)`, which is Yann's number indexed by slots instead of subrounds: 32 KiB at 32-slot rounds, 128 KiB at 8-slot rounds. One merged proof per block | |

**What it meets, and by how much (1,000,000 validators).** In the agent's reading, baseline 1 sets the bar (Few aggregators, [properties](../../../properties/aggregation-broadcast.md) L489–L492).

- **One vote:** 4 roles at both round lengths. That equals baseline 1. Option 2 as written reaches 16, but at 4 times the proving (§2, §4).
- **Finality progress** (more than a third of a slot):
  - 32-slot rounds: 37 roles, against baseline 1's 24. In machines, 29 to 34 under a measured node list against 18 to 21 ([properties](../../../properties/aggregation-broadcast.md) L334, aggregate figures from the dispersed note).
  - 8-slot rounds: 88 for a proposer on the 4 aggregation subnets. 24 for a proposer on the global topic only, which falls to 16 if the past proposers do not read the aggregation subnets (§4).
- **Proving:** 4 signatures per vote, so 125,000 per slot at 32-slot rounds (the same as baseline 1) and 500,000 at 8-slot rounds (the same as Weave v0 and upstream's carry-over) (§2).
- **Topic every node joins:**
  - 32-slot rounds: 16 to 64 leaf proofs, 3.3 to 13.1 MiB per slot. That is baseline 1's footprint, and 64 is Yann's bar.
  - 8-slot rounds: at most 24 merged proofs, 0.3 to 7.1 MiB.
  - The lane adds at most 8 merged proofs (§2; builders note: 2.4 MiB for k = 8).
- **Fairness** ("as long as one aggregator is honest, all attestations that were on time are included"):
  - It holds at 32-slot rounds for a proposer on `attestation_aggregate`. No role stands between an aggregator and the proposer.
  - At 8-slot rounds it holds for a proposer on the aggregation subnets. For a proposer on the global topic only, it also needs an honest publisher of a layer whose leaf for the vote is honest, or an honest past proposer that reads the aggregation subnets.

**What it misses.**

- **Merges on the critical path at 32-slot rounds.** Yann wants "merges should be on the non-critical path" ([properties](../../../properties/aggregation-broadcast.md) L458). At 32-slot rounds the proposer merges 24 to 72 proofs, head votes included: 3 to 6 merges in 2 levels before its block. On the staking machine 3 merges are 12.0 s (§2, §3). A slow proposer needs the lane or a builder.
- **The lane's resilience.** A proposer that reads only the lane depends on 8 known past proposers.
- **Late pickup.** Neither round length has a sweep for votes that missed the leaf cutoff.
- **Incentives.** Nothing pays leaf aggregators, publishers or past proposers.
- **The reference's merge.** Both trees need a merge that unites proofs. Under the reference's in-order merge, Option 1's 64 woven proofs of one vote value need 37 of a block's 16 places (§7; Weave draft v0 found the same for its own layout).
- **Merging time at 8-slot rounds.** A full-cover publisher does 5 merges: 1.9 to 7.6 s on the benchmark machines and 20.0 s on the staking machine (upper figures). A global-only proposer therefore gets the votes in the block of slot i+2 at best, and i+4 on staking machines. That costs the attester 12.5 % of gross pay at i+2 under the reference's decay, and 25 % net of the fixed penalty (§3).

**Why not the alternatives.**

- **Option 1 at 8-slot rounds.** It either proves 7,812 signatures per aggregator (4 times PQ Gasper's load: 2.0 to 8.1 s on the benchmark machines, 20.1 s on the staking machine) or has 1 aggregator per vote (one vote 1, finality 22) (§2–§4). Yann's rule "aggregators don't have higher load then in the current pq gasper specs" ([Weave README](../../pq-aggregation/weave/README.md) L55) excludes the first.
- **Option 2 as written (k = 16).** It proves every vote 16 times: 2,000,000 signatures per slot at 8-slot rounds, 1,024 leaf roles, 16 aggregation subnets of 13.1 MiB each per slot. That is 4 times the k = 4 variant, for one-vote resilience of 16 instead of 4 and the same 24 on the global path (§2, §4).
- **Weave v0 at 8-slot rounds.** Same leaves and proving. Its woven quarter-mergers cut the merged path at 12 roles, against 24, and leave 2.5 % of votes without an honest path at β = 1/3, against 1.2 to 1.4 % (§4). What it has over the variant is 1 merge per merger in the good case instead of 5 (§3).

## 2. The readings that make the trees countable

| Yann's words | Reading used (the agent's) | Alternative and what changes |
|---|---|---|
| "Option 1: 64 subnets, height 3" (write-up L48) | Height counts the levels on a vote's path: vote, intermediate aggregate, the block's final aggregate. PQ Gasper is height 3 in this count | — |
| "1 interwoven intermediate aggregate per subnet per RANDAO selection" | Each slot a public RANDAO-seeded draw (as `compute_aggregation_committee`, `eip8453/beacon-chain.md` L923–L945) picks one aggregator per subnet, 64 in all. Each proves its subnet woven with 3 others on a grid line, so d = k = 4 ("cube" layers, [dispersed note](../../pq-aggregation/dispersed-assignment/README.md) L214) | Lines reshuffled per RANDAO epoch: 30 to 35 instead of 37 (dispersed note L213) |
| "64 intermediate aggregates in global topic to proposer" | All 64 may publish on the topic every node joins, one message each per slot. A later layer stays silent when the union of what it has verified covers its signers, so the good case is 16 | Without that rule, 64 every slot |
| "Option 2: height 4: 16 subnet aggregators are put into 16 aggregation subnets: each agg subnet spans all committees" (write-up L49) | Every vote subnet has 16 leaf aggregators, and the *j*-th of each is in aggregation subnet *j*. So each aggregation subnet carries one complete cover of the slot. Leaf proofs are held at PQ Gasper's load: a leaf takes 1 vote subnet at 8-slot rounds (64 per aggregation subnet, 1,024 in all) and a grid line of 4 at 32-slot rounds (16 per aggregation subnet, 256 in all) | 16 woven leaf aggregators per aggregation subnet at every round length. That is the same at 32-slot rounds, and 4 times PQ Gasper's load at 8 |
| "global aggregation topic for the best possible aggregate of the past 16 aggregates" | One publisher per aggregation subnet merges its cover and publishes it. A past proposer merges the 16 covers into the best aggregate | — |
| "allowing only the 16 + 8 past proposers" | Senders on the global topic: the 16 publishers and the proposers of the last 8 slots (the builders note's k = 8), one message each per slot: 24 | The last 24 proposers: also 24 senders, and the same 24 to cut the global path if they read the aggregation subnets |

## 3. Comparison at 1,000,000 validators

The agent's figures (§2–§4). "Roles" are aggregators, publishers or mergers silenced in one slot, with the aggregators known.

| | Option 1, 32-slot | Option 1, 8-slot | Option 2 as written, 32 / 8-slot | Option 2 with k = 4, 8-slot (recommended) | Weave v0, 8-slot | Baseline 1, PQ Gasper |
|---|---|---|---|---|---|---|
| Votes per slot | 31,250 | 125,000 | 31,250 / 125,000 | 125,000 | 125,000 | 31,250 |
| Leaf roles × signatures each | 64 × 1,953 | 64 × 7,812 (4× load) | 256 / 1,024 × 1,953 | 256 × 1,953 | 256 × 1,953 | 64 × 1,953 |
| Signatures proved per vote | 4 | 4 | 16 | 4 | 4 | 4 |
| Senders on the topic every node joins | 64 | 64 | 24 | 24 | 16 | 64 |
| MiB per slot on it, good to worst | 3.3–13.1 | 3.3–13.1 | 0.3–7.1 | 0.3–7.1 | 1.2–4.7 | 3.3–13.1 |
| Merges per merging role | none | none | 1 / 5 | 5 | 1–5 | none |
| Proposer's merges before its block (global topic) | 3–6 | 3–6 | 1 | 1 | 1–3 | 1 |
| One vote: roles | 4 | 4 | 16 (1 if the proposer reads one aggregation subnet) | 4 | 4 | 4 |
| Finality: roles | **37** | 37 | 24 global path (16 if past proposers don't read the aggregation subnets); 6 / 22 on one aggregation subnet; ≥ 162 / 352 on all 16 | 88 on the 4 aggregation subnets; 24 (16) global only | 88 leaves; 12 mergers | 24 |
| No honest path, each role faulty w.p. 1/3 | 1.2 % | 1.2 % | 0.000004 % global; 33 % on one aggregation subnet | 1.2 % (1.4 % without past proposers) | 1.2 % leaves; 2.5 % merged path | 1.2 % |
| Fairness as Yann states it | Holds | Holds | Conditional on an honest publisher on the path | Conditional, global-only proposers | Conditional on an honest merger | Holds |
| First block with the votes: EPYC / Ryzen / staking PC | i+1 / i+2 / i+3 | i+1 / i+2 / i+4 | i+1 / i+2 / i+2 (32-slot); i+2 / i+2 / i+4 (8-slot) | i+2 / i+2 / i+4 | i+1 / i+2 / i+2 | i+1 / i+2 / i+2 (the spec waits 2) |

Notes on the table:

- **Option 1 in machines.** At 32-slot rounds it is the dispersed note's "aggregators on 4 whole subnets" with cube layers. Finality there is exact at 37, and `tree.py` §4 finds the same attack. In machines: "Under a measured node list the 64 roles sit on 52 to 60 machines, and finality breaks at 18 to 21 machines under the `pq` layout and at 29 to 34 under the grid layers. In the approximations it is 20 to 24 and 33 to 37" ([properties](../../../properties/aggregation-broadcast.md) L334). The voters' own level is "22 to 102 machines" measured (L308). These are aggregate figures from the repo. No per-node data is used here.
- **At 716,800.** The shapes are the same, at 1,400 signatures per leaf: exactly leanVM's benchmark subnet at 8-slot rounds on 64 subnets (§1, §2).

## 4. Counting the trees

### Shape (§1)

At 1,000,000, a slot carries 125,000 votes with 8-slot rounds and 31,250 with 32-slot rounds. The second is exactly a PQ Gasper slot.

- **On 64 subnets** that is 1,953 or 488 votes per subnet per slot.
- **The bar.** Yann's bar is "64 aggregators is already baseline for PQ gasper, (so we should avoid having more on the global topic)" ([properties](../../../properties/aggregation-broadcast.md) L499). With 4 provers per vote at PQ Gasper's load of 1,953 signatures per proof, a slot needs 4 × 31,250 / 1,953 = 64 proofs at 32-slot rounds, which is the bar. At 8-slot rounds it needs 256, which is 4 times the bar.
- **What follows.** Height 3 fits 32-slot rounds, and 8-slot rounds need a level that merges before the topic every node joins. This is the decisive arithmetic of part D.

### Bytes and verification per slot (§2)

| | Topic every node joins | Other topics |
|---|---|---|
| Option 1 | 16 to 64 leaf proofs at 209 KiB: 2.3 to 9.1 Mbit/s per copy, 10.3 to 41.1 Mbit/s at 4.5 copies. Verifying takes 0.16 to 1.34 s per node | — |
| Option 2 as written | 1 to 24 merged proofs at 303 KiB: 0.9 to 22.3 Mbit/s at 4.5 copies | Each aggregation subnet carries 13.1 MiB per slot at 8-slot rounds (64 leaf proofs) or 3.3 MiB at 32-slot rounds. All 16 together: 209.0 or 52.2 MiB |
| Option 2 with k = 4 | As Option 2 | 4 aggregation subnets of 13.1 MiB (8-slot) or 3.3 MiB (32-slot) |

- **Votes, for scale.** The votes of one subnet are 4.7 MiB per slot at 8-slot rounds and 1.2 MiB at 32-slot rounds. A node on 2 subnets takes 29.4 or 7.4 Mbit/s at 4.5 copies.
- **The proofs are not the heaviest load at 8-slot rounds.** The votes are.

### Work and time (§2, §3)

- **Leaf proofs, scaled linearly from 1,400 signatures (an assumption).**
  - 1,953 signatures: 0.5 s on the 32-core EPYC, 2.0 s on the 8-core Ryzen, 5.0 s on the staking mini PC at its upper figures.
  - 7,812 signatures (Option 1 at 8-slot rounds): 2.0, 8.1 and 20.1 s.
- **Merges:** 0.38 / 1.52 / 4.0 s each on the same three machines. For Option 1's proposer on the staking machine, the 3 merges of the good case take 12.0 s (§3).
- **The timeline.** A vote is cast at 6.0 s into slot i. Then 1.8 s of collecting and 1.0 s per handover (budgets, as Weave v0 uses them), and the proposer's own merges before its slot. The table above gives the first block on each machine.
- **What a slot of delay costs.** Under the reference's rewards, `r = (7/8) * (23/24)**(d - 1)` with a taper (`eip8453/beacon-chain.md` L1759–L1765), an attester keeps:

  | Included in the block of | Gross | Net of the fixed penalty |
  |---|---:|---:|
  | Slot i+1 | 1.000 | 1.000 |
  | Slot i+2 | 0.875 | 0.750 |
  | Slot i+3 | 0.838 | 0.676 |
  | Slot i+4 | 0.798 | 0.596 |

  Height is paid for in reward, unless the reward design (part C) stops counting slots this early.

### DoS resilience and a vote without an honest path (§4)

- **Option 1, cube.** One vote takes 4 roles. Finality takes 37, and the annealing attack finds 37, which matches the dispersed note's exact value. The `pq` layout of the same 64 roles takes 24.
- **Option 1 at 8-slot rounds, at PQ Gasper's load.** With d = k = 1: one vote 1, finality 22. With d = k = 2 on a ring (2 times the load): one vote 2, and an attack at 23.
- **Option 2 as written, by what the proposer reads:**

  | Proposer reads | One vote | Finality, 8-slot | Finality, 32-slot |
  |---|---:|---:|---:|
  | All 16 aggregation subnets | 16 | 352 | ≥ 162 for all but 1e-9 of shuffles; an attack at 174 |
  | One aggregation subnet | 1 | 22 | 6 |
  | The global topic only | 16 | 24 | 24 |

  The global-only 24 is the 16 publishers and the 8 past proposers, and it falls to 16 if the past proposers only read the global topic.
- **Option 2 with k = 4.** One vote takes 4 roles. Finality takes 88 at 8-slot rounds and 37 at 32-slot rounds for a proposer on all 4 aggregation subnets, and 22 or 6 for a proposer on one of them. For a proposer on the global topic only it takes 24, or 16. The cheapest attack silences all 24 senders. Any mix costs more, because the leaves of a layer cost 22 at 8-slot rounds, or at least 6 lines per grid direction at 32-slot rounds, against 4 publishers.
- **A vote without an honest path, each role faulty with probability 1/3 independently:**
  - k = 4: 1.234568 %. k = 1: 33.3 %. k = 2: 11.1 %.
  - Option 2 as written: 0.000002 % on all 16 aggregation subnets. On the global topic only, 0.000004 % when the past proposers read everything, and 0.008235 % when they don't.
  - Option 2 with k = 4, global only: 1.234587 %, or 1.361091 % without the past proposers.
  - Weave v0's merged path: 2.453894 %.

## 5. The properties

The property names and tags are those of [`properties/aggregation-broadcast.md`](../../../properties/aggregation-broadcast.md) at `5d02de4`. Line numbers are for that file. "Rec." is the recommendation: Option 1 and the lane at 32-slot rounds, Option 2 with k = 4 at 8-slot rounds. The scores are the agent's.

| Property (tag, line) | Option 1 | Option 2 as written | Rec. |
|---|---|---|---|
| Integrity (`human-inspired`, L187) | Holds: nodes verify before forwarding, and `process_stark` checks the block (`eip8453/beacon-chain.md` L2286–L2298). Both share the open leaf-index issue (specs 27) | Holds, the same | Holds |
| Sybil resilience (`agent-inspired`, L194) | 64 drawn senders, one message each per slot: ≤ 64 × (209 + 16) KiB = 14.1 MiB (§5) | Global ≤ 24 × (303 + 16) KiB = 7.5 MiB. An aggregation subnet takes 64 (8-slot) or 16 (32-slot) senders | As Option 1 at 32-slot rounds. At 8-slot rounds 24 on the global topic and 64 per aggregation subnet. The lane: 8 |
| Finality progress (`human`, L213) | 37 at 32-slot rounds, against 24. At 8-slot rounds 37 only at 4 times the load, or 22 | 24 (16) on the global path. 6 / 22 on one aggregation subnet | 37 (32-slot). 88 or 24 (16) at 8-slot rounds |
| Fairness (`human`, L215) | Holds: no level between an aggregator and the proposer, given no displacement (forward any proof that adds a signer, and compare coverage with the union) | Global-only proposers also need an honest publisher on a path with an honest leaf. One-aggregation-subnet proposers need that subnet's one leaf | Holds at 32. Conditional at 8, for global-only proposers |
| Complete (`human`, L251) | Holds for timely votes. Getting 1,953 votes per subnet per slot (8-slot) to the aggregators is not shown: the repo's gossipsub study "has every class of node keep up with 300 signatures per subnet and slot and none with 1,600, under PQ Gasper's deadline" ([Weave draft](../../pq-aggregation/weave/draft-v0.md) L160). At 32-slot rounds it is 488 | The same | The same |
| Reach (`external`, L257) | Up to the leaf cutoff, with no sweep | The same. 16 leaves per vote are 16 places to arrive at | The same as Option 1 |
| Tolerates asynchrony (`human`, L265) | Needs leaves that prove every vote value they collected. A block holds 16 values (`MAX_ATTESTATIONS_PQ`) | The same | The same, and §6 below |
| DoS resilience (`human`, L283) | One vote 4. Finality 37 | One vote 16 (global) or 1 (one aggregation subnet). Finality 24 (16) | One vote 4. Finality 37 / 88 / 24 |
| Censorship resistance (`human`, L340) | 4 colluding aggregators: 1.2 % at β = 1/3 | 16 for proposers on all aggregation subnets, and through the 24 senders on the global path | 4: 1.2 %. The proposer can always leave votes out |
| Byzantine tolerance (`human-inspired`, L354) | (1/3)^4 per vote | ≈ 0 for a global-only proposer when the past proposers read the aggregation subnets | (1/3)^4 |
| Incentive compatibility (`human-inspired`, L365) | Nothing pays an aggregator (`get_fg_rewards` pays the attester and the including proposer, `eip8453/beacon-chain.md` L1759) | Also unpaid: 16 publishers doing 1 to 5 merges each, and 8 past proposers | Unpaid. The builders note's motive for past proposers, "Every later vote adds weight to their block" (L25), is an argument from Gasper's fork choice. What pays them in DC is open |
| Fair to proposers (`human`, L385) | Fails without help: 24 to 72 proofs and 3 to 6 merges before the block, which is 12.0 s for 3 on the staking machine. The lane fixes it | Holds: 1 merged proof and 1 merge, 0.3 to 7.1 MiB | Holds through the lane / global topic |
| Late inclusion and the public fallback (`human`, L416, L429) | Includable for the current or previous target, with pay falling per slot (§3). No fallback: only the 64 may publish | "+ 8 past proposers" is a bounded public fallback, the builders note's lane | Lane at both round lengths. `process_stark` takes any proof, so the gate is on the topic, not the chain |
| Fast path (`human`, L439) | None defined. Compatible: votes still take the regular way | None. The lane could host one | None |
| Bandwidth (`human-inspired`, L471) | Every node: 3.3 to 13.1 MiB per slot | 0.3 to 7.1 MiB, and 13.1 MiB per aggregation subnet at 8-slot rounds | 3.3 to 13.1 (32-slot). 0.3 to 7.1 (8-slot) |
| CPU load (`human-inspired`, L475) | Leaf 0.5 to 2.0 s (5.0 s staking). 4 times that at 8-slot rounds | Leaf as baseline 1. Publishers do 5 merges at 8-slot rounds: 1.9 to 7.6 s (20.0 s staking) | As baseline 1. Publishers do 5 merges at 8-slot rounds |
| Few aggregators (`human`, L489) | 64, as baseline 1, and more resilient | 256 / 1,024 leaf roles and 24 senders | 64 (32-slot). 256 and 16 publishers (8-slot), as Weave's 272 roles |
| Low aggregation cost (`human`, L494) | 125,000 signatures per slot at 32-slot rounds, as baseline 1 | 500,000 / 2,000,000 | 125,000 / 500,000 |
| "merges should be on the non-critical path" (`human`, L458) | Misses: the proposer's merges are on its block's path | Meets: 1 merge on the proposer's path | Misses at 32 unless the lane is used. Meets at 8 |

## 6. Item 6: the final-aggregate cap

Yann's text (write-up L56): "Final aggregates are allowed an attestation data and bitfield of up to say `max (8 * 128kB / subslots_per_round, 16kB)`(compressed)". The agent reads kB as KiB. 128 KiB is 2^20 bits, and 16 KiB is 2^17 bits, which is `MAX_VALIDATORS_PER_AGGREGATE` bits (`eip8453/beacon-chain.md` L481). With kB = 1,000 B the cap is 2.3 % smaller.

**What the cap allows (§1 of `final_aggregate.py`).**

| Subrounds per round | 8 | 16 | 32 |
|---|---:|---:|---:|
| Cap | 128 KiB | 64 KiB | 32 KiB |
| Validators in a subround, at 1,000,000 | 125,000 | 62,500 | 31,250 |
| Raw bits of one vote value for that subround | 15.3 KiB | 7.6 KiB | 3.8 KiB |

At every subround count the cap holds 8.39 raw subround bitlists at 1,000,000, and 11.70 at 716,800. A full bitlist of V is 125,000 B.

**Does it hold "all new subrounds across all subnets, with at least 8 different targets" (L59)?** §2 of `final_aggregate.py`, for 1,000,000:

| Round length, subrounds per round | Cap | 8 targets raw | Forked 8 targets compressed | 8-way even split compressed | Blocks' worth of one target at 95 % |
|---|---:|---:|---:|---:|---:|
| 8-slot, 8 (1 per slot) | 128 KiB | 122.7 KiB, 96 % | 13 % | 52 % | 28.8 |
| 8-slot, 16 (2 per slot) | 64 KiB | 123.4 KiB, **193 %** | 27 % | **106 %** | 14.1 |
| 8-slot, 32 (4 per slot) | 32 KiB | **390 %** | 58 % | **216 %** | 6.8 |
| 32-slot, 32 (1 per slot) | 32 KiB | 31.2 KiB, 97 % | 14 % | 54 % | 27.2 |

The scenarios are assumptions: forked is 90 % on one target, 1 % on each of 7 others and 3 % absent; the even split is 12.5 % on each of 8 targets.

- **Raw.** It holds only when a slot has at most one subround and V ≤ 2^20. Even then it uses 96 to 97 % of the cap and leaves almost nothing for older votes.
- **Compressed.** The realistic forked case takes 13 to 14 % at one subround per slot. It fails only for the even 8-way split at 2 or more subrounds per slot.
- **The fix.** Index the cap by slots per round, not subrounds per round. A block carries a slot's subrounds, and the subrounds per slot do not change the slot's votes.

**Plain arithmetic of one slot's bits** (the agent's: raw, the entropy floor, and a list of absent positions; none of it from the unpublished bitfield-compression research).

| Participation, one target | 99 % | 95 % | 90 % | 80 % | 67 % |
|---|---:|---:|---:|---:|---:|
| Floor, 125,000 votes (raw 15.3 KiB) | 1.2 KiB | 4.4 KiB | 7.2 KiB | 11.0 KiB | 14.0 KiB |
| Absent list, 125,000 votes | 2.6 KiB | 13.0 KiB | raw | raw | raw |
| Floor, 31,250 votes (raw 3.8 KiB) | 0.3 KiB | 1.1 KiB | 1.8 KiB | 2.8 KiB | 3.5 KiB |

Forked 8 targets: a 11.5 KiB joint floor and 15.8 KiB with one bitfield per target, at 125,000 votes.

**b) "intentionally thight, such that round progress only happens if a large majority of votes was collected" (L58).** This does not work as a gate.

- **The floor is symmetric.** It is the same at p and 1 − p: 7.2 KiB at both 10 % and 90 %, and 14.0 KiB at both 33 % and 67 % (§3 of `final_aggregate.py`).
- **So a byte cap cannot tell a large majority from a small minority.** Set below one slot's 2/3 floor, it also stops honest blocks that carry forks, backlog or scattered absences.
- **That works against two `human` properties.** It runs against Tolerates asynchrony and "Degrades gracefully" (under bad network conditions "we should slow down, not stall"). Progress should be gated by the state's participation count, as `has_quorum` already does.

**d) "~512 ? vs 8 today" (L60).**

- **Values per committee.** A committee has 488 or 489 members at 1,000,000 and 350 at 716,800, so at most 489 vote values in one committee. 512 is 2^20 / 2^11.
- **What the byte cap lets through.** The smallest entry, one vote with its data, is 86 B. So the cap admits up to 1,524, 762 or 381 distinct (data, committee) entries per block at 128, 64 or 32 KiB. Each is its own signed message and its own proof statement.
- **The reference.** It allows 16 vote values (data and round) per block and at most 4,288 statements (268 committees per attestation × 16). Its "8 today" is Electra's `MAX_ATTESTATIONS_ELECTRA`. The reference's is 16 (§4 of `final_aggregate.py`).
- **Recommendation.** Keep a count cap of 16 (data, round) per block next to the byte cap. What a distinct message costs leanVM in a merge is not measured.

**The reference's limits against one slot (§5 of `final_aggregate.py`).**

- **One attestation per value.** A slot's committees have 125,000 members at 8-slot rounds, which is under 131,072, so one vote value of a slot fits one attestation. 8 values take 8 of the 16 places and 2,048 statements.
- **At 32-slot rounds** an attestation holds 4 slots of one value at 1,000,000, or 5 at 716,800, if they share a round. 8 values take 512 statements.
- **One round per aggregate.** "an aggregate covers one round, since its signers must share an XMSS leaf" (`eip8453/beacon-chain.md` L229–L231). Yann's (round) scope needs that leaf too.

**Intermediate aggregates' 16 KiB.**

- **A leaf aggregate at PQ Gasper's load** has 1,953 signers, 244 B of raw bits per value: 67 values fit raw in 16 KiB.
- **A full-slot merged proof at 8-slot rounds** has 15.3 KiB of raw bits for one value. Two values need compression; the forked 8 targets at their floor are 15.8 KiB.

## 7. Item 4: what bounds each topic under voluntary aggregation and the 16 + 8 rule

"aggregators can add any attestations they want" (write-up L64) is safe in one reading and not the other.

- **When only designated senders publish,** one message per sender per slot.
  - Adding votes changes what a message covers, and not how many messages there are.
  - The bound is senders × (proof + bits): Option 1's global topic is 14.1 MiB per slot; Option 2's is 7.5 MiB with 0.50 s of verification per node; an aggregation subnet of 64 senders is 14.1 MiB (§5).
  - The 16 + 8 rule is such a bound: 24 senders, with the 8 tied to stake through their proposals.
- **When anyone may publish and only content is checked** ("adds a new signer"), a topic can carry one message per vote.
  - That is 125,000 messages per slot at 8-slot rounds: 1,250 to 2,625 s of CPU per node and slot just to verify, against a 12 s slot, and 24.9 GiB of proofs (§5).
  - That is the failure that Yann's "if everyone can permissionlessly become an aggregator that wouldn't work" ([properties](../../../properties/aggregation-broadcast.md) L427) predicts.
  - So voluntary additions have to ride on designated messages, and no guarantee may count on them. The 2 December slides already say "Nothing may count on it".

## 8. Item "Aggregators propagate blobs" (write-up L31)

At 126,976 usable bytes per blob, a leaf proof takes 2 blobs and a merged proof 3 (§6 of `tree.py`). Blocks take 21 blobs today.

- **Option 1, and baseline 1:** the global topic's 16 to 64 proofs are 32 to 128 blobs per slot.
- **Either form of Option 2:** 3 to 72.
- **Weave v0:** 12 to 48.
- **What fits:** only the good case of a height-4 tree, one merged proof per slot, fits beside other blobs.

KZG is not post-quantum, as the 2 December slides note.

## 9. Issues with Yann's text

1. **Option 1 is "Closer to PQ Gasper - but better" only at 32-slot rounds.** At 8-slot rounds its 64 aggregates either prove 7,812 signatures each, 4 times PQ Gasper's load, against his rule "aggregators don't have higher load then in the current pq gasper specs", or have one aggregator per vote (one vote 1, finality 22). Item 1's "32 slot rounds in mind" is what makes Option 1 work. That should be said, since the reference has 8-slot rounds.
2. **Option 2 is 16-fold redundant.** "16 subnet aggregators … 16 aggregation subnets" proves every vote 16 times: 2,000,000 signatures per slot at 8-slot rounds and 1,024 leaf roles, which is upstream's carry-over count. That goes against "as few aggregators as possible" (L489) and "reduce aggreagtion costs" (L494). With 4 aggregation subnets, the same tree keeps 24 on the global path at a quarter of the proving.
3. **"the proposer can listen to just one".**
   - A proposer on one aggregation subnet depends on 1 aggregator per vote (33 % at β = 1/3), and finality takes 22 or 6 roles. That is below baseline 1's 4 and 24.
   - "or all 16" is 1,032 proofs and 71 merges in 3 levels at 8-slot rounds, and 209 MiB per slot. That is for builders only.
4. **"16 + 8" protects the global path only if the 8 read the aggregation subnets.** If they read only the global topic, they add no independent path, and 16 publishers cut it. For a global-only proposer, "one aggregator is honest" is not enough for Fairness: it also needs an honest publisher on the same path. That should be said next to Fairness, which Yann's agreed reading ends at the proposer (L215–L216).
5. **"64 subnets (Weave considers 256)".** Weave v0 has the reference's 16 vote subnets, with 64 leaf proofs (units), 256 committees and 256 leaf aggregators per slot. It has no 256 subnets. Yann may mean the 256 committees or aggregators.
6. **Item 6's cap is indexed by subrounds, but a block carries a slot.** At 2 subrounds per slot, 8 raw targets are 193 % of the cap. It also assumes V ≤ 2^20: 8 raw targets of one subround take 96 % of the cap at 1,000,000.
7. **6 b) cannot work** (§6): compressed size is symmetric in p and 1 − p, and a tight cap cuts honest blocks under forks and backlog.
8. **6 d)'s "~512" is the committee size at 2^20 validators.** The real exposure is per block: up to 1,524 distinct entries at 128 KiB, against 16 in the reference. A count cap is needed.
9. **Three items are numbered "2"** (L47, L61, L64), and there is no 3, so "item 2" is ambiguous in replies.
10. **"Latency (not important anymore )" (write-up L74) against the reference's rewards.** The rewards decay from the slot after the vote: 0.875 gross at i+2. At 8-slot rounds, either form of Option 2 reaches a global-only proposer in slot i+2 at best, even on the fastest benchmark machine. Weave v0 reaches i+1 only there (§3). Either rewards stop decaying within the tree's depth (part C), or tree height costs pay.
11. **Woven trees need the spec to change its merge.** Under the reference's in-order merge (`eip8453/validator.md` L298–L302):
    - Option 1's layer-1 cover fits 1 attestation, layer 2 needs 4, layers 3 and 4 need 16 each, and all 64 proofs need 37 of the block's 16 (§7).
    - Option 2's covers need 64 when subnet = index mod subnets, and 1 when a subnet's committees are adjacent.
    - Weave draft v0 raised this for its own layout (L244, L262).

## 10. Open uncertainties

- **leanVM figures.** Times are linear in signatures from 1,400, and proof sizes are constant: 209 KiB for a leaf, 303 KiB merged, at `035eff47a`. Neither is measured at 1,953 or 7,812 signatures. Merges with overlapping children or many distinct messages are unmeasured.
- **Network.** The 1.8 s collecting window, 1.0 s per handover and 4.5 copies per message are budgets from the repo's models, not measurements. Whether 1,953 votes per subnet per slot reach the aggregators in time (8-slot rounds) is the first thing to measure.
- **Roles, not machines,** except for Option 1's cube, where the dispersed note has machine figures. The 8 past proposers are known well ahead and may share machines with large operators.
- **The readings** of "per RANDAO selection", "height" and "16 + 8" (§2). Under the other readings the counts change as stated there.
- **Subrounds shorter or longer than a slot** (write-up L50–L54) are handled only in the cap check. The tree counts take one subround per slot.
- **The two cube attacks.** The cube's 37 is exact per the dispersed note, and this run's annealing matches it. The 162 for Option 2's 16 shuffled layers is a first-moment bound, and 174 is an attack found on one draw.

## Files

- [`tree.md`](tree.md): this note.
- [`sim/tree.py`](../sim/tree.py): shapes, counts, bytes, time, resilience, topic bounds, blobs, places under the reference's merge.
- [`sim/final_aggregate.py`](../sim/final_aggregate.py): item 6.
- [`results/tree.txt`](../results/tree.txt): both scripts' output. Rerun in `sim/` with `{ python3 tree.py; python3 final_aggregate.py; } > ../results/tree.txt`.
