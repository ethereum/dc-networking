---
title: Can PQ Gasper run on gossipsub?
status: draft
date: 2026-11-26
provenance: agent
---

# Can PQ Gasper run on gossipsub?

*Draft, 2026-11-26. Updated with runs that add disciplined IWANT and batch publishing. Written by an agent for Yann, who set the questions and has not reviewed it line by line.*

**Not at 1,600 signatures per subnet, with or without two gossipsub changes.** With 800k validators, PQ Gasper sends 25,000 signatures per slot, about 1,600 in each of 16 subnets. We simulated one such subnet in Shadow on 2,048 nodes, with EIP-7870 bandwidth, packet loss and churn. In the worst slot, only 23 % of EIP-7870 full nodes (50/15 Mbit/s) and 53 % of EIP-7870 attesters (50/25 Mbit/s) had every signature 4 s after publishing began. Gossipsub as clients run it today delivered to every class up to 300 signatures per subnet per slot; beyond that, forwarding fills EIP-7870 uplinks. With disciplined IWANT and batch publishing, two changes that leave the wire protocol alone, full nodes keep up with 400 and attesters with 600. At 1,600 the two classes are then at 15 % and 63 %.

## Gasper is the easier change, if gossipsub can carry it

Ethlabs calls PQ Gasper versus PQ decoupled consensus "the biggest open question" for [pqai27](https://ethlabs.org/writings/pqai27.html): Gasper is "plausibly the easier change", but "it is less clear how many compromises that takes". [Potuz](https://www.potuz.net/posts/pq/) wants PQ Gasper first and names the test: "We need POCs on the CL right now to see whether gossipsub is even viable". If Gasper needs new slot or epoch parameters, he would rather move to decoupled consensus.

## How many signatures per slot can EIP-7870 nodes carry?

**About 300 per subnet today, and 400 to 600 with the two changes of the next section. One Gasper subnet has 1,600, three to four times as many.**

![Bar chart of signatures per subnet per slot, against the 1,600 of one PQ Gasper subnet, for gossipsub today and with the two changes. EIP-7870 full nodes (50/15 Mbit/s, 330 nodes): passed 300 and failed 400 today; passed 400 and failed 600 with the changes. EIP-7870 attesters (50/25 Mbit/s, 976 nodes): passed 400 and failed 600 today; passed 600 and failed 800 with the changes. 1 Gbit nodes (742): passed 800 and failed 1,600 today; passed 1,600 with the changes.](charts/single-subnet.svg)

*Passed: at least 99 % of the class's nodes held every signature 8 s into the slot, in every slot. One run per load, and two seeds at 400. Today's attesters passed 400 with one seed and failed with the other. The 1 Gbit nodes' two results at 1,600 are one node apart. The setup is at the end.*

| Signatures per subnet per slot | Full nodes, today | Full nodes, with the changes | Attesters, today | Attesters, with the changes |
| --- | --- | --- | --- | --- |
| 300 | Pass, 99.1 % | Not run | Pass, 99.7 % | Not run |
| 400 | Fail, 98.5 % | **Pass, 99.4 %** | Pass, 99.1 % | Pass, 99.7 % |
| 400, seed 2 | Fail, 98.5 % | **Pass, 99.4 %** | Fail, 98.8 % | **Pass, 99.8 %** |
| 600 | Fail, 90.3 % | Fail, 97.6 % | Fail, 95.5 % | **Pass, 99.3 %** |
| 800 | Fail, 77.9 % | Fail, 90.0 % | Fail, 90.8 % | Fail, 98.3 % |
| 1,600 | Fail, 23.3 % | Fail, 15.2 % | Fail, 53.3 % | Fail, 62.9 % |

*The class's nodes that held every signature 8 s into the slot, in the run's worst slot. The 1,600 runs cover slots 2–14, the others slots 2–19. With the changes, the runs at 400 to 800 batch a node's attestations, and the 1,600 run has disciplined IWANT only (see the next section).*

## Do disciplined IWANT and batch publishing change the answer?

**They raise what EIP-7870 nodes can carry by a third to a half, and 1,600 still fails. Disciplined IWANT does the work; batch publishing finds few attestations to batch.**

Both come from Anton Nashatyrev's jvm-libp2p branch [`pq-gasper`](https://github.com/Nashatyrev/jvm-libp2p/tree/pq-gasper), and both change only what a node does, not what it sends on the wire.

- **Disciplined IWANT.** When peers announce a message the node has not seen, it asks one of them for it, not all of them. It asks the next announcer after 200 ms without a delivery. A peer that has not delivered after 400 ms is ignored for 30 s. The timeouts are Anton's, and here every node runs the policy.
- **Batch publishing**, from the ethresear.ch post [Improving DAS performance with gossipsub batch publishing](https://ethresear.ch/t/improving-das-performance-with-gossipsub-batch-publishing/21713). A node that publishes several messages at once sends one copy of each before it sends any second copy. For attestations, a node holds its bundles until its last signature of the slot is ready and publishes them as one batch.
- **Disciplined IWANT is what helps.** At 600 and 800 signatures, EIP-7870 nodes miss about a third as many signatures at 8 s as today (full nodes at 800: 0.42 % against 1.30 %). At 400 they send a third fewer IWANT requests, and the last signature arrives 0.3 to 0.5 s earlier at the 99th percentile.
- **It hurts where uplinks are already full.** At 1,600, full nodes miss 15.0 % of signatures against 12.8 % today. When signatures go out, a full node is ignoring 30 % of its peers, against 7 % at 400, and half of its attempts to fetch a message end without it. A likely cause: on a full uplink an honest answer often takes longer than 400 ms. No run tested other timeouts.
- **Batch publishing reaches few attestations.** A node needs more than 16 signatures in a slot to have two bundles. Only 1 Gbit nodes do: they hold 5.6 % of a slot's messages at 400 and 22 % at 1,600. At 400, the run with attestation batching and the run without it are a node apart, and a control run on another link gave the same result with and without the round-robin order.
- **Security:** [Anton's write-up](https://github.com/Nashatyrev/jvm-libp2p/blob/e7b69b840addf76b19b361988744754ea919588c/dc-slot-traffic-snappy.md) says disciplined IWANT "has security implications, since a node now depends on fewer announcers for each message it pulls", and that these are being investigated separately. In [his withholding-attack runs](https://github.com/Nashatyrev/jvm-libp2p/blob/e7b69b840addf76b19b361988744754ea919588c/pq-gasper-mesh-degree.md) with the policy on and a mesh degree of 8, honest nodes received 100 % of votes with 50 % attackers and 98.7 % with 80 %. No attack was simulated here.

## Why do EIP-7870 nodes fail?

**Forwarding fills their uplink: a class fails once it takes about half of it.**

![Line chart of mean upload 4–8 s into the slot, as a share of the uplink, against signatures per subnet per slot, for gossipsub today. EIP-7870 full nodes (50/15 Mbit/s): 34, 46, 56, 72, 84 and 115 % at 200, 300, 400, 600, 800 and 1,600 signatures; they passed up to 300. EIP-7870 attesters (50/25 Mbit/s): 23, 31, 39, 50, 59 and 85 %; they passed up to 400.](charts/uplink.svg)

*Gossipsub as clients run it today. The changes lower these shares by 2 to 4 points and let nodes pass at slightly higher ones: full nodes pass at 54 % (400 signatures) and fail at 69 % (600), and attesters pass at 47 % (600) and fail at 57 % (800).*

The numbers below are for gossipsub today.

- Every node in a subnet's mesh forwards each signature to its mesh peers. At 1,600, an EIP-7870 full node hands TCP 115 % of its uplink over 4–8 s on average, and 171 % at the busiest node. An EIP-7870 attester hands it 85 %, and 140 %. Downloads average 41 % and 50 % of the link.
- With the uplink full, the node's ACKs and IWANT requests queue behind its forwards. Paths into it see 16 to 31 times as many TCP timeouts as paths into an EIP-7870 node that doesn't forward, and peers drop forwards that wait more than 1 s.
- In a diagnostic run where 30 % of nodes never forward (512 nodes at 1,600), EIP-7870 nodes that don't forward miss 3 to 8 times fewer signatures: 2.2 % against 17.3 % for full nodes, and 2.0 % against 6.6 % for attesters.

## Does any single setting rescue 1,600?

**No. Each of these was tested on its own.**

- **Disciplined IWANT and batch publishing:** full nodes fall from 23 % to 15 % complete in the worst slot, and attesters rise from 53 % to 63 %.
- **More 1 Gbit nodes:** with 80 % of nodes on 1 Gbit, the EIP-7870 nodes' worst slots stay at 23 % and 53 %, though they miss about 40 % fewer signatures.
- **Smaller signatures:** 800 signatures of 2.4 kB, the same bytes as 1,600 of Potuz's 1.2 kB option, fail both EIP-7870 classes (78 % and 91 % complete in the worst slot). The 1.2 kB option also sends more messages, so it would fail by slightly more.
- **A cleaner network:** without packet loss, churn, NAT and slow CPUs, or without TCP slow start after idle, EIP-7870 full nodes pass at 400, only just.
- **Running today's BLS attestations alongside** turns the pass at 300 into a fail, by one node.

## What would PQ Gasper on gossipsub need?

**Fewer signatures per subnet, or EIP-7870 nodes that don't forward them, or another consensus design.**

- **About 400 signatures per subnet per slot with the two changes, and 300 without.** At 25,000 per slot, 400 is about 60 subnets, four times leanVM's 16, so four times as many aggregates to merge; 300 is about 80. If EIP-7870 nodes keep joining two backbone subnets as today, the budget per subnet nearly halves. With 16 subnets, 400 means consolidating to about 200k validators, and 300 to about 150k.
- **Or EIP-7870 nodes outside the subnet meshes.** They would publish their own signatures without forwarding others', and fast nodes would carry the subnets and aggregate. A run of exactly this passes: with the 1,306 EIP-7870 nodes only publishing, the 742 nodes on 1 Gbit hold every signature in time (99.5 % in the worst slot), and every signature of an EIP-7870 node reaches them ([third post](pq-gasper-which-nodes.md#what-if-eip-7870-nodes-only-publish-and-only-1-gbit-nodes-gossip)). How many fast nodes mainnet has, and how many subnets each could carry, is untested.
- **Or decoupled consensus.** Only a 512-member committee votes on the chain's critical path. Finality votes still come from the full validator set, in 4 s units sized like today's attestation slot ([dc-networking](https://github.com/ethereum/dc-networking)), so the same per-subnet limit applies, though a late vote only delays finality.

## Caveats

- One seed per load, except 400, where two seeds agree with the changes. The passes are close to the bar: today's at 300 and 400 have no node to spare, and with the changes full nodes pass 400 with 2 nodes incomplete of 3 allowed and attesters pass 600 with 7 of 9.
- The timeouts of disciplined IWANT were tuned for another load and not varied here, and its security implications are open (see above).
- With the changes, the runs at 600 and 800 have no counterpart without attestation batching, and the 1,600 run has none with it.
- 2,048 nodes is the largest network that fits the simulation machine, and the 1,600 run stopped after slot 14 at its memory limit. Mainnet has several times more nodes; 512 and 1,024 nodes gave the same verdicts as 2,048 at 1,600 signatures, and 512 nodes at 400 ([second post](pq-gasper-subnet-specs.md#does-the-number-of-nodes-change-the-results)).
- Each node joins one subnet, and aggregation is not simulated. leanVM aggregates 1,400 signatures in 0.4–1.6 s and merges 16 aggregates in another 0.4–1.7 s on 8- to 32-core machines.
- The 1 Gbit share, 36 % of nodes, is an assumption.
- [Barnabé Monnot's aggregation model](https://github.com/barnabemonnot/pq-aggregation-model) assumes 2 copies of each signature per node; our earlier runs measured 4 to 5.

## Setup

- **Nodes:** 2,048, all in the one subnet, each with the validator count of a node from a mainnet crawl. Nodes with more than 8 validators, and a fifth of the rest, are on 1 Gbit (742). The others are the EIP-7870 nodes, on the links [EIP-7870](https://eips.ethereum.org/EIPS/eip-7870) recommends: attesters, which have validators, at 50/25 Mbit/s (976) and full nodes, which have none, at 50/15 (330). The 1 Gbit nodes hold 97.5 % of the validators; [Where are the validators in the simulated network?](pq-gasper-simulated-network.md) has the distribution.
- **Signatures:** each slot draws 1,600 signers (200 to 800 in the load runs), weighted by validators, so 98 % of signatures come from 1 Gbit nodes. A signature is 2,404 B (leanXMSS). Each node bundles its own into messages of up to 16 and publishes them 4.0–4.5 s into the slot: at 1,600, that is 302 messages and 3.84 MB per slot.
- **Deadline:** every node needs every signature 8.0 s into the slot, when aggregation starts. A class passes when at least 99 % of its nodes have them all, in every slot from slot 2.
- **The two changes:** runs "with the changes" add disciplined IWANT on every node and batch publishing. A node's bundles are ready at different moments, so batch publishing has nothing to batch unless the node holds them until the last one. All runs except the 1,600 run do that, which delays the average signature by 18 ms at 400 and 42 ms at 800. In the 1,600 run no attestation is batched, so it tests disciplined IWANT alone.
- **Gossipsub:** rust-libp2p 0.49.5 with IDONTWANT. Each node runs one client's peer target, mesh degree and peer scoring, in mainnet's client mix: Lighthouse (53 %, 200 peers, D = 5), Prysm (21 %, 70 peers), and Nimbus, Teku, Lodestar and others (D = 8). The signature topic is scored as one of 16 subnets.
- **Network:** latencies between 12 cities from measured pings; fiber, cable and DSL access with jitter and 0.05–0.25 % packet loss; 30 % of EIP-7870 nodes behind NAT; connections that last 30 minutes on average, and nodes that restart, leave and join. Verifying a signature takes 400 µs, three times as long on a fifth of EIP-7870 nodes. The perturbations are [calibrated](../research/pq-gasper/gossipsub/results/realism-calibration.md) against mainnet's block and attestation arrival times.
- **TCP:** Linux 6.12's CUBIC with HyStart, its RTT estimate and timeouts, and slow start after idle.
- **Other traffic:** blocks, data columns, aggregates and sync-committee messages at mainnet rates; no BLS attestations, which PQ Gasper replaces.

## How the simulations were run

- **Simulator:** [Shadow](https://shadow.github.io/) 3.3.0 runs each node's real binary as a Linux process, and emulates the network and TCP under it in simulated time. [Three patches](../research/pq-gasper/gossipsub/sim/README.md): two Shadow bugs (upload limits were ignored, and writes over 64 KiB could stall a connection), per-packet jitter, and TCP that follows Linux 6.12.
- **Node:** `wbsim`, a rust-libp2p node (TCP, noise, yamux) on gossipsub 0.49.5 that scores peers as each client does. Two gossipsub patches allocate send queues on demand (same limits, less memory) and add the clients' IWANT-promise rules. A third adds disciplined IWANT and batch publishing, both off by default; with both off and Shadow's syscall-latency model off, the new binary's logs match the old one's byte for byte on a 64-node test.
- **Runs:** [`sim/gen_config.py`](../research/pq-gasper/gossipsub/sim/gen_config.py) and [`sim/perturb.py`](../research/pq-gasper/gossipsub/sim/perturb.py) write each run's Shadow configuration from flags: nodes, links, clients, perturbations and the publishing schedule. A run is 30 s of warm-up and 20 slots of 12 s. There were twelve runs with gossipsub as it is today, all with seed 1: six loads, five single-change levers and one diagnostic. Seven more test the two changes on these links: 400 with and without attestation batching, 600, 800, 1,600, and a pair with seed 2 at 400, one of them today's gossipsub.
- **Machine:** one server with 96 CPUs and 503 GiB. A 2,048-node run used 48 CPUs, 1.3–2.6 hours and up to 235 GiB.
- **Analysis:** every node logs each message it receives and, every 0.5 s, its traffic counters; [`pq1600.py`](../research/pq-gasper/gossipsub/p2psims/analysis/pq1600.py) turns the logs into completeness, latency, upload and dropped sends per class and slot.

```sh
# as run on the machine, whose paths the scripts keep: NAME HOSTS SLOTS THREADS [flags]
bash p2psims/runs/run_pq1600.sh Q2048x20-m1600-s1 2048 20 46
bash p2psims/runs/run_pq1600.sh Q2048x20-m400-s1 2048 20 46 --msgs 400
bash p2psims/runs/run_pq1600.sh Q2048x20-m400-bpdi-hold-s1 2048 20 46 --msgs 400 \
  --iwant disciplined --batch-publish --batch-hold   # with the wbsim built from all three patches
python3 -I p2psims/analysis/pq1600.py Q2048x20-m1600-s1 --per-slot
```

Every run and number is in the [full report](../research/pq-gasper/gossipsub/results/pq-gasper-one-subnet.md), and those with the two changes in [their own report](../research/pq-gasper/gossipsub/results/pq-gasper-batch-iwant.md). [`charts/generate_charts.py`](charts/generate_charts.py) draws the charts.
