# PQ-DC simple

Aim: show a decoupled-consensus (DC) slot that uses the PQ-Gasper aggregation
of the `pq` branch without change. Use it to find what to optimize.

## Rules

- **AC** (head votes, PTC, view freeze): from `pq-dc`.
- **FG aggregation**: copied from `pq`, because `pq-dc` has only TODOs for it.
- **Only FG attestations are aggregated and go in blocks.** Head votes
  propagate from 3 s to 6 s, in parallel to the block. They are not aggregated
  and not in any block.
- **Two changes from `pq-dc`**: round = 32 slots = 1 epoch (`pq-dc` has 8), and
  head votes are not in the block (`pq-dc` has `head_votes` in
  `BeaconBlockBody`, beacon-chain.md:826).
- 12 s slots, mainnet presets, 1,000,000 active validators.

Sources, all in `ethereum/consensus-specs`:

| Tag | Branch | Commit | What |
|---|---|---|---|
| `pq` | `pq` | `4c296784b` | PQ-Gasper (`specs/_features/pq/`) |
| `pq-dc` | `pq-dc` | `bde2349e1` | PQ + EIP-8453 decoupled consensus (`specs/_features/pq/`) |
| `gloas`, `phase0` | `pq` | `4c296784b` | `specs/gloas/`, `specs/phase0/` |

## Parameters

| Name | Value | Source |
|---|---|---|
| Slot | 12,000 ms | `phase0` `SLOT_DURATION_MS`, beacon-chain.md:690 |
| Round | 32 slots | **Changed.** `pq-dc` `SLOTS_PER_ROUND` = 8, beacon-chain.md:691 |
| Active validators | 1,000,000 | Assumption, as in `pq-data-per-slot.md` |
| FG votes per slot | 31,250 | 1,000,000 / 32 |
| FG committees per slot | 16 | `pq` `MAX_COMMITTEES_PER_SLOT_PQ`, beacon-chain.md:448. (`pq-dc`: 2,048 per round = 64 per slot at 32-slot rounds) |
| FG committee size | 1,953 | 1,000,000 / (32 × 16) |
| Attestation subnets | 16, one committee each | `pq` `ATTESTATION_SUBNET_COUNT_PQ`, p2p-interface.md:52 |
| Subnets per node | 2 | `phase0` `SUBNETS_PER_NODE` |
| Aggregators per committee | 4 | `pq` `AGGREGATORS_PER_COMMITTEE`, beacon-chain.md:392 |
| Head-vote committee | 1,024 | `pq-dc` `HEAD_VOTE_COMMITTEE_SIZE`, beacon-chain.md:702 |
| PTC | 512 | `gloas` `PTC_SIZE`, beacon-chain.md:600 |
| XMSS signature | 2,404 B | `pq` `XMSS_SIGNATURE_SIZE`, beacon-chain.md:398 |
| STARK proof | ~300 KB | leanVM measurement (`pq-data-per-slot.md`). `pq` cap `MAX_STARK_PROOF_SIZE` = 1 MiB is a placeholder, beacon-chain.md:460 |
| Attestations per block | 16 | `pq` `MAX_ATTESTATIONS_PQ`, beacon-chain.md:470 |
| Copies per message (κ) | 2–3 | Assumption: gossip duplicates, every topic. Lower and upper bound |
| Home node | 50 ↓ / 25 ↑ Mbit/s | `benchmarking/eth-slot-sim.md:22` |
| Link per node (arrival model) | 50 Mbit/s | Assumption, up and down. FIFO queue |
| Payload | 500 KB | Assumption. Builder sends it when it sees the block (`gloas` builder.md:254); due at 6.0 s (`PAYLOAD_DUE_BPS`) |
| FG aggregates in flight | 9–12 s | Assumption. From 7.2 s; may run into the next slot |

## One slot

Times are from the start of the slot. *Copied* means that `pq-dc` has a TODO
and we use the `pq` rule.

| Time | Event | Constant | Source |
|---|---|---|---|
| 0.0 s | Block. Carries FG aggregates of slot − 2, with one merged proof. No head votes | delay 2 | *Copied.* `pq` `MIN_ATTESTATION_INCLUSION_DELAY_PQ` = 2, beacon-chain.md:454. No head votes: **changed**, `pq-dc` beacon-chain.md:826 |
| 0.0 s | Builder sends the payload (500 KB) when it sees the block | | `gloas` builder.md:254 |
| 3.0 s | Head votes due, global topic `head_vote`, in parallel to the block | `HEAD_VOTE_DUE_BPS` = 2500 | `pq-dc` fork-choice.md:116 |
| 3.0 s | FG votes due, `attestation_{subnet_id}` | `ATTESTATION_DUE_BPS_GLOAS` = 2500 | *Copied.* `pq-dc` TODO, validator.md:578 |
| 4.8 / 5.4 / 6.0 / 6.6 s | FG aggregator *p* = 0..3 stops collecting | `AGGREGATION_CUTOFF_BPS` 4000 + *p* · `AGGREGATOR_DELAY_BPS` 500 | *Copied.* `pq` validator.md:91, 93 |
| 6.0 s | Support cutoff. Head votes stop propagating. Payload due for the PTC | `SUPPORT_CUTOFF_BPS` = 5000, `PAYLOAD_DUE_BPS` = 5000 | `pq-dc` fork-choice.md:117; `gloas` validator.md:47 |
| 7.2 / 7.8 / 8.4 / 9.0 s | FG aggregator *p* sends, unless a received aggregate is a superset. Aggregates are in flight for 9–12 s (assumed) and may run into the next slot | `AGGREGATE_DUE_BPS_PQ` 6000 + *p* · 500 | *Copied.* `pq` validator.md:92. `pq-dc` topic `attestation_aggregate` is TODO, p2p-interface.md:594 |
| 9.0 s | View freeze | `VIEW_FREEZE_BPS` = 7500 | `pq-dc` fork-choice.md:118 |
| 9.0 s | PTC votes due (XMSS). They propagate until 12 s | `PAYLOAD_ATTESTATION_DUE_BPS` = 7500 | `gloas` validator.md:48 |
| 24.0 s | Block N+2 includes FG votes of slot N | | |

## Four slots

Each slot repeats the same pattern, 12 s later. FG work of one cohort spans
three slots, so three cohorts are always in flight.

| | Slot N | Slot N+1 | Slot N+2 | Slot N+3 |
|---|---|---|---|---|
| FG cohort N | vote, aggregate | aggregates arrive, proposer N+2 merges | in block N+2 | |
| FG cohort N+1 | | vote, aggregate | aggregates arrive, proposer N+3 merges | in block N+3 |
| FG cohort N+2 | | | vote, aggregate | aggregates arrive, proposer N+4 merges |
| FG cohort N+3 | | | | vote, aggregate |
| Head votes | propagate 3–6 s | propagate 3–6 s | propagate 3–6 s | propagate 3–6 s |

Block N+2 proof = merge16(FG cohort N). Head votes are not in any block.
Aggregates of slot N may run into slot N+1. That is fine: only proposer N+2
needs them.

## Data per slot

A node receives each message of a topic κ times (gossip duplicates): κ = 2 is
the lower bound and κ = 3 the upper bound, on every topic. On average a node
also sends what it receives, because each copy that a node receives, another
node sent. Data columns (blobs) are not counted. 1 MB = 1,000,000 B.

| Object | Size | Count | Topic | Unique MB | κ = 2 | κ = 3 |
|---|---|---|---|---|---|---|
| FG vote (`SingleAttestation`) | 2,509 B | 1,953 per subnet | `attestation_{subnet_id}`, 2 subnets | 9.80 | 19.6 | 29.4 |
| Head vote (`HeadVoteMessage`) | 2,453 B | 1,024 | `head_vote`, global | 2.51 | 5.02 | 7.54 |
| PTC vote (`PayloadAttestationMessage`) | 2,454 B | 512 | global | 1.26 | 2.51 | 3.77 |
| FG aggregate (`SignedAggregateAndProof`) | ~303 KB | 16–64 | `attestation_aggregate`, global | 4.85–19.4 | 9.69–38.8 | 14.5–58.1 |
| Block | ~0.32 MB | 1 | `beacon_block`, global | 0.32 | 0.64 | 0.96 |
| Payload (`SignedExecutionPayloadEnvelope`) | 500 KB | 1 | `execution_payload`, global | 0.50 | 1.00 | 1.50 |
| **One node, MB per slot** | | | | **19.2–33.8** | **38.5–67.5** | **57.7–101.3** |
| **One node, average Mbit/s (down ≈ up)** | | | | **12.8–22.5** | **25.6–45.0** | **38.5–67.5** |
| **Share of a 50 Mbit/s link** | | | | **26–45%** | **51–90%** | **77–135%** |

Sizes: `SingleAttestation` = 8 + 8 + 81 (data) + 2,404 + 8 (round).
`HeadVoteMessage` = 8 + 41 + 2,404. `PayloadAttestationMessage` = 8 + 42 + 2,404
(the PTC signs with XMSS too). `SignedAggregateAndProof` ≈ 300,000 (proof) +
2,404 (signature) + ~430 (index, bits, data, committee bits, round). Ranges are
16–64 aggregates. At the 1 MiB spec cap: 67.5 MB unique.

### Rate over one slot, one node

Includes the aggregates of the previous slot. Lower bound: κ = 2, 16 aggregates
spread over 12 s. Upper bound: κ = 3, 64 aggregates over 9 s.

| Time in slot | What | Lower, Mbit/s | Upper, Mbit/s |
|---|---|---|---|
| 0.0–3.0 s | Block, payload, aggregates of slot − 1 | 9.5 | 56 |
| 3.0–4.2 s | FG votes, head votes, payload, aggregates of slot − 1 | 108 | 205 |
| 4.2–4.8 s | FG votes, head votes, payload (+ aggregates, lower) | 108 | 153 |
| 4.8–6.0 s | Head votes, payload (+ aggregates, lower) | 21 | 22 |
| 6.0–7.2 s | Aggregates of slot − 1 (lower) | 6.5 | 0 |
| 7.2–9.0 s | Aggregates | 6.5 | 52 |
| 9.0–12.0 s | Aggregates, PTC votes | 13 | 62 |

### Arrival on a 50 Mbit/s link, one node

FIFO queue. Seconds from the start of the batch's slot. The upper bound sends
101 MB per slot into a link that carries 75 MB per slot, so its queue grows
4.2 s per slot. The column shows slot N with an empty queue at the start of
slot N−1.

| Batch | Deadline | Lower | Upper (slot N) |
|---|---|---|---|
| Block | 3.0 s | 0.10 s | 6.97 s · late |
| Payload | 6.0 s | 0.26 s | 7.21 s · late |
| Head votes | 6.0 s | 3.80 s | 8.42 s · late |
| FG votes | 4.8 s (agg 0) – 6.6 s (agg 3) | 6.94 s · late | 13.1 s · late |
| FG aggregates | 22.5 s (merge, proposer N+2) | 8.75 s | 15.5–22.4 s |
| PTC votes | 12.0 s | 9.40 s | 23.0 s · late |

## Compute per slot

leanVM `29077b733` numbers from `pq-data-per-slot.md`, scaled linearly from
1,400 signatures.

| Who | Work | Laptop | AX42 | Budget |
|---|---|---|---|---|
| FG aggregator | Prove 1,953 XMSS | 1.69 s | 1.56 s | 2.4 s (cutoff → send) |
| Proposer N+2 | Merge FG 16 → 1 | 1.46 s | 1.33 s | 16.2–19.2 s after the start of N → 24 s |
| Every node | XMSS verify: 3,906 FG + 1,024 HV + 512 PTC = 5,442 | ? | ? | |
| Every node | STARK verify: 16–64 aggregates + 1 block | ? | ? | |

Network-wide, 64 FG proofs are made in each slot. Nobody proves head votes.

## Problems

1. **Vote burst at 3 s.** FG votes and head votes have the same deadline. A
   node on 2 subnets gets 11.3 MB of unique votes from 3.0 s to 4.8 s. With
   2–3 copies and the aggregates of the previous slot, that is 108–205 Mbit/s.
   On a 50 Mbit/s link the burst takes 3.9 s (κ = 2): FG votes arrive at
   6.9 s, after every aggregator cutoff (4.8–6.6 s).
2. **All aggregators prove.** Cutoff *p* (4.8–6.6 s) is before the send of
   *p* − 1 (7.2–8.4 s). No aggregator can skip its proof. The stagger can only
   save bandwidth. 64 FG proofs per slot.
3. **The skip rule is fragile.** Aggregator *p* skips only if one received
   aggregate is a superset. It collects 0.6 s longer than *p* − 1, so one late
   vote is enough to send another full proof. Expect 16–64 FG aggregates on a
   global topic: 4.85–19.4 MB unique, 9.7–58.1 MB with 2–3 copies (67.5 MB
   unique at the spec cap).
4. **Aggregates run into the next slot.** They go out from 7.2 s and are in
   flight for 9–12 s, so they overlap the next vote burst. That is fine for the
   proposer: only proposer N+2 needs them, at ~22.5 s. But they share the link
   with the next votes: 6.5–52 Mbit/s on top of the burst.
5. **The FG proof has 3.3–6.3 s of slack.** With aggregates in flight for
   9–12 s, proposer N+2 has all of them at 16.2–19.2 s, merges by 17.7–20.7 s
   and uses the proof at 24 s. With delay 1 this does not work: the aggregates
   arrive after block N+1.
6. **Merge fan-in is at the limit.** 16 FG proofs = the leanVM maximum of 16
   inputs per merge. A second `AttestationData` in a committee (for example
   target votes and timeouts), or late aggregates from older slots, need a
   second merge step.
7. **Aggregators are known in advance.** Selection is deterministic, with epoch
   lookahead. A DoS on 4 nodes removes 1,953 FG votes from the slot. `pq-dc`
   has selection as a TODO.
8. **Costs we do not know.** XMSS verify time, STARK verify time (every hop
   verifies each aggregate) and real proof size. 1 MiB is a placeholder.
9. **Home nodes cannot keep up.** With 2–3 copies a node receives 26–68 Mbit/s
   on average and sends about as much. That is 51–90% (κ = 2) to 77–135%
   (κ = 3) of a 50 Mbit/s link. Above 100% the queue grows every slot: at
   κ = 3 with 64 aggregates it grows 4.2 s per slot and every deadline is
   missed. A home node has 25 Mbit/s up.
