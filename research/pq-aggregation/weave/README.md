---
title: Weave
status: draft
date: 2026-11-30
provenance: agent
---

> **Provenance: agent.** Written 2026-11-30 by an agent, at Yann's request for "a simplified readme of the ideas / intuitions made for humans to read (essentially my inputs)". The ideas and the quotes are Yann's: from his messages of 25 to 30 November 2026, and from a chat with a colleague that he shared on 25 November, of which only his own lines are quoted. The sentences around them, the picture and the section [Where it stands](#where-it-stands) are the agent's. Yann has not reviewed the page.

# Weave

**Weave is a way to aggregate post-quantum finality votes with aggregators that do not repeat each other.** The aggregators of a subnet each prove it together with different other subnets. Their proofs cross like threads, and losing a few aggregators loses few votes. Yann gave it the name on 2026-11-30.

This page is the idea, in Yann's words. The protocol worked out from it, with its numbers and its open points, is [draft v0](draft-v0.md).

## The idea

- **Aggregators repeat each other today.** In PQ Gasper every subnet has 4 aggregators that prove the same votes, and with BLS it is about 16. Silence all of them and the subnet's votes are gone.
- **Give each a different set instead.** "instead of having 4-16 aggregators that do the same work, we have each aggregator aggregate a different subset of attestations".
- **It is error correction for aggregation.** "if we have aggregators that cover different subnets (instead of having 4-16 aggregators doing the same redundant work), we can keep fault tolerance the same, with less total aggregators."
- **It does not make single points of failure.** Every subnet keeps as many aggregators as before. What changes is which other subnets each of them holds.
- **An aggregator takes a few whole subnets.** "I want aggregators to aggregate a subset of subnets, e.g., 4 subnets in the above example (random or round robin)". A slice of every subnet does not work, "because you have to be in many more subnets".
- **Any handful of proofs should hold nearly everyone.** "any aggregate of 16 aggregates (or a bit more) should with a high probability cover the entire validator set".

## Yann's example

> say baseline is 4 subnets, with 4 aggregators each - 16 total aggregators.
> In this system you need to DoS 8 aggregators to break finality.
> Now say we change this to 16 total subnets, and assign each aggregator to 4 different subnets.
> The load on any aggregator and on the system as a whole stays the same (arguably), but any set of ~4 aggregators should cover most subnets - thus at 16 aggregators you would have higher fault tolerance.

Lay the 16 subnets out as a grid:

| | A | B | C | D |
|---|:---:|:---:|:---:|:---:|
| **1** | 0 | 1 | 2 | 3 |
| **2** | 4 | 5 | 6 | 7 |
| **3** | 8 | 9 | 10 | 11 |
| **4** | 12 | 13 | 14 | 15 |

- **Unwoven.** The 16 aggregators come in four groups of four, and each group holds one row. Silence the groups of rows 1 and 2, which is 8 aggregators, and half the subnets are gone.
- **Woven.** Four aggregators hold a row each, four a column each, and eight a diagonal each, in two families of diagonals. Every subnet still has 4 aggregators: its row's, its column's and its two diagonals'. But two aggregators never share more than one subnet. So the 4 machines that silence one subnet silence nothing else.

| Silenced aggregators | 4 | 8 | 12 |
|---|---:|---:|---:|
| Subnets lost at most, unwoven | 4 | 8 | 12 |
| Subnets lost at most, woven | 1 | 2 | 6 |

Finality needs two thirds of the votes, so it breaks once 6 of the 16 subnets are lost. That takes 8 silenced aggregators unwoven, as Yann says, and 12 woven. Any 5 of the woven proofs hold at least 12 of the 16 subnets, where unwoven it takes any 9.

## What we want

- **The goal.** "We want as few aggregators as possible to match safety of PQ Gasper with 16 subnets and 4 aggregators each."
- **Two baselines.** Baseline 0 is the "current BLS aggregator protocol": 64 subnets, with about 16 aggregators on each, drawn by a private lottery. Baseline 1 is PQ Gasper: 16 subnets, with 4 aggregators on each.
- **No heavier aggregators.** "aggregators don't have higher load then in the current pq gasper specs".
- **At most 16 proofs in one merge.** "I think 16 -> 1 is the most aggregates you can combine at once".

## What shapes the design

- **Merging is not on the critical path.** "I think merges should be on the non-critical path, so should not be an issue to merge everything that can be merged". Finality votes do not feed fork choice in decoupled consensus, so their delivery is "more relaxed in DC than in Gasper".
- **The attacker is counted in machines.** "The adversary should be measured by machines attacked at any given time (which I think can be simplified to machines attacked per slot)". The property is called DoS resilience.
- **Coverage is a matter of degree.** "I reckon its probabilistic, because we want as many attestations being part of the aggregate as possible".
- **Not every aggregator is honest.** A censoring one: "there might be aggregators that want to maliciously reduce yield of some validators, and thus don't include their attestations". A rational one. A Byzantine one, "doing the worst thing possible". And a network adversary "that can crash nodes (or simply disconnect them from the network)".
- **Known aggregators are targets.** "knowing aggregator in advance reduced security, as now they can be targeted via DoS". So a secret draw and a public one both stay in the design space.
- **Round robin or shuffle.** "shuffle seems to induce more churn on subnets", and it stays an option if it gives more resilience.
- **A slow proposer should still get a good aggregate.** "even a low bandwidth proposer should ideally get to include a good aggregate". Yann adds that this "can perhaps be compromised on, e.g., by relying on builders".
- **Not everyone may publish.** "if everyone can permissionlessly become an aggregator that wouldn't work".
- **A public fallback at the last level.** "with a sample selected to aggregate, or dedicated machines, or the last proposers (my builder note), or volunteers, or permissionless, etc."

## Where it stands

The agent's summary of the notes linked below. Nothing here is simulated or measured.

- **The example holds.** 12 silenced aggregators against 8. It is proved in Lean.
- **Against baseline 1, weaving saves a quarter where finality is the measure.** Cut baseline 1's votes into 64 subnets and put each aggregator on 4 of them. Then 48 woven aggregators take 25 silenced at once to stop finality, and baseline 1's 64 take 24. No layout of fewer than 38 could match.
- **It saves nothing for a single vote.** A vote is lost when all of its aggregators are silenced, woven or not. To match baseline 1's 4 machines for one vote, every vote needs 4 aggregators.
- **On the reference spec, volume sets the count.** A slot of PQ decoupled consensus has 4 times the votes of a slot of PQ Gasper. Draft v0 keeps 4 aggregators per vote at the same load each, which makes 256 leaf aggregators, and it weaves the 16 mergers above them. 12 woven mergers would do what 16 unwoven do.
- **Upstream's PQ decoupled consensus draws 1,024 aggregators per slot.** Since 29 November the `pq` branch of `ethereum/consensus-specs` gives each of a slot's 256 committees 4 aggregators, as PQ Gasper does. Draft v0 keeps the same 4 per vote with 256, because each of its aggregators proves four committees.
- **Mergers unite everything they hold.** That is up to 5 merges for one merger, where the first draft had 1. In return a single censoring aggregator can no longer keep a vote out.
- **It needs proofs that can be united.** leanVM's merge unites them. The reference spec's merge, as it is written, does not, and under it one slot's votes fill a block.

## Open, for Yann

1. **What does matching the safety of baseline 1 mean?** The draft reads it as three figures: 4 machines for one vote, 24 at once for finality, and the share of faulty stake that a vote survives. With all three there is nothing to save below 4 aggregators per vote. With finality alone there is.
2. **Which way to fewer aggregators?** Three per vote, a sweep that proves missed votes a slot later, or larger proofs, which undoes the rule on load above.
3. **Should the author of the reference spec hear about its merge?**

The [draft](draft-v0.md#for-yann) has these with their numbers, and four more.

## Read on

- [Draft v0](draft-v0.md), and [`budget.py`](budget.py), which prints the numbers on this page that are not in a quote.
- [The properties](../../../properties/aggregation-broadcast.md) that the draft is held against.
- [Dispersed aggregator assignment](../dispersed-assignment/README.md), where the 48 and the 25 come from. Woven is called dispersed there, and unwoven redundant.
- [Formal framework](../../../properties/formal/README.md), with the Lean proof of the example.
- [Interleaved aggregation](https://github.com/yannvon/dc-networking/blob/c63e3e50a3f12254c7abf8a25eab6511d61da8bc/research/pq-gasper/interleaved-aggregation.md), the same idea for PQ Gasper alone. It is on the branch `pq-gasper-multi-subnet-aggregation`, read at `c63e3e5` on 2026-11-30, and calls woven interleaved and unwoven aligned.
