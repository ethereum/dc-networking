---
title: Which nodes can carry a PQ Gasper subnet?
status: draft
date: 2026-11-27
provenance: agent
---

# Which nodes can carry a PQ Gasper subnet?

*Draft, 2026-11-27. Third post on PQ Gasper over gossipsub, after [Can PQ Gasper run on gossipsub?](pq-gasper-on-gossipsub.md) and [What does a node need to carry one PQ Gasper subnet?](pq-gasper-subnet-specs.md) This is the overview; the [findings in full](../research/pq-gasper/gossipsub/results/pq-gasper-which-nodes.md) are with the study. Written by an agent for Yann, who set the four questions and has not reviewed it line by line.*

**The nodes on data-centre lines, which hold about 97 % of the validators. On average more than 99 % of them hold every signature in time, whatever bandwidth the other nodes have.** For EIP-7870 nodes, more bandwidth is not enough: they also need an access line that loses almost no packets. Otherwise they can publish only their own signatures and leave the gossip to the fast nodes, which then carry the subnet.

One PQ Gasper subnet carries 1,600 signatures per slot, and every node in it must hold all of them 4 s after publishing begins. The [first post](pq-gasper-on-gossipsub.md) found that EIP-7870 nodes, on the 50/15 and 50/25 Mbit/s that [EIP-7870](https://eips.ethereum.org/EIPS/eip-7870) recommends, cannot keep up. This post answers four follow-up questions from Shadow simulations of 2,048 nodes. A class of nodes passes when at least 99 % of its nodes hold every signature in time, in every slot. "The two changes" are disciplined IWANT and batch publishing, the gossipsub changes of the [first post](pq-gasper-on-gossipsub.md#do-disciplined-iwant-and-batch-publishing-change-the-answer).

| Question | Answer |
| --- | --- |
| [What if bandwidth scales with the validators a node hosts?](#what-if-bandwidth-scales-with-the-validators-a-node-hosts) | Not enough on its own. With the usual packet loss, no class of EIP-7870 nodes passes. On loss-free lines and with the two changes, nodes pass from 3 validators (150/75 Mbit/s). |
| [What if EIP-7870 nodes only publish, and only 1 Gbit nodes gossip?](#what-if-eip-7870-nodes-only-publish-and-only-1-gbit-nodes-gossip) | Then the subnet works for the nodes that gossip. The 1 Gbit nodes hold every signature in time, and the EIP-7870 nodes hold none. |
| [Does the number of nodes change the results?](#does-the-number-of-nodes-change-the-results) | No. 512, 1,024 and 2,048 nodes give the same verdicts. |
| [Can more low-bandwidth nodes halt the network?](#can-more-low-bandwidth-nodes-halt-the-network) | Not in any run. The nodes that fall behind hold few validators: on average more than 98 % of the validators sit on nodes that hold every signature. |

## What if bandwidth scales with the validators a node hosts?

**Not enough on its own. Packet loss on the access line holds back the nodes that get more bandwidth, and a third of the nodes get no more.**

A node with n validators has n × 50/25 Mbit/s, EIP-7870's link for an attester, and a node without validators keeps 50/15. This is the scaling half of the avenue "raise EIP-7870's floor and scale it per validator" in the [avenues note](pq-gasper-avenues.md).

![Dot chart: the nodes of each validator class that hold every one of a slot's 1,600 signatures at 8.0 s in the worst slot, with EIP-7870 bandwidth per validator and the two gossipsub changes, on access lines with the usual packet loss and on loss-free access lines. A class passes with at least 99 %. 0 validators (50/15, 409 nodes): 10.0 % with the usual loss and 29.1 % on loss-free lines; 1 (50/25, 292): 57.7 and 65.6 %; 2 (100/50, 271): 83.0 and 98.2 %; 3 (150/75, 176): 83.5 and 100 %; 4–8 (200/100 to 400/200, 485): 87.3 and 99.4 %; 9–39 (450/225 to 1,000/975, 218): 98.6 and 99.1 %; 40 or more (1,000/1,000, 197): 99.5 and 99.5 %.](charts/validator-links-loss.svg)

*One run per column, both with the two changes. The run with the usual loss stopped at the machine's memory limit and covers slots 2–14; the other covers slots 2–19. Nodes with more than 8 validators are on data-centre lines in both runs. Those with 9 to 39 are one node short of the bar in the first run; on 1 Gbit they pass with no node to spare.*

- **With the usual packet loss, no class of EIP-7870 nodes passes.** Nodes with 2 to 8 validators have two to eight times the bandwidth and reach 83 to 87 %, up from 61 % on 50/25. With today's gossipsub they reach 70 to 77 %.
- **On loss-free lines, nodes pass from 3 validators.** Nodes with 2 validators, on 100/50, are three nodes short of the bar in the worst slot.
- **Nodes with 0 or 1 validators fail either way.** They are a third of the network and keep 50/15 and 50/25, and the subnet fills their uplink. They need a higher floor; the [second post](pq-gasper-subnet-specs.md) is about how high.
- **At 600 signatures per slot the rule gains nothing.** Bandwidth is not the limit at that load: the nodes that miss a signature are mostly on DSL-grade lines.

## What if EIP-7870 nodes only publish, and only 1 Gbit nodes gossip?

**Then the subnet works for the nodes that gossip: the 742 nodes on 1 Gbit hold every signature in time, and every signature of an EIP-7870 node reaches them. The EIP-7870 nodes hold none of the subnet's signatures.**

The 1,306 EIP-7870 nodes do not subscribe to the subnet. Those with validators publish their own signatures to it through gossipsub's fanout, as validators do today for attestation subnets they have not joined. This is close to the avenue "solo stakers only subscribe to subnets for aggregator duty", without the aggregator duty.

| | Every node gossips | Only 1 Gbit nodes gossip |
| --- | --- | --- |
| 1 Gbit nodes complete in the worst slot, gossipsub today | Fail by one node, 98.9 % | Pass, 99.5 % |
| The same, with the two changes | Pass, 99.1 % | Pass, 99.1 % |
| Upload of a 1 Gbit node | 54 Mbit/s | 31 Mbit/s |
| Upload of an EIP-7870 node, as a share of its uplink | 85 to 115 % | Under 1 % |

*Four runs, one per cell of the first two rows; each pair is compared over the slots both runs cover. The uploads are from the two runs with gossipsub today, as means over the 4 s. An EIP-7870 node's upload is what it hands to TCP: above 100 % its buffers fill.*

- **The signatures of EIP-7870 nodes arrive.** The first copy is at a 1 Gbit node 15 ms after publishing, at the median, and at least 99 % of the 1 Gbit nodes hold each of them in time.
- **The price: 64 % of the nodes hold no signatures.** They would learn the votes from aggregates, which are not simulated. Solo stakers are no longer in the backbone, which changes the security assumptions.
- **The subnet rests on the fast nodes.** There are 742 because 36 % of the nodes are assumed to be on 1 Gbit. Fewer fast nodes, and fast nodes in several subnets, were not tested.

## Does the number of nodes change the results?

**No. Networks of 512, 1,024 and 2,048 nodes give the same verdict for every configuration run at more than one size, by similar margins.**

| EIP-7870 nodes on | 512 nodes | 1,024 nodes | 2,048 nodes |
| --- | --- | --- | --- |
| 50/25, usual packet loss | Fail, 52.9 % | Fail, 52.7 % | Fail, 53.3 % |
| 100/100, loss-free lines | Pass, 99.1 % | Pass, 99.1 % | Pass, 99.2 % |
| 1,000/50, loss-free lines | Fail, 97.0 % | Fail, 96.8 % | Fail, 96.2 % |

*EIP-7870 nodes complete at 8.0 s in the worst slot, with gossipsub today and 1,600 signatures per slot. One run per cell. The first row is the attesters of the earlier posts' network.*

- **Twelve configurations ran on both 1,024 and 2,048 nodes, and all twelve agree.** The [second post](pq-gasper-subnet-specs.md#does-the-number-of-nodes-change-the-results) has the comparison.
- **Mainnet is several times larger.** 2,048 nodes is the most that fits the simulation machine, so the runs say nothing above that.

## Can more low-bandwidth nodes halt the network?

**Not in any run. Low-bandwidth nodes fall behind themselves, and the nodes that hold the validators keep up.**

![Paired bars for networks that differ in the share of nodes with 1 Gbit of upload, one subnet of 1,600 signatures per slot: the nodes that hold every signature at 8.0 s and the validators on such nodes, as means over the slots, and the same for nodes with more than 8 validators. Gossipsub today: 80 % of nodes on 1 Gbit (1,640 of 2,048): 90.4 % of nodes, 99.7 % of validators, 100.0 % of large nodes; 80 % on 1,024 nodes (818): 91.3, 99.8 and 100.0 %; 36 %, the posts' network (742 of 2,048): 67.2, 98.5 and 99.5 %; 36 % on 1,024 nodes (366): 68.8, 99.2 and 99.9 %; 36 % on 512 nodes (182): 68.7, 99.0 and 100.0 %; 10 %, bandwidth per validator (197 of 2,048): 67.4, 99.1 and 99.5 %. With disciplined IWANT and batch publishing: 36 %: 73.8, 99.2 and 99.7 %; 10 %: 73.6, 99.6 and 99.7 %.](charts/network-shapes.svg)

*One run per row, means over the run's slots. Every node gossips. In the 10 % network the other nodes have EIP-7870's bandwidth per validator.*

- **Nodes fail, validators don't.** From 80 % to 10 % of the nodes on 1 Gbit, the nodes that hold every signature fall from 90 % to 67 %. The validators on such nodes stay between 98.5 % and 99.8 %.
- **The reason is where the validators are.** Nodes with more than 8 validators hold [97 % of them](pq-gasper-simulated-network.md), and they sit on data-centre lines in every network here.
- **The same holds in all 45 runs counted this way,** at loads from 200 to 1,600 signatures per slot. Between 67 % and 100 % of the nodes hold every signature, and never less than 98 % of the validators sit on such nodes, on average over a run's slots.
- **The runs do not show whether consensus holds.** Finality, aggregation and proposing are not simulated, and no node misbehaves on purpose. In a diagnostic, nodes that never forward did cost the fast nodes.

## What this means for PQ Gasper

- **Bandwidth per validator does not carry a subnet of 1,600 signatures on its own.** Nodes pass only from 3 validators, on access lines that lose no packets, in a run that also has the two changes. The third of the nodes with 0 or 1 validators need a higher floor, or a way out of the gossip.
- **The fast nodes can carry the subnet without the EIP-7870 nodes.** Those then only publish, which costs them next to nothing. The price is the backbone: 64 % of the nodes no longer hold or forward signatures.
- **Counted by validators, the subnet is nearly complete in every run.** Whether that is enough is a question for consensus, which these runs do not simulate.

## Caveats

- **One seed, and at most 20 slots.** Five of the runs behind these answers stopped early and cover 12 to 15 slots.
- **The 1 Gbit share is an assumption.** In the earlier posts' network 36 % of the nodes are on 1 Gbit, and nearly all validators with them.
- **The two changes are not settled.** The timeouts of disciplined IWANT were not varied, and its security implications are still being investigated.
- **Bandwidth per validator ran on loss-free lines only with the two changes.**

The [findings in full](../research/pq-gasper/gossipsub/results/pq-gasper-which-nodes.md) have every table and number, the split by access line, and each run with its start, budget and files. [`charts/generate_charts.py`](charts/generate_charts.py) draws the charts.
