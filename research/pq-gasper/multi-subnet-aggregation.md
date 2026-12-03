---
title: PQ Gasper — multi-subnet aggregation
status: wip
date: 2026-12-01
provenance: agent
---

> **Provenance: agent.** Written 2026-11-27 by an agent as the front page of two notes on Yann's ideas, [woven-aggregation.md](woven-aggregation.md) and [voluntary-aggregation.md](voluntary-aggregation.md). Yann chose the names and has not reviewed the text line by line. Woven aggregation was called interleaved aggregation until 2026-12-01, when he wrote: "Call it woven instead of interleaved".
> - **Extended on 2026-12-01**, when Yann asked to "Compare all settings": the spec's 64 aggregators aligned on 16 subnets, woven on 64 subnets and woven on 256, each without and with voluntary additions of up to a share of the assigned signatures. The tables and "Fewer aggregators?" are from [`sim/multi_subnet_aggregation.py`](sim/multi_subnet_aggregation.py) (stdlib; run it with `python3`, about two minutes), which builds on the two notes' scripts. The post [Multi-subnet aggregation for PQ Gasper](../../posts/pq-gasper-multi-subnet-aggregation.md) tells the same with its motivation and a chart.
> - Every number is at V = 800,000. The verdict is the agent's wording. Yann, 2026-11-27: "happy to have both on the same level".
> - Flood counts for the woven layouts are the best attacks a search finds on spans drawn at random, averaged over 8 slots. They are not proven minimums. The search finds the exact number in 40 of 40 small cases and the exact 37 of the grid named below, and a search four times as long lowers the 35 and the 43 by 0.1 and 0.3.
> - Woven aggregation is the [dispersed aggregator assignment](../pq-aggregation/README.md#1-dispersed-aggregator-assignment) of the PQ aggregation workstream, taken here for PQ Gasper alone. The grid figures and the two bounds are from its note and its script.
> - Spec references are to the consensus-specs `pq` branch @ `b73c695` (2026-11-26). On 2026-12-01 its tip is `c8608e5`, which changes nothing in the attestation path.

# Multi-Subnet Aggregation

**Context.** In the `pq` spec an aggregate covers exactly one subnet. There are [16 subnets](https://github.com/ethereum/consensus-specs/blob/b73c6956b086e06b45158553f571106ef6c47eba/specs/_features/pq/p2p-interface.md#L48-L52) with one committee on each, [4 aggregators](https://github.com/ethereum/consensus-specs/blob/b73c6956b086e06b45158553f571106ef6c47eba/specs/_features/pq/beacon-chain.md#L391-L395) prove a committee, and gossip [rejects](https://github.com/ethereum/consensus-specs/blob/b73c6956b086e06b45158553f571106ef6c47eba/specs/_features/pq/p2p-interface.md#L367-L370) an aggregate that names any other number of committees. So a vote is in 4 proofs, and 4 faulty aggregators can lose 1/16 of a slot's votes.

**Main idea.** Let an aggregate cover more than one subnet. Two ideas follow from that, and neither needs the other.

- **Woven aggregation** keeps the spec's 64 aggregators and cuts the votes into more subnets, 64 or 256. Each aggregator proves a 16th of them, 4 or 16 assigned subnets, and the 4 aggregators of a subnet prove it together with different subnets. The spec's layout is the *aligned* one: the 4 aggregators of a subnet have the same span.
- **Voluntary aggregation** makes the assigned subnets a floor. An aggregator may add other subnets of the slot whose votes its node holds, up to a share of its assigned signatures. Nothing relies on it.

**Verdict.** The two do different things, and neither replaces the other.

- **Woven aggregation** changes the layout and adds no proving. Targeted faults lose less: halting finality takes about 35 floods at once on 64 subnets and about 43 on 256, instead of 24. A vote still has no honest aggregator 1 time in 81 at a third faulty. It changes the subnets, the backbone and how aggregators are drawn, and it sends more proofs when aggregators fail.
- **Voluntary aggregation** keeps the layout and adds proving. If every aggregator adds 25 %, that 1 in 81 becomes 1 in 160. On the spec's 16 subnets the least it can add is a whole committee, which is 100 %. It changes only what gossip and blocks accept.
- **Fewer aggregators** come with neither for free. 48 woven aggregators take as many floods as the spec's 64, and a vote then has 3 aggregators instead of 4.

Neither helps against an attacker that takes down all 64 aggregators of a slot.

## All settings

Every setting has the spec's 64 aggregators per slot, 4 assigned aggregators per vote and 1,563 assigned signatures per proof. A node that holds an aggregator's subnets relays 1/16 of all votes. A flood takes one aggregator's machine offline for the aggregation window.

| Layout | Additions, up to | Signatures per proof, at most | A vote has no honest aggregator, if a third are faulty | Floods to lose 1/16 of a slot's votes | Floods at once to halt finality, if the attacker knows the additions | The same, if it cannot predict them |
|---|---:|---:|---:|---:|---:|---:|
| Aligned, 16 subnets: the `pq` spec | none | 1,563 | 1 in 81 | 4 | 24 | 24 |
| | 100 % | 3,125 | 1 in 1,240 | 5 | 30 | 52 |
| Woven, 64 subnets | none | 1,563 | 1 in 81 | about 10 | about 35 | about 35 |
| | 25 % | 1,953 | 1 in 160 | 11 | 38 | 44 |
| | 50 % | 2,344 | 1 in 310 | 12 | 42 | 49 |
| | 100 % | 3,125 | 1 in 1,240 | 16 | 47 | 54 |
| Woven, 256 subnets | none | 1,563 | 1 in 81 | about 21 | about 43 | about 43 |
| | 25 % | 1,953 | 1 in 160 | 22 | 47 | 48 |
| | 50 % | 2,344 | 1 in 310 | 26 | 49 | 52 |
| | 100 % | 3,125 | 1 in 1,240 | 31 | 53 | 55 |

- **Additions.** Every aggregator adds up to that share of its assigned signatures, in subnets picked at random outside its span. The least it can add is one subnet: 100 % on 16 subnets, 25 % on 64 and 6 % on 256.
- **The honesty assumption depends on the additions and not on the layout.** An addition of a share e reaches any other subnet with probability e/15. 99.99 % of votes get in with up to 10 %, 12.5 %, 15 % and 22 % of the stake faulty, for no additions, 25 %, 50 % and 100 %.
- **DoS resilience depends on both.** Within a layout the last three columns grow with the additions. At equal additions they grow from 16 to 64 to 256 subnets.
- **Proving.** 0.8–1.4 s, 1.0–1.8 s, 1.2–2.1 s and 1.6–2.8 s on leanVM's four benchmark machines, against the 2.4 s that the spec allows. All four are within it up to 50 %, and three of them at 100 %.
- **Whole slots.** With all 64 aggregators of a slot flooded the slot is silent in every setting, and 704 floods per epoch halt finality.

| Per slot, without additions | Aligned, 16 subnets | Woven, 64 subnets | Woven, 256 subnets |
|---|---:|---:|---:|
| Votes on a subnet | 1,563 | 391 | 98 |
| Subnets that an aggregator proves, and that its node holds | 1 | 4 | 16 |
| Votes lost to 4 floods | 1/16 | 1/64 | 1/256 |
| Votes lost to 16 floods | 25 % | 12 % | 5 % |
| Votes lost to 32 floods | 50 % | 30 % | 17 % |
| Slots that lose votes, if a third are faulty | 18 % | 50 % | 84 % |
| Slots that lose 1/16 of their votes or more, if a third are faulty | 18 % | 2 % | 0.4 % |
| Proofs sent when nothing fails | 16 | 16 | 16 |
| Proofs sent if one of the first 16 aggregators is missing | 16 | 19 | 26 |
| Proofs sent if a third are faulty | 16 | 24 | 34 |
| Floods at once to halt finality, with spans along a grid | 24 | exactly 37 | 43 to 47 |
| The same with spans drawn at random, guaranteed for all but one draw in a billion | 24 | at least 30 | at least 40 |

- **The grid.** On 64 subnets the spans are the lines of four directions of a 4 × 4 × 4 grid, and on 256 the lines of four slopes of a 16 × 16 plane. Two aggregators then share at most one subnet. The 37 is exact and the 43 a bound, both from the note on [dispersed aggregator assignment](../pq-aggregation/dispersed-assignment/README.md#aggregators-on-a-few-whole-subnets). The 47 is the best attack found here. No layout of 64 aggregators with 4 per vote takes more than 49.
- **Proofs.** A proof is 204 KiB, so 16, 24 and 34 proofs are 3.1, 4.8 and 6.8 MiB, and all 64 are 12.8 MiB.

## Where each one helps

- **Random faults.** Only voluntary aggregation. Weaving moves the 4 proofs of a vote around, and 4 per vote is already the best that 64 proofs of this size can do.
- **Targeted faults.** Both. Weaving does it by layout: 4 targeted faults lose 1/64 or 1/256 of a slot's votes instead of 1/16, whatever the aggregators do. Voluntary aggregation does it only as far as aggregators add.
- **Speed when aggregators fail.** Voluntary aggregation: at a third faulty on the spec's layout, the first turn of aggregates proves 83 % of the votes instead of 67 % if all add a committee. Weaving sends more proofs then, 24 or 34 where the spec sends 16.
- **Load.** Weaving: topics a quarter or a 16th the size for the same 64 proofs. Voluntary aggregation costs proving time, and the votes of the added subnets.

## Fewer aggregators?

| Aggregators per slot | Per vote | Signatures per proof | A vote has no honest aggregator, if a third are faulty | 99.99 % of votes get in up to | Floods at once to halt finality | Floods per epoch, on whole slots |
|---|---:|---:|---:|---:|---:|---:|
| 64, the `pq` spec | 4 | 1,563 | 1 in 81 | 10 % faulty | 24 | 704 |
| 48 aligned, 16 subnets | 3 | 1,563 | 1 in 27 | 4.6 % | 18 | 528 |
| 48 woven, 64 subnets | 3 | 1,563 | 1 in 27 | 4.6 % | about 24 | 528 |
| 48 woven, 256 subnets | 3 | 1,563 | 1 in 27 | 4.6 % | about 29 | 528 |
| 32 woven, 64 subnets, 8 subnets each | 4 | 3,125 | 1 in 81 | 10 % | about 21 | 352 |
| 32 woven, 256 subnets, 32 subnets each | 4 | 3,125 | 1 in 81 | 10 % | 23 | 352 |
| 32 woven, 64 subnets | 2 | 1,563 | 1 in 9 | 1 % | 14 | 352 |
| 32 woven, 256 subnets | 2 | 1,563 | 1 in 9 | 1 % | about 17 | 352 |

- **Against a flooder of limited reach, yes.** 48 woven aggregators take about 24 floods at once on 64 subnets, 23 to 25 by draw and exactly 25 along the grid, and about 29 on 256. The spec's 64 take 24.
- **Not for the honesty assumption.** Fewer aggregators per vote lose more votes to random faults, in any layout.
- **Keeping 4 per vote takes proving.** 32 aggregators that each prove an 8th of a slot's votes keep the 1 in 81. Their 3,125 signatures take 1.6–2.8 s.
- **Not against whole slots.** A slot costs as many floods as it has aggregators.
- **Additions do not count toward it.** Nobody has to add.

## What both need

- **Aggregates that cover several committees.** Gossip rejects them today.
- **Aggregates that overlap.** Gossip has to compare them committee by committee, and a block needs a merge by union, which leanVM [can prove](https://github.com/leanEthereum/leanVM/blob/3d84ffc3c866d66f4c632848f8fc6f30a3350f76/doc/leanvm/body/10-ethereum.tex#L10).
- **Something else against whole slots.** With all 64 aggregators of a slot down, the slot is silent in both, and 11 silent slots of 32 halt finality.
- **For 256 subnets, a longer `attnets`.** The field in which a node advertises its subnets [keeps](https://github.com/ethereum/consensus-specs/blob/b73c6956b086e06b45158553f571106ef6c47eba/specs/_features/pq/p2p-interface.md#L843-L846) today's 64 bits.

## Together

- With woven aggregation a node holds the spans of all its validators, so nodes with several validators have more to add.
- An aggregator that adds 25 % on 64 subnets holds 5 subnets instead of 4.
