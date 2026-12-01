---
title: What does a node need to carry one PQ Gasper subnet?
status: draft
date: 2026-11-27
provenance: agent
---

# What does a node need to carry one PQ Gasper subnet?

*Draft, 2026-11-27. Follow-up to [Can PQ Gasper run on gossipsub?](pq-gasper-on-gossipsub.md) Updated with runs that add disciplined IWANT and batch publishing. Written by an agent for Yann, who set the questions and has not reviewed it line by line.*

**With gossipsub as clients run it today, a node needs about 100 Mbit/s of download and 75 to 100 of upload, on a line that loses almost no packets. With disciplined IWANT and batch publishing, 50 of upload is enough and the line may lose about 0.02 % of its packets.** One PQ Gasper subnet carries 1,600 signatures per subnet per slot, and every node must hold all of them 4 s after publishing begins. In simulation with today's gossipsub, EIP-7870 nodes whose access line drops no packets pass at 100/100 Mbit/s (down/up) with two seeds and at 1,000/75, and they fail at 50 in either direction. With the usual access-line loss of 0.05 to 0.25 % they fail at every speed tested, up to 1,000/200, and with a fifth of that loss only the lines at 0.01 % are at the bar: they pass on 2,048 nodes and are one node short in one slot on 1,024. With the two changes, which leave the wire protocol alone, 1,000/50 and 100/100 pass on loss-free lines and 1,000/25 and 50/100 fail. At a fifth of the usual loss the nodes then pass at 1,000/200, and with the usual loss they still fail at 1,000/100, with 91 % complete in the worst slot. CPU has room for verification five times slower, and gossip takes tens of MiB of memory. Unless noted, the numbers are from a network of 2,048 nodes. The same study on 1,024 nodes, twelve runs with today's gossipsub, gives the same verdict for every link tested, and so do the runs on 512 nodes.

![Dot chart on a log scale: the EIP-7870 nodes that miss at least one of a slot's 1,600 signatures at 8.0 s, in each run's worst slot, by their link (down/up in Mbit/s) and by packet loss on their access line, for gossipsub today and with disciplined IWANT and batch publishing. A run passes with at most 1 %. With the usual loss of 0.05–0.25 %: 50/15 77 % today and 85 % with the changes, 50/25 47 % and 37 %, 1,000/200 22 % today, and 1,000/100 21 % and 9 %. With a fifth of it: 1,000/200 4.8 % and 0.61 %. On loss-free lines: 50/100 22 % and 2.3 %, 1,000/25 19 % with the changes, 1,000/50 3.8 % and 0.23 %, 100/100 0.84 % and 0.61 % today with two seeds and 0.23 % with the changes, and today only 1,000/75 0.61 % and 1,000/100 0.31 %.](charts/subnet-link-limits.svg)

*One run per dot, on 2,048 nodes. Dark dots are gossipsub as clients run it today, and blue dots are runs with disciplined IWANT and batch publishing. A run passes when at most 1 % of the EIP-7870 nodes online miss a signature at 8.0 s, in every slot. The loss is per direction on the node's access line. 50/15 and 50/25 are the two EIP-7870 classes of the earlier post's runs.*

| Requirement | Today | With the two changes | What the runs show | Not tested |
| --- | --- | --- | --- | --- |
| Upload | 75 to 100 Mbit/s | 50 Mbit/s | Today 1,000/75 and 100/100 pass, and 1,000/50 fails narrowly, with 96.2 % of EIP-7870 nodes complete in the worst slot. With the changes 1,000/50 passes at 99.8 % and 1,000/25 fails at 81.4 % | 100/75 today, and 100/50 for every EIP-7870 node with the changes |
| Download | 100 Mbit/s | 100 Mbit/s | 100/100 passes today with two seeds, and with the changes with more room. 50/100 fails at 77.8 % today and at 97.7 % with the changes, because the simulated downlink queue drops packets from the burst | Speeds between 50 and 100, and a queue that delays instead of dropping |
| Access line | At most about 0.01 % packet loss per direction | At most about 0.02 % | At 1,000/200 today, nodes on lines losing 0.01 % pass on 2,048 nodes and are one node short in one slot on 1,024. Those at 0.02 % reach 96.8 % in the worst slot and those at 0.05 % reach 81.4 %. With the changes these are 99.5, 99.5 and 97.5 % | Real TCP, which repairs losses faster than the simulated one |
| CPU | Not the limit on 4 cores | Not rerun | At 2 ms per signature, five times the modelled cost, 100/100 still passes. Nodes at 6 ms finish by 6.9 s, 1.1 s before the deadline | Aggregation |
| Memory | Tens of MiB for gossip | Not rerun | The simulated node held about 90 MiB at 100/100 after 20 slots, against about 61 MiB with 200 signatures | Runs longer than 20 slots |

[EIP-7870](https://eips.ethereum.org/EIPS/eip-7870) recommends 50/15 Mbit/s down/up for a full node, 50/25 for an attester and 100/50 for a local block builder, with 4 to 8 cores and 32 to 64 GB of memory. With today's gossipsub the subnet asks for twice an attester's download and three to four times its upload. A local block builder's 100/50 has the download, and its upload is the 50 that fails narrowly. With the two changes the subnet asks for twice an attester's download and twice its upload, which is the local block builder's link. That exact link was not run for every EIP-7870 node: the download was tested at 100/100 and the upload at 1,000/50. In the [third post's network](pq-gasper-which-nodes.md#what-if-bandwidth-scales-with-the-validators-a-node-hosts), where only nodes with 2 validators have 100/50 and a third of the nodes have less, nodes at 100/50 are three short of the bar in the worst slot.

## The subnet: 1,600 signatures per slot, all held within 4 s

These are the assumptions of [the earlier post](pq-gasper-on-gossipsub.md#setup), unchanged.

- **Load:** 800k validators ÷ 32 slots ÷ 16 subnets ≈ 1,600 signatures per subnet per slot. Each is a 2,404 B leanXMSS signature, sent in bundles of up to 16 per publisher. That is about 302 messages and 3.84 MB per slot.
- **Deadline:** signatures go out 4.0–4.5 s into the 12 s slot. Every node must hold all 1,600 at 8.0 s, when aggregation starts.
- **Network:** 2,048 nodes, all in the subnet, with mainnet's validator distribution and client mix. Each client keeps its default gossipsub parameters, peer counts and scoring. Latencies between cities, churn, NAT, slow CPUs and Linux's TCP congestion control are modelled. Blocks, data columns and aggregates run alongside.
- **Nodes:** 742 nodes sit on 1 Gbit data-centre links. They are every node with more than 8 validators and a fifth of the others. The other 1,306 are the EIP-7870 nodes, and all of them get the link under test. The name is the earlier post's, where they sit on EIP-7870's 50/25 and 50/15 links; here their link is what varies. This is seed 1, the network of the earlier post; [Where are the validators in the simulated network?](pq-gasper-simulated-network.md) shows who holds its validators. Seed 2 draws another network, with 722 data-centre nodes and 1,326 EIP-7870 nodes.
- **Lines:** data-centre links lose 0.01 % of packets within a continent and 0.05 % between continents. Each EIP-7870 node also has an access line, drawn independently of its speed: fiber-grade with probability 45 %, cable-grade 33 % and DSL-grade 22 %. These lose 0.05, 0.1 and 0.25 % of packets in each direction and add 4, 8 and 13 ms each way. The latencies come from FCC measurements; the loss values are estimates within the FCC's "a few tenths of a percent is common" ([`sim/perturb.py`](../research/pq-gasper/gossipsub/sim/perturb.py) and the [calibration notes](../research/pq-gasper/gossipsub/results/realism-calibration.md)).
- **Loss levels:** a run gives the EIP-7870 nodes' access lines the usual loss, a fifth of it (0.01, 0.02 and 0.05 %), or none. The lines keep their latency and jitter and the backbone keeps its loss in all three. On a loss-free line an EIP-7870 node sees the same loss as a data-centre node.
- **Pass:** at least 99 % of the EIP-7870 nodes that are online hold every signature at 8.0 s, in every slot. Slots are numbered from 0, and slots 0 and 1 of a run's 20 are left out.

## Do disciplined IWANT and batch publishing lower the requirement?

**Yes: 50 Mbit/s of upload then passes, and a line may lose about 0.02 % of its packets. The download stays at 100.**

Nine more runs on 2,048 nodes add the [two changes of the earlier post](pq-gasper-on-gossipsub.md#do-disciplined-iwant-and-batch-publishing-change-the-answer): every node asks one announcer at a time for a message it lacks, and a node publishes its attestations of a slot as one batch. Neither changes the wire protocol.

| Access lines and link | Today, worst slot | With the two changes, worst slot | Signatures missed | Last signature | Upload, % of the uplink | Download, % of the downlink |
| --- | --- | --- | --- | --- | --- | --- |
| Loss-free, 1,000/50 | Fail, 96.2 % (50 of 1,302) | **Pass, 99.8 % (3 of 1,302)** | 0.040 → 0.008 % | 7.0 → 6.9 s | 52 / 114 | 3 / 6 |
| Loss-free, 100/100 | Pass, 99.2 % (11 of 1,302) | Pass, 99.8 % (3 of 1,302) | 0.013 → 0.007 % | 6.7 → 6.4 s | 31 / 64 | 39 / 53 |
| Loss-free, 50/100 | Fail, 77.8 % (289 of 1,303) | Fail, 97.7 % (30 of 1,304) | 0.28 → 0.077 % | 9.8 → 8.1 s | 27 / 38 | 66 / 53 |
| Loss-free, 1,000/25 | Not run | Fail, 81.4 % (242 of 1,302) | 0.77 % | 10.5 s | 83 / 151 | 3 / 4 |
| A fifth of the loss, 1,000/200 | Fail, 95.2 % (63 of 1,301) | **Pass, 99.4 % (8 of 1,302)** | 0.153 → 0.039 % | 9.5 → 7.2 s | 15 / 36 | 4 / 6 |
| Usual loss, 1,000/100 | Fail, 78.8 % (275 of 1,299) | Fail, 91.0 % (117 of 1,303) | 1.60 → 1.19 % | 13.4 → 10.5 s | 23 / 40 | 3 / 4 |

One run per cell, seed 1, slots 2–19; bold marks a link that failed today and now passes. The columns are those of the next section's table; an arrow goes from today's run to the run with the changes, and upload and download are those of the run with the changes. Two of these links also ran with disciplined IWANT but without batching attestations: 1,000/50 passes at 99.7 % (4 of 1,299) and 1,000/100 fails at 92.0 % (104 of 1,303). Data-centre nodes pass in every run, with a worst slot of 99.3 %. Sources: `pq1600-S2048x20-h<down>x<up>[-al0|-al02]-bpdi-hold-s1.txt` and the matching `specs-…` and `pq1600split-access-…` files (see Runs).

- **Upload: 50 passes and 25 does not.** At 1,000/50 the worst slot has 3 or 4 nodes incomplete where the bar allows 13, and every line type passes. Today the same link missed the bar in four slots. At 1,000/25 the uplink is full: nodes hand TCP 83 % of it over the 4 s and 151 % in the first second. 1,000/75 and 1,000/100 on loss-free lines were not rerun.
- **100/100 passes with room.** It has 3 nodes incomplete in the worst slot, against 11 and 8 today, and DSL-grade nodes now pass as a group of their own.
- **Download: 50 still fails, by much less.** 30 nodes are incomplete where the bar allows 13; today it was 289. The changes halve the node's IWANT requests, from 901 to 480 per slot, but not the copies its mesh peers push, about five per message. The downlink is 66 % busy over the 4 s. As today, the result depends on the simulated queue.
- **A fifth of the usual loss now passes.** At 1,000/200, fiber-grade lines at 0.01 % and cable-grade lines at 0.02 % both have 99.5 % of their nodes complete in the worst slot. DSL-grade lines at 0.05 % reach 97.5 % and fail as a group, while the EIP-7870 nodes as one class pass.
- **The usual loss still fails.** At 1,000/100 the worst slot rises from 78.8 % to 91.0 %. Fiber-grade lines at 0.05 % go from 97.3 % to 99.0 %, one node short of the bar. Cable-grade lines at 0.1 % go from 74 % to 95 %, and DSL-grade lines at 0.25 % from 43 % to 67 %. Asking the next announcer after 200 ms helps a lossy line most, but its loss still decides.
- **So a line may lose about 0.02 % per direction.** Lines at 0.02 % pass, and lines at 0.05 % are one node short with 4 ms of delay and fail with 13 ms. The two results come from different links, 1,000/200 and 1,000/100, with one seed each.
- **Disciplined IWANT does the work.** At 100/100 a node sends 195 IWANT requests per slot instead of 434, receives each message 5.3 times instead of 5.5, and hands TCP 64 % of its uplink in the first second instead of 71 %.
- **Batching attestations adds nothing, and costs a little on lossy lines.** Only 1 Gbit nodes have more than one bundle to batch; they hold 22 % of a slot's messages. At 1,000/100, nodes miss 1.19 % of signatures with it and 0.94 % without. A control run that holds the bundles but sends them in the usual order misses 1.15 %, so the cost comes from publishing later and all at once, not from the batch's order.
- **Data-centre nodes miss more on lossy lines**, though they stay far inside the bar: 0.050 % of signatures at 1,000/100, against 0.007 % today.
- **Two open points from the earlier post apply here too.** The timeouts of disciplined IWANT are Anton Nashatyrev's, tuned for another load and not varied, and his write-up says the policy has security implications that are still being investigated.

The sections below describe gossipsub as clients run it today. Their diagnostics, the CPU run and the 1,024-node network were not repeated with the changes.

## How much upload and download does a node need today?

**On loss-free lines, 100/100 and 1,000/75 pass, and 50 fails in either direction.**

| Link | Complete, worst slot | Signatures missed | Last signature | Upload, % of the uplink | Download, % of the downlink |
| --- | --- | --- | --- | --- | --- |
| 1,000/100 | 99.7 % (4 of 1,302) | 0.007 % | 5.9 s | 34 / 94 | 4 / 9 |
| 1,000/75 | 99.4 % (8 of 1,302) | 0.006 % | 6.2 s | 42 / 106 | 4 / 8 |
| **100/100** | **99.2 % (11 of 1,302)** | 0.013 % | 6.7 s | 33 / 71 | 41 / 60 |
| **100/100, seed 2** | **99.4 % (8 of 1,319)** | 0.013 % | 6.7 s | 34 / 73 | 42 / 61 |
| 1,000/50 | 96.2 % (50 of 1,302) | 0.040 % | 7.0 s | 55 / 123 | 4 / 6 |
| 50/100 | 77.8 % (289 of 1,303) | 0.28 % | 9.8 s | 30 / 43 | 64 / 63 |

One run per row, slots 2–19, with seed 1 unless the row says otherwise. Link is that of the EIP-7870 nodes, down/up in Mbit/s. Complete is the share of EIP-7870 nodes holding every signature at 8.0 s in the run's worst slot, with the incomplete nodes in brackets. Signatures missed is the share an EIP-7870 node lacks at 8.0 s. Last signature is the slot time at which a node's last signature arrives, at the 99th percentile. Upload and download give the share of the link used over the 4 s, then in the first second. Upload is what the node hands to TCP, so a value above 100 means its buffers fill. Data-centre nodes pass in every run of the study, and their worst slot is 99.5 %. Sources: `pq1600-S2048x20-h<down>x<up>-al0-s<seed>.txt` and the matching `specs-…` files (see Runs).

- **100/100 passes with both seeds, by a few nodes.** The bar allows 13 incomplete EIP-7870 nodes in a slot. The worst slot has 11 with seed 1 and 8 with seed 2. In both runs it is slot 2, the first slot counted, and every later slot is at 99.5 % or more. For 99 % of node-slots the last signature is in by 6.7 s, 1.3 s before the deadline.
- **Upload: 75 passes behind a fast downlink, and 50 is just short.** At 1,000/75 the worst slot has 8 of 1,302 EIP-7870 nodes incomplete. The uplink is then at its limit in the first second, when nodes hand TCP 106 % of it. At 1,000/50 the EIP-7870 nodes miss the bar in slots 2, 3, 4 and 6 and are at 99.0 % or more from slot 7 on. 100/75 was not run, so 100/100 is the smallest link that passed with both directions limited.
- **Download: 50 fails because the simulated downlink queue drops packets.** Shadow queues a node's incoming packets with CoDel: once packets have waited more than 10 ms for 100 ms, it drops packets at a rising rate until the wait is short again. A rerun on 512 nodes with packet captures shows it. At 50/100, packets sent in the first second wait up to 109 ms in an EIP-7870 node's queue (99th percentile), 1.5 to 2.2 of every 1,000 packets into EIP-7870 nodes are lost against 0.3 on the backbone alone, and TCP retransmits twice as many packets as at 100/100.
- **So the download limit depends on the queue.** A real line whose queue delays a burst instead of dropping from it may pass with less than 100. An EIP-7870 node takes in 41 Mbit/s over the 4 s when its downlink allows, so 50 leaves little room either way. Speeds between 50 and 100 were not tested.
- **DSL-grade nodes sit at the bar at 100/100.** Their line adds 13 ms each way, the most of the three types. They are complete in 99.6 % of node-slots with seed 1 and 99.3 % with seed 2. Counted as a group of their own, 279 and 293 nodes, they miss 99 % by one or two nodes in 3 and 8 of the 18 slots. At 1,000/75 and 1,000/100 every line type passes.

## How much packet loss can the access line have today?

**About 0.01 % per direction. With the usual 0.05 to 0.25 %, nodes fail at any speed.**

| Line of the node | Delay each way | Usual loss, EIP-7870 nodes at 1,000/200 | A fifth of the loss, 1,000/200 | No access loss, 1,000/100 |
| --- | --- | --- | --- | --- |
| Data-centre link, 742 nodes | None added | Backbone loss only: 99.9 (99.9) | 99.9 (99.6) | 99.98 (99.9) |
| Fiber-grade, 591 nodes | 4 ms | 0.05 % loss: 98.2 (97.4) | 0.01 % loss: 99.7 (99.3) | 99.9 (99.7) |
| Cable-grade, 436 nodes | 8 ms | 0.1 % loss: 79.0 (73.2) | 0.02 % loss: 98.2 (96.8) | 99.8 (99.5) |
| DSL-grade, 279 nodes | 13 ms | 0.25 % loss: 49.2 (44.1) | 0.05 % loss: 86.2 (81.4) | 99.6 (99.3) |

Each cell gives the line's packet loss per direction, then the percentage of node-slots complete at 8.0 s over slots 2–19, with the worst slot in brackets. All three runs use seed 1. On the usual lines, EIP-7870 nodes at 1,000/100 give the same picture: 98.3, 77.9 and 47.7 %. Sources: `pq1600split-access-S2048x20-h1000x200-s1.txt`, `…-h1000x200-al02-s1.txt` and `…-h1000x100-al0-s1.txt` (see Runs).

- **More upload does not help.** On the usual lines, 1,000/100 and 1,000/200 leave 78.8 % and 77.9 % of EIP-7870 nodes complete in the worst slot, with uplinks 26 % and 13 % busy over the 4 s.
- **Slower links do worse.** On the same lines, the 50/15 and 50/25 links of the earlier post reached 23 % and 53 %.
- **Loss on the access line is the cause.** Switching it off, with the line's latency and jitter kept, takes the same EIP-7870 nodes at 1,000/100 from 78.8 % to 99.7 %.
- **About 0.01 % per direction is what a line may lose.** With a fifth of the loss, fiber-grade nodes at 0.01 % pass with 99.3 % in the worst slot. Cable-grade nodes at 0.02 % miss the bar at 96.8 %, and the EIP-7870 nodes as one class reach 95.2 %. On 1,024 nodes the fiber-grade nodes are one node short of the bar in one slot.
- **The same loss costs more on a line with more delay.** At 0.05 %, DSL-grade nodes are complete in 86 % of node-slots and fiber-grade nodes in 98 %. Without loss the delay costs little, and DSL-grade nodes pass at 1,000/100.
- **Read the line types as loss and delay levels, not speeds.** The model draws an EIP-7870 node's line independently of its speed, and a real 100 Mbit/s uplink is fiber.
- **The model is probably harsher than real lines.** It drops each packet independently, and real lines lose packets in bursts, which costs TCP less at the same average rate. The [study's notes](../research/pq-gasper/gossipsub/p2psims/analysis/results-notes.md) also say the simulated TCP has no tail loss probe or RACK, so it repairs a loss at the end of a burst more slowly than Linux.

## How is the load spread over the 4 s?

**It is a burst: an EIP-7870 node uploads 33 Mbit/s over the 4 s and 71 to 94 in the first second.**

| Mbit/s, mean (90th percentile) | Upload over the 4 s | Upload in the first second | Download over the 4 s | Download in the first second |
| --- | --- | --- | --- | --- |
| EIP-7870 node at 100/100, loss-free | 33 (46) | 71 (110) | 41 (65) | 60 (74) |
| EIP-7870 node at 1,000/75, loss-free | 31 (43) | 79 (121) | 40 (56) | 76 (105) |
| EIP-7870 node at 1,000/100, loss-free | 34 (47) | 94 (137) | 42 (58) | 89 (123) |
| Data-centre node in the 100/100 run | 56 (80) | 162 (252) | 36 (52) | 79 (113) |
| Data-centre node when 80 % of nodes are on 1 Gbit | 38 (56) | 125 (192) | 32 (47) | 90 (134) |

Percentiles are over node-slots, slots 2–19, seed 1. Upload is what the node hands to TCP. Sources: `specs-S2048x20-h100x100-al0-s1.txt`, its counterparts for the other runs, and `specs-step0-Q2048x20-m1600-fs75-s1.txt` (see Runs).

- **The first second sets the link.** Over the 4 s an EIP-7870 node uses a third of a 100 Mbit/s uplink and 41 % of the downlink. In the first second, an EIP-7870 node with 1,000 Mbit/s of download takes in 89 Mbit/s and hands TCP 94.
- **Per slot:** an EIP-7870 node at 100/100 downloads about 21 MB in the 4 s. It receives each message 5.5 times.
- **Data-centre nodes carry more.** They are 36 % of the nodes and send 49 % of the upload in the 100/100 run, 56 Mbit/s each against 33.
- **Validators don't change it.** In the run with 80 % of nodes on 1 Gbit, nodes with more than 8 validators stay within 4 % of the others, although they publish most signatures. The load is forwarding, so the requirement holds for any node in the subnet.

## Are CPU and memory a limit?

**No: CPU has room for verification five times slower, and gossip needs tens of MiB.**

- **CPU:** the simulation charges 0.4 ms to verify a signature, so 1,600 signatures cost 0.64 core-seconds per slot. An EIP-7870 node verifies on 4 workers. The [calibration notes](../research/pq-gasper/gossipsub/results/realism-calibration.md) take the 0.4 ms from leanSig benchmarks of 0.19 to 0.39 ms on one Apple M1 core; that source was not re-checked for this note.
- **Five times slower verification still passes.** At 2 ms per signature, 100/100 has 5 of 1,302 EIP-7870 nodes incomplete in the worst slot, fewer than at 0.4 ms. Nodes then forward later, and they hand TCP 60 % of their uplink in the first second instead of 71 %.
- **Slow CPUs:** 232 of the EIP-7870 nodes verify three times slower. At 0.4 ms they do about as well as the others at 100/100: 99.69 % of their node-slots are complete with seed 1 and 99.65 % with seed 2, against 99.73 % and 99.76 %. In the 2 ms run they need 6 ms per signature, so 1,600 signatures take their 4 workers 2.4 s. They finish between 6.7 and 6.9 s, 1.1 s before the deadline, and still pass.
- **Where CPU would bind:** by the same arithmetic, the slow nodes run out of time at about 9 ms per signature on 4 workers. That is an extrapolation, not a run.
- **Memory:** the simulated node runs only the networking stack, built on rust-libp2p's gossipsub. At the end of the two 100/100 runs it held 89 and 91 MiB on average and 135 MiB at most. With 200 signatures per slot the earlier study's nodes held about 61 MiB, estimated from that run's peak memory, so the larger subnet adds about 30 MiB. Across all runs the average ranged from 80 to 102 MiB, and it was still rising slowly when each run ended. It is the simulator's memory, not a client's, so read it as tens of MiB.
- **Not covered:** aggregation is not part of the subnet's gossip and is not simulated.

## Does the number of nodes change the results?

**Not between 512 and 2,048 nodes: every configuration run at more than one size gets the same verdict, by similar margins. Larger networks do not fit the simulation machine, and mainnet has several times more nodes.**

| Today's gossipsub, 1,600 signatures unless noted | 512 nodes | 1,024 nodes | 2,048 nodes |
| --- | --- | --- | --- |
| Earlier post's links: full nodes, 50/15 | Fail, 19.8 % (69 of 86) | Fail, 25.8 % (118 of 159) | Fail, 23.3 % (253 of 330) |
| Earlier post's links: attesters, 50/25 | Fail, 52.9 % (114 of 242) | Fail, 52.7 % (234 of 495) | Fail, 53.3 % (455 of 974) |
| Earlier post's links: 1 Gbit nodes | Fail, 98.9 % (2 of 182) | Fail, 98.9 % (4 of 366) | Fail, 98.9 % (8 of 739) |
| Loss-free, 100/100 | Pass, 99.1 % (3 of 329) | Pass, 99.1 % (6 of 655) | Pass, 99.2 % (11 of 1,302) |
| Loss-free, 1,000/50 | Fail, 97.0 % (10 of 329) | Fail, 96.8 % (21 of 654) | Fail, 96.2 % (50 of 1,302) |
| 400 signatures, earlier post's links: full nodes | Fail, 98.8 % (1 of 86) | Not run | Fail, 98.5 % (5 of 330) |
| 400 signatures, earlier post's links: attesters | Pass, 99.2 % (2 of 242) | Not run | Pass, 99.1 % (9 of 970) |

*The class's nodes complete at 8.0 s in the run's worst slot, with the incomplete nodes in brackets. One run per cell, seed 1, slots 2–19; the 2,048-node run at 1,600 on the earlier post's links covers slots 2–14.*

- **Three sizes, the same verdicts.** From 512 to 2,048 nodes every class passes or fails alike. The 1 Gbit nodes are at 98.9 % at all three sizes, one node short of the bar each time.
- **Small classes are noisy.** On 512 nodes the full nodes are a class of 86, so each node is more than a point. Their 19.8 % is 3 to 5 nodes away from the 23.3 % and 25.8 % of the larger networks.
- **On 512 nodes, 100/100 passes with no node to spare,** as on 1,024: 3 of 329 incomplete, where the bar allows 3. An EIP-7870 node there hands TCP about 35 % of its uplink over the 4 s and 77 % in the first second, and downloads 43 % and 63 % of its downlink.
- **Fewer, larger messages.** A slot's 1,600 signatures travel in 193 messages on 512 nodes, 211 on 1,024 and 302 on 2,048, because a smaller network has fewer publishers and each bundles more.
- **1,000/50 fails alike at every size.** The worst slot is the first one counted each time, and 99.1, 98.9 and 99.0 % of node-slots are complete. The 1 Gbit nodes pass at all three sizes.

The rest of this section compares 1,024 with 2,048 nodes, link by link.

The study was repeated on a network half the size, with today's gossipsub. Only the node count changes: the slots, the 1,600 signatures per subnet per slot, the lines and the pass rule stay as above, so each run has a 2,048-node counterpart. The network has 366 nodes on 1 Gbit and 658 EIP-7870 nodes: 295 fiber-grade, 224 cable-grade and 139 DSL-grade, of which 152 have a slow CPU. A slot's signatures travel in about 211 messages instead of 302, because each publisher bundles more of them.

| Access lines and link | 2,048 nodes | 1,024 nodes |
| --- | --- | --- |
| Loss-free, 1,000/100 | Pass, 99.7 % (4 of 1,302) | Pass, 99.7 % (2 of 655) |
| Loss-free, 1,000/75 | Pass, 99.4 % (8 of 1,302) | Pass, 99.5 % (3 of 653) |
| Loss-free, 100/100 | Pass, 99.2 % (11 of 1,302) | Pass, 99.1 % (6 of 655) |
| Loss-free, 100/100, seed 2 | Pass, 99.4 % (8 of 1,319) | Pass, 99.4 % (4 of 656) |
| Loss-free, 100/100 at 2 ms | Pass, 99.6 % (5 of 1,302) | Pass, 99.8 % (1 of 653) |
| Loss-free, 1,000/50 | Fail, 96.2 % (50 of 1,302) | Fail, 96.8 % (21 of 654) |
| Loss-free, 50/100 | Fail, 77.8 % (289 of 1,303) | Fail, 81.0 % (124 of 654) |
| A fifth of the loss, 1,000/200 | Fail, 95.2 % (63 of 1,301) | Fail, 96.5 % (23 of 654) |
| Usual loss, 1,000/200 | Fail, 77.9 % (288 of 1,302) | Fail, 83.8 % (106 of 655) |
| Usual loss, 1,000/100 | Fail, 78.8 % (275 of 1,299) | Fail, 80.6 % (127 of 655) |
| Usual loss, 50/15 and 50/25 | Fail, 23 % and 53 % | Fail, 26 % and 53 % |
| Same, 80 % of nodes on 1 Gbit | Fail, 23 % and 53 % | Fail, 22 % and 48 % |

EIP-7870 nodes complete at 8.0 s in each run's worst slot, with the incomplete nodes in brackets. One run per cell, slots 2–19, seed 1 unless the row says otherwise. 2 ms is the time to verify a signature, five times the modelled 0.4 ms. 50/15 and 50/25 are the EIP-7870 links of the earlier post. Of its two 2,048-node runs, the one with 36 % of nodes on 1 Gbit was analysed over slots 2–14. Sources: the `pq1600-S1024x20-…` and `pq1600-Q1024x20-…` counterparts of the files above (see Runs).

- **Every run agrees.** The same links pass and the same links fail, by similar margins.
- **100/100 passes with no node to spare.** With 655 EIP-7870 nodes online the bar allows 6 incomplete nodes in a slot, and the worst slot with seed 1 has 6. With seed 2 it has 4 of 656.
- **A node carries the same load.** At 100/100 an EIP-7870 node hands TCP 34 % of its uplink over the 4 s and 75 % in the first second, and it downloads 42 % and 62 % of its downlink. On 2,048 nodes these are 33, 71, 41 and 60 %. It receives each message 5.7 times, against 5.5, and the simulated node holds 86 MiB of memory, against 89.
- **Data-centre nodes pass in the ten runs that test a link**, with a worst slot of 99.5 %. With the earlier post's links they miss the bar narrowly, at 98.9 %, as on 2,048 nodes. With 80 % of nodes on 1 Gbit they pass on both networks, at 99.5 % and 99.8 %.
- **With a fifth of the loss, the lines at 0.01 % are one node short.** Fiber-grade nodes have 3 of 293 incomplete in one slot, where the bar allows 2, and pass in the other 17 slots. On 2,048 nodes their worst slot was 99.3 %. Cable-grade nodes at 0.02 % reach 98.2 % and DSL-grade nodes at 0.05 % reach 85.5 %.
- **With loss, the smaller network completes a few points more:** 83.8 % against 77.9 % at 1,000/200 on the usual lines. A likely reason, not tested: a slot's signatures come in 211 messages instead of 302, so a lossy line has fewer to miss.
- **Slow CPUs finish at the same time.** At 2 ms per signature, the nodes that need 6 ms get their last signature at 6.9 s on both networks (99th percentile), and on 1,024 nodes all of them are complete in every slot.

## Runs

The 2,048-node study has eleven runs of 20 slots, on the network of the earlier post, at about 2 hours each. One of them, 1,000/400 on the usual lines, was stopped after 18 minutes because 100 and 200 already agreed. Two diagnostic runs used 512 nodes × 8 slots. Three runs of 512 nodes × 20 slots, on the earlier post's links and at 100/100 and 1,000/50 on loss-free lines, are part of the node-count comparison, with the earlier post's 512-node run at 400 signatures. The 1,024-node study has twelve runs of 20 slots, at about 60 to 75 minutes each: the ten completed runs again, and the earlier post's two runs with EIP-7870 links.

The runs with disciplined IWANT and batch publishing are nine more of 2,048 nodes × 20 slots, at 1.7 to 1.9 hours each: the six links of that section's table, 1,000/50 and 1,000/100 without batching attestations, and the control run at 1,000/100. They are part of a study of sixteen runs, whose other seven are in the earlier post.

They ran one at a time on p2psims, a shared server with 96 CPUs and 503 GiB: the 2,048-node runs on 23 November 2026 between 01:54 and 21:45 CET, the 1,024-node runs on 24 November between 01:20 and 14:06 CET, and the runs with the two changes between 24 November 20:01 and 26 November 00:50 CET. The machine's usual rules applied: at most 256 GB of RAM, CPUs 48–95 at nice 19, and half of that budget while another user is active. Memory peaked at 184 to 227 GiB in the 2,048-node runs, under the 235 GiB at which the watchdog stops a run, and at 88 to 120 GiB in the 1,024-node runs. The three 512-node runs of the node-count comparison ran on 26 and 27 November. Two of them started on half the budget while another user's jobs were running, although the machine's rules pause the queue then; the [study that ran them](../research/pq-gasper/gossipsub/results/pq-gasper-which-nodes.md#runs-budget-and-files) lists them. The budget changes how long a run takes, not its result.

Each run's analysis is a set of files named `<script>-<RUN>.txt`, where a run is `S<nodes>x20-h<down>x<up>[-al0|-al02][-v2000]-s<seed>`: `al0` is no access loss, `al02` a fifth of it, and `v2000` verification at 2 ms. The files of every run are in [`p2psims/analysis/out/`](../research/pq-gasper/gossipsub/p2psims/analysis/out/), in the gossipsub study's folder. [`runs/queue-specs.txt`](../research/pq-gasper/gossipsub/p2psims/runs/queue-specs.txt) lists each 2,048-node run of this study with its flags, and each 1,024-node run uses the flags of its counterpart. The study's two reports have every table, for [2,048 nodes](../research/pq-gasper/gossipsub/results/pq-gasper-subnet-specs.md) and for [1,024 nodes](../research/pq-gasper/gossipsub/results/pq-gasper-subnet-specs-1024.md). [`charts/generate_charts.py`](charts/generate_charts.py) draws the chart.

The runs with the two changes are named `…-bpdi-s1` (disciplined IWANT; batch publishing is on but no attestation gets batched), `…-bpdi-hold-s1` (disciplined IWANT and batching attestations) and `…-di-hold-s1` (the control run). [`runs/queue-batchiwant.txt`](../research/pq-gasper/gossipsub/p2psims/runs/queue-batchiwant.txt) lists them with their flags, and [their report](../research/pq-gasper/gossipsub/results/pq-gasper-batch-iwant.md) has every table and the implementation.

Not run:

- 100/75, which would say whether 75 of upload is enough behind a 100 Mbit/s downlink.
- With the two changes: 100/50 for every EIP-7870 node, the local block builder's link; an upload between 25 and 50; 1,000/200 with the usual loss; a second seed for any link; and other timeouts for disciplined IWANT.
- A download between 50 and 100.
- A third seed at 100/100, and a second seed for the other links.
- A network with fewer nodes on 1 Gbit and one link for the others. The [third post](pq-gasper-which-nodes.md#what-if-bandwidth-scales-with-the-validators-a-node-hosts) has 197 such nodes instead of 742, with links that scale with a node's validators.

## Risks

- **Real lossy lines may do better than the model.** The loss rates are estimates, each packet is dropped independently, and the simulated TCP repairs losses more slowly than Linux. Earliest signal: a node measured on a real cable or DSL line, or a testnet.
- **The download limit comes from the simulator's queue.** CoDel with a 10 ms target drops from the burst, and a deeper plain buffer would delay it. Earliest signal: the same measurement on a 50 Mbit/s line.
- **100/100 is close to the bar.** On 2,048 nodes it passes by two nodes with one seed and by five with the other, and on 1,024 nodes by none and by two. DSL-grade nodes alone sit at the bar. Another seed could miss by a node or two in one slot. The runs at 50 and 75 have one seed each.
- **The results with the two changes have one seed per link.** 1,000/50 passed in two runs that share a seed, and the 0.02 % loss limit rests on one run at 1,000/200. In the earlier post, a second seed at 400 signatures agreed with the first.
- **Disciplined IWANT is not settled.** Its timeouts were tuned for another load, they make full uplinks worse in the earlier post's 1,600 run, and its security implications are still being investigated. Earliest signal: a run with other timeouts, and the outcome of that investigation.
- **The result assumes that 36 % of nodes are on 1 Gbit.** They send about half of the traffic. With fewer of them, each EIP-7870 node forwards more. No run here tests this. In the [third post's network](pq-gasper-which-nodes.md#what-if-bandwidth-scales-with-the-validators-a-node-hosts), with 10 % of nodes on 1 Gbit and the two changes, nodes at 100/50 are three short of the bar on loss-free lines, where 1,000/50 passes here. That network differs in more than the 1 Gbit share.

## Out of scope

- A node that joins several subnets. The load adds up per subnet joined.
- Aggregation, and the traffic after 8.0 s.
- Nodes with more than 8 validators on less than 1 Gbit. They stay on 1 Gbit in every run here, as in the earlier post. In the [third post](pq-gasper-which-nodes.md#what-if-bandwidth-scales-with-the-validators-a-node-hosts), nodes with 9 to 39 validators have 225 to 975 Mbit/s of upload and do as on 1 Gbit.
