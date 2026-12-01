---
title: Where are the validators in the simulated network?
status: draft
date: 2026-11-27
provenance: agent
---

# Where are the validators in the simulated network?

*Draft, 2026-11-27. Explainer for [Can PQ Gasper run on gossipsub?](pq-gasper-on-gossipsub.md), [What does a node need to carry one PQ Gasper subnet?](pq-gasper-subnet-specs.md) and [Which nodes can carry a PQ Gasper subnet?](pq-gasper-which-nodes.md). Written by an agent for Yann, who asked where the validators are and to keep the answer as an explainer, and has not reviewed it line by line.*

**Almost all of them are on the 1 Gbit nodes: 97.5 %. The EIP-7870 nodes are 64 % of the network and hold 2.5 % of the validators.** The posts judge a class by how many of its nodes hold every signature in time, so their results count nodes, not validators. This note shows how the two differ in the network that nearly every 2,048-node run uses: 2,048 nodes with 126,255 validators.

![Paired bars: share of the 2,048 nodes and share of the 126,255 validators. By link: 1 Gbit nodes with more than 8 validators are 20.3 % of the nodes and hold 96.8 % of the validators; 1 Gbit nodes with 8 or fewer, 16.0 % and 0.7 %; EIP-7870 attesters at 50/25, 47.7 % and 2.5 %; EIP-7870 full nodes at 50/15, 16.1 % and none. By validators on the node: none, 20.0 % of the nodes; 1, 14.3 % and 0.2 % of the validators; 2–3, 21.8 % and 0.8 %; 4–8, 23.7 % and 2.1 %; 9–16, 6.6 % and 1.3 %; 17–64, 5.0 % and 2.5 %; 65–256, 4.1 % and 9.5 %; 257–1,024, 3.2 % and 25.2 %; over 1,024, 1.3 % and 58.4 %.](charts/validator-distribution.svg)

*The 2,048-node network of seed 1. Nodes with more than 8 validators, and a random fifth of the others, are on 1 Gbit. Three 2,048-node runs use seed 2, and the four runs with [bandwidth per validator](pq-gasper-which-nodes.md#what-if-bandwidth-scales-with-the-validators-a-node-hosts) keep these nodes and validators and change the links.*

## What this means for reading the results

- **EIP-7870 nodes forward, they hardly publish.** Each slot's signers are drawn in proportion to validators, so 1 Gbit nodes publish 97.6 % of the signatures. At 1,600 signatures per slot, about 37 of the 976 EIP-7870 attesters publish anything in a slot, one bundle each. Their load is other nodes' signatures.
- **When an EIP-7870 class fails, the nodes that fail hold little stake.** Full nodes hold no validators and attesters hold 2.5 %. The pass rule asks 99 % of a class's nodes to hold every signature, whatever they stake.
- **A few nodes publish most of a slot.** The 27 nodes with more than 1,024 validators hold 58 % of the validators, and the 21 largest nodes hold 52 %. The largest holds 5 % of them, and so publishes about 5 % of every slot's signatures.
- **Only large nodes have several bundles per slot.** A node needs more than 16 signatures in a slot for a second bundle. That is why batch publishing reached only 1 Gbit nodes.
- **The 1 Gbit rule is an assumption.** No data says which nodes sit in data centres. The rule puts 36 % of the nodes there, and nearly all validators with them.

## By link and by size

| Class | Nodes | Share of nodes | Validators | Share of validators |
| --- | --- | --- | --- | --- |
| 1 Gbit, more than 8 validators | 415 | 20.3 % | 122,266 | 96.8 % |
| 1 Gbit, 8 or fewer (the random fifth) | 327 | 16.0 % | 881 | 0.7 % |
| EIP-7870 attesters, 50/25 Mbit/s | 976 | 47.7 % | 3,108 | 2.5 % |
| EIP-7870 full nodes, 50/15 Mbit/s | 330 | 16.1 % | 0 | 0 % |
| All | 2,048 | 100 % | 126,255 | 100 % |

79 of the 1 Gbit nodes have no validators. No EIP-7870 node has more than 8.

| Validators on the node | Nodes | Share of nodes | Share of validators | Share of nodes in the crawl | Share of validators in the crawl |
| --- | --- | --- | --- | --- | --- |
| None | 409 | 20.0 % | 0 % | 19.9 % | 0 % |
| 1 | 292 | 14.3 % | 0.2 % | 15.6 % | 0.3 % |
| 2–3 | 447 | 21.8 % | 0.8 % | 23.2 % | 1.1 % |
| 4–8 | 485 | 23.7 % | 2.1 % | 21.7 % | 2.2 % |
| 9–16 | 136 | 6.6 % | 1.3 % | 6.8 % | 1.5 % |
| 17–64 | 103 | 5.0 % | 2.5 % | 5.2 % | 3.1 % |
| 65–256 | 84 | 4.1 % | 9.5 % | 3.7 % | 9.3 % |
| 257–1,024 | 65 | 3.2 % | 25.2 % | 2.6 % | 25.1 % |
| Over 1,024 | 27 | 1.3 % | 58.4 % | 1.2 % | 57.5 % |

- **The sample keeps the crawl's shape.** The 2,048 nodes are drawn from a mainnet crawl of 13,613 nodes with 727,723 validators. In both, a fifth of the nodes have no validators, the median node with validators has 4, and the largest 1 % of nodes hold 52 to 53 %.
- **The total varies with the draw.** A proportional sample would have 109,482 validators. Seed 1 drew 126,255 and seed 2 drew 92,087, because a handful of very large nodes decide the total. The crawl's largest node, with 19,524 validators, is in neither sample.
- **The load does not depend on that total.** A run sets the signatures per slot, 1,600 for one PQ Gasper subnet, and draws that many signers from the network's validators.

## By city

| City | Share of nodes, seed 1 | Share of validators, seed 1 | Share of validators, seed 2 |
| --- | --- | --- | --- |
| US east | 28.2 % | 35.9 % | 49.1 % |
| US west | 7.9 % | 5.4 % | 3.3 % |
| Frankfurt | 21.2 % | 16.7 % | 12.4 % |
| London | 6.7 % | 2.7 % | 2.8 % |
| Paris | 6.4 % | 4.8 % | 2.9 % |
| Amsterdam | 5.6 % | 2.6 % | 5.9 % |
| Helsinki | 6.0 % | 1.4 % | 8.3 % |
| Tokyo | 6.6 % | 19.3 % | 5.1 % |
| Singapore | 5.3 % | 8.7 % | 3.9 % |
| Seoul | 1.6 % | 1.0 % | 2.4 % |
| Sydney | 2.2 % | 0.4 % | 0.3 % |
| São Paulo | 2.3 % | 1.0 % | 3.8 % |

- **Nodes follow measured shares; validators follow chance.** A node's city is drawn with Probelab's country shares of dialable consensus nodes as weights, whatever its validator count. The model has no data on where validators are.
- **So a few large nodes decide the validator map.** With seed 1, three of the ten largest nodes landed in Tokyo, and Asia has 29 % of the validators with 13.5 % of the nodes. With seed 2, seven of the ten largest landed in US east, and Asia has 11 %.
- **What that can change:** where the bulk of a slot's signatures starts from, and so how far they travel to most nodes. At 400 signatures per slot the two seeds agree with disciplined IWANT and batch publishing, and differ in one verdict without them: attesters pass with seed 1 and fail with seed 2, three nodes apart. No run places large nodes by real operator locations.

## Source

[`validator_distribution.py`](../research/pq-gasper/gossipsub/p2psims/analysis/validator_distribution.py) reads the generated configuration of one run per seed and the validator-count column of the crawl. Its [output](../research/pq-gasper/gossipsub/p2psims/analysis/out/validator-distribution.txt) has every table, also for seed 2 and by continent and access line. The copy in the repo leaves out its two tables of the ten largest nodes, which have one row per node, and the size of each sample's largest node: the crawl is the measured node list of [`AGENTS.md`](../AGENTS.md), and nothing per node from it goes into the repo. [`charts/generate_charts.py`](charts/generate_charts.py) draws the chart.
