# PQ Gasper on one attestation subnet with disciplined IWANT and batch publishing (2,048 hosts, Shadow)

*Final, Nov 26, 2026, {{now}} CET: 16 runs at 2,048 hosts × 20 slots (one stopped at the memory cap) and smoke tests at
64 hosts × 6 slots.*

This follows up [pq-gasper-one-subnet.md](pq-gasper-one-subnet.md), the load ladder on EIP-7870 links (50/15 and
50/25 Mbit/s), and [pq-gasper-subnet-specs.md](pq-gasper-subnet-specs.md), the link study. It adds two changes from
Anton Nashatyrev's jvm-libp2p branch `pq-gasper`, neither of which changes the protocol or its security assumptions:

- **Disciplined IWANT:** a node asks one announcer of a missing message at a time, moves on after 200 ms and parks
  peers that do not deliver.
- **Batch publishing:** a node's simultaneous publishes go out round-robin, so every message has a first copy out
  before any has a second. This is the change in the ethresear.ch post
  [Improving DAS performance with gossipsub batch publishing](https://ethresear.ch/t/improving-das-performance-with-gossipsub-batch-publishing/21713).

The question is how far each change moves the two studies' boundaries.

**Load and requirement.** One PQ Gasper attestation subnet carries 1,600 signatures per subnet per slot (800,000
validators / 32 slots / 16 subnets). The load ladder also runs 400, 600 and 800. Each signature is 2,404 B, bundled up to
16 per publisher, and published 4.0–4.5 s into the slot. Every node subscribes, and every node of every class must hold
all of the slot's signatures at 8.0 s. Hosts not in a data centre are called EIP-7870 nodes here; the earlier reports
call them home nodes. As before, the 1 Gbit hosts are those with more than 8 validators plus 20 % of the rest.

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

{{table:headline}}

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

{{table:smoke}}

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

{{table:load-delivery}}

{{table:load-traffic}}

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

{{table:load-pulls}}

Parking grows with the load. At 4.0 s, a 50/15 node has 7 % of its peers parked at 400 signatures, 11 % at 600, 16 % at
800 and 30 % at 1,600. Up to 800, most pulls end because the mesh delivers the message from a peer the node did not ask:
only 16–28 of 68–130 pulls are answered by an asked peer. Broken asks grow much faster than pulls, though: 28, 73, 144
and 705 per 50/15 node-slot.

{{table:load-subgroups}}

### Link study: every EIP-7870 node on one link, 1,600 signatures

{{table:link-delivery}}

{{table:link-traffic}}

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

{{table:link-pulls}}

{{table:link-subgroups}}

### Attestation batching: what the hold does

All at 2,048 hosts, seed 1 unless noted, over slots 2–19 (`.amp-out/holdstats-m*-s1.txt` and
`.amp-out/holdstats-Q2048x20-m400-bpdi-hold-s2.txt`). The link-study runs share the 1,600-signature schedule.

{{table:holdstats}}

- **Who batches:** under bundles of 16, at 1,600 signatures 23 of 257 publishers per slot have more than one bundle.
  They hold 22 % of the messages and 55 % of the signatures, and all are 1 Gbit hosts: the 37 EIP-7870 publishers per
  slot always have one bundle. At 400 signatures it is 3.8 publishers and 5.6 % of the messages on seed 1, and 2.6 and
  3.8 % on seed 2, all in batches of two.
- **The delay:** at 1,600 signatures the hold delays 44 % of signatures: by 84 ms on average over all signatures, by
  151 ms for the batching publishers' signatures, and by at most 442 ms.

Messages missed at 8.0 s, split by how many bundles the publisher has in the slot (`.amp-out/holdsplit-RUN.txt`):

{{table:holdsplit}}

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

{{table:columns}}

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

{{seed2}}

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
