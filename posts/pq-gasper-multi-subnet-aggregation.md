# Multi-subnet aggregation for PQ Gasper

*Draft, 2026-12-01. An agent wrote it at Yann's request, on two ideas of his. He has not reviewed it line by line.*

**PQ Gasper's 64 aggregators tolerate more when no two of them prove the same votes.** In the `pq` spec the 4 aggregators of a subnet all prove that subnet. Flood those 4 machines and a 16th of the slot's votes is in no proof. Flood 24 and finality halts. If the same votes are cut into 64 or 256 subnets and every aggregator proves its own 16th of them, the same 64 proofs take about 35 or 43 floods to halt finality. If an aggregator may also prove up to 25 % more than it is assigned, a vote is left without an honest aggregator 1 time in 160 instead of 1 in 81, with a third of the aggregators faulty. Drawing fewer aggregators is a different trade: 48 woven ones take as many floods as the spec's 64, but a vote then has 3 aggregators instead of 4.

![Line chart of the share of a slot's votes left without a proof, against the number of the slot's 64 aggregators that are flooded at once. Aligned on 16 subnets, which is the pq spec: 12.5 % at 8 floods, 25 % at 16, 37.5 % at 24, 50 % at 32 and 75 % at 48, so it passes a third of the votes at 24. Woven on 64 subnets: 4.7 %, 11.7 %, 20.3 %, 30.3 % and 55.7 %, and it passes a third at about 35. Woven on 256 subnets: 1.6 %, 4.7 %, 9.9 %, 17.4 % and 44.0 %, and it passes a third at about 43.](charts/multi-subnet-floods.svg)

*800,000 validators and 64 aggregators per slot, each proving 1,563 signatures. The aligned line is exact. The woven lines are the best attacks a search found, averaged over 8 slots with spans drawn at random.*

## PQ Gasper has few aggregators, and they repeat each other

- **With BLS an aggregate costs almost nothing.** Today a slot has [64 subnets](https://github.com/ethereum/consensus-specs/blob/b73c6956b086e06b45158553f571106ef6c47eba/specs/phase0/p2p-interface.md#L307), and a private lottery draws [about 16 aggregators](https://github.com/ethereum/consensus-specs/blob/b73c6956b086e06b45158553f571106ef6c47eba/specs/phase0/validator.md#L105) on each. An aggregate is one signature and a bitfield, and nobody knows an aggregator before it publishes.
- **With hash-based signatures an aggregate is a proof.** leanVM proves 1,400 signatures in 0.7 to 1.3 s on its [benchmark machines](https://github.com/leanEthereum/leanVM/blob/3d84ffc3c866d66f4c632848f8fc6f30a3350f76/doc/site/benchmarks.json), the proof is 204 KiB, and one merge takes [at most 16](https://github.com/leanEthereum/leanVM/blob/3d84ffc3c866d66f4c632848f8fc6f30a3350f76/doc/leanvm/body/10-ethereum.tex#L44) proofs.
- **So the `pq` spec has fewer of everything.**
  - 16 committees per slot on [16 subnets](https://github.com/ethereum/consensus-specs/blob/b73c6956b086e06b45158553f571106ef6c47eba/specs/_features/pq/p2p-interface.md#L48-L52), "so that there are as many attestation committees per slot as there are attestation subnets" ([`1b246ff`](https://github.com/ethereum/consensus-specs/commit/1b246ff72126eeb3993d100acc851372b3798600)). One merge of 16 proofs then makes the block's proof.
  - [4 aggregators](https://github.com/ethereum/consensus-specs/blob/b73c6956b086e06b45158553f571106ef6c47eba/specs/_features/pq/beacon-chain.md#L391-L395) per committee, drawn in public: "Every committee now has exactly four aggregators rather than a random number that is sometimes zero" ([`e26cc6f`](https://github.com/ethereum/consensus-specs/commit/e26cc6fe90416184d3f4369cbc49e13ebe9ad411)). That is 64 proofs per slot, 12.8 MiB if all of them travel.
- **The [avenues post](pq-gasper-avenues.md) names the price:** "Reduce number of Aggregators: E.g., from 16 to 4", at the cost of "Worse security, worse fairness". In numbers, from the note on [aggregator selection](../research/pq-gasper/aggregator-selection.md):
  - A committee's 4 aggregators are known 32 to 64 slots ahead, and all 4 prove the same 1,563 votes. Flooding their machines for a few seconds keeps a 16th of the slot's votes off the chain.
  - 24 floods at once, on 6 committees, halt finality.
  - With a third of the stake faulty, a vote has no honest aggregator 1 time in 81. With today's lottery of 16 it is 0.002 % of the time.
- **One proof per subnet also fixes how large a subnet is.** 16 subnets carry about 1,600 signatures each per slot. In [our simulations](pq-gasper-on-gossipsub.md) home nodes keep up with about 300, and the way out named there is "about 80 subnets, five times leanVM's 16, so five times as many aggregates to merge".

So PQ Gasper has three questions for its aggregation. Can the same 64 proofs tolerate more? Can fewer proofs tolerate the same? And can subnets be smaller without more proofs?

## The idea: an aggregate covers several subnets

Both ideas are Yann's, and each works without the other.

- **Woven aggregation.** Keep the 64 aggregators and the 16th of a slot's votes that each of them proves, and cut the votes into more subnets. An aggregator then proves 4 subnets of 64, or 16 of 256. The spans are assigned so that every subnet has 4 aggregators, and so that these 4 prove it together with different other subnets. Their proofs cross like threads. The spec's layout is the *aligned* one: the 4 aggregators of a subnet have the same span.
- **Voluntary aggregation.** The assigned span is a floor. An aggregator may also prove other subnets whose votes its node holds, up to some share of its assigned signatures. Nothing in the protocol relies on it.

[Weave](../research/pq-aggregation/weave/README.md) is the protocol for PQ decoupled consensus that rests on the first idea. It has the idea as a picture.

## All settings, side by side

Two measures, which the two ideas move separately:

- **The honesty assumption** is what has to hold of the aggregators themselves: of those that prove a vote, one is honest and online. Aggregators are drawn by stake, so it holds with a probability that depends on the faulty share of stake and on how many aggregators prove a vote.
- **DoS resilience** is the number of aggregators that an attacker has to flood at once. A flood takes one aggregator's machine offline for the aggregation window. The attacker knows which machine runs which aggregator, and picks.

Every setting has the spec's 64 aggregators per slot, 4 assigned aggregators per vote and 1,563 assigned signatures per proof, at 800,000 validators. A node that holds an aggregator's subnets relays a 16th of all votes: 1 subnet of 16, 4 of 64 or 16 of 256.

### The three layouts

| Per slot, without additions | Aligned, 16 subnets: the `pq` spec | Woven, 64 subnets | Woven, 256 subnets |
|---|---:|---:|---:|
| Votes on a subnet | 1,563 | 391 | 98 |
| Subnets that an aggregator proves | 1 | 4 | 16 |
| A vote has no honest aggregator, if a third are faulty | 1 in 81 | 1 in 81 | 1 in 81 |
| Votes lost to 4 floods | 1/16 | 1/64 | 1/256 |
| Floods to lose 1/16 of the slot's votes | 4 | about 10 | about 21 |
| Floods at once to halt finality | 24 | about 35 | about 43 |
| Floods per epoch to halt finality, for an attacker that reaches all 64 at once | about 700 | about 700 | about 700 |
| Slots that lose 1/16 of their votes or more, if a third are faulty | 18 % | 2 % | 0.4 % |
| Proofs sent, if nothing fails | 16 | 16 | 16 |
| Proofs sent, if a third are faulty | 16 | 24 | 34 |

- **The layout does nothing for a single vote.** A vote has 4 aggregators in all three, and it is lost when all 4 are faulty or flooded. No layout of 64 such proofs does better.
- **It decides what is lost together.** Aligned, the 4 floods that lose one vote lose a 16th of the slot. Woven, they lose one subnet, and the other subnets of those 4 aggregators keep 2 or 3 aggregators of their own.
- **How the spans are cut matters.** The woven columns are for spans drawn at random. Cut along a grid, so that two aggregators never share more than one subnet, 64 subnets take exactly 37 floods, by the note on [dispersed aggregator assignment](../research/pq-aggregation/dispersed-assignment/README.md#aggregators-on-a-few-whole-subnets). 256 subnets then take at least 43 by a bound of that note, and at most 47 by the search here. No layout of 64 aggregators with 4 per vote takes more than 49.
- **Whole slots stay as cheap.** Flooding all 64 aggregators of a slot silences it in every layout, and 11 silent slots of 32 halt finality.
- **Finer weaving sends more proofs when aggregators fail.** A subnet's aggregators take turns, and one stays silent if earlier proofs cover its subnets. Woven, the subnets of a missing aggregator are spread over several aggregators of the next turn: with one of the first 16 missing, 19 proofs travel on 64 subnets and 26 on 256. At a third faulty it is 34 proofs on 256 subnets, 6.8 MiB, where the spec sends 16.

### With voluntary additions

Every aggregator adds up to the given share of its assigned signatures, in subnets picked at random outside its span.

| Additions, up to | None | 25 % | 50 % | 100 % |
|---|---:|---:|---:|---:|
| Signatures per proof, at most | 1,563 | 1,953 | 2,344 | 3,125 |
| Proving time on leanVM's four benchmark machines | 0.8–1.4 s | 1.0–1.8 s | 1.2–2.1 s | 1.6–2.8 s |
| Of those four, within the 2.4 s that the spec allows | 4 | 4 | 4 | 3 |
| Aggregators that prove a vote, on average | 4 | 5 | 6 | 8 |
| A vote has no honest aggregator, if a third are faulty | 1 in 81 | 1 in 160 | 1 in 310 | 1 in 1,240 |
| Faulty share up to which 99.99 % of votes get in | 10 % | 12.5 % | 15 % | 22 % |
| Floods at once to halt finality: aligned, 16 subnets | 24 | — | — | 30 to 52 |
| The same: woven, 64 subnets | about 35 | 38 to 44 | 42 to 49 | 47 to 54 |
| The same: woven, 256 subnets | about 43 | 47 to 48 | 49 to 52 | 53 to 55 |

In "30 to 52", 30 is for an attacker that knows what every aggregator adds, and 52 for one that cannot predict it.

- **Additions weaken the honesty assumption, in every layout alike.** An addition of a share e reaches any other subnet with probability e/15, whatever the size of a subnet. So the first six rows hold for all three layouts.
- **Smaller subnets make smaller additions possible.** With 16 subnets the least an aggregator can add is a whole committee, which doubles its proving. With 64 subnets it is 25 %, and with 256 it is 6 %. Up to 50 % fits the spec's 2.4 s on all four benchmark machines.
- **They are not a guarantee.** The guarantee stays one honest aggregator of the 4 that are assigned. The columns take every aggregator to add. If only half of them add, the three rows on aggregators per vote and on the honesty assumption are those of half the share.
- **They need the votes.** An aggregator that adds 25 % on 64 subnets holds 5 subnets instead of 4.

## Can PQ Gasper draw fewer aggregators?

| Aggregators per slot | Per vote | Signatures per proof | No honest aggregator, if a third are faulty | 99.99 % of votes get in up to | Floods at once to halt finality | Floods per epoch, on whole slots |
|---|---:|---:|---:|---:|---:|---:|
| 64, the `pq` spec | 4 | 1,563 | 1 in 81 | 10 % faulty | 24 | 704 |
| 48 aligned, 16 subnets | 3 | 1,563 | 1 in 27 | 4.6 % | 18 | 528 |
| 48 woven, 64 subnets | 3 | 1,563 | 1 in 27 | 4.6 % | about 24 | 528 |
| 48 woven, 256 subnets | 3 | 1,563 | 1 in 27 | 4.6 % | about 29 | 528 |
| 32 woven, 64 subnets | 4 | 3,125 | 1 in 81 | 10 % | about 21 | 352 |
| 32 woven, 256 subnets | 4 | 3,125 | 1 in 81 | 10 % | 23 | 352 |

- **Against a flooder of limited reach, yes.** 48 woven aggregators take about 24 floods at once on 64 subnets, 23 to 25 by draw and exactly 25 along a grid, and about 29 on 256. The spec's 64 take 24.
- **Not for the honesty assumption.** With 3 aggregators per vote a vote has no honest aggregator 1 time in 27 at a third faulty. For 99.99 % of votes to get in, 4.6 % of the stake may be faulty instead of 10 %.
- **Keeping 4 per vote takes proving, not layout.** 32 aggregators that each prove an 8th of the slot keep the 1 in 81 and come close to the 24 floods. Each proves 3,125 signatures, which fits the spec's 2.4 s on three of the four benchmark machines.
- **Whole slots get cheaper with every aggregator that goes.** A slot costs as many floods as it has aggregators: 528 or 352 per epoch instead of 704.
- **Additions are no reason to draw fewer.** Nothing may count on them.

So weaving is better spent on the spec's 64: the same honesty assumption and the same proving, and about 35 or 43 floods instead of 24.

## What the spec would have to change

- **An aggregate that names several committees.** Gossip [rejects](https://github.com/ethereum/consensus-specs/blob/b73c6956b086e06b45158553f571106ef6c47eba/specs/_features/pq/p2p-interface.md#L367-L370) any number but one today.
- **Aggregates that overlap.** Gossip's [superset rule](https://github.com/ethereum/consensus-specs/blob/b73c6956b086e06b45158553f571106ef6c47eba/specs/_features/pq/p2p-interface.md#L373-L379) and the aggregator's [broadcast rule](https://github.com/ethereum/consensus-specs/blob/b73c6956b086e06b45158553f571106ef6c47eba/specs/_features/pq/validator.md#L619-L650) compare aggregates of one committee, and would have to compare committee by committee. A block needs a merge that unites what its inputs prove. leanVM's merge [does](https://github.com/leanEthereum/leanVM/blob/3d84ffc3c866d66f4c632848f8fc6f30a3350f76/doc/leanvm/body/10-ethereum.tex#L10), and the spec's [`stark_merge_proofs`](https://github.com/ethereum/consensus-specs/blob/b73c6956b086e06b45158553f571106ef6c47eba/specs/_features/pq/beacon-chain.md#L949-L957) proves their concatenation.
- **For weaving, more committees and assigned spans.** A slot has 64 or 256 committees, one per subnet. A validator's node holds its span, and aggregators are drawn per span. A node's subscriptions then show which spans its validators have.
- **256 subnets do not fit `attnets`,** the field in which a node advertises its subnets. It [keeps](https://github.com/ethereum/consensus-specs/blob/b73c6956b086e06b45158553f571106ef6c47eba/specs/_features/pq/p2p-interface.md#L843-L846) today's 64 bits.
- **A network simulation.** Nothing here shows that an aggregator on 4 subnets of 64, or on 16 of 256, has its votes by its cutoff.

## Caveats

- **It is counting, not simulation.** The model is one slot, in which a subnet's votes get in if one aggregator that proves it is honest and reachable.
- **The woven flood counts are attacks found, not proven minimums.** The search finds the exact number on every small layout tried, and the exact 37 of the grid. A search four times as long moves the 35 and the 43 by less than half a flood. What is guaranteed, by a bound of the note on dispersed aggregator assignment: spans drawn at random take at least 30 floods on 64 subnets and 40 on 256, except for one draw in a billion.
- **Additions are an upper level.** Every aggregator adds, and picks at random. An attacker that cannot predict them is counted in expectation.
- **Proving times are for four benchmark machines,** scaled from 1,400 signatures in proportion. [Staking machines](../properties/aggregation-broadcast.md#performant) have been measured slower.
- **Machines are counted as aggregators.** A machine that runs several of a slot's aggregators loses them together.

## How the numbers were computed

- **Scripts.** [`multi_subnet_aggregation.py`](../research/pq-gasper/sim/multi_subnet_aggregation.py) prints every number of the three tables and the chart's data. It is stdlib Python, has a fixed seed and takes about two minutes. It builds on [`woven_aggregation.py`](../research/pq-gasper/sim/woven_aggregation.py) and [`voluntary_aggregation.py`](../research/pq-gasper/sim/voluntary_aggregation.py). [`charts/generate_charts.py`](charts/generate_charts.py) draws the chart.
- **Notes.** [Multi-subnet aggregation](../research/pq-gasper/multi-subnet-aggregation.md) is the front page of the two notes behind this post, [woven aggregation](../research/pq-gasper/woven-aggregation.md) and [voluntary aggregation](../research/pq-gasper/voluntary-aggregation.md).
- **Sources.** The `pq` branch of consensus-specs at `b73c695` (2026-11-26). Its tip on 2026-12-01, `c8608e5`, changes nothing in the attestation path. leanVM's benchmarks at `be190e90a`, and its document at `3d84ffc`.

```sh
python3 research/pq-gasper/sim/multi_subnet_aggregation.py
python3 posts/charts/generate_charts.py
```
