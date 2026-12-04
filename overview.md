---
title: "DC networking: strawman proposal and intuitions"
status: draft
date: 2026-12-04
provenance: agent
---

# DC networking: strawman proposal and intuitions

*Draft, 2026-12-04. Yann's write-up of 3 December, reworked by an agent at his request and revised along his feedback of 4 December; he has not reviewed this revision. [`research/strawman/`](research/strawman/README.md) has the full strawman and traces every number.*

How finality votes travel in post-quantum decoupled consensus (PQ-DC), for 1,000,000 validators that sign with XMSS and aggregate with leanVM proofs:

- **Rounds of 32 slots.** Each slot s, a cohort of 31,250 validators votes. Its votes get a slot to spread and a slot to aggregate, and the block of slot s + 3 includes them.
- **Two broadcast stages.** Votes go out on 64 vote subnets, aggregates on 4 aggregation subnets and a global topic.
- **A fast path on top,** outside the spec for now. Once it carries a vote every slot from 70 % of the stake, a block is final one to one and a half minutes after it is proposed, and the regular path becomes the fallback.

## Why PQ-DC, and not PQ Gasper

![Timelines over slots i to i+3. PQ Gasper: votes due at 3 s, as fork choice needs them, have 1.8–3.6 s until the aggregators stop at 4.8–6.6 s, then 2.4 s to prove; slot i+2 includes them. PQ-DC: votes sent 6–10 s into slot i have 8–12 s until the leaf aggregators stop at 18 s, then a slot to prove and merge; slot i+3 includes them. A new cohort every slot.](assets/overview/time-budget.svg)

1. **More time.**
   - A vote has 8 to 12 s to reach its aggregators, instead of 1.8 to 3.6 s. PQ Gasper's votes are due 3 s into the slot because fork choice needs them, and its aggregators stop collecting at 4.8 to 6.6 s ([`pq` spec](https://github.com/ethereum/consensus-specs/blob/c8608e56d554b7e445bb85f0f5ca9972108376f7/specs/_features/pq/validator.md?plain=1#L594-L599)). Finality votes in PQ-DC do not feed fork choice.
   - Aggregators have a slot to prove and merge, instead of 2.4 s, so a staking mini PC can aggregate.
2. **Pipelining.** That time comes from overlap, not from longer slots: a new cohort votes every slot while the ones before it aggregate, three in flight, so proving stays off the critical path. The one exception is the proposer's last merge (see the costs).
3. **Fewer compromises.** PQ-DC needs fewer of the [compromises that PQ Gasper would need](posts/pq-gasper-avenues.md); the strawman [lists which](research/strawman/README.md#6-issues-in-the-write-up).
4. **Faster and more fault tolerant.** Heights are optimistic: a height opens in the block that carries its quorum, mid-round, without waiting for the round to end ([Mikhail's optimistic height advancement](meetings/2026-10-06.md)). Aggregation can be voluntary: with a slot to prove, aggregators can add votes they were not assigned, so a vote can survive the loss of its own aggregators, and leanVM's merge counts the overlap once ([voluntary aggregation](research/pq-gasper/voluntary-aggregation.md)).
5. **Future-ready: an incentive-compatible fast path.** Every validator can also send its vote on a fast path, and has reason to: that insures its reward against silenced aggregators. A vote that lands early counts toward finality at once and still earns its full reward ([§3.7](research/strawman/README.md#37-the-fast-path-as-an-extension-point)).

**What it costs.**

- **The available chain:** 512 head votes per slot, each with a VRF proof ([spec](https://github.com/ethereum/consensus-specs/blob/c8608e56d554b7e445bb85f0f5ca9972108376f7/specs/_features/eip8453/beacon-chain.md?plain=1#L846-L851)): 1.8 MB per slot to every node, 0.5 MB of credentials in every block, and a view merge. The block's proof also covers the previous slot's head votes, so the proposer's last merge waits for them, 6 s before its block. A staking mini PC then has 4.5 s to spare, 0.7 s if that merge costs as much as a merge of 16; PQ Gasper's proposer has 15 s or more ([numbers](research/strawman/results/round-length.md)).
- **A new vote broadcast.** In Shadow at this vote load, tuned gossipsub did not get every vote to EIP-7870 nodes in time; a paced pull, which announces and requests, did ([Shadow results](research/strawman/README.md#33-attestation-broadcast)).
- **Regular-path finality stays near Gasper's:** a block is final about 13 minutes after it is proposed at 95 % participation (774 s), where Gasper today takes about 16 (954 s). Fast finality comes from the fast path.
- **Spec work:** 32-slot rounds and 64 subnets, a vote broadcast that announces and requests, with a send rule, an inclusion delay, a reward slot and window, aggregation subnets and a global topic, a format for the final aggregate, and a merge that unites proofs ([what it changes](research/strawman/README.md#39-what-it-changes-in-the-reference)).

## The strawman

![32-slot rounds, 6.4 minutes: each slot's votes reach the block 3 slots later, and a height opens mid-round once 2/3 are on chain. Finality: about 13 minutes at 95 % participation, against about 16 for Gasper today. Later, a fast-path subnet, for example 10 Gbit/s, saves up to 2 slots per height; with a vote every slot and 70 % of stake, a height every 2–3 slots, finality in 1–1.5 minutes, the regular path as fallback.](assets/overview/round.svg)

**Rounds.** 32 slots at 1,000,000 validators, Yann's decision for the regular path ([requirements](design/requirements.md#round--timing)), and fewer as the validator set consolidates (proposed). A cohort sends in the 4 s after the support cutoff, 6 s into its slot, each validator at an offset set by its index (proposed). Its aggregators collect for a slot, and the block of slot s + 3 includes it. Heights float: a height opens once its quorum is on chain, mid-round or not.

**Inclusion and rewards, aligned with the fast path.** Rewards follow a fixed schedule on the regular path: the attesters of slot s and the proposer of slot s + 3 are paid in full if the votes are on chain by the end of slot s + 3, whoever included them. So a vote sent faster, on the fast path, can be included earlier and count toward finality at once, at no loss of pay, and having two ways onto the chain insures its reward. Later inclusion pays the includer at the reference's decayed rate. Nothing depends on when a block was published, so nobody gains by delaying one to catch more votes ([rewards](research/strawman/analysis/rewards.md)).

**Fast path, later.** Every validator can also send its vote on a fast path, for example a 10 Gbit/s subnet outside the spec where builders aggregate. Carrying the same votes faster saves up to 2 slots per height. A vote every slot would open a height every two or three slots and, with 70 % of the stake on it, make a block final one to one and a half minutes after it is proposed; the regular path then becomes the fallback. Because a block becomes an FG source only a slot after it, finality takes four slots at the earliest. Those per-slot votes earn nothing yet, so the 70 % is an assumption, and they need slashing rules ([§3.7](research/strawman/README.md#37-the-fast-path-as-an-extension-point)).

**Two broadcast stages, two boxes.** Attestation broadcast and aggregation broadcast are separate: each can be chosen, changed and optimized on its own. They share each node's uplink, though: in Shadow the proofs and head votes, on gossipsub, starved the votes (below).

- **Attestation broadcast.** 64 subnets, perhaps 256 later; each node joins 2. In Shadow at 2,048 nodes, with the votes alone, a paced pull got every vote to every class of node by the aggregators' cutoff, at about one copy, with the sends spread over the 4 s; tuned gossipsub did not, even with the sends spread over the slot ([Shadow results](research/strawman/README.md#33-attestation-broadcast)). With the proofs and head votes on top, the pull failed too (below). Candidates: the pull, or Sukun's [Pollinate](personal/sukun/pollinate-sim-results.md), which also announces and requests.
- **Aggregation broadcast.** WOOF, to be defined, or tuned gossipsub. An aggregation subnet carries 16 leaf proofs per slot, the global topic a few full proofs.

**Aggregation: four aggregation subnets (Option 2 in the table below).**

![The aggregation tree. 64 vote subnets feed 4 aggregation subnets of 16 leaf aggregators each; every vote has 4 aggregators, one per aggregation subnet. Each aggregation subnet merges its leaf proofs 16 to 1 into one full proof, which goes to a global topic, where past proposers fill gaps. A weak proposer reads the global topic and 1 aggregation subnet, a strong one reads all 4; the block holds one proof.](assets/overview/tree.svg)

- **Structure.** Each slot, each aggregation subnet has 16 leaf aggregators that prove 4 vote subnets each, so together they prove every vote once, and every vote has 4 aggregators, one per aggregation subnet. Intermediate aggregators merge a subnet's 16 leaf proofs into one full proof and publish it on the global topic, where past proposers re-merge any subnet whose full proof is missing. A weak proposer reads the global topic and one aggregation subnet, a strong one all four.
- **Covers.** Woven: each aggregation subnet groups the vote subnets along a different direction of a 4 × 4 × 4 grid, so two aggregators share at most one vote subnet. That needs a merge that unites proofs, as leanVM's does. The reference's merge concatenates in order, so it needs aligned covers, cut the same way on every aggregation subnet.
- **Resilience.** Aggregators silenced in one slot to keep a third of its votes out of a block ([numbers](research/strawman/results/round-length.md)):

  | Proposer | Aggregators |
  |---|---:|
  | Unites the four woven covers | 37 |
  | Reads all four, covers aligned for the reference's merge | 24 |
  | Reads the global topic, two past proposers re-merging each aggregation subnet | 24 (16 if they do not re-merge) |
  | Reads one aggregation subnet only | 4 (its intermediate aggregators), or 6 leaf aggregators |
  | PQ Gasper | 24 |

  The 37 comes from the woven layout: PQ Gasper woven over 64 subnets reaches it too ([multi-subnet aggregation](posts/pq-gasper-multi-subnet-aggregation.md)).
- **Cost.** 64 leaf and 16 intermediate aggregators per slot, against PQ Gasper's 64. They prove 125,000 signatures per slot, as in PQ Gasper, and make 16 merges.

**Final aggregate.** At most 16 vote values per block with the uniting merge (4 under the reference's merge), bitfields compressed without loss (a link to the compression research will follow), and a cap of max(8 × 128 KiB / slots per round, 16 KiB) per slot: 32 KiB at 32-slot rounds. A tight cap would gate progress together with the quorum; 32 KiB is not tight: a slot forked over 8 targets fills 14 % of it ([§3.5](research/strawman/README.md#35-the-final-aggregate)).

## Not settled yet

- **A node's total load does not fit yet.** With the strawman's proofs and head votes on top of the votes, in Shadow at 512 hosts, EIP-7870 uplinks ran at 82 to 89 % on average and the pull's votes starved: on average 16, 49 and 82 % of 50/15, 50/25 and 1 Gbit nodes held every vote at the cutoff ([total load](research/strawman/README.md#310-open-problems)). Leaving the leaf proofs, most of those bytes, to 1 Gbit nodes helped, to 48, 89 and 99 %, but not enough: EIP-7870 nodes still forward the full proofs and head votes, 3 MB per slot, their uplinks stayed at 69 to 83 %, and delivery got worse slot by slot. The arithmetic agrees: over a 15 Mbit/s uplink at 2 copies in every case computed, as for PQ Gasper on the `pq` spec's 16 subnets.
- **Attestation broadcast:** a new protocol, the paced pull or Pollinate. The pull passes on its own in Shadow at 2,048 nodes, but not yet under that total load.
- **A merge that unites proofs** needs a spec change, and its order of statements is still to be confirmed with leanVM. Without it, 24 rather than 37.
- **The aggregation subnets' timing.** 1 s per hop is a budget, not a measurement. On staking machines inclusion at s + 3 holds with hops of up to 4.4 s; the only measurement of aggregates in the repository, [Sukun's gossipsub run](personal/sukun/pq-dc-sim-results.md), delivered them with a median delay of 4.0 to 8.2 s. Doubling the pull's bandwidth did not deliver the votes sooner, so the leaf cutoff stays at 18 s.
- **Head votes in the block's proof** put the proposer's last merge on the critical path; [Sukun's PQ-DC simple](personal/sukun/pq-dc-simple.md) keeps them out of the block. How they are aggregated is a TODO in the reference spec.
- **The source rule.** In the reference a block becomes an FG source a slot after it. That adds a slot per height on the regular path and puts the fast path's floor at four slots; whether it is intended is a question for the spec.
- **More** in the [open problems](research/strawman/README.md#310-open-problems): several vote values per slot, votes that miss their aggregators, pay for aggregators and the fast path, one-time leaves for aggregation messages, and a backlog after missed proposals.

## Other options, kept for later

| Question | Options | Now | Why |
|---|---|---|---|
| Subrounds and slots | All at once (Barnabé's); one per slot, half a slot long (the reference); one per slot, k slots long; several per slot ([Q17](research/fg/pipelined-units/)); free-running ([Q19](research/fg/free-running-committees/README.md)); two-slot subrounds | One per slot, k = 3, coupled to the slot | Every block closes one cohort. Decoupling, for shorter slots, comes later: the fast path can open a height every two or three slots, so it matters less ([six structures](research/strawman/README.md#2-six-structures)) |
| Aggregation tree | Option 1: 64 woven proofs on one global topic. Option 2 as written: 16 aggregation subnets | Option 2, 4 aggregation subnets and a global topic | Option 1 sends up to 64 proofs to every node and leaves the proposer up to 6 merges. Option 2 as written proves every vote 16 times ([tree analysis](research/strawman/analysis/tree.md)) |
| Covers | Woven, aligned | Woven, with a uniting merge | 37 against 24. Aligned works with the reference's merge |
| Vote subnets | 16 (the reference), 64, 256 | 64 | 488 votes per subnet per slot. 256 needs a wider `attnets` |
| Round length | 8, 16 or 32 slots | 32 at 1,000,000 validators | Decided ([round length](research/strawman/README.md#4-round-length-decided-on-2026-12-03)) |
| Attestation broadcast | Tuned gossipsub, Pollinate, a paced pull, blobs | An announce-and-request protocol: the paced pull or Pollinate (proposed; the write-up has Pollinate, or tuned gossipsub) | In Shadow at this load a paced pull passed, and tuned gossipsub failed with the sends within 4 s or spread over 12 s ([Shadow results](research/strawman/README.md#33-attestation-broadcast)). [Gossipsub study](posts/pq-gasper-on-gossipsub.md), [Pollinate](personal/sukun/pollinate-sim-results.md) |

## Research directions and ongoing work

- **Properties of every component, as design prompts:** bandwidth, latency, DoS resilience, slow nodes ([properties](properties/README.md), [formal model](properties/formal/README.md)).
- **A builders' lane** for the fast path, fallback and resilience ([builders post](posts/pq-gasper-builders.md)).
- **Pollinate** for attestation broadcast ([results](personal/sukun/pollinate-sim-results.md), [Sukun's PQ-DC networking plan](personal/sukun/pq-dc-networking-plan.md)), and **WOOF** for aggregation broadcast.
- **Blobs to propagate attestations:** the next proposer can aggregate and discard them, they help against DoS, and they are a natural choice for the proposer. Today's blobs do not fit: they rely on KZG, which is not post-quantum, and lack the capacity ([blob propagation](research/pq-aggregation/blob-propagation/README.md), a study of blobs for aggregates).
- **Woven and voluntary aggregation:** [Weave](research/pq-aggregation/weave/README.md), [dispersed assignment](research/pq-aggregation/dispersed-assignment/README.md), [woven](research/pq-gasper/woven-aggregation.md) and [voluntary](research/pq-gasper/voluntary-aggregation.md) aggregation.
- **Barnabé's "all at once" approach** ([2026-10-27](meetings/2026-10-27.md)): no pipelining, and one block in 32 carries the round's votes, which a node on 2 subnets needs 54 s to receive at 50 Mbit/s and 4.5 copies. Presumably faster in the best case.
- **Prefix consensus and moving targets,** for lower-latency consensus later ([free-running committees](research/fg/free-running-committees/README.md#5-extra-where-targets-come-from-and-what-it-costs)).
- [Open questions](research/open_questions.md) · [strawman, analyses and issues](research/strawman/README.md) · [slides](personal/yann/2026-12-03-strawman.html) · [PQ-DC load arithmetic](research/pq/README.md) · [aggregation deck](personal/yann/2026-12-02-aggregation-strategy.html)

## Available chain

- **Head votes:** low latency, a committee of [512](https://github.com/ethereum/consensus-specs/blob/c8608e56d554b7e445bb85f0f5ca9972108376f7/specs/_features/eip8453/beacon-chain.md?plain=1#L490) in expectation to every node, priority over other traffic, and a [VRF proof](https://github.com/ethereum/consensus-specs/blob/c8608e56d554b7e445bb85f0f5ca9972108376f7/specs/_features/eip8453/beacon-chain.md?plain=1#L1664-L1684) in each. They are due 3 s into the slot, and the support cutoff is at 6 s ([local store](https://github.com/ethereum/consensus-specs/blob/c8608e56d554b7e445bb85f0f5ca9972108376f7/specs/_features/eip8453/fork-choice/local-store.md?plain=1#L70-L72)). The next block's proof covers them; how they are aggregated is a TODO in the reference spec.
- **View merge:** in the reference spec. Before its head vote, a validator merges the previous slot's head votes it received by the view freeze, 9 s into that slot, with those the proposer declares ([`compute_merged_view`](https://github.com/ethereum/consensus-specs/blob/c8608e56d554b7e445bb85f0f5ca9972108376f7/specs/_features/eip8453/fork-choice/available-chain.md?plain=1#L448)).
