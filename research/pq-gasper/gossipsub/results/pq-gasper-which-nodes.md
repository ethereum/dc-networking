---
title: Which nodes can carry a PQ Gasper subnet? The findings in full
status: draft
date: 2026-12-01
provenance: agent
---

# Which nodes can carry a PQ Gasper subnet? The findings in full

*2026-12-01. The study behind the post [Which nodes can carry a PQ Gasper subnet?](../../../../posts/pq-gasper-which-nodes.md), which is its overview. It has nine new runs, six of 2,048 nodes × 20 slots and three of 512 × 20, smoke tests of 64 nodes × 6 slots, and 39 earlier runs analysed again. The runs ended on 27 November 2026; the four questions are Yann's. This document merges the run report written on the simulation machine, final on 27 November at 09:35 CET, with the write-up of its findings. Agents wrote both, and Yann has not reviewed them line by line.*

**The nodes on data-centre lines, which hold nearly all the validators: on average more than 99 % of them hold every signature in time, whatever bandwidth the other nodes have. With EIP-7870's bandwidth per validator and two gossipsub changes, smaller nodes join them from 3 validators (150/75 Mbit/s), on lines that lose no packets.** The earlier posts put every node with more than 8 validators, and a random fifth of the others, on 1 Gbit. This study changes who has bandwidth and who gossips, on one subnet of 1,600 signatures per slot. Its four questions and their answers:

- **[What if bandwidth scales with the validators a node hosts?](#what-if-bandwidth-scales-with-the-validators-a-node-hosts)** With the usual packet loss no class of EIP-7870 nodes passes: their worst slots are 10 to 87 %, against 15 to 62 % on today's links. Nodes with 40 or more validators pass. On loss-free lines and with the two changes, nodes pass [from 3 validators](#from-how-many-validators-does-a-node-pass-on-loss-free-lines) (150/75 Mbit/s), fail narrowly with 2 (100/50) and fail with 0 or 1, whose uplinks are full. [At 600 signatures per slot](#does-bandwidth-per-validator-help-at-600-signatures-per-slot) the rule gains nothing.
- **[What if EIP-7870 nodes only publish, and only 1 Gbit nodes gossip?](#what-if-eip-7870-nodes-only-publish-and-only-1-gbit-nodes-gossip)** Then the 1 Gbit nodes pass: 99.46 % of them are complete in the worst slot, where they fail at 98.92 % when every node gossips, and 99.05 % with the changes, as in the reference. Each uploads 31 Mbit/s instead of 54. Every signature of an EIP-7870 node reaches at least 99 % of them in time, and the EIP-7870 nodes hold none of the subnet's signatures.
- **[Does the number of nodes change the results?](#does-the-number-of-nodes-change-the-results)** No verdict changes between 512, 1,024 and 2,048 nodes in the three configurations run at all three sizes.
- **[Can more low-bandwidth nodes halt the network?](#can-more-low-bandwidth-nodes-halt-the-network)** Not in any run. The nodes that fall behind hold few validators: 97 % of the validators sit on the 415 nodes with more than 8. In each of the 45 runs in which every node gossips, at least 98.4 % of the validators sit on nodes that hold every signature, on average over the run's slots. In the worst slot of the 1,600 runs it is 97.14 to 99.99 %, against 64 to 99.8 % of the nodes.

## Setup

- **Load and deadline:** one attestation subnet of 1,600 signatures per slot: 800,000 validators ÷ 32 slots ÷ 16 subnets. A signature is 2,404 B. A node bundles up to 16 of its own into a message and publishes 4.0–4.5 s into the 12 s slot. Every node that subscribes to the subnet must hold all of a slot's signatures at 8.0 s. One pair of runs has 600 signatures per slot. PQ Gasper replaces today's BLS attestations, so the runs carry none.
- **Network:** that of [the first post](../../../../posts/pq-gasper-on-gossipsub.md#setup), with seed 1: 2,048 nodes × 20 slots with mainnet's validator counts and client mix, each client's own gossipsub parameters, peer targets and scoring, WonderNetwork latencies between cities, access lines with packet loss (fiber-, cable- and DSL-grade), churn, NAT, verification delay and slow CPUs. Three runs have 512 nodes.
- **Today's links:** nodes with more than 8 validators, and a random fifth of the others, are on 1 Gbit: 742 nodes. The other 1,306 are the EIP-7870 nodes, on 50/25 Mbit/s (down/up) with validators and on 50/15 without.
- **Gossipsub:** *today* is gossipsub as clients run it, the `cf2` binary. *With the changes* is disciplined IWANT and batch publishing, with a node's bundles held so that they go out as one batch (`cf3 --iwant disciplined --batch-publish --batch-hold`), from the [study of the two changes](pq-gasper-batch-iwant.md).
- **Simulator:** Shadow 3.3.0 with our patches and the rtt6 TCP build (Linux 6.12's CUBIC, HyStart and slow start after idle), started by `runs/run_pq1600.sh`.
- **Pass:** from slot 2, at least 99 % of a class's online nodes hold every signature at 8.0 s in every slot, and late first deliveries, messages first received 8–16 s into the slot, don't build up over the run.
- **Table cells:** where a cell has three numbers, they are the class's nodes complete at 8.0 s in the worst slot, with the incomplete of the online nodes in brackets / the node-slots complete on average / the signatures missed at 8.0 s, as a share of those needed.
- **Runs that stopped early:** three of the new 2,048-node runs, and both 1,600 references on today's links, stopped at the machine's memory limit or when another user became active. Each run is compared with its reference over the slots both cover.

## What if bandwidth scales with the validators a node hosts?

**Then, with the two gossipsub changes, nodes pass from 3 validators (150/75 Mbit/s) if their access line loses no packets. With the usual packet loss no class of EIP-7870 nodes passes, with or without the changes: nodes with 2 to 8 validators get two to eight times the bandwidth and reach 70 to 87 %. Nodes with 0 or 1 validators keep EIP-7870's links and fail either way.**

This is the scaling half of the avenue "raise EIP-7870's floor and scale it per validator" in [the avenues note](../../../../posts/pq-gasper-avenues.md); the floor stays where it is. The rule: a node with n validators has n × 50/25 Mbit/s, EIP-7870's link for an attester, capped at 1 Gbit in each direction. A node without validators has 50/15. No node gets 1 Gbit by chance: the 327 nodes that the earlier posts put there by the random draw become EIP-7870 nodes with access lines. That leaves 197 nodes with 1 Gbit of upload, where the earlier posts have 742. Nodes with more than 8 validators keep data-centre lines. The others are EIP-7870 nodes on fiber-, cable- or DSL-grade access lines with the usual packet loss. Nodes, cities, validator counts, clients and the signing schedule are those of the earlier posts. The generator's flag is `--validator-links`.

![Dot chart: the nodes of each validator class that hold every one of a slot's 1,600 signatures at 8.0 s in the worst slot, on today's links and with EIP-7870 bandwidth per validator. A class passes with at least 99 %. Gossipsub today: 0 validators (50/15, 409 nodes) 23.3 % today and 18.1 % per validator; 1 (50/25, 292) 54.8 and 48.5 %; 2 (100/50, 271) 51.1 and 70.1 %; 3 (150/75, 176) 51.7 and 72.2 %; 4–8 (200/100 to 400/200, 485) 48.8 and 76.8 %; 9–39 (450/225 to 1,000/975, 218) 98.2 and 97.3 %; 40 or more (1,000/1,000, 197) 99.0 and 99.5 %. With disciplined IWANT and batch publishing: 15.2 and 10.0 %; 59.2 and 57.7 %; 60.5 and 83.0 %; 61.6 and 83.5 %; 61.3 and 87.3 %; 99.1 and 98.6 %; 99.5 and 99.5 %. With the changes on loss-free lines, bandwidth per validator only: 29.1 %; 65.6 %; 98.2 %; 100 %; 99.4 %; 99.1 %; 99.5 %.](../../../../posts/charts/validator-links.svg)

*One run per column, seed 1. In the first two groups, both runs with bandwidth per validator stopped at the machine's memory limit and cover slots 2–13 and 2–14; the runs on today's links are cut to the same slots. "Today" is the class on the earlier posts' links: 50/15 or 50/25 up to 8 validators, leaving out the random fifth on 1 Gbit, and 1 Gbit above. With the changes, the run with bandwidth per validator also batches a node's attestations and the run on today's links does not. The third group is the run of the [next section](#from-how-many-validators-does-a-node-pass-on-loss-free-lines), over slots 2–19; today's links were not run on loss-free lines at this load.*

The same runs class by class, with today's gossipsub over slots 2–13:

| Validators | Link, today → per validator (Mbit/s) | Today's links | Bandwidth per validator |
| --- | --- | --- | --- |
| 0 | 50/15 → 50/15 | Fail, 23.33 % (253 of 330) / 28.6 % / 12.85 % | Fail, 18.14 % (334 of 408) / 24.3 % / 12.77 % |
| 1 | 50/25 → 50/25 | Fail, 54.81 % (108 of 239) / 57.9 % / 4.03 % | Fail, 48.45 % (150 of 291) / 52.8 % / 4.44 % |
| 2 | 50/25 → 100/50 | Fail, 51.12 % (109 of 223) / 58.0 % / 3.83 % | Fail, 70.11 % (81 of 271) / 73.5 % / 2.22 % |
| 3 | 50/25 → 150/75 | Fail, 51.66 % (73 of 151) / 55.5 % / 4.19 % | Fail, 72.16 % (49 of 176) / 75.1 % / 2.30 % |
| 4–8 | 50/25 → 200/100 to 400/200 | Fail, 48.75 % (185 of 361) / 52.9 % / 4.31 % | Fail, 76.76 % (112 of 482) / 78.7 % / 2.03 % |
| 9–39 | 1 Gbit → 450/225 to 1,000/975 | Fail, 98.17 % (4 of 218) / 99.24 % / 0.044 % | Fail, 97.25 % (6 of 218) / 99.31 % / 0.022 % |
| 40 or more | 1 Gbit, unchanged | Fail, 98.98 % (2 of 196) / 99.70 % / 0.009 % | Pass, 99.49 % (1 of 196) / 99.70 % / 0.006 % |

And with the changes, over slots 2–14:

| Validators | Link, today → per validator (Mbit/s) | Today's links | Bandwidth per validator |
| --- | --- | --- | --- |
| 0 | 50/15 → 50/15 | Fail, 15.15 % (280 of 330) / 24.6 % / 15.01 % | Fail, 10.02 % (368 of 409) / 18.2 % / 17.71 % |
| 1 | 50/25 → 50/25 | Fail, 59.24 % (97 of 238) / 68.8 % / 3.43 % | Fail, 57.73 % (123 of 291) / 65.5 % / 4.55 % |
| 2 | 50/25 → 100/50 | Fail, 60.54 % (88 of 223) / 68.4 % / 3.39 % | Fail, 83.03 % (46 of 271) / 87.2 % / 2.45 % |
| 3 | 50/25 → 150/75 | Fail, 61.59 % (58 of 151) / 71.9 % / 2.87 % | Fail, 83.52 % (29 of 176) / 87.7 % / 1.89 % |
| 4–8 | 50/25 → 200/100 to 400/200 | Fail, 61.28 % (139 of 359) / 72.5 % / 2.94 % | Fail, 87.34 % (61 of 482) / 90.0 % / 1.76 % |
| 9–39 | 1 Gbit → 450/225 to 1,000/975 | Pass, 99.08 % (2 of 218) / 99.58 % / 0.027 % | Fail, 98.62 % (3 of 218) / 99.47 % / 0.058 % |
| 40 or more | 1 Gbit, unchanged | Pass, 99.49 % (1 of 196) / 99.84 % / 0.039 % | Pass, 99.49 % (1 of 196) / 99.96 % / 0.001 % |

*Cells as in [Setup](#setup). One run per column, seed 1. The columns for today's links have each class's EIP-7870 nodes and leave out its nodes on 1 Gbit by the random draw: 79, 53, 48, 25 and 122 in the classes from 0 to 4–8 validators. With bandwidth per validator those are EIP-7870 nodes too. With the changes, the reference on today's links is `Q2048x20-m1600-bpdi-s1`, the only 1,600 run with the changes on those links; it does not hold a node's bundles for the batch.*

The first two groups of the chart, and these tables, have the usual packet loss on access lines:

- **40 or more validators: pass.** These 197 nodes hold 94 % of the validators. In the worst slot one of them is incomplete, and they miss 0.006 % of signatures with today's gossipsub and 0.001 % with the changes. On today's links the class is within a node of that: 2 of 196 are incomplete in the worst slot with today's gossipsub, one more than the bar allows, and 1 with the changes.
- **9 to 39 validators: as on 1 Gbit.** They now have 225 to 975 Mbit/s of upload. On average 99.3 to 99.5 % of them are complete, against 99.2 to 99.6 % on 1 Gbit. The bar allows 2 incomplete nodes of 218 in a slot; the worst slot has 3 to 6 in three of the four runs and 2 in the fourth. With the changes the two runs are one node apart, so the pass next to a fail is not a change.
- **2 to 8 validators: better, and far from the bar.** On average 74 to 79 % of them are complete with today's gossipsub, against 53 to 58 % on 50/25, and 87 to 90 % with the changes, against 68 to 72 %. They miss about half as many signatures with today's gossipsub and a third fewer with the changes. Their own uplink is not the limit: they use 23 to 53 % of it over the 4 s.
- **0 and 1 validators: a little worse, on a full uplink.** Their links don't change, and fewer of their peers are on 1 Gbit. They fail on every type of line: in the worst slot 1 to 19 % of the nodes without validators are complete and 26 to 62 % of those with one, on fiber-, cable- and DSL-grade lines alike. With today's gossipsub, nodes on 50/15 hand TCP 112 % of their uplink over the 4 s and 134 % in the first second, and nodes on 50/25 hand it 81 % and 105 %. With the changes it is 111 % and 115 %, and 81 % and 93 %. Scaling does nothing for these 701 nodes; they need a higher floor. The [second post](../../../../posts/pq-gasper-subnet-specs.md) puts it at about 100 Mbit/s down and 50 up with the changes, on a line that loses about 0.02 % of its packets.

| Validators (link) | Fiber-grade line, 0.05 % loss | Cable-grade, 0.1 % | DSL-grade, 0.25 % |
| --- | --- | --- | --- |
| 2 (100/50) | 81.0 → 94.0 % | 65.0 → 89.0 % | 43.6 → 43.6 % |
| 3 (150/75) | 93.7 → 93.7 % | 56.4 → 89.1 % | 45.2 → 50.0 % |
| 4–8 (200/100 to 400/200) | 96.0 → 96.9 % | 71.7 → 91.2 % | 35.0 → 58.0 % |
| For comparison: every EIP-7870 node at 1,000/100 | 97.3 → 99.0 % | 74.1 → 95.2 % | 43.4 → 67.0 % |

*Nodes complete at 8.0 s in the worst slot, with today's gossipsub → with the changes. The last row is the [link study's run](../../../../posts/pq-gasper-subnet-specs.md#how-much-packet-loss-can-the-access-line-have-today), in which 742 nodes are on 1 Gbit. The groups are small, 42 to 226 nodes.*

- **The access line decides for 2 to 8 validators.** Within a class, fiber-grade nodes are near the bar and DSL-grade nodes far below it; the DSL-grade nodes miss 6.2 to 8.9 % of the signatures. Nodes with 4 to 8 validators come within 4 points of nodes with 1,000/100 on fiber- and cable-grade lines and within 9 on DSL-grade lines, so most of their gap to the bar is the line and not the bandwidth. With 2 validators and today's gossipsub the 50 Mbit/s of upload also bind: 81 % on fiber-grade lines.
- **Fewer fast peers cost little.** 1 Gbit nodes are 11 % of the other nodes' mesh peers, where they were 35 to 36 %, and 14 to 17 % of a 1 Gbit node's, where they were 54 to 56 %. By class, with today's gossipsub, the share runs from 7.8 % for nodes without validators to 16.5 % for nodes with 40 or more. The classes on data-centre lines do as well as before. What it costs nodes on access lines is at most the few points by which nodes with 4 to 8 validators trail the 1,000/100 run. Those points could also come from their smaller download, 200 to 400 Mbit/s against 1,000, or from the other differences between the two networks; no run separates them.

## From how many validators does a node pass on loss-free lines?

**From 3, at 150/75 Mbit/s. Nodes with 2 validators, at 100/50, miss the bar in two slots, by one node and by three. Nodes with 0 or 1 validators fail on a full uplink.**

The same network ran once more with the changes, on access lines that lose no packets. The lines keep their delay and the backbone keeps its loss, as in the [second post](../../../../posts/pq-gasper-subnet-specs.md#the-subnet-1600-signatures-per-slot-all-held-within-4-s), so only bandwidth separates the classes. It is the third group of the chart above.

| Validators (link) | Nodes complete, worst slot | Complete on average | Signatures missed | Upload, % of the uplink |
| --- | --- | --- | --- | --- |
| 0 (50/15) | Fail, 29.10 % (290 of 409) | 58.56 % | 6.481 % | 122 / 161 |
| 1 (50/25) | Fail, 65.64 % (100 of 291) | 81.94 % | 1.258 % | 94 / 126 |
| 2 (100/50) | Fail, 98.15 % (5 of 271) | 99.61 % | 0.019 % | 61 / 109 |
| 3 (150/75) | **Pass, 100 % in every slot** | 100 % | 0 % | 48 / 96 |
| 4–8 (200/100 to 400/200) | **Pass, 99.38 % (3 of 483)** | 99.85 % | 0.017 % | 32 / 71 |
| 9–39 (450/225 to 1,000/975) | Pass, 99.08 % (2 of 218) | 99.75 % | 0.021 % | 16 / 38 |
| 40 or more (1,000/1,000) | Pass, 99.49 % (1 of 196) | 99.91 % | 0.010 % | 6 / 14 |

*One run with the changes, seed 1, slots 2–19; it completed all 20 slots. Bold marks the classes of EIP-7870 nodes that fail with the usual loss and pass here. Complete on average is over node-slots. Signatures missed is the share a node lacks at 8.0 s. Upload is what a node hands to TCP, over the 4 s and then in the first second; above 100 its buffers fill.*

For comparison, the loss-free runs in which every EIP-7870 node has the same link:

| Link of every EIP-7870 node (Mbit/s) | Run | Nodes complete, worst slot / on average / signatures missed |
| --- | --- | --- |
| 1,000/50 | `S2048x20-h1000x50-al0-bpdi-hold-s1` | Pass, 99.77 % (3 of 1,302) / 99.89 % / 0.008 % |
| 100/100 | `S2048x20-h100x100-al0-bpdi-hold-s1` | Pass, 99.77 % (3 of 1,302) / 99.91 % / 0.007 % |
| 50/100 | `S2048x20-h50x100-al0-bpdi-hold-s1` | Fail, 97.70 % (30 of 1,304) / 98.66 % / 0.077 % |
| 1,000/25 | `S2048x20-h1000x25-al0-bpdi-hold-s1` | Fail, 81.41 % (242 of 1,302) / 89.58 % / 0.772 % |

*The runs of the [second post](../../../../posts/pq-gasper-subnet-specs.md#do-disciplined-iwant-and-batch-publishing-lower-the-requirement) with the changes, slots 2–19: 1,306 EIP-7870 nodes next to 742 nodes on 1 Gbit. Cells as in [Setup](#setup).*

- **3 validators and more pass.** Nodes with 3 validators are complete in every slot, and nodes with 4 to 8 have 3 of 483 incomplete in the worst slot, where the bar allows 4. With the usual loss the two classes reach 83.5 and 87.3 %.
- **2 validators are three nodes short.** 100/50 is EIP-7870's link for a local block builder. These nodes miss the bar in two of the 18 slots, 2 and 8, with 3 and 5 of 271 incomplete where it allows 2. Their uplink carries what a passing one does: 61 % over the 4 s and 109 % in the first second, against 52 and 114 % in the network where every EIP-7870 node has 1,000/50 and [the nodes pass](../../../../posts/pq-gasper-subnet-specs.md#do-disciplined-iwant-and-batch-publishing-lower-the-requirement). Here their download is 100 Mbit/s, and a third of the nodes around them have full uplinks. No run separates the two.
- **0 and 1 validators fail on a full uplink.** They hand TCP 122 % and 94 % of it over the 4 s, and 161 % and 126 % in the first second. The second post found the same limit with one link for all EIP-7870 nodes: 1,000/25 fails at 81.4 %. Their late first deliveries don't build up: on 50/15 there are 9.8 per node-slot in the first half of the run and 6.8 in the second.
- **Loss, not delay, held nodes with 2 to 8 validators back.** DSL-grade lines add 13 ms each way and fiber-grade lines 4 ms. Without loss the two do about as well: 98.18 against 98.28 % in the worst slot with 2 validators, 98.00 against 99.10 % with 4 to 8, and 100 % on every line with 3. With the usual loss, DSL-grade nodes reach 44 to 58 %.
- **Counted by validators, almost nothing is missing.** On average 89.0 % of the nodes hold every signature, and 99.9 % of the validators sit on such nodes.
- **For the avenue:** with the two changes, EIP-7870's bandwidth per validator carries the subnet from 3 validators, on lines that lose no packets. It leaves out the 701 nodes with 0 or 1 validators, a third of this network.

Not run: this network on loss-free lines with today's gossipsub, a fifth of the usual loss, and a second seed.

## Does bandwidth per validator help at 600 signatures per slot?

**No. On today's links every class of EIP-7870 nodes is already within two points of the bar, and with bandwidth per validator it stays there. Nodes with 2 to 8 validators get no better with two to eight times the bandwidth; the nodes that miss a signature are mostly on DSL-grade lines.**

600 signatures per slot is the most that EIP-7870 attesters carry with the changes, in the [first post](../../../../posts/pq-gasper-on-gossipsub.md#how-many-signatures-per-slot-can-eip-7870-nodes-carry). Both runs here have the changes and the usual packet loss.

| Validators | Today's links | Bandwidth per validator |
| --- | --- | --- |
| 0 | 50/15: fail, 97.58 % (8 of 330) / 98.96 % / 0.114 % | 50/15: fail, 97.05 % (12 of 407) / 98.49 % / 0.207 % |
| 1 | 50/25: pass, 99.58 % (1 of 237) / 99.86 % / 0.004 % | 50/25: fail, 98.27 % (5 of 289) / 99.10 % / 0.152 % |
| 2 | 50/25: fail, 98.65 % (3 of 223) / 99.13 % / 0.151 % | 100/50: fail, 98.52 % (4 of 271) / 99.26 % / 0.108 % |
| 3 | 50/25: fail, 98.68 % (2 of 151) / 99.74 % / 0.012 % | 150/75: fail, 98.86 % (2 of 176) / 99.68 % / 0.025 % |
| 4–8 | 50/25: fail, 98.89 % (4 of 361) / 99.60 % / 0.052 % | 200/100 to 400/200: fail, 98.96 % (5 of 483) / 99.45 % / 0.088 % |
| 9–39 | 1 Gbit: pass, 100 % in every slot | 450/225 to 1,000/975: pass, 100 % in every slot |
| 40 or more | 1 Gbit: pass, 100 % in every slot | 1,000/1,000: pass, 100 % in every slot |

*Each cell has the class's link, then the numbers as in [Setup](#setup). One run per column, with the changes, seed 1, slots 2–19. The left column is the first post's run at 600, split by validators; it leaves out each class's nodes on 1 Gbit, which are complete in every slot.*

- **The classes move by a node or two.** With 2 to 8 validators, 2 to 4 nodes are incomplete in the worst slot on today's links and 2 to 5 with bandwidth per validator. The nodes are complete in 99.1 to 99.7 % of node-slots in both.
- **Bandwidth is not what limits them at 600.** On 50/25, a node with 2 to 8 validators hands TCP 46 to 48 % of its uplink over the 4 s and about 100 % in the first second. With bandwidth per validator that falls to 12 to 29 % and 27 to 64 %, and the result is the same. The two lowest classes keep their links and are less loaded than at 1,600: nodes on 50/15 hand TCP 72 % of their uplink over the 4 s and nodes on 50/25 hand it 51 %, and 126 % and 102 % in the first second. Late first deliveries stay small: on 50/15, 0.15 per node-slot in the first half of the run and 0.20 in the second.
- **The misses are on DSL-grade lines.** With bandwidth per validator, 90.9 to 96.0 % of a class's DSL-grade nodes are complete in the worst slot. On fiber-grade lines every node with 1, 3 or 4 to 8 validators is complete in every slot, and the worst slot is 95.6 % without validators and 98.3 % with 2. On cable-grade lines it is 97.9 to 99.0 %. On today's links it is the same: DSL-grade attesters are at 97.1 %, and fiber-grade attesters are complete in every slot.
- **Nodes with 1 validator do worse on the same link.** They pass on today's links with 1 of 237 incomplete, and fail with 5 of 289. Their link is 50/25 in both networks. What differs is around them: 12 % of their mesh peers are on 1 Gbit, against 41 %, and the class gains the 53 nodes that the earlier posts put on 1 Gbit. No run separates the two.
- **Why the first post's pass reads as fails here.** There the attesters are one class of 972 nodes, which passes with 7 incomplete where the bar allows 9. Split by validators, classes of 151 to 361 nodes allow 1 to 3, and three of them are one node over.

## What if EIP-7870 nodes only publish, and only 1 Gbit nodes gossip?

**Then the 1 Gbit nodes carry the subnet. They hold every signature in time, with today's gossipsub and with the changes, and every signature of an EIP-7870 node reaches them. The EIP-7870 nodes spend next to nothing on the subnet and hold none of its signatures.**

This is close to the avenue "solo stakers only subscribe to subnets for aggregator duty" in [the avenues note](../../../../posts/pq-gasper-avenues.md), without the aggregator duty. The 1,306 EIP-7870 nodes do not subscribe to the subnet. Those with validators publish their own signatures to it through gossipsub's fanout, as validators do today for attestation subnets they have not joined. Only the 742 nodes on 1 Gbit subscribe, mesh and forward, and only they must hold every signature. Nodes, links and the signing schedule are those of the earlier posts. The generator's flag is `--pq-fast-only`. For a topic it has not joined, a Lighthouse or Prysm node sends a message to as many subscribed peers as its mesh would have, and a Teku, Nimbus or Lodestar node to every subscribed peer. An EIP-7870 node has 62 peers on 1 Gbit on average and at least 13, measured in `Q2048x20-m400-s1` at slot 10, so a publisher always has subscribers to send to.

| The 1 Gbit nodes | Today, every node gossips | Today, only 1 Gbit nodes gossip | With the changes, every node gossips | With the changes, only 1 Gbit nodes gossip |
| --- | --- | --- | --- | --- |
| Nodes complete, worst slot | Fail, 98.92 % (8 of 739) | **Pass, 99.46 % (4 of 739)** | Pass, 99.05 % (7 of 740) | Pass, 99.05 % (7 of 740) |
| Node-slots complete on average | 99.54 % | 99.78 % | 99.57 % | 99.51 % |
| Signatures missed | 0.020 % | 0.016 % | 0.050 % | 0.045 % |
| Last signature | 6.95 s | 6.02 s | 7.03 s | 6.61 s |
| Upload over the 4 s / in the first second, Mbit/s | 53.6 / 131.7 | 31.0 / 111.0 | 50.6 / 122.2 | 30.8 / 107.1 |
| Download over the 4 s / in the first second, Mbit/s | 29.3 / 66.5 | 29.7 / 89.9 | 28.8 / 68.6 | 29.5 / 85.6 |
| Copies received per message | 4.42 | 4.35 | 4.32 | 4.41 |
| Sends queued per node-slot | 3,436 | 1,530 | 3,138 | 1,509 |
| Of them dropped after 1 s in the queue | 39 % | 14 % | 38 % | 12 % |
| Messages requested by IWANT per node-slot | 99 | 57 | 78 | 46 |

*One run per column, seed 1. Each pair is compared over the slots both runs cover: 2–14 with today's gossipsub and 2–16 with the changes. The first row has the incomplete nodes in brackets. Signatures missed is the share a 1 Gbit node lacks at 8.0 s. Last signature is the slot time at which a node's last signature arrives, at the 99th percentile. Upload is what a node hands to TCP. Sends are the subnet's messages that a node queues for its peers 4–16 s into the slot. With the changes, the run in which only 1 Gbit nodes gossip also batches a node's attestations, and the run in which every node gossips does not.*

- **The 1 Gbit nodes pass, with little room.** With today's gossipsub the worst slot has 4 of 739 incomplete, where the bar allows 7. That run completed all 20 slots: over slots 2–19 its worst slot is the same, 99.83 % of node-slots are complete and 0.012 % of the signatures are missed. Its reference stopped at the memory limit, so the comparison ends at slot 14. With the changes the worst slot has 7 of 740, the most the bar allows. On average 99.8 % and 99.5 % of the 1 Gbit nodes are complete.
- **With today's gossipsub, a narrow fail becomes a pass.** When every node gossips, 8 of the 1 Gbit nodes are incomplete in the worst slot, one more than the bar allows.
- **With the changes it makes no difference.** The worst slot has 7 incomplete either way. Disciplined IWANT costs the fast nodes a little in both networks: they miss two to three times as many signatures as with today's gossipsub.
- **A fast node has less to send.** Over the 4 s it uploads 31 Mbit/s instead of 54, because it no longer feeds slow peers, and it drops 14 % of its queued sends instead of 39 %. Signatures arrive sooner: in the first second a fast node takes in 90 Mbit/s instead of 67, and its last signature arrives almost a second earlier. At 5.0 s the 1 Gbit nodes hold 96.4 % of a slot's signatures, against 92.6 %. A 1 Gbit node's mesh has 6.71 peers on average instead of 8.13, all of them on 1 Gbit where 54 % were.

The signatures that EIP-7870 nodes publish, followed to the 1 Gbit nodes:

| Run | Their signatures (messages) | In messages that at least 99 % of the 1 Gbit nodes hold at 8.0 s | In messages that every 1 Gbit node holds | First copy at a 1 Gbit node | 99 % of the 1 Gbit nodes hold it |
| --- | --- | --- | --- | --- | --- |
| Only 1 Gbit nodes gossip, gossipsub today (slots 2–19) | 684 (668) | 100 % | 96.49 % | 0.015 / 0.052 / 0.096 s | 0.55 / 1.01 / 1.31 s |
| Only 1 Gbit nodes gossip, with the changes (2–16) | 571 (558) | 100 % | 98.42 % | 0.015 / 0.054 / 0.102 s | 0.41 / 0.95 / 1.34 s |
| Every node gossips, gossipsub today (2–14) | 496 (486) | 100 % | 92.54 % | 0.034 / 0.166 / 0.487 s | 0.91 / 1.51 / 1.77 s |
| Every node gossips, with the changes but no bundles held (2–16) | 571 (558) | 100 % | 82.66 % | 0.029 / 0.131 / 0.439 s | 0.92 / 1.64 / 1.92 s |

*Their signatures are those that EIP-7870 nodes published over the slots in brackets, with the messages they travel in. The last two columns count from a message's publishing, in seconds, as median / 90th percentile / 99th percentile. The last two rows are the references.*

- **Every signature of an EIP-7870 node arrives.** These nodes publish 2.4 % of a slot's signatures. In both runs each of them is in a message that at least 99 % of the 1 Gbit nodes hold at 8.0 s, and no publish failed. With today's gossipsub the first copy is at a 1 Gbit node 15 ms after publishing at the median and within 0.1 s for 99 % of the messages. 99 % of the 1 Gbit nodes hold a message 0.5 s after publishing at the median, where it takes 0.9 s when every node gossips.
- **How many copies a publisher sends depends on its client.** A Lighthouse node sends its message to 5.4 subscribed peers on average and a Prysm node to 8.3; nodes of the remaining clients send 9.6 copies. Teku, Nimbus and Lodestar nodes send it to every subscribed peer they have: 45, 68 and 85 copies on average, up to about 0.2 MB for one signature. With the changes the six numbers are 5.5, 8.1, 8.9, 45, 66 and 86. gossipsub 0.49.5 keeps counters for at most 50 topics that a node has not joined, so about 35 % of the publishes have none: with today's gossipsub the copies were counted for 433 of the 668 publishes.
- **The subnet costs an EIP-7870 node next to nothing.** Over the 4 s it uploads 0.01 Mbit/s and downloads 0.06, in both runs over the compared slots. When these nodes gossip they upload 17 and 21 Mbit/s, 115 % and 85 % of the two classes' uplinks, and download 21 and 25. Over slots 2–19 the run with today's gossipsub averages 0.05 Mbit/s of upload on 50/15 and 0.08 on 50/25, and 0.13 and 0.16 of download, because in its last slot these nodes use 5 % of their uplink, against 0.1 % or less in every other slot. The measure is all of a node's traffic in the 4 s, not only the subnet's; what that slot carries was not looked into.
- **The price is that 64 % of the nodes hold no signatures.** They would learn the votes from aggregates, which are not simulated. The avenues note names the cost: solo stakers are no longer in the backbone, which changes the security assumptions. The subnet also rests on the fast nodes alone, 742 here because 36 % of the nodes are assumed to be on 1 Gbit.

Not tested:

- **Fewer fast nodes.** With bandwidth per validator, only 197 nodes have 1 Gbit of upload.
- **Fast nodes in several subnets.** One subnet takes 31 Mbit/s of a fast node's upload over the 4 s and 111 in the first second. By that arithmetic 16 subnets would take 0.5 Gbit/s and 1.8 Gbit/s. That is an extrapolation, not a run.
- **EIP-7870 nodes that subscribe when they aggregate**, as the avenue has it.
- **Slots 17 to 19 with the changes.** That run was stopped at slot 17, when another user's jobs started on the shared machine. It was not rerun, because its reference ends at slot 16 too.

## Does the number of nodes change the results?

**No. In the three configurations run at 512, 1,024 and 2,048 nodes, every class passes or fails alike at all three sizes. Worst slots move by up to 6 points and averages by under 3.**

| Configuration: class | 512 nodes | 1,024 nodes | 2,048 nodes |
| --- | --- | --- | --- |
| Today's links, usual loss (slots 2–14): nodes on 50/15 | Fail, 19.77 % (69 of 86) / 29.7 % / 11.07 % | Fail, 25.79 % (118 of 159) / 31.4 % / 11.25 % | Fail, 23.33 % (253 of 330) / 28.5 % / 12.77 % |
| Same: nodes on 50/25 | Fail, 52.89 % (114 of 242) / 57.9 % / 3.37 % | Fail, 52.73 % (234 of 495) / 58.2 % / 3.68 % | Fail, 53.29 % (455 of 974) / 55.8 % / 4.09 % |
| Same: nodes on 1 Gbit | Fail, 98.90 % (2 of 182) / 99.45 % / 0.015 % | Fail, 98.91 % (4 of 366) / 99.29 % / 0.031 % | Fail, 98.92 % (8 of 739) / 99.54 % / 0.020 % |
| Every EIP-7870 node at 100/100, loss-free lines (slots 2–19): the EIP-7870 nodes | Pass, 99.09 % (3 of 329) / 99.81 % / 0.006 % | Pass, 99.08 % (6 of 655) / 99.68 % / 0.013 % | Pass, 99.16 % (11 of 1,302) / 99.72 % / 0.013 % |
| Same: nodes on 1 Gbit | Pass, 100 % in every slot | Pass, 99.73 % (1 of 366) | Pass, 99.59 % (3 of 740) |
| Every EIP-7870 node at 1,000/50, loss-free lines (slots 2–19): the EIP-7870 nodes | Fail, 96.96 % (10 of 329) / 99.09 % / 0.027 % | Fail, 96.79 % (21 of 654) / 98.94 % / 0.040 % | Fail, 96.16 % (50 of 1,302) / 99.02 % / 0.040 % |
| Same: nodes on 1 Gbit | Pass, 100 % in every slot | Pass, 99.73 % (1 of 366) | Pass, 99.59 % (3 of 739) |

*Gossipsub today, 1,600 signatures per slot, seed 1, one run per cell; cells as in [Setup](#setup). On today's links the three runs are compared over slots 2–14, where the 2,048-node run stopped at the memory limit. The three 512-node runs are this study's; the others are from the earlier studies.*

- **A narrow fail of the 1 Gbit nodes is one or two nodes.** On 512 nodes the class has 182 nodes, so one incomplete node costs 0.55 points.
- **Node count was not varied with the changes.** Apart from smoke tests, every run with the changes has 2,048 nodes. There 1,000/50 on loss-free lines passes with them, where it fails narrowly at all three sizes with today's gossipsub.
- **The second post has the comparison link by link.** Its section [Does the number of nodes change the results?](../../../../posts/pq-gasper-subnet-specs.md#does-the-number-of-nodes-change-the-results) sets twelve configurations on 1,024 nodes against 2,048, and has what a node carries at each size.
- **Larger networks do not fit the simulation machine,** and mainnet has several times more nodes.

## Can more low-bandwidth nodes halt the network?

**Not in any run. Low-bandwidth nodes fall behind themselves, and the nodes that hold the validators keep up. With 20 %, 64 % and 90 % of the nodes below 1 Gbit of upload, about 99.5 % or more of the nodes with more than 8 validators hold every signature.**

![Paired bars for networks that differ in the share of nodes with 1 Gbit of upload, one subnet of 1,600 signatures per slot: the nodes that hold every signature at 8.0 s and the validators on such nodes, as means over the slots, and the same for nodes with more than 8 validators. Gossipsub today: 80 % of nodes on 1 Gbit (1,640 of 2,048): 90.4 % of nodes, 99.7 % of validators, 100.0 % of large nodes; 80 % on 1,024 nodes (818): 91.3, 99.8 and 100.0 %; 36 %, the posts' network (742 of 2,048): 67.2, 98.5 and 99.5 %; 36 % on 1,024 nodes (366): 68.8, 99.2 and 99.9 %; 36 % on 512 nodes (182): 68.7, 99.0 and 100.0 %; 10 %, bandwidth per validator (197 of 2,048): 67.4, 99.1 and 99.5 %. With disciplined IWANT and batch publishing: 36 %: 73.8, 99.2 and 99.7 %; 10 %: 73.6, 99.6 and 99.7 %.](../../../../posts/charts/network-shapes.svg)

*One run per row, means over the run's slots. Every node is in the subnet. The runs at 80 % and the 1,024- and 512-node runs cover slots 2–19; the 2,048-node runs at 36 % and 10 % stopped at the memory limit and end between slot 13 and slot 16. In the 10 % network the nodes below 1 Gbit are not all on EIP-7870's 50/25: 932 of them have 100/50 to 400/200.*

- **Nodes fail, validators don't.** From 80 % to 36 % of nodes on 1 Gbit, the nodes holding every signature fall from 90 % to 67 %. The validators on such nodes go from 99.7 % to 98.5 %.
- **Cutting the 1 Gbit nodes to 10 % made neither number worse.** 67 % of the nodes and 99.1 % of the validators, and with the changes 74 % and 99.6 %. On loss-free lines that network has 89 % and 99.9 %.
- **The reason is where the validators are.** The 415 nodes with more than 8 validators hold [97 % of them](../../../../posts/pq-gasper-simulated-network.md), 122,266 of 126,255, and they sit on data-centre lines in every network here.
- **A slow node's own signatures get out.** On 1 Gbit nodes in the posts' network, signatures published by EIP-7870 nodes are missing no more often than the others: 0.012 % against 0.020 %.
- **Slow nodes in the mesh cost the fast nodes little.** With the EIP-7870 nodes gossiping, 99.5 % of the 1 Gbit nodes hold every signature on average. Without them it is 99.8 % (see the section above).
- **Fast nodes find each other.** A 1 Gbit node's mesh has 85 %, 54 % and 17 % of 1 Gbit peers in the three networks, above their 80 %, 36 % and 10 % of the nodes. In the posts' network that share rises with the load, from 40 % at 200 signatures per slot to 54 % at 1,600. Peer scoring is the likely cause; no run isolates it.
- **Smaller networks give the same picture.** On 1,024 nodes, 69 % of the nodes and 99.2 % of the validators; on 512 nodes, 69 % and 99.0 %.
- **One large node moves the validator number by a point or two.** In the worst slot of the 1,600 runs, 97.14 to 99.99 % of the validators sit on complete nodes, against 64 to 99.8 % of the nodes. The lowest is slot 11 of the posts' network: 429 incomplete nodes hold 3,611 validators, and a single 1 Gbit node that lacks 79 of the 1,600 signatures carries 53 % of the gap. Nodes holding at least two thirds of a slot's signatures have 99.7 % or more of the validators in every run.

![Scatter of 45 runs, both axes from 60 to 100 %: the share of nodes that hold every signature at 8.0 s against the share of validators on such nodes, as means over each run's slots. Nodes range from 67 to 100 %, validators from 98.5 to 100 %. Every dot lies above the diagonal on which validators would be spread evenly over nodes.](../../../../posts/charts/stake-vs-nodes.svg)

*The 40 runs of 2,048 nodes in the three posts in which all nodes are in the subnet, the two 1,024-node runs on the earlier posts' links and the three 512-node runs at 1,600 signatures: loads from 200 to 1,600 signatures per slot, links from 50/15 to 1,000/200 and three levels of packet loss. The ten 1,024-node runs of the link study were not counted by validators.*

What the runs do not cover:

- **Consensus.** They measure whether signatures reach nodes in time. Finality, aggregation and proposing are not simulated, so a slow node that aggregates or proposes is not tested.
- **More than 64 % of nodes on EIP-7870's own links.** The network with fewer 1 Gbit nodes gives the others more bandwidth, not less.
- **Nodes that misbehave.** Nodes that don't forward do cost the fast nodes. In a diagnostic on 512 nodes where 30 % of all nodes never forward, the 1 Gbit nodes that do forward missed 0.25 % of signatures, against 0.010 % in the same network without such nodes, and 97.9 % of them were complete on average, against 99.4 %. The reference is `Q512x20-m1600-s1` over the diagnostic's slots, 2–7, where the 1 Gbit nodes fail at 98.90 % (2 of 182) and the two EIP-7870 classes reach 27.91 % and 54.32 % in the worst slot. No run has nodes that misbehave on purpose.
- **Another validator distribution.** If stake moved to nodes on EIP-7870 links, their failures would count.
- **More than 20 slots, and more than one seed per network.**

### Validators on complete nodes, run by run

| Run | Nodes | Signatures per slot | Slots | Validators on complete nodes, worst slot / mean (%) | Nodes complete, worst slot / mean (%) | Worst slot by validators: incomplete nodes with validators (their validators) | Largest of them: link, share of the shortfall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `Q2048x20-m1600-vlinks-s1` (stopped early) | 2,048 | 1,600 | 2–13 | 98.80 / 99.07 | 65.35 / 67.36 | slot 2: 360 (1,511) | 1 Gbit, 29 % |
| `Q2048x20-m1600-vlinks-bpdi-hold-s1` (stopped early) | 2,048 | 1,600 | 2–14 | 99.50 / 99.59 | 70.44 / 73.56 | slot 11: 256 (625) | data-centre line, 2 % |
| `Q2048x20-m1600-vlinks-al0-bpdi-hold-s1` | 2,048 | 1,600 | 2–19 | 99.60 / 99.89 | 80.60 / 89.03 | slot 18: 59 (505) | 1 Gbit, 84 % |
| `Q2048x20-m600-vlinks-bpdi-hold-s1` | 2,048 | 600 | 2–19 | 99.97 / 99.98 | 99.02 / 99.31 | slot 18: 12 (33) | EIP-7870, 4–8 validators, 18 % |
| `Q2048x20-m1600-fanout-s1` | 2,048 | 1,600 | 2–19 | 99.97 / 99.99 | 99.46 / 99.83 | slot 9: 4 (33) | 1 Gbit, 48 % |
| `Q2048x20-m1600-fanout-bpdi-hold-s1` (stopped early) | 2,048 | 1,600 | 2–16 | 99.96 / 99.98 | 99.05 / 99.51 | slot 8: 6 (44) | 1 Gbit, 34 % |
| `Q512x20-m1600-s1` | 512 | 1,600 | 2–19 | 98.83 / 98.99 | 64.12 / 68.70 | slot 13: 114 (342) | 50/25, 2 % |
| `S512x20-h100x100-al0-s1` | 512 | 1,600 | 2–19 | 99.99 / 100.00 | 99.41 / 99.88 | slot 3: 2 (4) | 100/100, 75 % |
| `S512x20-h1000x50-al0-s1` | 512 | 1,600 | 2–19 | 99.88 / 99.99 | 98.04 / 99.41 | slot 2: 8 (35) | 1,000/50, 23 % |
| `Q1024x20-m1600-fs75-s1` | 1,024 | 1,600 | 2–19 | 99.71 / 99.79 | 89.32 / 91.35 | slot 13: 86 (250) | 50/25, 3 % |
| `Q1024x20-m1600-s1` | 1,024 | 1,600 | 2–19 | 98.25 / 99.21 | 65.20 / 68.77 | slot 2: 185 (1,520) | 1 Gbit, 66 % |
| `Q2048x20-m1600-bpdi-s1` (stopped early) | 2,048 | 1,600 | 2–16 | 98.92 / 99.21 | 68.40 / 73.80 | slot 13: 359 (1,357) | 1 Gbit, 20 % |
| `Q2048x20-m1600-fs75-s1` | 2,048 | 1,600 | 2–19 | 99.64 / 99.68 | 89.31 / 90.41 | slot 13: 140 (459) | 50/25, 2 % |
| `Q2048x20-m1600-s1` (stopped early) | 2,048 | 1,600 | 2–14 | 97.14 / 98.45 | 65.15 / 67.22 | slot 11: 429 (3,611) | 1 Gbit, 53 % |
| `Q2048x20-m200-s1` | 2,048 | 200 | 2–19 | 100.00 / 100.00 | 100.00 / 100.00 | none | – |
| `Q2048x20-m300-att-s1` | 2,048 | 300 | 2–19 | 99.99 / 100.00 | 99.80 / 99.90 | slot 16: 3 (14) | 50/25, 50 % |
| `Q2048x20-m300-s1` | 2,048 | 300 | 2–19 | 100.00 / 100.00 | 99.80 / 99.93 | slot 5: 3 (6) | 50/25, 67 % |
| `Q2048x20-m400-bpdi-hold-s1` | 2,048 | 400 | 2–19 | 99.99 / 100.00 | 99.80 / 99.93 | slot 4: 3 (12) | 50/25, 50 % |
| `Q2048x20-m400-bpdi-hold-s2` | 2,048 | 400 | 2–19 | 99.99 / 100.00 | 99.85 / 99.94 | slot 7: 2 (5) | 50/25, 60 % |
| `Q2048x20-m400-bpdi-s1` | 2,048 | 400 | 2–19 | 100.00 / 100.00 | 99.90 / 99.95 | slot 5: 2 (4) | 50/25, 50 % |
| `Q2048x20-m400-clean-s1` | 2,048 | 400 | 2–19 | 100.00 / 100.00 | 99.90 / 99.99 | none | – |
| `Q2048x20-m400-s1` | 2,048 | 400 | 2–19 | 99.98 / 99.99 | 99.46 / 99.68 | slot 14: 8 (29) | 50/25, 21 % |
| `Q2048x20-m400-s2` | 2,048 | 400 | 2–19 | 99.95 / 99.98 | 99.31 / 99.54 | slot 6: 12 (44) | 50/25, 18 % |
| `Q2048x20-m400-ssr0-s1` | 2,048 | 400 | 2–19 | 99.98 / 99.99 | 99.66 / 99.83 | slot 14: 5 (21) | 50/25, 38 % |
| `Q2048x20-m600-bpdi-hold-s1` | 2,048 | 600 | 2–19 | 99.98 / 99.99 | 99.36 / 99.63 | slot 16: 7 (29) | 50/25, 28 % |
| `Q2048x20-m600-s1` | 2,048 | 600 | 2–19 | 98.31 / 99.84 | 96.77 / 97.64 | slot 5: 45 (2,132) | 1 Gbit, 94 % |
| `Q2048x20-m800-bpdi-hold-s1` | 2,048 | 800 | 2–19 | 99.95 / 99.97 | 97.70 / 98.50 | slot 11: 17 (58) | 50/25, 10 % |
| `Q2048x20-m800-s1` | 2,048 | 800 | 2–19 | 99.75 / 99.81 | 92.32 / 93.61 | slot 9: 91 (315) | 1 Gbit, 7 % |
| `S2048x20-h1000x100-al0-s1` | 2,048 | 1,600 | 2–19 | 99.97 / 99.99 | 99.80 / 99.87 | slot 8: 4 (38) | 1 Gbit, 89 % |
| `S2048x20-h1000x100-bpdi-hold-s1` | 2,048 | 1,600 | 2–19 | 99.68 / 99.80 | 94.18 / 95.32 | slot 15: 87 (402) | 1 Gbit, 34 % |
| `S2048x20-h1000x100-bpdi-s1` | 2,048 | 1,600 | 2–19 | 99.81 / 99.85 | 94.81 / 95.99 | slot 11: 75 (242) | 1 Gbit, 6 % |
| `S2048x20-h1000x100-di-hold-s1` | 2,048 | 1,600 | 2–19 | 99.61 / 99.77 | 94.37 / 95.50 | slot 17: 91 (488) | 1 Gbit, 39 % |
| `S2048x20-h1000x100-s1` | 2,048 | 1,600 | 2–19 | 99.27 / 99.50 | 86.43 / 87.57 | slot 14: 197 (917) | 1 Gbit, 31 % |
| `S2048x20-h1000x200-al02-bpdi-hold-s1` | 2,048 | 1,600 | 2–19 | 99.63 / 99.95 | 99.56 / 99.69 | slot 10: 9 (461) | 1 Gbit, 92 % |
| `S2048x20-h1000x200-al02-s1` | 2,048 | 1,600 | 2–19 | 99.87 / 99.91 | 96.91 / 97.62 | slot 16: 50 (169) | 1,000/200, 5 % |
| `S2048x20-h1000x200-s1` | 2,048 | 1,600 | 2–19 | 99.45 / 99.53 | 85.85 / 88.04 | slot 14: 216 (688) | 1,000/200, 1 % |
| `S2048x20-h1000x25-al0-bpdi-hold-s1` | 2,048 | 1,600 | 2–19 | 99.37 / 99.71 | 87.95 / 93.29 | slot 8: 123 (794) | 1 Gbit, 53 % |
| `S2048x20-h1000x50-al0-bpdi-hold-s1` | 2,048 | 1,600 | 2–19 | 99.98 / 99.99 | 99.76 / 99.90 | slot 13: 4 (21) | 1 Gbit, 71 % |
| `S2048x20-h1000x50-al0-bpdi-s1` | 2,048 | 1,600 | 2–19 | 99.99 / 99.99 | 99.80 / 99.90 | slot 12: 2 (16) | 1 Gbit, 62 % |
| `S2048x20-h1000x50-al0-s1` | 2,048 | 1,600 | 2–19 | 99.91 / 99.97 | 97.45 / 99.33 | slot 19: 3 (111) | 1 Gbit, 90 % |
| `S2048x20-h1000x75-al0-s1` | 2,048 | 1,600 | 2–19 | 99.92 / 99.99 | 99.56 / 99.87 | slot 19: 3 (107) | 1 Gbit, 93 % |
| `S2048x20-h100x100-al0-bpdi-hold-s1` | 2,048 | 1,600 | 2–19 | 99.66 / 99.98 | 99.80 / 99.92 | slot 15: 2 (427) | 1 Gbit, 99 % |
| `S2048x20-h100x100-al0-s1` | 2,048 | 1,600 | 2–19 | 99.96 / 99.99 | 99.46 / 99.78 | slot 18: 5 (48) | 1 Gbit, 71 % |
| `S2048x20-h100x100-al0-s2` | 2,048 | 1,600 | 2–19 | 98.96 / 99.92 | 99.46 / 99.75 | slot 3: 6 (955) | 1 Gbit, 96 % |
| `S2048x20-h100x100-al0-v2000-s1` | 2,048 | 1,600 | 2–19 | 99.99 / 100.00 | 99.71 / 99.90 | slot 2: 6 (17) | 100/100, 35 % |
| `S2048x20-h50x100-al0-bpdi-hold-s1` | 2,048 | 1,600 | 2–19 | 99.94 / 99.97 | 98.43 / 99.12 | slot 5: 22 (73) | 1 Gbit, 21 % |
| `S2048x20-h50x100-al0-s1` | 2,048 | 1,600 | 2–19 | 99.37 / 99.63 | 85.85 / 91.22 | slot 5: 139 (799) | 1 Gbit, 36 % |

*The share of validators whose node holds every signature of the slot at 8.0 s, next to the share of nodes that do. The last two columns describe the worst slot by validators: the incomplete nodes with validators that carry its shortfall, with their validators, and the largest of them with its link and its share of the shortfall. The validator count of that node is left out: [`AGENTS.md`](../../../../AGENTS.md) keeps anything per node from the measured node list out of the repo, and the simulated nodes take their validator counts from it. In the two runs in which only 1 Gbit nodes gossip, only those 742 nodes are judged: the 3,108 validators on EIP-7870 nodes hold no signatures by design. The study's nine runs come first. Of the 39 earlier runs analysed again, `S2048x20-h1000x400-s1` was stopped early and has no data. The scatter above has the 45 rows in which every node gossips.*

## Runs, budget and files

The nine runs of this study, in the order they started on p2psims, a shared server with 96 CPUs and 503 GiB:

| Run | What it is | Nodes × slots | Started (CET) | Another user active at start | Budget | End | Wall time | Peak memory | Slots analysed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `Q2048x20-m1600-vlinks-s1` | Bandwidth per validator, gossipsub today | 2,048 × 20 | 26 Nov, 12:48 | No | Full | Memory limit at 215 s of simulated time, in slot 15 | 5,749 s | 236.0 GiB | 2–13 |
| `Q2048x20-m1600-vlinks-bpdi-hold-s1` | Bandwidth per validator, with the changes | 2,048 × 20 | 26 Nov, 14:27 | No | Full | Memory limit at 226 s of simulated time, in slot 16 | 5,832 s | 236.7 GiB | 2–14 |
| `Q2048x20-m1600-fanout-s1` | Only 1 Gbit nodes gossip, gossipsub today | 2,048 × 20 | 26 Nov, 16:08 | No | Full | Finished | 4,901 s | 138.4 GiB | 2–19 |
| `Q2048x20-m1600-fanout-bpdi-hold-s1` | Only 1 Gbit nodes gossip, with the changes | 2,048 × 20 | 26 Nov, 17:33 | No | Full | Stopped by the guard at 18:45, at 241 s of simulated time in slot 17, when another user became active | 4,306 s | 134.1 GiB | 2–16 |
| `Q512x20-m1600-s1` | The earlier posts' network on 512 nodes, gossipsub today | 512 × 20 | 26 Nov, 19:11 | Yes, against the rule | Half | Finished | 3,556 s | 61.1 GiB | 2–19 |
| `S512x20-h100x100-al0-s1` | 512 nodes, every EIP-7870 node at 100/100 on loss-free lines, gossipsub today | 512 × 20 | 26 Nov, 20:11 | Yes, against the rule | Half | Finished | 2,830 s | 50.6 GiB | 2–19 |
| `Q2048x20-m1600-vlinks-al0-bpdi-hold-s1` | Bandwidth per validator on loss-free access lines, with the changes | 2,048 × 20 | 27 Nov, 04:30 | No | Full | Finished | 6,738 s | 221.2 GiB | 2–19 |
| `Q2048x20-m600-vlinks-bpdi-hold-s1` | Bandwidth per validator at 600 signatures per slot, with the changes | 2,048 × 20 | 27 Nov, 06:26 | No | Full | Finished | 5,823 s | 168.3 GiB | 2–19 |
| `S512x20-h1000x50-al0-s1` | 512 nodes, every EIP-7870 node at 1,000/50 on loss-free lines, gossipsub today | 512 × 20 | 27 Nov, 08:07 | No | Full | Finished | 2,307 s | 49.4 GiB | 2–19 |

*Seed 1 and 1,600 signatures per slot unless the row says otherwise. Wall time is how long the run took. Peak memory is the largest summed PSS of the run's processes.*

- **Budget:** the full budget is CPUs 48–95 at nice 19 and a limit of 235 GiB on a run's memory, at which a watchdog stops it. Half of it is CPUs 72–95 and 117 GiB. The machine's rule is that no run starts while another user is active.
- **Two runs broke that rule.** A queue script, `runs/rq-queue2.sh`, since retired, started the two 512-node runs of 26 November on the half budget while another user's jobs held the queue. The budget changes how long a run takes, not its result.
- **Three runs stopped early.** Two reached the memory limit. The third was stopped by the guard, a script that applies the half budget when another user becomes active: the run held 134.1 GiB, above the half budget's 117. None was rerun.
- **Smoke tests:** 64 nodes × 6 slots on 26 November between 12:32 and 12:48, on the full budget with no other user active.

The earlier runs they are compared with:

| Run | What it is | Slots analysed |
| --- | --- | --- |
| `Q2048x20-m1600-s1` | The earlier posts' network, gossipsub today | 2–14, stopped at the memory limit; cut to 2–13 for the comparison by class of validators |
| `Q2048x20-m1600-bpdi-s1` | The same with disciplined IWANT and batch publishing, no bundles held | 2–16, stopped at the memory limit; cut to 2–14 for the comparison by class of validators |
| `Q2048x20-m600-bpdi-hold-s1` | The first post's run at 600 with the changes, split by validators here | 2–19 |
| `S2048x20-h1000x100-s1`, `S2048x20-h1000x100-bpdi-hold-s1` | Every EIP-7870 node at 1,000/100 with the usual loss, for the comparison by access line | 2–19 |
| `S2048x20-h1000x50-al0-bpdi-hold-s1`, `S2048x20-h100x100-al0-bpdi-hold-s1`, `S2048x20-h50x100-al0-bpdi-hold-s1`, `S2048x20-h1000x25-al0-bpdi-hold-s1` | One link for every EIP-7870 node on loss-free lines, with the changes | 2–19 |
| `Q1024x20-m1600-s1`, `S1024x20-h100x100-al0-s1`, `S1024x20-h1000x50-al0-s1`, `S2048x20-h100x100-al0-s1`, `S2048x20-h1000x50-al0-s1` | The node-count comparison on 1,024 and 2,048 nodes | 2–19; `Q1024x20-m1600-s1` cut to 2–14 for that comparison |
| `Q2048x20-m1600-fs75-s1`, `Q1024x20-m1600-fs75-s1` | 80 % of nodes on 1 Gbit | 2–19 |
| `Q512x8-m1600-leaf30-s1` | Diagnostic of the first post: 512 nodes, 30 % of them never forward | 2–7, compared with `Q512x20-m1600-s1` over the same slots |
| `Q2048x20-m400-s1` | The first post's run at 400, for the peers that EIP-7870 nodes have | Slot 10 |
| The other runs of the [table by validators](#validators-on-complete-nodes-run-by-run) | Counted again by validators | As that table says |

Files, in the [gossipsub study's folder](../README.md):

- **Generator:** [`sim/gen_config.py`](../sim/gen_config.py) has `--validator-links` for bandwidth per validator and `--pq-fast-only` for the network in which only 1 Gbit nodes subscribe; [`sim/perturb.py`](../sim/perturb.py) changed with it. Without these flags they write the same configurations as before, byte for byte.
- **Queue:** [`runs/queue-rq.txt`](../p2psims/runs/queue-rq.txt) lists the runs with their flags, and [`runs/rq-queue.sh`](../p2psims/runs/rq-queue.sh) started each with [`runs/run_pq1600.sh`](../p2psims/runs/run_pq1600.sh).
- **Per class:** every output is a file `<script>-<RUN>.txt` in [`p2psims/analysis/out/`](../p2psims/analysis/out/). [`pq1600.py`](../p2psims/analysis/pq1600.py) judges the nodes that subscribe, and its `pq1600vclass-<RUN>.txt` files split a run by validators per node. [`rq1split.py`](../p2psims/analysis/rq1split.py) splits those classes by access line: [`rq1split-vlinks-m1600.txt`](../p2psims/analysis/out/rq1split-vlinks-m1600.txt) and the two `rq1split-<RUN>.txt` files.
- **Signatures of EIP-7870 publishers:** [`rq2.py`](../p2psims/analysis/rq2.py) follows each message to the 1 Gbit nodes and counts the copies its publisher sent; `rq2-<RUN>.txt` has the two runs and their two references.
- **Validators on complete nodes:** [`rq4.py`](../p2psims/analysis/rq4.py) weights every node by its validators. [`rq4-existing.txt`](../p2psims/analysis/out/rq4-existing.txt) has the earlier runs and `rq4-<RUN>.txt` the runs of this study. [`rq4table.py`](../p2psims/analysis/rq4table.py) turns the machine's copies into the table by validators. The copies here leave out the validator counts given for single nodes, as the [p2psims README](../p2psims/README.md) explains.
- **References over the compared slots:** `pq1600vclass-Q2048x20-m1600-s1-slots2-13.txt`, `pq1600vclass-Q2048x20-m1600-bpdi-s1-slots2-14.txt`, `pq1600vclass-Q2048x20-m600-bpdi-hold-s1.txt`, `pq1600-Q2048x20-m1600-fanout-s1-slots2-14.txt` and `pq1600-Q{512,1024}x20-m1600-s1-slots2-14.txt`, in the same folder.
- **Script names:** the numbers in `rq1split`, `rq2` and `rq4` are those of the questions in the order they were asked: 1 bandwidth per validator, 2 EIP-7870 nodes that only publish, 3 the number of nodes, 4 validators on complete nodes.
- **Registry:** [`results-notes-research-questions.md`](../p2psims/analysis/results-notes-research-questions.md) is the study's part of the machine's run registry, with every number and decision as it happened. It cites the machine's paths: `.amp-out/` is [`p2psims/analysis/`](../p2psims/analysis/) here, `runs/` is [`p2psims/runs/`](../p2psims/runs/), and `repo/results/pq-gasper-research-questions.md` is the run report merged into this document.
- **Charts:** [`charts/generate_charts.py`](../../../../posts/charts/generate_charts.py).
