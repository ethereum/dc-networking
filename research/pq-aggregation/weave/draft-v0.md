---
title: Weave — protocol draft v0
status: draft
date: 2026-11-30
provenance: agent
---

> **Provenance: agent.** Written 2026-11-27 by an agent, after Yann's "let's work on the aggregation protocol and it's properties", and revised on 2026-11-30 after his reply to it: the name, the goal with its two baselines, and mergers that unite every leaf. It is a first draft to react to. Yann has not read it line by line, and nothing in it is decided beyond what is marked as his.
> - **What is whose.** The protocol's steps and parameters are the agent's proposal. A step that is taken from a spec says so. Items tagged `human` are Yann's, with the date, and items tagged `external` give what a source says ([legend](../../../properties/README.md#origin-tags)). Yann's own inputs are collected on the [front page](README.md).
> - **Quotes.** Every quote of the reference spec is from Francesco's `pq-dc` branch at `474a3a4`, of 2026-11-27, and every quote of leanVM from its `main` at `0884f60`, read the same day. Three quotes are from upstream, one from `pq-dc` at `bde2349` and two from `pq` at `241e84f`, and say so. Each was matched by script against the file at that commit. On 2026-11-30 Francesco's branch stands at `0f6a582` and leanVM's `main` at `c8e6f75`, and every quote is still in its file there. Citations of the form "specs 23" and "discord F22" name entries of the [background notes](../background/README.md).
> - **Numbers.** Every number is printed by [`budget.py`](budget.py) (stdlib, a few seconds). It is arithmetic: one copy of each message, benchmark times added up, and roles counted as machines, with 800,000 validators as the example. Nothing is simulated or measured.

# Weave: protocol draft v0

**What this is.** Weave is one concrete protocol for what the reference spec leaves open: who proves a slot's finality votes, who merges the proofs, on which topics they travel and when, and what a proposer includes. Yann named it on 2026-11-30, and the ideas behind it are on the [front page](README.md). It is put together from what this workstream already has, so that the [properties](../../../properties/aggregation-broadcast.md) can be held against something. It is topic 4 of the [PQ aggregation strategy](../README.md), and [Q29](../../open_questions.md).

**In short.** Three steps over three slots. [Requirements](../../../design/requirements.md) has had the timing since July: "vote in slot *i*, aggregate in *i+1*, include in *i+2*".

1. **Leaf.** Aggregators on the votes' subnet prove them, four aggregators for every four committees. Each proves what one aggregator of the `pq` spec proves.
2. **Merge.** Mergers, which follow no vote subnet, unite the leaf proofs of four subnets, 16 to 64 of them, into one proof for a quarter of the slot.
3. **Include.** The proposer of slot i+2 unites the merged proofs it holds, one attestation for each vote value, and merges them into the block's proof.

**What it rests on.** A merge that unites proofs. leanVM has one. The reference spec's merge, as it reads, cannot put two proofs behind one attestation when their committees interleave, and one slot's votes then take all 16 places of a block ([What a merge can do](#what-a-merge-can-do)).

## The goal, and the two baselines

`human` (Yann, 2026-11-30) "We want as few aggregators as possible to match safety of PQ Gasper with 16 subnets and 4 aggregators each. (baseline 1, baseline 0 is current BLS aggregator protocol)".

| Per slot, at 800,000 validators | Baseline 0: BLS today | Baseline 1: PQ Gasper | Baseline 1's aggregators on PQ-DC, upstream | Weave v0 |
|---|---:|---:|---:|---:|
| Votes | 25,000 | 25,000 | 100,000 | 100,000 |
| Subnets | 64 | 16 | 16 | 16 |
| Aggregators | 1,024, by a private lottery | 64, by a public draw | 1,024, by a public draw | 256 leaf aggregators and 16 mergers |
| Signatures in one aggregator's proof | none: a BLS signature | 1,563 | 391 | 1,563 |
| Aggregators that hold a given vote | 16 | 4 | 4 | 4 |
| One chosen vote: aggregators to silence | 16 | 4 | 4 | 4 |
| Finality: aggregators to silence at once, when they are known | 352 | 24 | 344 | 88 leaf aggregators, or 12 mergers on the merged path |
| A vote without an honest aggregator, a third of stake faulty | 0.002 % | 1.2 % | 1.2 % | 1.2 % |

Baseline 0 is the [baseline of the properties](../../../properties/aggregation-broadcast.md#baseline-todays-p2p-stack), and its column is from there: its lottery targets 16 aggregators per committee, and the counts vary around that. Baseline 1 is the `pq` spec ([design note](../../pq-gasper/design.md)).

- **Upstream has carried baseline 1's aggregators over as they are.** Since 2026-11-29 the `pq` branch of `ethereum/consensus-specs` has decoupled consensus on top of PQ, read here at `241e84f` and in part. It draws aggregators for every attestation committee, as PQ Gasper does: "For FG attestations, the aggregators for committee `index` at its scheduled `slot` are the validators in `get_aggregation_committee(state, slot, index)`" (upstream [`validator.md` L585–L586](https://github.com/ethereum/consensus-specs/blob/241e84f1906fe229cec7f2192acb8c9b172f7729/specs/_features/eip8453/validator.md?plain=1#L585-L586)), and `AGGREGATORS_PER_COMMITTEE` is 4 (upstream [`beacon-chain.md` L395](https://github.com/ethereum/consensus-specs/blob/241e84f1906fe229cec7f2192acb8c9b172f7729/specs/_features/pq/beacon-chain.md?plain=1#L395)). A slot has 256 committees, so that is 1,024 aggregators per slot, each proving 391 signatures. Its aggregate messages, topics and deadlines are TODOs.
- **What "safety" is taken to mean** (the agent's reading, which Yann has not confirmed). In the properties safety is integrity, and no number of aggregators changes that. So the goal is read as the three figures of baseline 1 that its aggregators set: 4 to silence for one vote, 24 at once for finality, and 1.2 % for a vote without an honest aggregator.
- **Where v0 stands.** It matches the first and the third and passes the second, with 272 roles, where baseline 1 has 64 and upstream's carry-over 1,024. Against baseline 1 the reason is volume. A slot of the reference spec has 4 times the votes of a slot of PQ Gasper, and a proof is no larger (Yann's rule of 2026-11-25), so 64 proofs hold a slot once, against 16. Against upstream it is the size of a proof: a leaf of v0 proves four committees.

### How few aggregators match baseline 1

1. **One vote and faulty aggregators: 4 per vote, under any layout.** A vote is lost when all its aggregators are, so both figures depend on the aggregators per vote and on nothing else, which the [formal note](../../../properties/formal/README.md) proves. Matching them takes 64 aggregators in baseline 1's shape and 256 leaf aggregators on the reference spec's. Weaving saves none of them.

   | Aggregators per vote, on the reference spec's shape | Leaf aggregators | One chosen vote | No honest aggregator, a third faulty | Finality, at once |
   |---|---:|---:|---:|---:|
   | 1 | 64 | 1 | 33.3 % | 22 |
   | 2 | 128 | 2 | 11.1 % | 44 |
   | 3 | 192 | 3 | 3.7 % | 66 |
   | 4, which is v0 | 256 | 4 | 1.2 % | 88 |
   | Baseline 1 | 64 | 4 | 1.2 % | 24 |

2. **Finality: the layout decides, and weaving saves a quarter.** Cut baseline 1's votes into 64 subnets and put an aggregator on 4 of them, which is its load. Then 48 aggregators in three grid layers take 25 at once, against baseline 1's 24 with 64 ([dispersed note](../dispersed-assignment/README.md#aggregators-on-a-few-whole-subnets), exact). No assignment of fewer than 38 can match: with 37, some 23 leave 22 of the 64 subnets without an aggregator (an averaging bound, the agent's, in `budget.py`). Whether fewer than 48 can is not known.
3. **On the reference spec's shape finality does not bind.** Counted in machines, two aggregators per vote already take 44 at once. What binds there is the single vote.
4. **Among the mergers, 12 woven do what 16 unwoven do.** Three grid tiers take 9 silenced mergers to cut more than a third of a slot off the merged path, against 8 for four tiers with the same quarters (enumerated). A subnet then has 3 mergers.

   | Mergers | Tiers | The same quarters in every tier | Grid tiers |
   |---:|---:|---:|---:|
   | 8 | 2 | 4 | 5 |
   | 12 | 3 | 6 | 9 |
   | 16, which is v0 | 4 | 8 | 12 |

5. **Three ways to fewer leaf aggregators, none of which v0 takes.**
   - *Three per vote.* 192 leaf aggregators, at 3 machines for one vote and 3.7 % in place of 1.2 %.
   - *A sweep.* The next slot's aggregators prove the votes that missed, so that a vote has more than its own slot's aggregators behind it. It is not designed ([left out](#left-out-of-v0)).
   - *Larger leaves.* Proving is off the critical path as merging is, so a leaf could prove a whole subnet: 64 aggregators, which is baseline 1's layout. Scaled from 1,400 signatures, such a leaf takes 3.1 to 5.7 s on the benchmark machines and 8.0 to 16.1 s on a staking machine. It breaks the rule that an aggregator proves no more than one of the `pq` spec does (Yann, 2026-11-25).

## What the reference spec fixes

Read on Francesco's `pq-dc` branch at `474a3a4` ([`specs/`](../../../specs/README.md)). Upstream's `pq-dc` has the same counts, the same subnets, the same three proof functions and the same TODOs. It differs in who sits on a committee and in how long a vote can be included ([comparison](../../../specs/README.md#where-upstream-differs)).

- **The shape.** A round has 8 slots and 2,048 committees, so a slot has 256 committees on 16 subnets, 16 on each. At 800,000 validators a committee has 391 members, a slot has 100,000 votes and a subnet 6,250.
- **A slot's committees are neighbours, and a subnet's are 16 apart.** "The committees are split in index order into blocks of" 256, "one block per slot of a round" ([`beacon-chain.md` L1584–L1586](https://github.com/ethlabs-org/consensus-specs/blob/474a3a424b84cd905e27e0d3186eae0478c7e6ef/specs/_features/pq/beacon-chain.md?plain=1#L1584-L1586)). A committee's subnet is its index modulo 16: `committee_index % ATTESTATION_SUBNET_COUNT_PQ` ([`validator.md` L924](https://github.com/ethlabs-org/consensus-specs/blob/474a3a424b84cd905e27e0d3186eae0478c7e6ef/specs/_features/pq/validator.md?plain=1#L924)).
- **A vote is cast once.** A validator signs "at or after the support cutoff", half way through its committee's slot ([`validator.md` L720–L721](https://github.com/ethlabs-org/consensus-specs/blob/474a3a424b84cd905e27e0d3186eae0478c7e6ef/specs/_features/pq/validator.md?plain=1#L720-L721)). How late it may sign is open: "*TODO*: Specify the FG attestation deadline and source observation for each assigned slot and staggered committee schedule" ([`validator.md` L714–L715](https://github.com/ethlabs-org/consensus-specs/blob/474a3a424b84cd905e27e0d3186eae0478c7e6ef/specs/_features/pq/validator.md?plain=1#L714-L715)). It "cannot vote again while a height lasts across rounds" ([`beacon-chain.md` L2818](https://github.com/ethlabs-org/consensus-specs/blob/474a3a424b84cd905e27e0d3186eae0478c7e6ef/specs/_features/pq/beacon-chain.md?plain=1#L2818)).
- **An aggregate holds one vote value and one round.** It is built from attestations "with identical data and round, and distinct signers" ([`validator.md` L1000](https://github.com/ethlabs-org/consensus-specs/blob/474a3a424b84cd905e27e0d3186eae0478c7e6ef/specs/_features/pq/validator.md?plain=1#L1000)). It may cover any committees, up to 131,072 validators counted over all their members ([`beacon-chain.md` L730](https://github.com/ethlabs-org/consensus-specs/blob/474a3a424b84cd905e27e0d3186eae0478c7e6ef/specs/_features/pq/beacon-chain.md?plain=1#L730)).
- **A proof has one statement per committee, and they go by committee index.** "Statements are per attestation committee so that the proposer can merge the proofs of aggregates that cover different committees into the block's `proof`" ([`beacon-chain.md` L2135–L2137](https://github.com/ethlabs-org/consensus-specs/blob/474a3a424b84cd905e27e0d3186eae0478c7e6ef/specs/_features/pq/beacon-chain.md?plain=1#L2135-L2137)). An attestation's statements come "for each committee of `attestation` in order" ([`beacon-chain.md` L2148](https://github.com/ethlabs-org/consensus-specs/blob/474a3a424b84cd905e27e0d3186eae0478c7e6ef/specs/_features/pq/beacon-chain.md?plain=1#L2148)).
- **A block has 16 places.** It takes up to 16 attestations ([`beacon-chain.md` L813](https://github.com/ethlabs-org/consensus-specs/blob/474a3a424b84cd905e27e0d3186eae0478c7e6ef/specs/_features/pq/beacon-chain.md?plain=1#L813)).
- **How long a vote can be included.** "Only attestations for the current target of `state`, and for its previous target with a finality pair that names a pending justification of `state`, are valid" ([`validator.md` L460–L462](https://github.com/ethlabs-org/consensus-specs/blob/474a3a424b84cd905e27e0d3186eae0478c7e6ef/specs/_features/pq/validator.md?plain=1#L460-L462)). One for the previous target "credits no flag or reward" ([`beacon-chain.md` L3354–L3355](https://github.com/ethlabs-org/consensus-specs/blob/474a3a424b84cd905e27e0d3186eae0478c7e6ef/specs/_features/pq/beacon-chain.md?plain=1#L3354-L3355)).
- **Open: everything this note is about.**
  - "*TODO*: Specify aggregator selection for head votes and FG attestations" ([`validator.md` L938](https://github.com/ethlabs-org/consensus-specs/blob/474a3a424b84cd905e27e0d3186eae0478c7e6ef/specs/_features/pq/validator.md?plain=1#L938)).
  - "*TODO*: Specify aggregate gossip messages, their proof wrappers and broadcast deadlines. Gossip deduplication must use the data, round and signers" ([`validator.md` L1074–L1075](https://github.com/ethlabs-org/consensus-specs/blob/474a3a424b84cd905e27e0d3186eae0478c7e6ef/specs/_features/pq/validator.md?plain=1#L1074-L1075)).
  - The topic for aggregates has a name, `attestation_aggregate`, and nothing else: "*TODO*: Specify this topic, which propagates aggregated FG attestations, together with aggregator selection in the honest validator guide" ([`p2p-interface.md` L664–L665](https://github.com/ethlabs-org/consensus-specs/blob/474a3a424b84cd905e27e0d3186eae0478c7e6ef/specs/_features/pq/p2p-interface.md?plain=1#L664-L665)).
  - The container of an aggregate on the wire is a TODO too, and one leaf of a validator's key per slot "stays reserved for their replacement" ([`validator.md` L105–L108](https://github.com/ethlabs-org/consensus-specs/blob/474a3a424b84cd905e27e0d3186eae0478c7e6ef/specs/_features/pq/validator.md?plain=1#L105-L108)).

## What a merge can do

The reference spec and the proof system behind it differ here, and Weave depends on the difference.

- **In the reference spec a merge concatenates, in order.** `stark_merge_proofs` returns "one proof of the concatenation, in order, of the lists of statements" that its inputs prove ([`beacon-chain.md` L1449–L1450](https://github.com/ethlabs-org/consensus-specs/blob/474a3a424b84cd905e27e0d3186eae0478c7e6ef/specs/_features/pq/beacon-chain.md?plain=1#L1449-L1450)). The proposer merges "the proofs of the aggregates behind `body.attestations`, ordered as the attestations are and, within each, by committee index" ([`validator.md` L483–L485](https://github.com/ethlabs-org/consensus-specs/blob/474a3a424b84cd905e27e0d3186eae0478c7e6ef/specs/_features/pq/validator.md?plain=1#L483-L485)), and the result has to prove "the XMSS statements of its attestations, followed by those of its head votes" ([`beacon-chain.md` L3294–L3295](https://github.com/ethlabs-org/consensus-specs/blob/474a3a424b84cd905e27e0d3186eae0478c7e6ef/specs/_features/pq/beacon-chain.md?plain=1#L3294-L3295)).
  - The functions are a stand-in, and the stand-in checks the order. Its file is "A reference stand-in for STARK proofs of XMSS signatures" ([`utils/stark.py` L2](https://github.com/ethlabs-org/consensus-specs/blob/474a3a424b84cd905e27e0d3186eae0478c7e6ef/tests/core/pyspec/eth_consensus_specs/utils/stark.py?plain=1#L2)), and it verifies "for each of `statements` in turn and each of its public keys in order" ([`utils/stark.py` L41–L42](https://github.com/ethlabs-org/consensus-specs/blob/474a3a424b84cd905e27e0d3186eae0478c7e6ef/tests/core/pyspec/eth_consensus_specs/utils/stark.py?plain=1#L41-L42)).
  - Upstream says what is meant to stay when the real proof comes: "They stand in for a recursive STARK, which would change the encoding of `AttestationProof` but not how these functions are used" (upstream [`beacon-chain.md` L1290–L1291](https://github.com/ethereum/consensus-specs/blob/bde2349e1e86763aed845e8a064cb22805628e0c/specs/_features/pq/beacon-chain.md?plain=1#L1290-L1291)).
- **In leanVM a merge unites, and nothing is ordered.** A proof proves "every `(pubkey, message)` claim of two lists", and "Each list is strictly sorted (so without duplicates)" ([`crates/claims/src/lib.rs` L13–L17](https://github.com/leanEthereum/leanVM/blob/0884f6060a46944e86cfb39f75171e2c98213b65/crates/claims/src/lib.rs?plain=1#L13-L17)). A node takes raw signatures and up to 16 child proofs (`MAX_RECURSIONS`, [`crates/aggregation/src/lib.rs` L64](https://github.com/leanEthereum/leanVM/blob/0884f6060a46944e86cfb39f75171e2c98213b65/crates/aggregation/src/lib.rs?plain=1#L64)). It "may publish any subset of the signature claims supported by its raw signatures and verified children. The default is their sorted, deduplicated union" ([`doc/leanvm/body/10-ethereum.tex` L10](https://github.com/leanEthereum/leanVM/blob/0884f6060a46944e86cfb39f75171e2c98213b65/doc/leanvm/body/10-ethereum.tex?plain=1#L10)).
  - `external` Client developers were told the same: "It outputs the union of the signers; if a signer appears twice, they are included and counted only once" ([discord F22](../background/eth-rnd-discord.md)).
  - A claim leaves out the leaf index, which the spec's statement names: "Each leanXMSS signature carries the leaf index it was made at", and "the claim does not record it" ([`doc/leanvm/body/10-ethereum.tex` L8](https://github.com/leanEthereum/leanVM/blob/0884f6060a46944e86cfb39f75171e2c98213b65/doc/leanvm/body/10-ethereum.tex?plain=1#L8)). That gap is an open issue upstream ([specs 27](../background/consensus-specs.md)).
- **So under the spec's merge, proofs whose committees interleave stay apart** (the agent's inference from the quotes above). Two proofs can stand behind one attestation only if the committees of one all come before those of the other. A subnet's committees are 16 apart, so a proof of two of them has a committee of every other subnet in between, and no proof that holds one of those can share its attestation. Of a slot's 64 leaf proofs, the 16 that hold the first four committees of their subnets all interleave, and so do the 16 that hold the next four. So the 64 need 16 attestations for one vote value, and a block has 16. Nothing is left for a second vote value, for votes for the previous target, or for the votes of a missed slot. Upstream's `pq-dc` has the same merge, subnets and blocks, so it holds there too.

| Attestations that one slot's votes of one vote value need, of a block's 16 | The 64 leaf proofs | The 4 merged proofs of the rows | The 4 merged proofs of another tier |
|---|---:|---:|---:|
| The spec's merge, and the spec's subnets | 16 | 16 | 16 |
| The spec's merge, with a subnet's committees next to one another | 1 | 1 | 4 |
| A merge that unites | 1 | 1 | 1 |

- **Weave is written for a merge that unites.** leanVM's does, and the [properties](../../../properties/aggregation-broadcast.md#aggregators) already take a merge to be that. What Weave asks of the reference spec is a merge whose result proves, for each vote value and round, the union of the signers that its inputs prove, in whatever order they come.
  - It was the agent's choice in the first draft. Asked about it, Yann answered on 2026-11-30 that it "should not be an issue to merge everything that can be merged", and added that he may not have understood the question. The question is put again under [For Yann](#for-yann).
- **If the spec's merge stays as it reads, there are two ways to fit,** and v0 takes neither.
  - A subnet's committees next to one another: `index // 16` in place of `index % 16`, within a slot. The leaf proofs and the rows then fit one place, and the merged proofs of the other tiers take a place each. Two proofs that share a committee still cannot be made one, so each takes a place of its own. And how a block is cut into attestations follows from which proofs its proposer held.
  - Proofs of one committee each, which is what the statements are made for: 256 leaf proofs per slot in place of 64. A merger can then join only neighbours in index order, and neighbours sit on different subnets. Upstream's `pq` branch has had such proofs since 2026-11-29 ([above](#the-goal-and-the-two-baselines)).

## The protocol

### Parameters

| | In v0 | Where it comes from |
|---|---|---|
| Unit | 4 committees of one subnet: 1,563 signatures. A subnet has 4 units and a slot 64 | `human` An aggregator proves no more than one of the `pq` spec does (Yann, 2026-11-25). There that is one committee, of the same size |
| Leaf aggregators | 4 per unit, one in each of 4 tiers. 16 per subnet and 256 per slot | The `pq` spec's 4 per committee ([design note](../../pq-gasper/design.md)) |
| Mergers | 16 per slot, 4 in each of 4 tiers. A merger takes 4 subnets, which is 16 units | leanVM merges up to 16 proofs in one step |
| Merge | One that unites: raw signatures and up to 16 proofs go in, and one proof of all their signers comes out | leanVM ([above](#what-a-merge-can-do)). The reference spec's merge reads narrower |
| Quarters | The four mergers of a tier split the 16 subnets into four quarters. Tier 1 takes the rows of the 4 × 4 grid of subnets, tier 2 the columns, and tiers 3 and 4 two families of diagonals | The dispersed assignment of [topic 1](../dispersed-assignment/README.md), in the example that the [formal note](../../../properties/formal/README.md) proves |
| Selection | A public draw by effective balance, kept in the state a lookahead ahead, as the `pq` spec's aggregation committees are. Leaf aggregators come from their unit's committees, mergers from all validators | [Design note](../../pq-gasper/design.md). A private lottery stays in the [design space](../README.md#design-space) |
| Timing | Vote in slot i, leaf proofs by its end, merged proofs in slot i+1, block of slot i+2 | [Requirements](../../../design/requirements.md) |

### Who does what

| Role | Follows | At its time |
|---|---|---|
| Leaf aggregator of a unit, tiers 1 to 4 | Its vote subnet, `attestation_{subnet_id}`, and that subnet's leaf-proof topic | Proves every valid vote of its unit that it holds, and publishes one message on `attestation_aggregate_{subnet_id}`, unless it is covered |
| Merger of a quarter, tiers 1 to 4 | The leaf-proof topics of its 4 subnets, and the global topic | Unites every leaf proof of its 16 units that it holds, and publishes one message on `attestation_aggregate`, unless it is covered |
| Proposer of slot i+2 | The global topic. The 16 leaf-proof topics too, if its machine can | Unites the aggregates that add validators, one attestation for each vote value and round, and merges their proofs with those of the head votes into the block's |
| Every other node | The global topic | Verifies and forwards merged proofs. It learns the votes from the block |

`attestation_aggregate` is the reference spec's name for the topic it has yet to specify. `attestation_aggregate_{subnet_id}` is this draft's.

### One slot's votes in time

| Seconds from the start of slot i | Who | What |
|---:|---|---|
| 6.0 | Voters of slot i | Sign, and send on their subnet |
| 7.8, 8.4, 9.0, 9.6 | Leaf tiers 1 to 4 | Stop collecting |
| 10.2, 10.8, 11.4, 12.0 | Leaf tiers 1 to 4 | Publish, unless covered. 2.4 s to prove |
| 13.0, 14.2, 15.4, 16.6 | Merger tiers 1 to 4 | Start merging |
| 15.4, 16.6, 17.8, 19.0 | Merger tiers 1 to 4 | Publish, unless covered, when one merge is enough: 2.4 s for it. Later when there are more leaves, as below |
| 22.5 | Proposer of slot i+2 | Has to hold the proofs: 1.5 s to verify and merge |
| 24.0 | Proposer of slot i+2 | Block |

- **The leaf steps are the `pq` spec's.** Each of its four aggregators collects for 1.8, 2.4, 3.0 or 3.6 s and proves for 2.4 s, which "lets later aggregators include late attestations" ([specs 23](../background/consensus-specs.md)).
- **The merger steps are this draft's,** and nothing backs them yet.
- **Merging is off the critical path.** `human` (Yann, 2026-11-30) "I think merges should be on the non-critical path". The agent's reading: these votes do not feed fork choice, so a merged proof that misses the block of slot i+2 goes into a later one, and what it costs is time to finality.
  - A merger that unites every leaf has 16 proofs when one leaf per unit is out and 64 when all four tiers are. That is 1 to 5 merges, one after another, because leanVM runs one at a time: "Calls run one at a time: a second waits for the first" ([`crates/aggregation/src/node.rs` L35](https://github.com/leanEthereum/leanVM/blob/0884f6060a46944e86cfb39f75171e2c98213b65/crates/aggregation/src/node.rs?plain=1#L35)).
  - Five merges take 3.2 to 6.4 s on the benchmark machines. On the slowest of them the merger tiers then publish by 19.4, 20.6, 21.8 and 23.0 s, so 3 of the 4 are in time for slot i+2.
  - On a staking machine five merges take 11.0 to 20.0 s. Its first tier publishes by 24.0 to 33.0 s, which is in time for slot i+3, whose proposer has to hold the proofs by 34.5 s. Its last tier, at 27.6 to 36.6 s, can miss that as well.
- **The proposer's own merge is on the critical path.** A block needs its proof. v0 gives the proposer 1.5 s, which is one merge, of four quarters and the head votes, and on the benchmark machines only: a staking machine takes 2.2 to 4.0 s for one merge.
- **The budget.** Between the vote and the moment the proposer of slot i+2 has to hold the proofs lie 16.5 s. v0 spends 3.6 on collecting, 2.4 on proving, 1.0 on handing over and 6.0 on the merger tiers, and leaves 3.5.
- **The block of slot i+1 is too early.** Its proposer has to hold the proofs by 10.5 s, when one leaf tier of four is out.
- **Collecting has the first claim on the 3.5 s.** Nothing shows that 6,250 votes reach a subnet's aggregators in 3.6 s. This repo's [gossipsub study](../../../posts/pq-gasper-on-gossipsub.md) has every class of node keep up with 300 signatures per subnet and slot and none with 1,600, under PQ Gasper's deadline.

### Rules

1. **One message per role and slot.** A message is a list of attestations, one for each vote value among its votes, with one proof for all of them. Its sender signs it at the leaf that the reference spec keeps for this. A validator holds at most one role per slot.
2. **Covered means silent.** A role holder is covered when every signer it would prove is in an aggregate that it has received and verified. It then publishes nothing.
   - `external` The `pq` spec has the rule for an aggregator of one committee: "Each received aggregate is compared on its own, not together with the others" ([specs 24](../background/consensus-specs.md)). Its reason is that a proposer there includes one aggregate per committee.
   - Here mergers and proposers unite what they hold (rules 4 and 5), so that reason is gone, and a role holder compares with all the aggregates it has received together (the agent's reading).
3. **Gossip, on both topics, in this order.**
   - REJECT a message whose signer does not hold a role for that slot, or whose committees lie outside that role's.
   - IGNORE a second message of the same role holder for the slot.
   - IGNORE a message for a target that is neither the current target of the head state nor its previous target with a finality pair that names a pending justification, as the reference spec does for single votes.
   - IGNORE a covered message: every signer in it is in an aggregate already seen for the same vote value and round.
   - REJECT a message whose proof does not verify. This check is the costly one, 10 to 21 ms, and it comes last.
4. **A merger unites every leaf.** `human` (Yann, 2026-11-30) "merge everything that can be merged". It takes every leaf proof of its 16 units that adds a signer to those it has taken. That is one merge while it has 16 proofs or fewer, and two levels beyond that: up to 64 proofs and 5 merges.
5. **A proposer unites what it holds.** "A proposer should prefer aggregates that add target, progress or pending-finality participation" ([`validator.md` L470–L471](https://github.com/ethlabs-org/consensus-specs/blob/474a3a424b84cd905e27e0d3186eae0478c7e6ef/specs/_features/pq/validator.md?plain=1#L470-L471)). For each vote value and round it makes one attestation, with the signers of every proof it merges.

### Left out of v0

- **A sweep for late votes.** A vote that reaches none of its unit's aggregators by the last cutoff, 3.6 s after it was cast, is in no proof.
- **A fallback.** Rule 3 rejects a proof from anyone but a role holder.
- **A private lottery,** pay for aggregators and mergers, the aggregates of head votes, the third level of delivery, and a second message as evidence that an aggregator equivocated.

## The properties, held against v0

The names and definitions are those of [`properties/aggregation-broadcast.md`](../../../properties/aggregation-broadcast.md). A cell that says it holds means that it follows from the rules above. Nothing is proved or measured.

| Property | With v0 | It rests on, or lacks |
|---|---|---|
| **Safety** | | |
| Integrity | Holds | Every node verifies a proof before it forwards it, and `process_stark` checks the block's. It rests on the proof system, whose claims do not name the leaf yet ([specs 27](../background/consensus-specs.md)) |
| Sybil resilience | Holds for a public draw. A leaf-proof topic has 16 senders per slot and the global topic 16, with one message each: at most 3.2 and 4.4 MiB per slot, against 0.8 and 1.1 MiB when rule 2 keeps the later tiers silent | A sender is tied to a staked validator before its proof is checked. Under a private lottery the number of senders varies |
| Accountable | Holds | The signer bits and the block's proof are on chain. Leaf and merged proofs can be dropped once a block has their votes |
| Equivocation evidence travels | Not for aggregates | Rule 3 drops a role holder's second message |
| **Liveness** | | |
| Complete | Holds for a vote that reaches every aggregator of its unit by that aggregator's cutoff, which the properties call a timely vote | Getting it there is attestation broadcast's, and it is not shown at 6,250 votes per subnet |
| Reach | Up to the last cutoff, 3.6 s after the vote | No sweep |
| No displacement | Holds at gossip, by rule 3, and at a merge, by rule 4 | For the leaves that a merger holds when it starts. A leaf that reaches it later is in another tier's merged proof, or with a proposer on that leaf-proof topic |
| DoS resilience, one vote | 4 machines: the leaf aggregators of its unit | The same under any layout |
| DoS resilience, finality | Leaf level: 88 of a slot's 256 leaf aggregators. Merge level: 12 of the 16 mergers, or 8 if every tier took the same quarters | Roles, not machines, and known aggregators only. A proposer on the 16 leaf-proof topics needs no merger, so the merge level stops finality only while every proposer depends on it. The `pq` spec in PQ Gasper: 24 of 64 |
| Censorship resistance | A censor needs all 4 aggregators of a vote's unit, or all 4 mergers of its subnet on the merged path | A third of stake holds one or the other 2.5 % of the time, and the 4 aggregators alone 1.2 %, which is all that a proposer on that leaf-proof topic depends on. The proposer itself can leave a vote out |
| Byzantine tolerance | Silent aggregators lose a unit when all 4 of its aggregators are theirs: 1.2 % per unit and slot at a third of stake | For the ones that are not silent, as for censoring |
| Incentive compatibility | Not addressed | Nothing pays an aggregator or a merger. Rule 2 adds a way to shirk: a role holder that publishes nothing looks covered |
| Fair to proposers | A proposer on the global topic takes 4 merged proofs, 1.1 MiB per slot, and does one merge of 12 | It depends on the mergers: with 12 of them silenced, more than a third of a slot's votes reach it in no merged proof |
| **Recoverable** | | |
| Late inclusion | A proof stays includable for as long as the reference spec allows its votes | Nothing new is proved late |
| Fallback | None | Rule 3 |
| Tolerates missed proposals | Five slots of backlog are 20 quarters in 4 places, and 3 merges in 2 levels for the proposer | Quarters of several slots unite while they share a vote value and a round, 5 to a place of 131,072 validators |
| Degrades gracefully | Three quarters of four still add three quarters of a slot's votes, and a merger that holds 15 leaves publishes 15 | |
| **Performant** | | |
| Latency | 13.0 s from the vote to the last merged proof when one merge is enough, and 18.0 s to the block | Budgets, not measurements. With five merges the last merger tier publishes at 23.0 s on the slowest benchmark machine, after the proposer of slot i+2 has to hold the proofs |
| Bandwidth | Every node: 1.1 to 4.4 MiB of merged proofs per slot, 0.8 to 3.1 Mbit/s. A node on a vote subnet: 15.0 MiB of votes and 0.8 to 3.2 MiB of leaf proofs | One copy of each message. The votes are 19 times the leaf proofs, and they are attestation broadcast's |
| CPU load | A leaf: 0.78 to 1.41 s on the benchmark machines and 2.0 to 4.0 s on a staking machine. A merge of 16: 0.65 to 1.27 s, and 2.2 to 4.0 s. A merger with 64 leaves does five: 3.2 to 6.4 s, and 11.0 to 20.0 s | The 2.4 s budgets fit the benchmark machines only |
| Redundant work | All four tiers prove. Between one and four publish | `external` Aggregates of one committee "overlap heavily but rarely cover one another" ([specs 26](../background/consensus-specs.md)) |
| Merge | For a quarter, one merge of 16 when one leaf per unit is out, and 5 merges in 2 levels when all four tiers are. One merge of 12 for the block | A proposer that takes all 16 merged proofs has 24 proofs: 3 merges in 2 levels |
| Few aggregators | 272 roles per slot: 256 leaf aggregators and 16 mergers, where baseline 1 has 64 | It is 4 per vote, on a slot with 4 times the votes. [How few would do](#how-few-aggregators-match-baseline-1) |
| **Also wanted** | | |
| Encoding independent of the topology | Holds | A block's attestation names committees, not units, tiers or quarters |

## In numbers

**Load per kind of node,** per slot, one copy of each message.

| Kind of node | When the later tiers stay silent | When every role publishes |
|---|---:|---:|
| Every node: the global topic | 1.1 MiB, 0.8 Mbit/s | 4.4 MiB, 3.1 Mbit/s |
| On one vote subnet, with its leaf proofs | 15.8 MiB, 11.0 Mbit/s | 18.1 MiB, 12.7 Mbit/s |
| Merger: the leaf proofs of 4 subnets, and the global topic | 4.3 MiB, 3.0 Mbit/s | 17.1 MiB, 12.0 Mbit/s |
| Proposer on all 16 leaf-proof topics | 13.8 MiB, 9.7 Mbit/s | 55.4 MiB, 38.7 Mbit/s |

**Silenced roles per slot that leave more than a third of a slot's votes without a proof.**

| Level | Roles per slot | With the same sets in every tier | With grid tiers |
|---|---:|---:|---:|
| Leaf | 256 | 88, which is v0 | 92 |
| Merge | 16 | 8 | 12, which is v0 |
| Merge, four times as many mergers | 64 | 32 | 48 |
| The `pq` spec in PQ Gasper | 64 | 24 | |

## What the draft shows

1. **v0 matches baseline 1 with 272 roles against 64, and weaving is not what brings that down.** One vote needs its 4 aggregators under any layout, and a slot of the reference spec has 4 times the votes. Weaving saves a quarter where finality is the measure: 48 aggregators for 64 in baseline 1's shape, and 12 mergers for 16 here ([above](#how-few-aggregators-match-baseline-1)).
2. **The reference shape is Yann's example, at the merge level.** 16 subnets and 16 mergers, 4 subnets per merger and 4 mergers per subnet. That is the example that the [formal note](../../../properties/formal/README.md) proves: grid tiers break at 12 silenced mergers, and equal tiers at 8.
3. **Inside a subnet, dispersing gains little: 92 against 88.** An attacker that wants a third of a slot takes whole subnets, and a subnet whose 16 aggregators are silent is lost under any layout. To gain, an aggregator's committees would have to lie on several subnets, and it would have to follow each of them, at 6,250 votes per slot.
4. **The reference spec's merge has no room for this protocol.** Its stand-in keeps the order of its inputs, a block's proof goes by committee index, and a subnet's committees are 16 apart. So leaf proofs that hold the same positions on different subnets interleave and cannot share an attestation, and one slot's votes of one vote value take all 16 places of a block. leanVM's merge unites and has no order, and v0 is written for it. Either the spec's merge says the same, or a subnet's committees become neighbours, or aggregators prove one committee at a time.
5. **Uniting every leaf costs merges and gives back two properties.** A merger has up to 64 proofs: 5 merges in 2 levels, 3.2 to 6.4 s on the benchmark machines and 11.0 to 20.0 s on a staking machine. In return no vote is displaced at a merge, and a censor needs all 4 aggregators of a unit or all 4 mergers of a subnet.
6. **Mergers serve the proposers that need them.** A proposer that follows all 16 leaf-proof topics takes 13.8 MiB per slot and does 6 merges in 2 levels, and needs no merger. So 12 silenced mergers take more than a third of a slot's votes off the merged path, and those votes are lost only if no proposer that can still include them does without it. Such a proposer can also unite every leaf, which is 264 proofs and 20 merges in 3 levels when every tier publishes.
7. **More mergers cost bytes that every node carries.** 64 mergers break at 48 with grid tiers, and put up to 17.5 MiB per slot on the global topic when all of them publish. Fewer are possible where finality is the measure: 12 in three grid tiers take 9.
8. **The votes are the heavy part.** A vote subnet carries 15.0 MiB per slot before gossip duplicates, 19 times its leaf proofs.

## For Yann

**Answered on 2026-11-30.**

- **A merge that unites, and a merger that unites every leaf.** `human` "I think merges should be on the non-critical path, so should not be an issue to merge everything that can be merged". Rule 4 follows it.
  - Yann added that he may not have understood the question, so here it is again. The first question was not about time. It was whether two proofs that overlap, or whose committees interleave, can be made into one proof at all. leanVM's merge can. The reference spec's proof functions, as they read, cannot, and Weave needs them to.
- **The name, the goal and the two baselines** are his, and are at the top of this note.

**Open.**

1. **What does matching the safety of baseline 1 mean?** It is read here as three figures: 4 to silence for one vote, 24 at once for finality, and 1.2 % with a third of stake faulty. With all three the count is 4 per vote, which is v0's. With finality alone, 48 woven aggregators match baseline 1's 64 in its own shape, and here 128 leaf aggregators pass it. The agent's default is all three.
2. **Which way to fewer aggregators, if any?** Three per vote, a sweep, or larger leaves ([above](#how-few-aggregators-match-baseline-1)). The third undoes a rule of yours. The agent would look at the sweep first, because Reach and late inclusion ask for one as well.
3. **Should the spec's author hear about the merge?** Nothing found says that anyone has raised it: no issue or pull request on either repository mentions the merge functions, and the Discord archive, which ends on 2026-11-25, has no message on their order.
4. **Leaf aggregators as in the `pq` spec, on one subnet?** Four for every four committees, in tiers 0.6 s apart. The alternative, committees on several subnets, costs each aggregator several vote subnets.
5. **Grid quarters for the mergers, and how many mergers?** 16 is the example. More of them raise the 12 and the bytes on the global topic together. Fewer lower both: 12 in three grid tiers take 9.
6. **Who proves a vote that missed its cutoffs?** The next slot's aggregators on the same subnet, a proposer that follows vote subnets, or nobody. With a merge that unites, whoever does it adds the late signatures to a proof that exists, and proves only those.
7. **A public draw for v0?** Both regimes stay in the design space. v0 takes the one that the `pq` spec has.

## Not done

- **Machines.** The figures count roles. A slot's 256 leaf aggregators sit on fewer machines, and how many is not computed here.
- **Any measurement.** The timeline is a budget. The time it takes 6,250 votes to reach a subnet's aggregators is the first thing to measure.
- **The secret regime,** pay, the aggregates of head votes, and upstream's variant, where committees rotate.
- **The two ways to fit the spec's merge,** beyond the count of places. And of leanVM only the claims and the merge were read, not the prover.
- **Whether fewer than 48 woven aggregators match baseline 1** in its own shape. No fewer than 38 can.
- **Proofs.** Nothing here is in the [Lean project](../../../properties/formal/README.md) except the 12 and the 8, which are its example.
