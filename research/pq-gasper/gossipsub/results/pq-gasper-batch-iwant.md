---
title: PQ Gasper on one attestation subnet with disciplined IWANT and batch publishing (2,048 hosts, Shadow)
status: final
date: 2026-11-26
provenance: agent
---

# PQ Gasper on one attestation subnet with disciplined IWANT and batch publishing (2,048 hosts, Shadow)

*Final, Nov 26, 2026, 01:14 CET: 16 runs at 2,048 hosts × 20 slots (one stopped at the memory cap) and smoke tests at
64 hosts × 6 slots.*

*Written by an agent on the simulation machine, after Yann asked for runs with disciplined IWANT and batch publishing. Yann has not reviewed it line by line.*

This follows up [pq-gasper-one-subnet.md](pq-gasper-one-subnet.md), the load ladder on EIP-7870 links (50/15 and
50/25 Mbit/s), and [pq-gasper-subnet-specs.md](pq-gasper-subnet-specs.md), the link study. It adds two changes from
Anton Nashatyrev's jvm-libp2p branch `pq-gasper`. Neither changes the wire protocol. Anton's own write-up
(`dc-slot-traffic-snappy.md` on that branch) says disciplined IWANT has security implications that are being
investigated separately, since a node depends on fewer announcers for each message it pulls; no attack was simulated
here:

- **Disciplined IWANT:** a node asks one announcer of a missing message at a time, moves on after 200 ms and parks
  peers that do not deliver.
- **Batch publishing:** a node's simultaneous publishes go out round-robin, so every message has a first copy out
  before any has a second. This is the change in the ethresear.ch post
  [Improving DAS performance with gossipsub batch publishing](https://ethresear.ch/t/improving-das-performance-with-gossipsub-batch-publishing/21713).

The question is how far each change moves the two studies' boundaries.

**Load and requirement.** One PQ Gasper attestation subnet carries 1,600 signatures per subnet per slot (800,000
validators / 32 slots / 16 subnets). The load ladder also runs 400, 600 and 800. Each signature is 2,404 B, bundled up to
16 per publisher, and published 4.0–4.5 s into the slot. Every node subscribes, and every node of every class must hold
all of the slot's signatures at 8.0 s. Hosts not in a data centre are called EIP-7870 nodes, as in the
earlier reports. As before, the 1 Gbit hosts are those with more than 8 validators plus 20 % of the rest.

**Pass rule** (as before): from slot 2, at least 99 % of a class's online nodes hold every signature at 8.0 s in every
slot, and late first deliveries (first received 8–16 s) do not build up. Signatures missed at 8.0 s are given too.

**The three states compared:**
- **Baseline:** the earlier studies' runs (`bin/cf2`). Each client keeps its own IWANT behaviour, and every publish goes
  out on its own.
- **IWANT+BP:** disciplined IWANT for every node, plus batch publish for publishes due at the same millisecond
  (`bin/cf3` with `--iwant disciplined --batch-publish`). Those publishes are the proposer's 128 data columns and a few
  aggregates. A node's PQ bundles become ready at different milliseconds, so this state batched no PQ message: for the
  PQ topic it is disciplined IWANT alone.
- **IWANT+BP+hold:** attestation batching, as Yann asked for it. On top of IWANT+BP, each publisher holds its bundles of
  the slot until its last signature of the slot is ready, then publishes them in one batch (`--batch-hold`). The
  earlier bundles leave later, and that delay is part of the result.

## Result

Each cell gives the verdict, the worst slot (share of the class's online nodes complete at 8.0 s, with incomplete of
online), and the signatures missed at 8.0 s.

| Configuration (every node needs all signatures at 8.0 s) | EIP-7870 class | Baseline (cf2) | IWANT+BP | IWANT+BP+hold |
|---|---|---|---|---|
| 400 signatures, EIP-7870 50/15 and 50/25, usual access loss | 50/15 | fail: 98.48 % (5 of 330); 0.046 % | **pass**: 99.70 % (1 of 329); 0.021 % | **pass**: 99.39 % (2 of 330); 0.021 % |
|  | 50/25 | **pass**: 99.07 % (9 of 970); 0.025 % | **pass**: 99.79 % (2 of 974); 0.009 % | **pass**: 99.69 % (3 of 973); 0.019 % |
| 400 signatures, seed 2 | 50/15 | fail: 98.46 % (5 of 325); 0.085 % | not run | **pass**: 99.39 % (2 of 327); 0.031 % |
|  | 50/25 | fail: 98.79 % (12 of 992); 0.049 % | not run | **pass**: 99.80 % (2 of 990); 0.005 % |
| 600 signatures, 50/15 and 50/25, usual access loss | 50/15 | fail: 90.30 % (32 of 330); 0.400 % | not run | fail: 97.58 % (8 of 330); 0.114 % |
|  | 50/25 | fail: 95.48 % (44 of 974); 0.187 % | not run | **pass**: 99.28 % (7 of 972); 0.057 % |
| 800 signatures, 50/15 and 50/25, usual access loss | 50/15 | fail: 77.88 % (73 of 330); 1.295 % | not run | fail: 89.97 % (33 of 329); 0.421 % |
|  | 50/25 | fail: 90.75 % (90 of 973); 0.579 % | not run | fail: 98.25 % (17 of 973); 0.181 % |
| 1,600 signatures, 50/15 and 50/25, usual access loss (slots 2–14) | 50/15 | fail: 23.33 % (253 of 330); 12.772 % | fail: 15.15 % (280 of 330); 15.009 % | not run |
|  | 50/25 | fail: 53.29 % (455 of 974); 4.090 % | fail: 62.86 % (361 of 972); 3.149 % | not run |
| 1,600 signatures, every EIP-7870 node on 1000/100, usual access loss | 1000/100 | fail: 78.83 % (275 of 1,299); 1.595 % | fail: 92.02 % (104 of 1,303); 0.942 % | fail: 91.02 % (117 of 1,303); 1.191 % |
| 1,600, 1000/200, a fifth of the access loss | 1000/200 | fail: 95.16 % (63 of 1,301); 0.153 % | not run | **pass**: 99.39 % (8 of 1,302); 0.039 % |
| 1,600, 1000/50, access loss off | 1000/50 | fail: 96.16 % (50 of 1,302); 0.040 % | **pass**: 99.69 % (4 of 1,299); 0.004 % | **pass**: 99.77 % (3 of 1,302); 0.008 % |
| 1,600, 1000/25, access loss off | 1000/25 | not run | not run | fail: 81.41 % (242 of 1,302); 0.772 % |
| 1,600, 100/100, access loss off | 100/100 | **pass**: 99.16 % (11 of 1,302); 0.013 % | not run | **pass**: 99.77 % (3 of 1,302); 0.007 % |
| 1,600, 50/100, access loss off | 50/100 | fail: 77.82 % (289 of 1,303); 0.283 % | not run | fail: 97.70 % (30 of 1,304); 0.077 % |

1 Gbit nodes pass in every run except the 1,600-signature baseline (98.92 %, 8 of 739; 99.05 % with IWANT+BP).

- **Disciplined IWANT lowers the EIP-7870 nodes' misses in every configuration but one, and four failing configurations
  now pass:**
  - 400 signatures: 50/15 on both seeds, and 50/25 on seed 2 (its baseline passed on seed 1 and failed on seed 2);
  - 600 on 50/25 (with the hold; 7 incomplete of the 9 allowed);
  - 1000/50 without access loss;
  - 1000/200 at a fifth of the access loss.

  Signatures missed at 8.0 s fall to between a tenth and four fifths of the baseline's, and to a third or less at 600,
  800, 1000/200, 1000/50 and 50/100. 100/100 already passed and now passes by a wider margin; its DSL, fiber and
  slow-CPU subgroups, which failed before, now pass too.
- **Still failing:**
  - 50/15 at 600 signatures (97.6 %) and both EIP-7870 classes at 800 (90.0 and 98.3 %);
  - 50/15 and 50/25 at 1,600 signatures (15 and 63 %, without the hold);
  - 1000/100 with the usual access loss (92.0 % without the hold, 91.0 % with it; DSL hosts 70 and 67 %);
  - 50/100 without access loss (97.7 %);
  - 1000/25 without access loss (81.4 %, uplink saturated).
- **Boundaries in Yann's configuration (IWANT+BP+hold), 1,600 signatures:**
  - Upload at 1,000 down, access loss off: between 25 and 50 Mbit/s (before: between 50 and 75).
  - Download at 100 up, access loss off: still between 50 and 100 Mbit/s, but 50/100 is much closer: 30 incomplete in
    the worst slot against 13 allowed (before, 289).
  - Access loss: with a fifth of the modelled loss, 1000/200 now passes (its DSL hosts still fail). With the full
    modelled loss, 1000/100 still fails; 1000/200 was not rerun at full loss.
  - On the EIP-7870 links themselves: both classes pass at 400 signatures on both seeds, and 50/25 passes at 600 (one
    seed, near the bar). Before, both passed at 300, and 50/25 passed at 400 on seed 1 but not on seed 2.
- **Disciplined IWANT hurts where uplinks are saturated.** At 1,600 signatures on 50/15 and 50/25 (slots 2–14), 50/15
  misses 15.0 % of signatures at 8.0 s against 12.8 % (DSL hosts: 21.9 against 15.1 %), while 50/25 improves (3.1
  against 4.1 %). The pull counters for a 50/15 node:
  - at 4.0 s, 30 % of its peers are parked (mean 50, p90 81, of about 165);
  - about two thirds of its asks break at 400 ms;
  - half its pulls end without the message;
  - it ignores 5,700 offers from parked peers per slot.

  This fits the reading that on full uplinks the ask waits behind the asker's own forwards and the answer (a bundle of
  up to 38 kB) behind the answering peer's, so an honest answer often takes longer than 400 ms. The 30 s park then
  removes a good peer for two and a half slots. No run without parking tested this.
- **Batch publish does nothing measurable for the attestations; for the columns it helps a slow proposer.**
  - Without the hold, it batched no PQ message: a node's bundles are never ready in the same millisecond. It batched the
    proposer's 128 columns (every proposer was a 1 Gbit node) and 2 % of the aggregates.
  - With the hold, a fifth of the messages at 1,600 signatures (4–6 % at 400) go out in batches, all from 1 Gbit
    publishers: no EIP-7870 node has more than one bundle in a slot. The control run without batch publish gives the
    same PQ result as the run with it, so the round-robin order adds nothing measurable for the attestations.
  - For the columns it saves tens of milliseconds in most slots: in the cleanest pair (1000/100 with the hold, with and
    without batch publish), nodes held all their custody columns 31–48 ms earlier at the median. On seed 2 it removed a
    slow proposer's tail. In the four slots of a Prysm node with 70 peers in Seoul, the last column's first copy arrived
    0.43–0.52 s after publish instead of 0.9–1.6 s, and nodes held all their custody columns at p99 after 0.9–1.0 s
    instead of 1.4–1.7 s.
- **The hold costs a little where it acts.**
  - It delays the average signature by 84 ms at 1,600 signatures (9–18 ms at 400, depending on the seed).
  - The held bundles miss clearly more than without the hold (1000/100: 1.43 against 0.97 % of their messages; 1000/50:
    0.010 against 0.004 %), while single bundles miss less or about the same.
  - Net, at 1000/100 the signatures missed rise from 0.94 to 1.19 %. At 400 and 1000/50 the verdicts do not change.
  - The first second gets lighter for forwarders, not harder as expected: EIP-7870 upload over 4–5 s falls (1000/100:
    40 against 46 % of the uplink; 400 signatures on 50/15: 129 against 132 %), presumably because part of the burst
    moves later.
- **1 Gbit nodes miss more on lossy access lines**, though still few. At 1000/100 with the usual loss, disciplined IWANT
  doubles their signatures missed (0.007 to 0.015 %) and the hold triples them again (0.050 %), four fifths of them on
  held bundles; at 1000/200 with a fifth of the loss, 0.013 against 0.001 %. Without access loss they miss fewer.

## What was implemented

Every change is off by default. Without the new flags, `gen_config.py` writes byte-identical configurations and
`bin/cf3` behaves as `bin/cf2` (see Validation).

### Disciplined IWANT (`--iwant disciplined`)

Implemented in the patched gossipsub 0.49.5 (`repo/sim/gossipsub-0.49.5-batch-iwant.patch`, on top of the lazy-queue
and sim-scoring patches), after jvm-libp2p commit 9949de48 (`IWantPolicy.DISCIPLINED`):

- For each message id it has not seen, a node keeps the peers that announced it by IHAVE, in the order they did.
- It asks one announcer at a time. 200 ms after an ask without a delivery, it asks the next announcer in offer order.
- A peer that has not delivered 400 ms after it was asked is parked for 30 s: its offers are ignored and it is not
  asked.
- A pull ends when the message arrives from anyone (a late answer is taken), 3 s after the pull started
  (`iwant_followup_time`), or when nobody is left to ask. A later IHAVE starts it again.
- One timer, armed for the earliest deadline, drives the retries. Serving IWANTs is unchanged.

The policy applies to every node, whatever its client. In the baseline, rust-libp2p (Lighthouse) skips an id already
requested until that promise ends after 3 s, and the other clients ask every announcer. Each client's IWANT-promise
scoring (`iwant_promise_mode`, `--client-p3-promises`) applies to the IWANTs the policy sends, so the scoring assumptions
do not change. The four parameters are Anton's defaults. `bin/cf4` exposes them as `--pull-asks`, `--pull-retry-ms`,
`--pull-broken-ms` and `--pull-park-ms`, but no run used it.

Three differences from Anton's code, all accepted by the coordinator:
1. A new announcer is asked at once when the newest outstanding ask for that id is past 200 ms. Anton's code checks the
   pull's retry deadline instead, which its sweep sets to "never" once no offer is left. There, an announcer that
   arrives after that point waits until the pull ends.
2. The sweep first parks every peer whose ask has broken, then picks the next announcers. Anton's sweep does both in
   one pass in map order, so a peer can be asked for one id in the same pass that parks it for another. The sweep here
   also skips offers from disconnected peers and sends all retries to one peer as one IWANT.
3. An id left unasked because the peer's IWANT budget for the heartbeat (`max_ihave_length`) ran out is swept at once.

### Batch publish (`--batch-publish`)

A `publish_batch` sits next to `publish`, after jvm-libp2p commits 4c06c59e (`publishBatch`) and cee7d8cf
(`broadcastOutboundBatch`, round-robin like go-libp2p-pubsub's `RoundRobinMessageIDScheduler`):

- `publish`'s own code chooses each message's recipients, split out as `prepare_publish`: mesh, fanout for topics the
  node does not subscribe to, flood publish and explicit peers.
- Each message's recipient list is shuffled once.
- Copies are queued in rounds: round r holds the r-th recipient of every message that has one, with the messages in a
  fresh random order each round. So each peer's queue leads with the messages it is the first target of, and every
  message has one copy queued before any has two.

wbsim hands every set of two or more of a node's own publishes due at the same slot and millisecond to
`publish_batch`, whatever their kind (columns, aggregates, sync-committee contributions, PQ bundles), and logs a
`pubbatch` event. Publish times do not change.

### Attestation batching (`--batch-hold`)

This is a `gen_config.py` flag. Every bundle of a publisher in a slot is published when that publisher's last signature
of the slot is ready, instead of when the bundle's own last signature is ready.

- Ready times, bundle contents and the number of messages stay the same (checked on the generated schedules at 400 and
  1,600 signatures). Earlier bundles therefore leave later, by at most the 0.5 s publish window.
- With `--batch-publish`, `bin/cf3` hands a publisher's bundles to `publish_batch` as one batch; no new binary was
  needed.
- Under bundles of 16, only publishers with more than 16 signatures in the slot have more than one bundle. All of
  these are 1 Gbit hosts, because an EIP-7870 node has at most 8 validators.

### Counters and analysis

- **Node log:** the periodic counters now include, per topic, pulls started, retries (second and later asks for an id),
  pulls answered by an asked peer, asks broken (no delivery at 400 ms), pulls ended without the message, peers parked,
  and offers ignored from parked peers. Publish batches are logged as `pubbatch` events.
- **`.amp-out/batchiwant.py`** reports these counters per class, plus the peers parked at 4.0 s into each slot, publish
  batches by kind, and column, block and aggregate arrivals.
- **`.amp-out/holdstats.py`** measures what the hold does to a schedule.
- **`.amp-out/holdsplit.py`** splits the misses by how many bundles the publisher has.

### Builds and tests

`bin/cf3/wbsim` (sha256 19ac0a8f…, source `bin/cf3/main.rs`) ran every run here. `bin/cf2` is unchanged (sha256
5d44d2d8…, source `bin/cf2/main.rs`). The new patch applies on gossipsub 0.49.5 with the lazy-queue and sim-scoring
patches, the tree cf2 was built from, and reproduces the tree that built cf3 and cf4.

Five new unit tests in the gossipsub crate cover:
- the round-robin queue order per peer for a batch with unequal recipient lists;
- `publish_batch` keeping `publish`'s recipients;
- for the pulls: one ask at a time, the move to the next announcer at 200 ms, parking at 400 ms, no ask to a parked
  peer, and asking again once the park ends.

All 156 tests pass with and without the metrics feature. Each of seven deliberately wrong versions of the new code fails
at least one new test.

## Validation (64 hosts × 6 slots)

The test network has 9 hosts on 50/15, 33 on 50/25 and 22 on 1 Gbit, with 1,600 signatures per subnet per slot, judged
over slots 2–5.

- **Shadow is deterministic here.** A rerun of the cf2 configuration gave byte-identical node logs on all 64 hosts.
- **`bin/cf3` with both changes off matches `bin/cf2`.** With Shadow's `model_unblocked_syscall_latency` off, the node
  logs were byte-identical on all 64 hosts. With it on, as in every run of these studies, the two binaries diverge like
  a change of seed (0 of 64 logs identical), as the lazy-queue patch did earlier. The first two rows below show how far.
- **The counters show each change acting:**
  - disciplined IWANT cuts IWANT ids per 50/15 node-slot from 722–813 without it to 167–202 with it;
  - batch publish forms 415 batches: 4 are a proposer's 128 columns, 411 are aggregates, and none holds a PQ message;
  - the hold puts 367 of 541 PQ messages into 32 batches (at 64 hosts the large publishers have many more bundles than
    at 2,048).

The cf3 runs (`T6b-*`) used the final cf3 build; `T6-cf2-s1` is the same configuration on cf2.

| Run | Binary and changes | 50/15: mean complete / signatures missed at 8.0 s | 50/25 | 1 Gbit | IWANT ids per node-slot, 50/15 / 50/25 / 1 Gbit | PQ messages in a batch |
|---|---|---|---|---|---|---|
| T6-cf2-s1 | cf2 (baseline) | 22.2 / 9.56 % | 51.9 / 4.94 % | 100.0 / 0.00 % | 780 / 346 / 73 | – |
| T6b-cf3-s1 | cf3, both off | 30.6 / 11.80 % | 50.4 / 5.18 % | 100.0 / 0.00 % | 722 / 351 / 63 | – |
| T6b-cf3di-s1 | cf3, IWANT | 11.1 / 30.47 % | 42.8 / 10.07 % | 100.0 / 0.00 % | 200 / 174 / 36 | – |
| T6b-cf3bp-s1 | cf3, BP | 16.7 / 11.22 % | 58.8 / 4.11 % | 100.0 / 0.00 % | 813 / 337 / 82 | 0 of 541 |
| T6b-cf3bpdi-s1 | cf3, IWANT+BP | 19.4 / 25.46 % | 48.9 / 7.80 % | 100.0 / 0.00 % | 202 / 165 / 47 | 0 of 541 |
| T6b-cf3bpdi-hold-s1 | cf3, IWANT+BP+hold | 13.9 / 26.61 % | 46.6 / 8.63 % | 100.0 / 0.00 % | 167 / 160 / 44 | 367 of 541 |

At 1,600 signatures on 64 hosts, far past the bar, disciplined IWANT made both EIP-7870 classes worse. At 2,048 hosts and
1,600 signatures it made 50/15 worse and 50/25 better.

## Runs

All runs use 2,048 hosts × 20 slots, seed 1 unless named, and the stack and flags of `runs/run_pq1600.sh`, run one at a
time:

- rtt6 Shadow and `bin/cf3/wbsim`;
- the client mix with each client's scoring;
- mainnet validator counts;
- WonderNetwork latencies, packet loss, churn, NAT, verification delay and slow CPUs;
- no BLS attestations.

The list followed the coordinator's order, with these changes as the runs came in:
- **After run 1 improved:** the queue continued with Anton's parameters; the 512-host parameter test was only for a
  regression. Both attribution runs were dropped: batch publish alone because it batched no PQ message, and disciplined
  IWANT alone because in run 1 batch publish moved columns, blocks and aggregates by less than the spread between runs.
  The control run later isolated batch publish.
- **From run 5 on:** at Yann's request, the remaining configurations ran with the hold. The 1,600-signature run on 50/15
  and 50/25 was not repeated with it because of the memory cap.
- **Added runs:**
  - 1000/25 with the hold: run 4 passed at 1000/50, so this is the next harder upload;
  - the control run without batch publish, because the 1000/100 pair differed clearly;
  - 1000/50 with the hold, to check run 4's pass in Yann's configuration.
- **Last:** the seed-2 pair at 400 signatures.

| # | Run | Configuration (1,600 signatures per subnet per slot unless noted; every node needs all at 8.0 s) | Variant | Compared with | Wall, peak PSS |
|---|---|---|---|---|---|
| 1 | `Q2048x20-m400-bpdi-s1` | 400 signatures, EIP-7870 50/15 and 50/25, usual access loss | IWANT+BP | `Q2048x20-m400-s1` | 1.48 h, 148 GiB |
| 2 | `S2048x20-h1000x100-bpdi-s1` | every EIP-7870 node on 1000/100, usual access loss | IWANT+BP | `S2048x20-h1000x100-s1` | 1.87 h, 218 GiB |
| 3 | `Q2048x20-m1600-bpdi-s1` | 1,600 on 50/15 and 50/25, usual access loss | IWANT+BP | `Q2048x20-m1600-s1` | 1.78 h; stopped at the 236 GiB cap at 250 s simulated; analysed over slots 2–14, like its baseline |
| 4 | `S2048x20-h1000x50-al0-bpdi-s1` | 1000/50, access loss off | IWANT+BP | `S2048x20-h1000x50-al0-s1` | 1.76 h, 199 GiB |
| 5 | `Q2048x20-m400-bpdi-hold-s1` | 400 signatures, 50/15 and 50/25 | IWANT+BP+hold | run 1 (and its baseline) | 1.47 h, 147 GiB |
| 6 | `S2048x20-h1000x100-bpdi-hold-s1` | 1000/100, usual access loss | IWANT+BP+hold | run 2 (and its baseline) | 1.88 h, 219 GiB |
| 7 | `S2048x20-h1000x25-al0-bpdi-hold-s1` | 1000/25, access loss off (added) | IWANT+BP+hold | no baseline; 1000/50 as neighbour | 1.79 h, 215 GiB |
| 8 | `S2048x20-h1000x100-di-hold-s1` | 1000/100, usual access loss (control, added) | IWANT+hold, no batch publish | run 6 | 1.88 h, 218 GiB |
| 9 | `Q2048x20-m600-bpdi-hold-s1` | 600 signatures, 50/15 and 50/25 | IWANT+BP+hold | `Q2048x20-m600-s1` | 1.58 h, 164 GiB |
| 10 | `S2048x20-h1000x50-al0-bpdi-hold-s1` | 1000/50, access loss off (added) | IWANT+BP+hold | run 4 and `S2048x20-h1000x50-al0-s1` | 1.74 h, 198 GiB |
| 11 | `S2048x20-h100x100-al0-bpdi-hold-s1` | 100/100, access loss off | IWANT+BP+hold | `S2048x20-h100x100-al0-s1` (and `-s2`) | 1.77 h, 199 GiB |
| 12 | `Q2048x20-m800-bpdi-hold-s1` | 800 signatures, 50/15 and 50/25 | IWANT+BP+hold | `Q2048x20-m800-s1` | 1.67 h, 181 GiB |
| 13 | `S2048x20-h1000x200-al02-bpdi-hold-s1` | 1000/200, a fifth of the access loss | IWANT+BP+hold | `S2048x20-h1000x200-al02-s1` | 1.81 h, 199 GiB |
| 14 | `S2048x20-h50x100-al0-bpdi-hold-s1` | 50/100, access loss off | IWANT+BP+hold | `S2048x20-h50x100-al0-s1` | 1.81 h, 222 GiB |
| 15 | `Q2048x20-m400-bpdi-hold-s2` | 400 signatures, 50/15 and 50/25, seed 2 | IWANT+BP+hold | run 16 | 1.46 h, 146 GiB |
| 16 | `Q2048x20-m400-s2` | 400 signatures, 50/15 and 50/25, seed 2 | baseline (`bin/cf2`) | run 15 | 1.50 h, 148 GiB |

## Results by configuration

In every table, every node of every class must hold all of the slot's signatures at 8.0 s. "Held at 5 / 6 s" is the
mean share of the slot's signatures a node holds then. Upload is the bytes handed to TCP: above 100 %, the node writes
more than its uplink carries and its socket buffers fill.

### Load ladder: EIP-7870 50/15 and 50/25 nodes, usual access loss

| Configuration | Variant | Class (hosts) | Complete at 8.0 s: worst slot (incomplete of online) | Mean complete | Signatures missed at 8.0 / 9.0 s | Last needed signature p50 / p90 / p99 | Late first deliveries per node-slot, first / second half |
|---|---|---|---|---|---|---|---|
| 400 | baseline | 50/15 (330) | 98.48 % (5 of 330), fail | 99.31 % | 0.046 / 0.023 % | 5.35 / 6.06 / 7.40 s | 0.04 / 0.03 |
| 400 | baseline | 50/25 (976) | 99.07 % (9 of 970), **pass** | 99.56 % | 0.025 / 0.009 % | 5.12 / 5.73 / 6.93 s | 0.02 / 0.03 |
| 400 | baseline | 1 Gbit (742) | 100.00 % (0 of 739), **pass** | 100.00 % | 0.000 / 0.000 % | 4.80 / 5.08 / 5.45 s | 0.00 / 0.00 |
| 400 | IWANT+BP | 50/15 (330) | 99.70 % (1 of 329), **pass** | 99.81 % | 0.021 / 0.010 % | 5.34 / 6.05 / 6.99 s | 0.01 / 0.01 |
| 400 | IWANT+BP | 50/25 (976) | 99.79 % (2 of 974), **pass** | 99.96 % | 0.009 / 0.006 % | 5.09 / 5.66 / 6.47 s | 0.01 / 0.00 |
| 400 | IWANT+BP | 1 Gbit (742) | 100.00 % (0 of 739), **pass** | 100.00 % | 0.000 / 0.000 % | 4.81 / 5.01 / 5.43 s | 0.00 / 0.00 |
| 400 | IWANT+BP+hold | 50/15 (330) | 99.39 % (2 of 330), **pass** | 99.83 % | 0.021 / 0.005 % | 5.33 / 6.06 / 6.93 s | 0.01 / 0.02 |
| 400 | IWANT+BP+hold | 50/25 (976) | 99.69 % (3 of 973), **pass** | 99.91 % | 0.019 / 0.008 % | 5.10 / 5.71 / 6.59 s | 0.01 / 0.02 |
| 400 | IWANT+BP+hold | 1 Gbit (742) | 100.00 % (0 of 739), **pass** | 100.00 % | 0.000 / 0.000 % | 4.81 / 5.01 / 5.51 s | 0.00 / 0.00 |
| 400, seed 2 | baseline | 50/15 (329) | 98.46 % (5 of 325), fail | 99.13 % | 0.085 / 0.035 % | 5.31 / 5.98 / 7.43 s | 0.04 / 0.09 |
| 400, seed 2 | baseline | 50/25 (997) | 98.79 % (12 of 992), fail | 99.34 % | 0.049 / 0.023 % | 5.10 / 5.72 / 7.03 s | 0.03 / 0.04 |
| 400, seed 2 | baseline | 1 Gbit (722) | 100.00 % (0 of 718), **pass** | 100.00 % | 0.000 / 0.000 % | 4.78 / 4.98 / 5.48 s | 0.00 / 0.00 |
| 400, seed 2 | IWANT+BP+hold | 50/15 (329) | 99.39 % (2 of 327), **pass** | 99.80 % | 0.031 / 0.011 % | 5.32 / 6.04 / 7.05 s | 0.02 / 0.02 |
| 400, seed 2 | IWANT+BP+hold | 50/25 (997) | 99.80 % (2 of 990), **pass** | 99.94 % | 0.005 / 0.001 % | 5.09 / 5.70 / 6.70 s | 0.00 / 0.00 |
| 400, seed 2 | IWANT+BP+hold | 1 Gbit (722) | 100.00 % (0 of 718), **pass** | 100.00 % | 0.000 / 0.000 % | 4.76 / 4.99 / 5.42 s | 0.00 / 0.00 |
| 600 | baseline | 50/15 (330) | 90.30 % (32 of 330), fail | 94.20 % | 0.400 / 0.222 % | 5.78 / 6.97 / 10.68 s | 0.47 / 0.38 |
| 600 | baseline | 50/25 (976) | 95.48 % (44 of 974), fail | 97.01 % | 0.187 / 0.086 % | 5.44 / 6.31 / 9.23 s | 0.20 / 0.20 |
| 600 | baseline | 1 Gbit (742) | 99.86 % (1 of 739), **pass** | 99.98 % | 0.000 / 0.000 % | 4.83 / 5.02 / 5.74 s | 0.00 / 0.00 |
| 600 | IWANT+BP+hold | 50/15 (330) | 97.58 % (8 of 330), fail | 98.96 % | 0.114 / 0.039 % | 5.72 / 6.74 / 7.94 s | 0.07 / 0.09 |
| 600 | IWANT+BP+hold | 50/25 (976) | 99.28 % (7 of 972), **pass** | 99.58 % | 0.057 / 0.026 % | 5.39 / 6.14 / 7.33 s | 0.03 / 0.06 |
| 600 | IWANT+BP+hold | 1 Gbit (742) | 100.00 % (0 of 739), **pass** | 100.00 % | 0.000 / 0.000 % | 4.86 / 5.23 / 5.72 s | 0.00 / 0.00 |
| 800 | baseline | 50/15 (330) | 77.88 % (73 of 330), fail | 83.18 % | 1.295 / 0.709 % | 6.26 / 8.86 / 13.12 s | 1.75 / 1.66 |
| 800 | baseline | 50/25 (976) | 90.75 % (90 of 973), fail | 92.34 % | 0.579 / 0.288 % | 5.80 / 7.02 / 10.45 s | 0.78 / 0.76 |
| 800 | baseline | 1 Gbit (742) | 99.59 % (3 of 740), **pass** | 99.93 % | 0.002 / 0.000 % | 4.95 / 5.21 / 6.02 s | 0.00 / 0.00 |
| 800 | IWANT+BP+hold | 50/15 (330) | 89.97 % (33 of 329), fail | 94.76 % | 0.421 / 0.146 % | 6.16 / 7.54 / 9.06 s | 0.33 / 0.40 |
| 800 | IWANT+BP+hold | 50/25 (976) | 98.25 % (17 of 973), fail | 98.64 % | 0.181 / 0.081 % | 5.70 / 6.65 / 8.08 s | 0.16 / 0.18 |
| 800 | IWANT+BP+hold | 1 Gbit (742) | 99.86 % (1 of 739), **pass** | 99.98 % | 0.000 / 0.000 % | 4.99 / 5.20 / 6.07 s | 0.00 / 0.00 |
| 1,600 (slots 2–14) | baseline | 50/15 (330) | 23.33 % (253 of 330), fail | 28.51 % | 12.772 / 9.459 % | 8.91 / 15.36 / 18.53 s | 26.91 / 26.94 |
| 1,600 (slots 2–14) | baseline | 50/25 (976) | 53.29 % (455 of 974), fail | 55.79 % | 4.090 / 2.511 % | 7.57 / 11.38 / 16.32 s | 9.67 / 9.42 |
| 1,600 (slots 2–14) | baseline | 1 Gbit (742) | 98.92 % (8 of 739), fail | 99.54 % | 0.020 / 0.011 % | 5.16 / 5.40 / 6.95 s | 0.04 / 0.06 |
| 1,600 (slots 2–14) | IWANT+BP | 50/15 (330) | 15.15 % (280 of 330), fail | 24.64 % | 15.009 / 8.991 % | 9.07 / 14.15 / 17.70 s | 29.62 / 30.60 |
| 1,600 (slots 2–14) | IWANT+BP | 50/25 (976) | 62.86 % (361 of 972), fail | 70.56 % | 3.149 / 1.422 % | 7.19 / 9.23 / 13.45 s | 6.33 / 6.59 |
| 1,600 (slots 2–14) | IWANT+BP | 1 Gbit (742) | 99.05 % (7 of 740), **pass** | 99.58 % | 0.049 / 0.021 % | 5.08 / 5.47 / 7.01 s | 0.09 / 0.12 |

| Configuration | Variant | Class | Upload, % of uplink: 4–8 s / 4–5 s | Download, % of downlink: 4–8 s / 4–5 s | Held at 5 / 6 s | Copies received per needed message | IWANT ids per node-slot | PQ sends dropped after 1 s per node-slot (% of queued) |
|---|---|---|---|---|---|---|---|---|
| 400 | baseline | 50/15 | 55.9 / 134.7 % | 22.9 / 31.4 % | 72.4 / 98.8 % | 6.02 | 169 | 171 (22 %) |
| 400 | baseline | 50/25 | 38.5 / 100.5 % | 23.5 / 39.8 % | 82.1 / 99.4 % | 6.03 | 126 | 144 (18 %) |
| 400 | baseline | 1 Gbit | 1.7 / 5.4 % | 1.1 / 2.5 % | 98.3 / 100.0 % | 5.31 | 21 | 72 (6 %) |
| 400 | IWANT+BP | 50/15 | 54.6 / 132.3 % | 21.5 / 30.3 % | 70.4 / 98.4 % | 5.71 | 123 | 161 (22 %) |
| 400 | IWANT+BP | 50/25 | 36.9 / 99.1 % | 22.2 / 39.5 % | 81.8 / 99.5 % | 5.78 | 88 | 136 (18 %) |
| 400 | IWANT+BP | 1 Gbit | 1.6 / 5.2 % | 1.1 / 2.5 % | 98.1 / 100.0 % | 5.29 | 19 | 70 (6 %) |
| 400 | IWANT+BP+hold | 50/15 | 54.2 / 129.1 % | 21.3 / 30.2 % | 69.4 / 98.3 % | 5.71 | 115 | 157 (21 %) |
| 400 | IWANT+BP+hold | 50/25 | 37.0 / 98.2 % | 22.1 / 39.0 % | 80.4 / 99.3 % | 5.80 | 84 | 132 (17 %) |
| 400 | IWANT+BP+hold | 1 Gbit | 1.6 / 5.1 % | 1.1 / 2.5 % | 97.7 / 100.0 % | 5.34 | 19 | 65 (6 %) |
| 400, seed 2 | baseline | 50/15 | 57.8 / 143.4 % | 23.8 / 33.2 % | 72.9 / 98.9 % | 6.14 | 173 | 158 (21 %) |
| 400, seed 2 | baseline | 50/25 | 39.7 / 105.2 % | 24.3 / 42.0 % | 81.5 / 99.4 % | 6.12 | 123 | 139 (17 %) |
| 400, seed 2 | baseline | 1 Gbit | 1.7 / 5.6 % | 1.1 / 2.8 % | 98.1 / 100.0 % | 5.24 | 21 | 67 (6 %) |
| 400, seed 2 | IWANT+BP+hold | 50/15 | 57.0 / 139.1 % | 22.2 / 31.8 % | 70.1 / 98.3 % | 5.85 | 116 | 147 (20 %) |
| 400, seed 2 | IWANT+BP+hold | 50/25 | 38.4 / 103.8 % | 23.1 / 41.2 % | 80.8 / 99.2 % | 5.90 | 87 | 131 (17 %) |
| 400, seed 2 | IWANT+BP+hold | 1 Gbit | 1.6 / 5.4 % | 1.1 / 2.8 % | 98.2 / 100.0 % | 5.24 | 17 | 66 (6 %) |
| 600 | baseline | 50/15 | 71.6 / 141.0 % | 29.9 / 32.4 % | 55.7 / 94.9 % | 5.79 | 318 | 335 (33 %) |
| 600 | baseline | 50/25 | 50.1 / 107.2 % | 31.9 / 42.0 % | 68.0 / 97.9 % | 5.81 | 250 | 317 (29 %) |
| 600 | baseline | 1 Gbit | 2.5 / 7.3 % | 1.4 / 3.2 % | 97.2 / 100.0 % | 5.09 | 35 | 184 (12 %) |
| 600 | IWANT+BP+hold | 50/15 | 69.0 / 133.4 % | 28.6 / 31.0 % | 53.2 / 93.7 % | 5.53 | 213 | 296 (30 %) |
| 600 | IWANT+BP+hold | 50/25 | 47.4 / 102.3 % | 29.6 / 40.3 % | 65.6 / 97.6 % | 5.53 | 157 | 276 (27 %) |
| 600 | IWANT+BP+hold | 1 Gbit | 2.3 / 6.8 % | 1.4 / 3.2 % | 96.8 / 99.9 % | 5.01 | 24 | 151 (11 %) |
| 800 | baseline | 50/15 | 84.3 / 140.4 % | 34.2 / 32.8 % | 45.0 / 89.0 % | 5.43 | 472 | 487 (39 %) |
| 800 | baseline | 50/25 | 59.1 / 107.6 % | 38.5 / 42.3 % | 56.3 / 95.2 % | 5.61 | 414 | 506 (38 %) |
| 800 | baseline | 1 Gbit | 3.2 / 8.9 % | 1.7 / 3.9 % | 96.4 / 99.9 % | 4.83 | 45 | 353 (18 %) |
| 800 | IWANT+BP+hold | 50/15 | 81.3 / 131.6 % | 33.9 / 30.1 % | 40.2 / 86.3 % | 5.28 | 334 | 432 (36 %) |
| 800 | IWANT+BP+hold | 50/25 | 56.7 / 102.3 % | 36.1 / 39.6 % | 52.1 / 94.2 % | 5.34 | 248 | 426 (34 %) |
| 800 | IWANT+BP+hold | 1 Gbit | 3.0 / 8.0 % | 1.7 / 3.8 % | 94.3 / 99.8 % | 4.86 | 34 | 270 (16 %) |
| 1,600 (slots 2–14) | baseline | 50/15 | 114.9 / 144.9 % | 41.2 / 34.3 % | 23.9 / 60.3 % | 4.20 | 1140 | 883 (49 %) |
| 1,600 (slots 2–14) | baseline | 50/25 | 85.1 / 109.6 % | 50.2 / 44.7 % | 33.7 / 76.4 % | 4.56 | 1035 | 1,121 (52 %) |
| 1,600 (slots 2–14) | baseline | 1 Gbit | 5.4 / 13.2 % | 2.9 / 6.7 % | 92.6 / 99.5 % | 4.42 | 99 | 1,341 (39 %) |
| 1,600 (slots 2–14) | IWANT+BP | 50/15 | 111.1 / 131.3 % | 37.7 / 30.0 % | 21.5 / 52.8 % | 3.77 | 979 | 841 (49 %) |
| 1,600 (slots 2–14) | IWANT+BP | 50/25 | 82.6 / 103.8 % | 51.6 / 41.0 % | 31.3 / 72.3 % | 4.29 | 810 | 1,087 (54 %) |
| 1,600 (slots 2–14) | IWANT+BP | 1 Gbit | 5.0 / 12.0 % | 2.9 / 6.8 % | 93.2 / 99.3 % | 4.30 | 79 | 1,200 (38 %) |

- **400 signatures:**
  - Disciplined IWANT turns 50/15 from fail (5 incomplete of 330 in the worst slot; 3 allowed) to pass (1). With the
    hold it stays at 2.
  - Seed 2 agrees: the baseline fails both classes (5 and 12 incomplete) and all three changes pass both (2 and 2); see
    Seed 2 at 400 signatures.
  - IWANT ids fall by a quarter to a third (50/15: 169 to 123; 50/25: 126 to 88), and copies per needed message from
    6.0 to 5.7.
  - Upload in the first second falls by a few points, but 50/15 stays above its uplink (132 %).
- **600 and 800 signatures (with the hold):**
  - Misses fall to under a third: at 600, 0.400 to 0.114 % for 50/15 and 0.187 to 0.057 % for 50/25; at 800, 1.295 to
    0.421 % and 0.579 to 0.181 %.
  - The last signature's p99 for 50/15 falls from 10.7 to 7.9 s at 600 and from 13.1 to 9.1 s at 800, and late first
    deliveries fall to a fifth.
  - 50/25 passes at 600 with 7 incomplete of the 9 allowed. 50/15 still fails at 600 (8 of 330), and both classes fail
    at 800.
  - The uplink is the limit: at 800, 50/15 hands TCP 132 % of its uplink over 4–5 s and 81 % over 4–8 s.
- **1,600 signatures** (no hold, slots 2–14): 50/15 gets worse and 50/25 better; see Result.

| Configuration | Variant | Class | Pulls started | Retries | Answered by an asked peer | Asks broken (no delivery at 400 ms) | Pulls ended without the message | Parks | Offers from parked peers ignored | Peers parked at 4.0 s: mean / p90 (% of connections) |
|---|---|---|---|---|---|---|---|---|---|---|
| 400 | IWANT+BP | 50/15 | 68 | 56 | 16.1 | 28 | 1.0 | 4.9 | 202 | 10.8 / 26 (7 %) |
| 400 | IWANT+BP | 50/25 | 57 | 31 | 14.7 | 13 | 0.4 | 2.4 | 94 | 4.7 / 15 (3 %) |
| 400 | IWANT+BP | 1 Gbit | 17 | 2 | 2.0 | 0 | 0.0 | 0.1 | 4 | 0.3 / 0 (0 %) |
| 400 | IWANT+BP+hold | 50/15 | 64 | 51 | 15.0 | 26 | 0.9 | 4.9 | 192 | 10.7 / 28 (7 %) |
| 400 | IWANT+BP+hold | 50/25 | 53 | 31 | 13.6 | 14 | 0.5 | 2.3 | 100 | 4.7 / 15 (3 %) |
| 400 | IWANT+BP+hold | 1 Gbit | 16 | 2 | 1.9 | 1 | 0.0 | 0.1 | 4 | 0.3 / 0 (0 %) |
| 400, seed 2 | IWANT+BP+hold | 50/15 | 65 | 52 | 15.1 | 26 | 1.1 | 4.7 | 181 | 10.2 / 25 (7 %) |
| 400, seed 2 | IWANT+BP+hold | 50/25 | 55 | 32 | 14.6 | 15 | 0.5 | 2.4 | 102 | 4.9 / 15 (3 %) |
| 400, seed 2 | IWANT+BP+hold | 1 Gbit | 15 | 2 | 1.7 | 0 | 0.0 | 0.1 | 4 | 0.3 / 0 (0 %) |
| 600 | IWANT+BP+hold | 50/15 | 97 | 118 | 21.8 | 73 | 3.7 | 7.9 | 464 | 17.1 / 36 (11 %) |
| 600 | IWANT+BP+hold | 50/25 | 84 | 74 | 23.3 | 40 | 1.7 | 4.1 | 238 | 8.4 / 21 (6 %) |
| 600 | IWANT+BP+hold | 1 Gbit | 20 | 4 | 2.0 | 2 | 0.1 | 0.2 | 10 | 0.5 / 1 (0 %) |
| 800 | IWANT+BP+hold | 50/15 | 130 | 210 | 28.3 | 144 | 9.1 | 11.5 | 909 | 24.6 / 48 (16 %) |
| 800 | IWANT+BP+hold | 50/25 | 115 | 136 | 32.2 | 83 | 4.7 | 6.5 | 483 | 13.3 / 28 (9 %) |
| 800 | IWANT+BP+hold | 1 Gbit | 26 | 8 | 2.8 | 4 | 0.3 | 0.4 | 22 | 0.9 / 1 (1 %) |
| 1,600 (slots 2–14) | IWANT+BP | 50/15 | 338 | 754 | 25.9 | 705 | 165.9 | 22.2 | 5,719 | 49.7 / 81 (30 %) |
| 1,600 (slots 2–14) | IWANT+BP | 50/25 | 274 | 582 | 50.4 | 481 | 70.4 | 17.0 | 2,934 | 35.9 / 60 (23 %) |
| 1,600 (slots 2–14) | IWANT+BP | 1 Gbit | 57 | 23 | 4.2 | 13 | 2.5 | 0.7 | 75 | 1.8 / 5 (1 %) |

Parking grows with the load. At 4.0 s, a 50/15 node has 7 % of its peers parked at 400 signatures, 11 % at 600, 16 % at
800 and 30 % at 1,600. Up to 800, most pulls end because the mesh delivers the message from a peer the node did not ask:
only 16–28 of 68–130 pulls are answered by an asked peer. Broken asks grow much faster than pulls, though: 28, 73, 144
and 705 per 50/15 node-slot.

| Configuration | Variant | Subgroup: complete at 8.0 s, worst slot (incomplete of online) |
|---|---|---|
| 400 | baseline | 50/15 cable 98.28 % (2 of 116); 50/15 dsl 94.37 % (4 of 71); 50/15 fiber 99.30 % (1 of 143) pass; 50/25 cable 99.38 % (2 of 320) pass; 50/25 dsl 96.10 % (8 of 205); 50/25 fiber 99.78 % (1 of 445) pass; 50/15 fast CPU 98.55 % (4 of 275); 50/25 fast CPU 98.87 % (9 of 794); 50/15 slow CPU 96.36 % (2 of 55); 50/25 slow CPU 98.30 % (3 of 176) |
| 400 | IWANT+BP | 50/15 cable 100.00 % (0 of 116) pass; 50/15 dsl 98.59 % (1 of 71); 50/15 fiber 100.00 % (0 of 143) pass; 50/25 cable 99.69 % (1 of 320) pass; 50/25 dsl 99.51 % (1 of 205) pass; 50/25 fiber 100.00 % (0 of 446) pass; 50/15 fast CPU 99.64 % (1 of 275) pass; 50/25 fast CPU 99.75 % (2 of 797) pass; 50/15 slow CPU 98.18 % (1 of 55); 50/25 slow CPU 99.43 % (1 of 176) pass |
| 400 | IWANT+BP+hold | 50/15 cable 100.00 % (0 of 116) pass; 50/15 dsl 98.59 % (1 of 71); 50/15 fiber 99.30 % (1 of 143) pass; 50/25 cable 100.00 % (0 of 318) pass; 50/25 dsl 98.56 % (3 of 208); 50/25 fiber 100.00 % (0 of 446) pass; 50/15 fast CPU 99.64 % (1 of 274) pass; 50/25 fast CPU 99.62 % (3 of 797) pass; 50/15 slow CPU 98.18 % (1 of 55); 50/25 slow CPU 99.43 % (1 of 176) pass |
| 400, seed 2 | baseline | 50/15 cable 99.12 % (1 of 114) pass; 50/15 dsl 92.65 % (5 of 68); 50/15 fiber 99.30 % (1 of 143) pass; 50/25 cable 99.01 % (3 of 302) pass; 50/25 dsl 95.09 % (11 of 224); 50/25 fiber 99.57 % (2 of 466) pass; 50/15 fast CPU 98.23 % (5 of 283); 50/25 fast CPU 98.98 % (8 of 781); 50/15 slow CPU 97.62 % (1 of 42); 50/25 slow CPU 97.13 % (6 of 209) |
| 400, seed 2 | IWANT+BP+hold | 50/15 cable 100.00 % (0 of 114) pass; 50/15 dsl 97.06 % (2 of 68); 50/15 fiber 100.00 % (0 of 143) pass; 50/25 cable 100.00 % (0 of 303) pass; 50/25 dsl 99.10 % (2 of 223) pass; 50/25 fiber 100.00 % (0 of 467) pass; 50/15 fast CPU 99.30 % (2 of 286) pass; 50/25 fast CPU 99.87 % (1 of 781) pass; 50/15 slow CPU 97.56 % (1 of 41); 50/25 slow CPU 99.52 % (1 of 209) pass |
| 600 | baseline | 50/15 cable 92.24 % (9 of 116); 50/15 dsl 74.65 % (18 of 71); 50/15 fiber 90.21 % (14 of 143); 50/25 cable 97.50 % (8 of 320); 50/25 dsl 82.69 % (36 of 208); 50/25 fiber 99.33 % (3 of 445) pass |
| 600 | IWANT+BP+hold | 50/15 cable 98.28 % (2 of 116); 50/15 dsl 94.37 % (4 of 71); 50/15 fiber 96.50 % (5 of 143); 50/25 cable 99.69 % (1 of 320) pass; 50/25 dsl 97.10 % (6 of 207); 50/25 fiber 100.00 % (0 of 446) pass; 50/15 fast CPU 97.81 % (6 of 274); 50/25 fast CPU 99.25 % (6 of 796) pass; 50/15 slow CPU 94.55 % (3 of 55); 50/25 slow CPU 98.30 % (3 of 176) |
| 800 | baseline | 50/15 cable 79.31 % (24 of 116); 50/15 dsl 56.34 % (31 of 71); 50/15 fiber 81.82 % (26 of 143); 50/25 cable 91.56 % (27 of 320); 50/25 dsl 69.76 % (62 of 205); 50/25 fiber 96.19 % (17 of 446); 50/15 fast CPU 78.91 % (58 of 275); 50/25 fast CPU 90.08 % (79 of 796); 50/15 slow CPU 67.27 % (18 of 55); 50/25 slow CPU 88.64 % (20 of 176) |
| 800 | IWANT+BP+hold | 50/15 cable 88.79 % (13 of 116); 50/15 dsl 81.69 % (13 of 71); 50/15 fiber 90.91 % (13 of 143); 50/25 cable 99.06 % (3 of 320) pass; 50/25 dsl 92.79 % (15 of 208); 50/25 fiber 99.33 % (3 of 446) pass; 50/15 fast CPU 90.15 % (27 of 274); 50/25 fast CPU 98.12 % (15 of 797); 50/15 slow CPU 83.64 % (9 of 55); 50/25 slow CPU 96.59 % (6 of 176) |
| 1,600 (slots 2–14) | baseline | 50/15 cable 19.83 % (93 of 116); 50/15 dsl 22.54 % (55 of 71); 50/15 fiber 23.78 % (109 of 143); 50/25 cable 51.25 % (156 of 320); 50/25 dsl 37.50 % (130 of 208); 50/25 fiber 59.33 % (181 of 445); 50/15 fast CPU 25.09 % (206 of 275); 50/25 fast CPU 51.69 % (385 of 797); 50/15 slow CPU 14.55 % (47 of 55); 50/25 slow CPU 56.25 % (77 of 176) |
| 1,600 (slots 2–14) | IWANT+BP | 50/15 cable 14.66 % (99 of 116); 50/15 dsl 1.41 % (70 of 71); 50/15 fiber 18.18 % (117 of 143); 50/25 cable 63.52 % (116 of 318); 50/25 dsl 40.38 % (124 of 208); 50/25 fiber 67.64 % (144 of 445) |

### Link study: every EIP-7870 node on one link, 1,600 signatures

| Configuration | Variant | Class (hosts) | Complete at 8.0 s: worst slot (incomplete of online) | Mean complete | Signatures missed at 8.0 / 9.0 s | Last needed signature p50 / p90 / p99 | Late first deliveries per node-slot, first / second half |
|---|---|---|---|---|---|---|---|
| 1000/100, usual loss | baseline | 1000/100 (1,306) | 78.83 % (275 of 1,299), fail | 80.63 % | 1.595 / 0.861 % | 5.68 / 9.10 / 13.42 s | 3.28 / 4.00 |
| 1000/100, usual loss | baseline | 1 Gbit (742) | 99.59 % (3 of 739), **pass** | 99.79 % | 0.007 / 0.004 % | 5.05 / 5.27 / 6.31 s | 0.03 / 0.01 |
| 1000/100, usual loss | IWANT+BP | 1000/100 (1,306) | 92.02 % (104 of 1,303), fail | 93.82 % | 0.942 / 0.529 % | 5.56 / 6.99 / 10.34 s | 1.52 / 1.99 |
| 1000/100, usual loss | IWANT+BP | 1 Gbit (742) | 99.46 % (4 of 740), **pass** | 99.80 % | 0.015 / 0.004 % | 5.09 / 5.29 / 6.50 s | 0.03 / 0.04 |
| 1000/100, usual loss | IWANT+BP+hold | 1000/100 (1,306) | 91.02 % (117 of 1,303), fail | 92.86 % | 1.191 / 0.679 % | 5.65 / 7.15 / 10.53 s | 1.39 / 1.93 |
| 1000/100, usual loss | IWANT+BP+hold | 1 Gbit (742) | 99.32 % (5 of 740), **pass** | 99.65 % | 0.050 / 0.023 % | 5.11 / 5.31 / 6.56 s | 0.05 / 0.07 |
| 1000/100, usual loss | IWANT+hold (control) | 1000/100 (1,306) | 91.39 % (112 of 1,301), fail | 93.13 % | 1.148 / 0.651 % | 5.66 / 7.14 / 10.91 s | 1.31 / 1.89 |
| 1000/100, usual loss | IWANT+hold (control) | 1 Gbit (742) | 99.46 % (4 of 739), **pass** | 99.68 % | 0.044 / 0.021 % | 5.16 / 5.35 / 6.47 s | 0.05 / 0.06 |
| 1000/200, a fifth of the loss | baseline | 1000/200 (1,306) | 95.16 % (63 of 1,301), fail | 96.30 % | 0.153 / 0.074 % | 5.14 / 6.12 / 9.47 s | 0.27 / 0.36 |
| 1000/200, a fifth of the loss | baseline | 1 Gbit (742) | 99.59 % (3 of 739), **pass** | 99.93 % | 0.001 / 0.000 % | 5.07 / 5.17 / 5.99 s | 0.00 / 0.00 |
| 1000/200, a fifth of the loss | IWANT+BP+hold | 1000/200 (1,306) | 99.39 % (8 of 1,302), **pass** | 99.59 % | 0.039 / 0.016 % | 5.23 / 5.92 / 7.17 s | 0.06 / 0.05 |
| 1000/200, a fifth of the loss | IWANT+BP+hold | 1 Gbit (742) | 99.46 % (4 of 739), **pass** | 99.86 % | 0.013 / 0.004 % | 5.13 / 5.26 / 6.27 s | 0.02 / 0.02 |
| 1000/50, loss off | baseline | 1000/50 (1,306) | 96.16 % (50 of 1,302), fail | 99.02 % | 0.040 / 0.026 % | 5.27 / 5.96 / 7.02 s | 0.10 / 0.06 |
| 1000/50, loss off | baseline | 1 Gbit (742) | 99.59 % (3 of 739), **pass** | 99.86 % | 0.006 / 0.002 % | 5.14 / 5.47 / 6.02 s | 0.02 / 0.01 |
| 1000/50, loss off | IWANT+BP | 1000/50 (1,306) | 99.69 % (4 of 1,299), **pass** | 99.87 % | 0.004 / 0.001 % | 5.29 / 5.94 / 6.88 s | 0.01 / 0.01 |
| 1000/50, loss off | IWANT+BP | 1 Gbit (742) | 99.73 % (2 of 739), **pass** | 99.94 % | 0.002 / 0.001 % | 5.19 / 5.44 / 6.25 s | 0.00 / 0.00 |
| 1000/50, loss off | IWANT+BP+hold | 1000/50 (1,306) | 99.77 % (3 of 1,302), **pass** | 99.89 % | 0.008 / 0.002 % | 5.31 / 5.97 / 6.93 s | 0.01 / 0.01 |
| 1000/50, loss off | IWANT+BP+hold | 1 Gbit (742) | 99.73 % (2 of 739), **pass** | 99.92 % | 0.003 / 0.000 % | 5.18 / 5.39 / 6.19 s | 0.00 / 0.01 |
| 1000/25, loss off | IWANT+BP+hold | 1000/25 (1,306) | 81.41 % (242 of 1,302), fail | 89.58 % | 0.772 / 0.230 % | 5.56 / 7.99 / 10.45 s | 1.11 / 0.89 |
| 1000/25, loss off | IWANT+BP+hold | 1 Gbit (742) | 99.46 % (4 of 739), **pass** | 99.82 % | 0.017 / 0.005 % | 5.21 / 5.57 / 6.81 s | 0.02 / 0.02 |
| 100/100, loss off | baseline | 100/100 (1,306) | 99.16 % (11 of 1,302), **pass** | 99.72 % | 0.013 / 0.005 % | 5.37 / 6.04 / 6.67 s | 0.03 / 0.03 |
| 100/100, loss off | baseline | 1 Gbit (742) | 99.59 % (3 of 740), **pass** | 99.88 % | 0.006 / 0.005 % | 5.14 / 5.28 / 5.73 s | 0.01 / 0.02 |
| 100/100, loss off | baseline, seed 2 | 100/100 (1,326) | 99.39 % (8 of 1,319), **pass** | 99.73 % | 0.013 / 0.008 % | 5.38 / 6.01 / 6.66 s | 0.03 / 0.02 |
| 100/100, loss off | baseline, seed 2 | 1 Gbit (722) | 99.58 % (3 of 718), **pass** | 99.77 % | 0.005 / 0.002 % | 4.96 / 5.24 / 5.97 s | 0.01 / 0.01 |
| 100/100, loss off | IWANT+BP+hold | 100/100 (1,306) | 99.77 % (3 of 1,302), **pass** | 99.91 % | 0.007 / 0.004 % | 5.45 / 5.87 / 6.39 s | 0.01 / 0.01 |
| 100/100, loss off | IWANT+BP+hold | 1 Gbit (742) | 99.73 % (2 of 739), **pass** | 99.93 % | 0.004 / 0.000 % | 5.15 / 5.35 / 5.85 s | 0.00 / 0.01 |
| 50/100, loss off | baseline | 50/100 (1,306) | 77.82 % (289 of 1,303), fail | 86.37 % | 0.283 / 0.081 % | 6.78 / 8.21 / 9.79 s | 0.70 / 0.52 |
| 50/100, loss off | baseline | 1 Gbit (742) | 99.46 % (4 of 739), **pass** | 99.77 % | 0.013 / 0.005 % | 5.10 / 5.23 / 6.44 s | 0.04 / 0.02 |
| 50/100, loss off | IWANT+BP+hold | 50/100 (1,306) | 97.70 % (30 of 1,304), fail | 98.66 % | 0.077 / 0.021 % | 6.50 / 7.18 / 8.08 s | 0.14 / 0.06 |
| 50/100, loss off | IWANT+BP+hold | 1 Gbit (742) | 99.59 % (3 of 739), **pass** | 99.92 % | 0.007 / 0.002 % | 5.17 / 5.59 / 6.63 s | 0.01 / 0.01 |

| Configuration | Variant | Class | Upload, % of uplink: 4–8 s / 4–5 s | Download, % of downlink: 4–8 s / 4–5 s | Held at 5 / 6 s | Copies received per needed message | IWANT ids per node-slot | PQ sends dropped after 1 s per node-slot (% of queued) |
|---|---|---|---|---|---|---|---|---|
| 1000/100, usual loss | baseline | 1000/100 | 25.6 / 49.1 % | 3.3 / 4.4 % | 57.9 / 92.4 % | 4.88 | 643 | 952 (46 %) |
| 1000/100, usual loss | baseline | 1 Gbit | 5.5 / 15.4 % | 3.2 / 7.2 % | 92.3 / 99.8 % | 4.53 | 124 | 665 (24 %) |
| 1000/100, usual loss | IWANT+BP | 1000/100 | 24.0 / 46.2 % | 3.1 / 4.3 % | 56.8 / 92.0 % | 4.53 | 517 | 980 (49 %) |
| 1000/100, usual loss | IWANT+BP | 1 Gbit | 5.2 / 14.6 % | 3.2 / 7.2 % | 91.7 / 99.6 % | 4.47 | 106 | 634 (24 %) |
| 1000/100, usual loss | IWANT+BP+hold | 1000/100 | 23.2 / 39.8 % | 3.1 / 3.7 % | 48.7 / 89.9 % | 4.81 | 458 | 832 (43 %) |
| 1000/100, usual loss | IWANT+BP+hold | 1 Gbit | 5.2 / 13.5 % | 3.2 / 6.6 % | 87.5 / 99.4 % | 4.54 | 88 | 538 (21 %) |
| 1000/100, usual loss | IWANT+hold (control) | 1000/100 | 23.5 / 40.6 % | 3.1 / 3.7 % | 48.5 / 90.1 % | 4.82 | 454 | 826 (42 %) |
| 1000/100, usual loss | IWANT+hold (control) | 1 Gbit | 5.2 / 13.3 % | 3.2 / 6.6 % | 87.0 / 99.5 % | 4.57 | 87 | 540 (21 %) |
| 1000/200, a fifth of the loss | baseline | 1000/200 | 16.5 / 42.5 % | 3.9 / 7.2 % | 80.0 / 98.7 % | 5.38 | 339 | 574 (30 %) |
| 1000/200, a fifth of the loss | baseline | 1 Gbit | 5.3 / 16.9 % | 3.6 / 8.6 % | 94.1 / 99.9 % | 4.87 | 140 | 348 (15 %) |
| 1000/200, a fifth of the loss | IWANT+BP+hold | 1000/200 | 15.3 / 36.1 % | 3.7 / 6.3 % | 71.7 / 98.5 % | 5.32 | 224 | 492 (27 %) |
| 1000/200, a fifth of the loss | IWANT+BP+hold | 1 Gbit | 5.1 / 15.3 % | 3.5 / 7.8 % | 88.6 / 99.7 % | 4.81 | 91 | 290 (13 %) |
| 1000/50, loss off | baseline | 1000/50 | 54.9 / 123.2 % | 3.6 / 6.0 % | 78.7 / 99.3 % | 5.00 | 310 | 674 (38 %) |
| 1000/50, loss off | baseline | 1 Gbit | 5.4 / 15.7 % | 3.2 / 6.9 % | 91.2 / 99.8 % | 4.43 | 124 | 413 (17 %) |
| 1000/50, loss off | IWANT+BP | 1000/50 | 52.6 / 120.5 % | 3.5 / 5.9 % | 78.2 / 99.1 % | 4.75 | 210 | 665 (38 %) |
| 1000/50, loss off | IWANT+BP | 1 Gbit | 5.1 / 15.2 % | 3.2 / 6.9 % | 90.5 / 99.7 % | 4.32 | 107 | 386 (17 %) |
| 1000/50, loss off | IWANT+BP+hold | 1000/50 | 52.3 / 114.0 % | 3.4 / 5.5 % | 72.2 / 98.9 % | 5.04 | 162 | 517 (31 %) |
| 1000/50, loss off | IWANT+BP+hold | 1 Gbit | 5.1 / 14.1 % | 3.1 / 6.3 % | 85.6 / 99.7 % | 4.45 | 88 | 309 (14 %) |
| 1000/25, loss off | IWANT+BP+hold | 1000/25 | 83.4 / 150.8 % | 2.7 / 3.7 % | 60.0 / 90.5 % | 4.63 | 300 | 726 (41 %) |
| 1000/25, loss off | IWANT+BP+hold | 1 Gbit | 5.0 / 13.5 % | 2.9 / 6.2 % | 87.8 / 99.2 % | 4.36 | 83 | 496 (20 %) |
| 100/100, loss off | baseline | 100/100 | 33.2 / 71.4 % | 41.3 / 59.8 % | 72.9 / 99.4 % | 5.49 | 434 | 562 (30 %) |
| 100/100, loss off | baseline | 1 Gbit | 5.6 / 16.2 % | 3.6 / 7.9 % | 92.3 / 99.9 % | 4.74 | 125 | 407 (16 %) |
| 100/100, loss off | baseline, seed 2 | 100/100 | 34.2 / 73.4 % | 42.3 / 60.9 % | 73.0 / 99.4 % | 5.63 | 498 | 615 (31 %) |
| 100/100, loss off | baseline, seed 2 | 1 Gbit | 5.7 / 16.9 % | 3.6 / 8.3 % | 94.6 / 99.9 % | 4.67 | 122 | 453 (17 %) |
| 100/100, loss off | IWANT+BP+hold | 100/100 | 31.4 / 63.8 % | 39.0 / 53.3 % | 65.1 / 99.6 % | 5.34 | 195 | 417 (24 %) |
| 100/100, loss off | IWANT+BP+hold | 1 Gbit | 5.2 / 14.3 % | 3.5 / 7.1 % | 87.1 / 99.8 % | 4.73 | 89 | 285 (13 %) |
| 50/100, loss off | baseline | 50/100 | 30.3 / 43.4 % | 63.6 / 62.6 % | 42.7 / 87.1 % | 5.21 | 901 | 883 (42 %) |
| 50/100, loss off | baseline | 1 Gbit | 5.4 / 14.1 % | 3.4 / 7.2 % | 92.1 / 99.7 % | 4.68 | 107 | 1,007 (33 %) |
| 50/100, loss off | IWANT+BP+hold | 50/100 | 26.8 / 37.8 % | 65.5 / 53.3 % | 36.6 / 86.4 % | 5.04 | 480 | 710 (37 %) |
| 50/100, loss off | IWANT+BP+hold | 1 Gbit | 5.1 / 11.6 % | 3.2 / 6.7 % | 87.3 / 99.4 % | 4.63 | 78 | 632 (25 %) |

- **1000/100 with the usual access loss: still fails, bound by loss** (download at 3 % of the link, upload at 24 %).
  - Disciplined IWANT lifts the worst slot from 78.8 to 92.0 %, cable hosts from 74 to 97 % and DSL hosts from 43 to
    70 %.
  - Misses fall from 1.60 to 0.94 %, the last signature's p99 from 13.4 to 10.3 s, and late first deliveries by half.
  - Late first deliveries still build up, from 1.52 to 1.99 per node-slot between the first and second half of the
    run.
  - Within the run, the lossier lines gain most (DSL hosts 27 points, cable 22, fiber 1), as the coordinator guessed for
    the 200 ms retry, but the lines' loss still decides the result.
- **1000/200 at a fifth of the access loss: now passes** (99.39 %, 8 of 1,302).
  - Cable hosts pass (99.54 %). DSL hosts still fail (97.49 %, 7 of 279), as do slow CPUs (98.70 %, 3 of 231).
  - Misses fall to a quarter, and late first deliveries to a sixth.
- **1000/50 without access loss: passes in both states** (99.69 and 99.77 %); the baseline failed in slots 2–4 and 6.
- **1000/25 without access loss: fails** (81.41 %). The uplink is saturated: 83 % over 4–8 s, 151 % over 4–5 s, and a
  third of node-slots at 90 % or more.
- **100/100: passes** with 3 incomplete (11 in the baseline, 8 in the seed-2 baseline), and every subgroup passes.
- **50/100: still fails** (97.70 %, 30 of 1,304), with a quarter of the baseline's misses. The 50 Mbit/s downlink limits
  it:
  - it runs at 65 % of capacity on average over 4–8 s, and about five copies of each message arrive;
  - in the specs study's diagnostic, the CoDel downlink queue dropped packets in the publish burst;
  - disciplined IWANT halves the IWANT ids (901 to 480) but cannot reduce the mesh's eager copies.

| Configuration | Variant | Class | Pulls started | Retries | Answered by an asked peer | Asks broken (no delivery at 400 ms) | Pulls ended without the message | Parks | Offers from parked peers ignored | Peers parked at 4.0 s: mean / p90 (% of connections) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1000/100, usual loss | IWANT+BP | 1000/100 | 212 | 317 | 75.6 | 218 | 18.6 | 7.5 | 1,369 | 15.0 / 37 (10 %) |
| 1000/100, usual loss | IWANT+BP | 1 Gbit | 77 | 30 | 5.7 | 14 | 1.3 | 0.9 | 93 | 2.0 / 6 (1 %) |
| 1000/100, usual loss | IWANT+BP+hold | 1000/100 | 194 | 274 | 67.8 | 189 | 15.7 | 7.5 | 1,230 | 14.9 / 37 (10 %) |
| 1000/100, usual loss | IWANT+BP+hold | 1 Gbit | 64 | 25 | 4.2 | 12 | 1.3 | 0.8 | 81 | 1.8 / 5 (1 %) |
| 1000/100, usual loss | IWANT+hold (control) | 1000/100 | 192 | 272 | 67.2 | 187 | 15.0 | 7.4 | 1,221 | 14.7 / 37 (10 %) |
| 1000/100, usual loss | IWANT+hold (control) | 1 Gbit | 65 | 23 | 4.7 | 10 | 1.0 | 0.8 | 69 | 1.7 / 4 (1 %) |
| 1000/200, a fifth of the loss | IWANT+BP+hold | 1000/200 | 129 | 95 | 28.8 | 49 | 1.4 | 2.9 | 323 | 5.8 / 17 (4 %) |
| 1000/200, a fifth of the loss | IWANT+BP+hold | 1 Gbit | 72 | 19 | 2.9 | 7 | 0.7 | 0.6 | 49 | 1.3 / 3 (1 %) |
| 1000/50, loss off | IWANT+BP | 1000/50 | 125 | 87 | 11.3 | 43 | 1.8 | 3.0 | 236 | 6.7 / 19 (5 %) |
| 1000/50, loss off | IWANT+BP | 1 Gbit | 79 | 28 | 5.8 | 12 | 0.7 | 0.9 | 77 | 2.1 / 7 (1 %) |
| 1000/50, loss off | IWANT+BP+hold | 1000/50 | 102 | 61 | 8.4 | 28 | 1.0 | 2.5 | 166 | 5.9 / 17 (4 %) |
| 1000/50, loss off | IWANT+BP+hold | 1 Gbit | 66 | 22 | 4.7 | 8 | 0.5 | 0.8 | 56 | 1.8 / 5 (1 %) |
| 1000/25, loss off | IWANT+BP+hold | 1000/25 | 133 | 175 | 15.6 | 125 | 11.7 | 6.0 | 677 | 13.9 / 36 (10 %) |
| 1000/25, loss off | IWANT+BP+hold | 1 Gbit | 57 | 26 | 4.5 | 14 | 1.1 | 0.8 | 76 | 1.8 / 5 (1 %) |
| 100/100, loss off | IWANT+BP+hold | 100/100 | 125 | 70 | 16.3 | 26 | 0.8 | 3.2 | 167 | 6.5 / 15 (4 %) |
| 100/100, loss off | IWANT+BP+hold | 1 Gbit | 70 | 20 | 3.6 | 6 | 0.6 | 0.7 | 53 | 1.6 / 5 (1 %) |
| 50/100, loss off | IWANT+BP+hold | 50/100 | 190 | 296 | 49.5 | 200 | 10.4 | 12.5 | 1,207 | 25.3 / 42 (16 %) |
| 50/100, loss off | IWANT+BP+hold | 1 Gbit | 56 | 23 | 4.0 | 12 | 2.0 | 0.8 | 75 | 2.0 / 5 (1 %) |

| Configuration | Variant | Subgroup: complete at 8.0 s, worst slot (incomplete of online) |
|---|---|---|
| 1000/100, usual loss | baseline | cable 74.08 % (113 of 436); dsl 43.37 % (158 of 279); fiber 97.27 % (16 of 587); fast CPU 78.15 % (234 of 1071); slow CPU 78.79 % (49 of 231) |
| 1000/100, usual loss | IWANT+BP | cable 96.56 % (15 of 436); dsl 70.04 % (83 of 277); fiber 98.64 % (8 of 589); fast CPU 92.16 % (84 of 1071); slow CPU 90.04 % (23 of 231) |
| 1000/100, usual loss | IWANT+BP+hold | cable 95.18 % (21 of 436); dsl 67.03 % (92 of 279); fiber 98.98 % (6 of 588); fast CPU 91.04 % (96 of 1072); slow CPU 89.61 % (24 of 231) |
| 1000/100, usual loss | IWANT+hold (control) | cable 96.10 % (17 of 436); dsl 68.35 % (88 of 278); fiber 98.47 % (9 of 588); fast CPU 91.40 % (92 of 1070); slow CPU 89.61 % (24 of 231) |
| 1000/200, a fifth of the loss | baseline | cable 96.79 % (14 of 436); dsl 81.36 % (52 of 279); fiber 99.32 % (4 of 587) pass; fast CPU 95.14 % (52 of 1070); slow CPU 94.81 % (12 of 231) |
| 1000/200, a fifth of the loss | IWANT+BP+hold | cable 99.54 % (2 of 436) pass; dsl 97.49 % (7 of 279); fiber 99.49 % (3 of 587) pass; fast CPU 99.44 % (6 of 1069) pass; slow CPU 98.70 % (3 of 231) |
| 1000/50, loss off | baseline | cable 96.31 % (16 of 434); dsl 97.85 % (6 of 279); fiber 95.25 % (28 of 589); fast CPU 95.99 % (43 of 1071); slow CPU 96.97 % (7 of 231) |
| 1000/50, loss off | IWANT+BP | cable 99.54 % (2 of 436) pass; dsl 99.28 % (2 of 276) pass; fiber 99.49 % (3 of 589) pass; fast CPU 99.63 % (4 of 1072) pass; slow CPU 99.13 % (2 of 231) pass |
| 1000/50, loss off | IWANT+BP+hold | cable 99.77 % (1 of 435) pass; dsl 99.64 % (1 of 276) pass; fiber 99.83 % (1 of 587) pass; fast CPU 99.72 % (3 of 1071) pass; slow CPU 99.13 % (2 of 231) pass |
| 1000/25, loss off | IWANT+BP+hold | cable 80.88 % (83 of 434); dsl 84.23 % (44 of 279); fiber 80.48 % (115 of 589); fast CPU 82.07 % (192 of 1071); slow CPU 78.35 % (50 of 231) |
| 100/100, loss off | baseline | cable 99.31 % (3 of 435) pass; dsl 98.57 % (4 of 279); fiber 98.98 % (6 of 589); fast CPU 99.25 % (8 of 1071) pass; slow CPU 98.70 % (3 of 231) |
| 100/100, loss off | baseline, seed 2 | cable 99.52 % (2 of 417) pass; dsl 98.63 % (4 of 292); fiber 99.34 % (4 of 610) pass; fast CPU 99.53 % (5 of 1067) pass; slow CPU 98.80 % (3 of 251) |
| 100/100, loss off | IWANT+BP+hold | cable 99.77 % (1 of 436) pass; dsl 99.64 % (1 of 279) pass; fiber 99.66 % (2 of 587) pass; fast CPU 99.81 % (2 of 1068) pass; slow CPU 99.57 % (1 of 231) pass |
| 50/100, loss off | baseline | cable 77.01 % (100 of 435); dsl 75.27 % (69 of 279); fiber 79.63 % (120 of 589); fast CPU 76.77 % (249 of 1072); slow CPU 78.88 % (49 of 232) |
| 50/100, loss off | IWANT+BP+hold | cable 97.93 % (9 of 434); dsl 94.62 % (15 of 279); fiber 98.47 % (9 of 589); fast CPU 97.39 % (28 of 1072); slow CPU 97.40 % (6 of 231) |

### Attestation batching: what the hold does

All at 2,048 hosts, seed 1 unless noted, over slots 2–19 (`.amp-out/holdstats-m*-s1.txt` and
`.amp-out/holdstats-Q2048x20-m400-bpdi-hold-s2.txt`). The link-study runs share the 1,600-signature schedule.

| Signatures per subnet per slot | Messages per slot | Publishers per slot (EIP-7870 nodes among them) | Publishers with two or more bundles (EIP-7870 nodes) | Their share of the slot's messages / signatures | Batches over slots 2–19 by size | Delay the hold adds per signature: mean over all / mean for those publishers / max | Signatures delayed |
|---|---|---|---|---|---|---|---|
| 400 | 137.0 | 133.2 (10.5) | 3.8 (0.0) | 5.6 / 20.4 % | 2: 69 | 18 / 86 / 310 ms | 15.3 % |
| 400, seed 2 | 135.8 | 133.3 (12.1) | 2.6 (0.0) | 3.8 / 13.0 % | 2: 46 | 9 / 66 / 279 ms | 10.0 % |
| 600 | 172.5 | 165.4 (15.5) | 5.9 (0.0) | 7.5 / 27.0 % | 2: 87; 3: 20 | 31 / 115 / 361 ms | 18.8 % |
| 800 | 203.1 | 189.0 (19.8) | 9.8 (0.0) | 11.8 / 35.4 % | 2: 104; 3: 66; 4-7: 6 | 42 / 120 / 388 ms | 28.1 % |
| 1,600 | 300.7 | 256.6 (37.1) | 23.1 (0.0) | 22.4 / 55.3 % | 2: 246; 3: 78; 4-7: 91 | 84 / 151 / 442 ms | 44.2 % |

- **Who batches:** under bundles of 16, at 1,600 signatures 23 of 257 publishers per slot have more than one bundle.
  They hold 22 % of the messages and 55 % of the signatures, and all are 1 Gbit hosts: the 37 EIP-7870 publishers per
  slot always have one bundle. At 400 signatures it is 3.8 publishers and 5.6 % of the messages on seed 1, and 2.6 and
  3.8 % on seed 2, all in batches of two.
- **The delay:** at 1,600 signatures the hold delays 44 % of signatures: by 84 ms on average over all signatures, by
  151 ms for the batching publishers' signatures, and by at most 442 ms.

Messages missed at 8.0 s, split by how many bundles the publisher has in the slot (`.amp-out/holdsplit-RUN.txt`):

| Configuration | Class | Comparison run | Publishers with one bundle: comparison → hold | Publishers with two or more bundles: comparison → hold |
|---|---|---|---|---|
| 400 | 50/15 | IWANT+BP, no hold | 0.012 → 0.008 % | 0.029 → 0.033 % |
| 400 | 50/25 | IWANT+BP, no hold | 0.006 → 0.009 % | 0.010 → 0.034 % |
| 400 | 1 Gbit | IWANT+BP, no hold | 0.000 → 0.000 % | 0.000 → 0.000 % |
| 400, seed 2 | 50/15 | baseline | 0.047 → 0.015 % | 0.140 → 0.047 % |
| 400, seed 2 | 50/25 | baseline | 0.026 → 0.002 % | 0.077 → 0.002 % |
| 400, seed 2 | 1 Gbit | baseline | 0.000 → 0.000 % | 0.000 → 0.000 % |
| 600 | 50/15 | baseline | 0.255 → 0.043 % | 0.385 → 0.178 % |
| 600 | 50/25 | baseline | 0.117 → 0.028 % | 0.195 → 0.085 % |
| 600 | 1 Gbit | baseline | 0.000 → 0.000 % | 0.000 → 0.000 % |
| 800 | 50/15 | baseline | 0.805 → 0.146 % | 1.378 → 0.617 % |
| 800 | 50/25 | baseline | 0.370 → 0.077 % | 0.606 → 0.246 % |
| 800 | 1 Gbit | baseline | 0.001 → 0.000 % | 0.002 → 0.000 % |
| 1000/100, usual loss | 1000/100 | IWANT+BP, no hold | 0.700 → 0.502 % | 0.970 → 1.427 % |
| 1000/100, usual loss | 1 Gbit | IWANT+BP, no hold | 0.011 → 0.013 % | 0.014 → 0.064 % |
| 1000/100, usual loss | 1000/100 | none (control: hold without BP) | 0.480 % | 1.384 % |
| 1000/100, usual loss | 1 Gbit | none (control: hold without BP) | 0.011 % | 0.057 % |
| 1000/200, a fifth of the loss | 1000/200 | baseline | 0.104 → 0.013 % | 0.164 → 0.049 % |
| 1000/200, a fifth of the loss | 1 Gbit | baseline | 0.001 → 0.004 % | 0.001 → 0.015 % |
| 1000/50, loss off | 1000/50 | baseline | 0.031 → 0.002 % | 0.042 → 0.010 % |
| 1000/50, loss off | 1 Gbit | baseline | 0.005 → 0.001 % | 0.005 → 0.003 % |
| 1000/50, loss off | 1000/50 | IWANT+BP, no hold | 0.002 → 0.002 % | 0.004 → 0.010 % |
| 1000/50, loss off | 1 Gbit | IWANT+BP, no hold | 0.001 → 0.001 % | 0.002 → 0.003 % |
| 100/100, loss off | 100/100 | baseline | 0.010 → 0.002 % | 0.013 → 0.009 % |
| 100/100, loss off | 1 Gbit | baseline | 0.005 → 0.001 % | 0.005 → 0.004 % |
| 50/100, loss off | 50/100 | baseline | 0.187 → 0.018 % | 0.294 → 0.101 % |
| 50/100, loss off | 1 Gbit | baseline | 0.011 → 0.001 % | 0.013 → 0.010 % |

- **Against the same flags without the hold** (400 signatures on seed 1, 1000/100 and 1000/50), the held bundles miss
  more (1000/100: 0.970 to 1.427 %; 1000/50: 0.004 to 0.010 %; 400 on 50/25: 0.010 to 0.034 %), while single bundles
  miss less or about the same.
- **Against the baselines,** which combines disciplined IWANT with the hold, single bundles' misses fall to a third or
  less, and held bundles' mostly to between a quarter and seven tenths, so the held bundles lose ground. The exception
  is 400 signatures on seed 2, with few held bundles (46 batches of two), where both fall to a third or less.
- **1 Gbit nodes** also miss more of the held bundles at 1000/100 and 1000/200 (0.064 and 0.015 %), still far inside
  the bar.
- **The control run** (hold without batch publish) misses as much as the run with batch publish: 1.384 against 1.427 %
  on held bundles and 0.480 against 0.502 % on single bundles. The cost comes from publishing later and all at once,
  not from the round-robin order.

### Batch publish: columns, blocks and aggregates

Times are in ms after publish; the columns' publish is block + 50 ms (`.amp-out/batchiwant-RUN.txt`). "Last column's
first arrival" is when the last of a slot's columns first reaches a node other than its publisher, over the slots.

| Run | PQ messages in a batch | Last column's first arrival p50 / p90 / max | Class | All custody columns held p50 / p90 / p99 | Block p50 / p90 / p99 | Aggregate p50 / p90 / p99 |
|---|---|---|---|---|---|---|
| Q2048x20-m400-s1 | no batch publish | 208 / 534 / 637 | 50/15 | 288 / 576 / 789 | 435 / 750 / 1066 | 233 / 854 / 1305 |
| | | | 50/25 | 326 / 612 / 812 | 413 / 708 / 989 | 182 / 801 / 1180 |
| | | | 1 Gbit | 342 / 650 / 932 | 348 / 621 / 819 | 99 / 194 / 415 |
| Q2048x20-m400-bpdi-s1 | 0 of 2,466 | 152 / 584 / 710 | 50/15 | 263 / 566 / 771 | 442 / 735 / 1065 | 233 / 906 / 1586 |
| | | | 50/25 | 298 / 597 / 811 | 420 / 701 / 1006 | 185 / 831 / 1280 |
| | | | 1 Gbit | 320 / 657 / 942 | 354 / 608 / 853 | 101 / 207 / 455 |
| Q2048x20-m400-bpdi-hold-s1 | 138 of 2,466 | 143 / 409 / 600 | 50/15 | 258 / 546 / 752 | 446 / 735 / 1040 | 243 / 929 / 1612 |
| | | | 50/25 | 296 / 587 / 788 | 426 / 705 / 960 | 184 / 849 / 1345 |
| | | | 1 Gbit | 320 / 640 / 995 | 363 / 616 / 771 | 100 / 210 / 475 |
| Q2048x20-m1600-s1 | no batch publish | 148 / 554 / 709 | 50/15 | 318 / 733 / 1633 | 444 / 815 / 1447 | 862 / 2146 / 4157 |
| | | | 50/25 | 324 / 684 / 965 | 379 / 634 / 964 | 404 / 1142 / 2071 |
| | | | 1 Gbit | 331 / 708 / 1096 | 269 / 447 / 664 | 88 / 230 / 654 |
| Q2048x20-m1600-bpdi-s1-s2to14 | 0 of 3,912 | 168 / 582 / 715 | 50/15 | 296 / 708 / 1518 | 481 / 847 / 1348 | 1002 / 2711 / 4820 |
| | | | 50/25 | 298 / 663 / 937 | 403 / 709 / 1053 | 411 / 1331 / 2763 |
| | | | 1 Gbit | 302 / 702 / 1033 | 293 / 526 / 710 | 89 / 200 / 711 |
| S2048x20-h1000x100-di-hold-s1 | no batch publish | 192 / 670 / 721 | 1 Gbit | 323 / 708 / 1027 | 306 / 478 / 703 | 101 / 211 / 501 |
| | | | 1000/100 | 290 / 628 / 872 | 380 / 622 / 944 | 191 / 934 / 2062 |
| S2048x20-h1000x100-bpdi-hold-s1 | 1,210 of 5,413 | 134 / 457 / 652 | 1 Gbit | 275 / 611 / 923 | 292 / 500 / 689 | 99 / 205 / 574 |
| | | | 1000/100 | 259 / 584 / 818 | 372 / 628 / 962 | 188 / 934 / 2113 |
| Q2048x20-m400-s2 | no batch publish | 198 / 1316 / 1563 | 50/15 | 369 / 786 / 1399 | 431 / 652 / 976 | 219 / 823 / 1317 |
| | | | 50/25 | 398 / 908 / 1607 | 415 / 637 / 934 | 186 / 855 / 1236 |
| | | | 1 Gbit | 411 / 1055 / 1722 | 345 / 527 / 714 | 92 / 206 / 494 |
| Q2048x20-m400-bpdi-hold-s2 | 92 of 2,445 | 274 / 440 / 518 | 50/15 | 360 / 642 / 903 | 416 / 646 / 1025 | 223 / 879 / 1609 |
| | | | 50/25 | 399 / 689 / 953 | 399 / 626 / 939 | 184 / 881 / 1365 |
| | | | 1 Gbit | 412 / 705 / 1033 | 335 / 529 / 756 | 89 / 201 / 475 |

In every run with `--batch-publish`, batch publish acted on the proposer's 128 data columns in every slot with blobs (one
batch of 128 per slot) and on about 200–220 batches of 2–3 aggregates per run (2 % of the aggregates). Every proposer was
a 1 Gbit host. Column IWANTs are rare (0.2–1.6 ids per node-slot in every run), and the hold moves only PQ publishes at
4.0–4.5 s, so the column differences below are batch publish's, apart from noise.

- **The cleanest pair is 1000/100 with the hold:** the control run differs only in lacking batch publish. With batch
  publish, the last column's first copy arrived 58 ms earlier at the median (134 against 192 ms) and 213 ms earlier at
  p90. Nodes held all their custody columns 31–48 ms earlier at the median and 44–104 ms earlier at p90 and p99.
- **Seed 2 at 400 signatures had a slow proposer.** n1246, a Prysm node with 70 peers on 1 Gbit in Seoul, proposed
  slots 11, 14, 15 and 17. In the baseline, the last column's first copy arrived 1,563, 1,316, 1,316 and 880 ms after
  publish; with batch publish 518, 428, 432 and 438 ms. Over all slots, nodes held all their custody columns after
  0.90–1.03 s at p99 instead of 1.40–1.72 s, and after 0.64–0.71 s at p90 instead of 0.79–1.06 s; the median moved by
  less than 10 ms. Presumably each of its few, long-distance connections carried many of the 128 columns, so without
  batch publish the last columns' copies queued behind many others. This pair also differs in disciplined IWANT and the
  hold (see above for why that should not matter for columns).
- **Seed 1 had no such proposer.** Its slowest column slots took at most 637 ms, from Lighthouse nodes with 200 peers in
  Seoul and Tokyo, and batch publish moved them both ways (Seoul 637 → 710 and 515 → 600 ms, Tokyo 505 → 340 ms).
  Custody columns completed 22–29 ms earlier at the median at 400 and 1,600 signatures, with tails within 20 ms at 400
  and up to 115 ms earlier (p99, 50/15) at 1,600.
- **The median slot's last column** moved both ways with batch publish (seed 1: 152 against 208 ms; seed 2: 274
  against 198 ms). What a node needs, all its custody columns, did not get later at the median in any pair.
- **Blocks** arrived within 40 ms of the comparison at the median in every pair.
- **Aggregates** arrived as before at the median (within 10 ms at 400 signatures), but EIP-7870 nodes got them 100–310 ms
  later at p99 in every disciplined run at 400, on both seeds, with and without the hold; 1 Gbit nodes within 60 ms.
  That is probably disciplined IWANT, which acts on every topic, rather than batch publish, which batched 2 % of the
  aggregates: at 1000/100 with the hold, aggregates arrive the same with and without batch publish. At 1,600 signatures,
  50/15 nodes got aggregates 140 ms later at the median, in line with their worse PQ delivery in that run.

So batch publish brings the columns out as designed. With these 1 Gbit proposers it saves tens of milliseconds in most
slots, and up to a second in the slots of a slow, poorly connected proposer. Its benefit should grow as the proposer's
uplink gets slower; no run had a proposer below 1 Gbit. The control run doubles as the attribution run for batch publish,
so the separate run with disciplined IWANT alone was not needed.

### Seed 2 at 400 signatures

Seed 2 draws other hosts, links, validator counts and publishers: 329 hosts on 50/15, 997 on 50/25 and 722 on 1 Gbit.
Its pair is the cf2 baseline against all three changes. The delivery, traffic, pull and subgroup tables above have its
rows.

| 400 signatures per subnet per slot (every node needs all at 8.0 s) | Seed 1: baseline | Seed 1: IWANT+BP+hold | Seed 2: baseline | Seed 2: IWANT+BP+hold |
|---|---|---|---|---|
| 50/15: worst slot (incomplete of online) | fail, 98.48 % (5 of 330) | **pass**, 99.39 % (2 of 330) | fail, 98.46 % (5 of 325) | **pass**, 99.39 % (2 of 327) |
| 50/25: worst slot (incomplete of online) | **pass**, 99.07 % (9 of 970) | **pass**, 99.69 % (3 of 973) | fail, 98.79 % (12 of 992) | **pass**, 99.80 % (2 of 990) |
| Signatures missed at 8.0 s, 50/15 / 50/25 | 0.046 / 0.025 % | 0.021 / 0.019 % | 0.085 / 0.049 % | 0.031 / 0.005 % |
| Upload 4–5 s, % of uplink, 50/15 / 50/25 | 134.7 / 100.5 % | 129.1 / 98.2 % | 143.4 / 105.2 % | 139.1 / 103.8 % |
| IWANT ids per node-slot, 50/15 / 50/25 | 169 / 126 | 115 / 84 | 173 / 123 | 116 / 87 |
| Peers parked at 4.0 s, 50/15 / 50/25 | – | 10.7 / 4.7 | – | 10.2 / 4.9 |
| PQ messages published in batches | – | 138 of 2,466 (5.6 %) | – | 92 of 2,445 (3.8 %) |

- **The seeds agree.** With the three changes, both EIP-7870 classes pass on both seeds, with 2–3 incomplete nodes in
  the worst slot. The baseline fails 50/15 on both seeds (5 incomplete, 3 allowed) and 50/25 on seed 2 (12, 9 allowed).
- **Seed 2 is harder for the baseline:** it misses about twice as many signatures as seed 1. The changes cut them to a
  third for 50/15 and to a tenth for 50/25.
- **The counters replicate.** IWANT ids, pulls and parked peers are within a few percent of seed 1: per 50/15
  node-slot, 65 pulls started, 52 retries and 26 broken asks, against 64, 51 and 26 on seed 1.
- **The hold** batched fewer messages on seed 2 (46 batches of two, all from 1 Gbit publishers) and delayed the average
  signature by 9 ms (18 ms on seed 1). Against the baseline, the held bundles' misses fell as much as the single
  bundles' (50/15: 0.140 to 0.047 % and 0.047 to 0.015 % of their messages).
- **Subgroups:** with the changes, the remaining incomplete 50/15 nodes are DSL hosts (97.06 %, 2 of 68) and slow CPUs
  (97.56 %, 1 of 41). In subgroups this small, a single incomplete node already fails the 99 % rule. 50/25's DSL hosts,
  which failed in the baseline (95.09 %, 11 of 224), now pass (99.10 %).
- **Columns:** seed 2 had the slow proposer described under batch publish above.

## Where a change did nothing

- **Batch publish without the hold, for the attestations:** no PQ message was batched (0 of 2,466 at 400 signatures;
  one batch of two of 5,413 at 1,600). For the columns it saved tens of milliseconds in most slots, and up to a
  second in the slots of one slow proposer; blocks did not move.
- **The round-robin order with the hold:** the control run without batch publish gave the same result.
- **The hold at 400 signatures:** one node more or less, within the spread between runs. Elsewhere it costs a little
  on the held bundles.
- **Disciplined IWANT** made saturated 50/15 uplinks at 1,600 signatures worse, and left 1000/100 with the usual access
  loss failing, though better.

## Caveats

- **Seeds.** Each configuration ran on one seed, except 400 signatures (baseline and all three changes on seeds 1 and
  2) and the 100/100 baseline. The two seeds agree at 400 (see Seed 2 at 400 signatures). Between seeds, and between
  cf2 and cf3 with both changes off, the worst slot moves by a few nodes (100/100 baseline: 11 and 8 incomplete on
  seeds 1 and 2; 400 baseline on 50/25: 9 and 12), and the signatures missed by up to a factor of two.
- **Results near the bar:** 50/15 at 400 signatures (1–2 incomplete of 3 allowed, on both seeds), 50/25 at 600 (7 of
  9), and 1000/200 at a fifth of the loss (8 of 13).
- **Comparisons.** The hold runs at 600, 800, 100/100, 1000/200 and 50/100 are compared with baselines that have
  neither change, so they show disciplined IWANT and the hold together. The hold alone was measured at 400, 1000/100
  and 1000/50.
- **Pull parameters.** These are Anton's (1 ask, 200 ms, 400 ms, 30 s), tuned for a different load. A longer
  broken-promise timeout and no parking were not tested; the 512-host test that would have done so was planned only if
  run 1 had regressed. `bin/cf4` can set the parameters.
- **Who batches.** Every proposer was a 1 Gbit node, and only 1 Gbit publishers had more than one bundle, so batch
  publish never acted for an EIP-7870 publisher.
- **The hold** models a node that publishes all its attestations of the slot in one call once the last is signed.
- **Memory cap.** The 1,600-signature run on 50/15 and 50/25 reached the memory cap in slot 16, and its baseline in slot
  14, so both are compared over slots 2–14. It was not repeated with the hold.
- **As in the earlier studies:**
  - today's BLS attestations are not simulated;
  - the simulated TCP has no tail loss probe or RACK, which makes it pessimistic on lossy lines;
  - the 50/100 result depends on Shadow's CoDel downlink queue;
  - 20 slots is short: build-up of late first deliveries is checked only within the run.

## Commands and files

```
# one run, as the queue starts it (run_pq1600.sh adds the stack of the two earlier studies):
#   taskset -c 48-95 nice -n 19 bash runs/run_pq1600.sh NAME 2048 20 46 \
#     --binary /home/yann/p2p-ministry-gossip2000/bin/cf3/wbsim --iwant disciplined --batch-publish [--batch-hold] [flags]
# queue: runs/batchiwant-queue.sh reads runs/queue-batchiwant.txt and analyses each run at its end; watchdog
#   runs/watchdog256.sh 235 30, runs/memlog.sh, runs/pq1600-guard.py (all stopped when the study ended)
# analysis: .amp-out/pq1600.py RUN --per-slot (env SPLIT=access or SPLITCPU=1 for subgroups), .amp-out/specs.py,
#   .amp-out/pqdiag.py, .amp-out/late.py, .amp-out/specs1024-slotcounts.py, .amp-out/batchiwant.py RUN [--slots A B]
# hold: .amp-out/holdstats.py NOHOLD HOLD (schedule); .amp-out/holdsplit.py [COMPARISON ...] HOLDRUN (misses by bundles)
# build: repo/sim/gossipsub-0.49.5-batch-iwant.patch on gossipsub 0.49.5 + the lazy-queue and sim-scoring patches;
#   bin/cf3/main.rs -> bin/cf3/wbsim; repo/sim/wbsim/src/main.rs (cf3 + pull parameters as flags) -> bin/cf4/wbsim
# registry: .amp-out/results-notes.md, section "PQ Gasper batch publish + disciplined IWANT"
# export: .amp-out/scratch/batchiwant-export.tar.gz (this report, the patch, the sources, scripts, queue file and every
#   analysis output of the new runs)
```
