# PQ data per slot

Aim: find how much data a node must process in one slot.

## Parameters

| Symbol | Meaning | Values |
|---|---|---|
| N | Validators | 1,000,000 |
| E | Slots in which each validator votes one time | 8, 16, 32 |
| S | Subnets | 16, 32, 64 |
| K | Attestation aggregators per subnet | 4 |

Units: 1 KB = 1,000 B. 1 MB = 1,000 KB. 1 MB = 8 Mbit.

## Objects

| Object | Size | Count per slot | Made by | Topic |
|---|---|---|---|---|
| Vote | 1,500 B | N / E | Each validator that votes in the slot | Its subnet |
| Attestation aggregate | 300 KB | S · K | K attestation aggregators per subnet | Its subnet. Sampling gets 1 per subnet to proof aggregator 1 |
| Level-1 proof | 300 KB | 4 (S = 32, 64) | Proof aggregator 1 | To proof aggregator 2 |
| Merged aggregate | 300 KB | 1 | Proof aggregator 2 (proof aggregator 1 if S = 16) | Global |
| Block | 300 KB | 1 | Proposer | Global |
| Payload | 300 KB | 1 | Builder | Global |

## Volume per slot

One copy of each message. Gossip duplicates are not counted.

| E | S | Votes | Votes per subnet | Votes, all subnets | Votes, 1 subnet | Attestation aggregates, 1 subnet | Merged + block + payload |
|---|---|---|---|---|---|---|---|
| 8 | 16 | 125,000 | 7,813 | 187.5 MB | 11.7 MB | 1.2 MB | 0.9 MB |
| 8 | 32 | 125,000 | 3,906 | 187.5 MB | 5.9 MB | 1.2 MB | 0.9 MB |
| 8 | 64 | 125,000 | 1,953 | 187.5 MB | 2.9 MB | 1.2 MB | 0.9 MB |
| 16 | 16 | 62,500 | 3,906 | 93.8 MB | 5.9 MB | 1.2 MB | 0.9 MB |
| 16 | 32 | 62,500 | 1,953 | 93.8 MB | 2.9 MB | 1.2 MB | 0.9 MB |
| 16 | 64 | 62,500 | 977 | 93.8 MB | 1.5 MB | 1.2 MB | 0.9 MB |
| 32 | 16 | 31,250 | 1,953 | 46.9 MB | 2.9 MB | 1.2 MB | 0.9 MB |
| 32 | 32 | 31,250 | 977 | 46.9 MB | 1.5 MB | 1.2 MB | 0.9 MB |
| 32 | 64 | 31,250 | 488 | 46.9 MB | 0.7 MB | 1.2 MB | 0.9 MB |

## Proof aggregation

One merge takes at most 16 child proofs (leanVM `MAX_RECURSIONS = 16`). Thus 64 → 1 in one level is not possible. Input is one copy. Times are linear scale from the measured 16 → 1.

| S | Proof aggregator 1 | Proof aggregator 2 | Time, laptop | Time, AX42 |
|---|---|---|---|---|
| 16 | 1 × (16 → 1), 4.8 MB in | — | 1.46 s | 1.33 s |
| 32 | 4 × (8 → 1), 2.4 MB in each | 1 × (4 → 1), 1.2 MB in | 0.73 + 0.37 = 1.10 s + 1 hop | 0.67 + 0.33 = 1.00 s + 1 hop |
| 64 | 4 × (16 → 1), 4.8 MB in each | 1 × (4 → 1), 1.2 MB in | 1.46 + 0.37 = 1.83 s + 1 hop | 1.33 + 0.33 = 1.66 s + 1 hop |

Final merge at the proposer or builder: merged aggregate + goldfish proof → 1 proof (2 → 1). Time: 0.18 s laptop, 0.17 s AX42. The block then has one proof. It still carries both claim lists (bitfield + message for each).

## Network time (S = 32, 8 ⇒ 4)

Time = 500 ms hop + data / bandwidth. 2 copies of each message. The receiver's download link is the limit.

| Step | Data received | 25 Mbps | 50 Mbps | 100 Mbps |
|---|---|---|---|---|
| Votes → attestation aggregator (E = 8) | 11.7 MB | 4.25 s | 2.38 s | 1.44 s |
| Votes → attestation aggregator (E = 16) | 5.9 MB | 2.38 s | 1.44 s | 0.97 s |
| Votes → attestation aggregator (E = 32) | 2.9 MB | 1.44 s | 0.97 s | 0.73 s |
| 8 attestation aggregates → proof aggregator 1 | 4.8 MB | 2.04 s | 1.27 s | 0.88 s |
| 4 level-1 proofs → proof aggregator 2 | 2.4 MB | 1.27 s | 0.88 s | 0.69 s |
| Merged aggregate | 0.6 MB | 0.69 s | 0.60 s | 0.55 s |
| Block | 0.6 MB | 0.69 s | 0.60 s | 0.55 s |
| Payload | 0.6 MB | 0.69 s | 0.60 s | 0.55 s |
| **Total (E = 8)** | | **9.63 s** | **6.32 s** | **4.66 s** |
| **Total (E = 16)** | | **7.76 s** | **5.38 s** | **4.19 s** |
| **Total (E = 32)** | | **6.82 s** | **4.91 s** | **3.95 s** |

Each total is 1 vote row + all rows below the vote rows, as 6 hops in sequence (3 s of hop latency). Compute time is not included.

## Measured compute

leanVM `29077b733`, experimental prover, `bins/leanvm/bench.sh`. Laptop: Ryzen 7 7840U, 8 cores, balanced power profile. Other machines: [leanVM benchmarks](https://leanethereum.github.io/leanVM/).

| Benchmark | Threads | Laptop | AX42 (Ryzen 7 PRO 8700GE) | M4 Max |
|---|---|---|---|---|
| Aggregation, 1,400 XMSS (209 KiB) | 8 | 1.21 s | 1.12 s | 0.82 s |
| Aggregation, 1,400 XMSS (209 KiB) | all | 1.21 s | 1.12 s | 0.75 s |
| Recursion 16 → 1 (303 KiB) | 8 | 1.45 s | 1.32 s | 0.89 s |
| Recursion 16 → 1 (303 KiB) | all | 1.46 s | 1.33 s | 0.83 s |

## Open

- Sampling strategy that gets 1 attestation aggregate from each subnet to proof aggregator 1.
- Who is proof aggregator 1 and proof aggregator 2?
- Goldfish votes need their own XMSS leaf range. The current PQ spec has none.
