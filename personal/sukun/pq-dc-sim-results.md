# PQ-DC simulation results

Aim: measure message delays and node bandwidth for PQ decoupled consensus on
GossipSub, with full slots and with attestations only.

## Setup

- Simulator: eth-slot-sim on Shadow, one process per node, go-libp2p-pubsub
  v0.17.1 (`01f2e9cb90ac`). 100 nodes, 50–78 peers each, country-pair
  latencies. 12 s slots.
- Supernodes: 1,024/1,024 Mbit/s. Home nodes: 25/50 or 50/100 Mbit/s (up/down).
- GossipSub: D=8 (D_low 6, D_high 12) or D=2 (1/3 full slot, 2/3 attestations
  only). D_lazy 6, heartbeat 700 ms, IDONTWANT above 1 KB, no flood publish.
  Per-peer send queue 20,000 RPCs (go default is 32), so the sim queues and does
  not drop.
- 1 MB = 1,000,000 B.

## Full slots

### Configuration

- 16,000 validators, 1 FC subnet, 8 rounds per finality slot.
- Validators are spread uniformly: 160 per node, home nodes included. Thus
  home nodes hold 48–79% of validators, and send that share of the votes and
  aggregates (only 21% of aggregates come from supernodes at 50/100). This is
  not realistic: a home node has 1–3 validators and supernodes hold the rest.
- FC attestations: 1,941 per slot, 2,509 B. Each validator sends at one of 7
  times, 0–6 s into the slot.
- FC aggregates: 32 or 64 aggregators per slot. Each stops at 8.04 s and proves
  2,000 XMSS signatures (1.6 s), then publishes a 300,000 B proof on one global
  topic. No superset rule: every aggregate goes to every node. 6 ms verify per
  hop.
- AC votes (head votes): 1,024 per slot, 2,453 B, at 3 s.
- PTC: 512 votes, 2,454 B.
- ePBS: consensus block, 500 KB payload, 128 columns (3 blobs).
- The proposer of slot n + 2 merges the aggregates of round n into its block.
- 6 slots. Numbers are for slot 3 (zero-based, the 4th slot) unless the table
  says otherwise.

### Slot 3

| | 25/50<br>48 home / 52 super<br>64 agg, D=8 | 50/100<br>79 home / 21 super<br>64 agg, D=8 | 25/50<br>48 home / 52 super<br>64 agg, D=2 | 50/100<br>79 home / 21 super<br>64 agg, D=2 | 50/100<br>79 home / 21 super<br>32 agg, D=8 | 50/100<br>79 home / 21 super<br>32 agg, D=2 |
|---|---|---|---|---|---|---|
| Aggregates published | 51 | 51 | 51 | 51 | 28 | 28 |
| AC votes in by 6 s | 42.3% | 70.7% | 46.9% | 40.5% | 81.0% | 53.3% |
| AC vote p50, from slot start (ms) | 7,062 | 4,018 | 7,048 | 6,879 | 3,328 | 5,833 |
| Consensus block p50 / p99 (ms) | 470 / 21,156 | 1,254 / 4,736 | 1,488 / 19,252 | 2,616 / 7,371 | 938 / 3,855 | 2,462 / 5,023 |
| FC attestation p50 (ms) | 5,340 | 2,822 | 3,552 | 4,398 | 2,306 | 3,525 |
| Aggregate bits ÷ FC attestations, min–max | 0.01–0.89 | 0.08–0.94 | 0.01–0.98 | 0.11–0.93 | 0.13–0.97 | 0.28–0.96 |
| Aggregate delay p50 / p90 (ms) | 4,198 / 31,524 | 9,951 / 23,219 | 3,370 / 40,780 | 9,500 / 17,999 | 5,347 / 13,797 | 5,760 / 11,557 |
| Aggregates held by a home node | 22.1 / 51 | 50.9 / 51 | 40.9 / 51 | 51 / 51 | 28 / 28 | 28 / 28 |
| FC attestations included (of 1,941) | 1,708 | 1,819 | 47 | 1,724 | 1,869 | 1,829 |
| Home: unique aggregate MB | 6.6 | 15.3 | 12.3 | 15.3 | 8.4 | 8.4 |
| Home: aggregate MB received | 17.7 | 73.1 | 20.2 | 78.1 | 58.4 | 63.5 |
| Home: link use up / down | 92% / 77% | 91% / 86% | 84% / 70% | 88% / 84% | 91% / 80% | 85% / 78% |
| Home: data queued ÷ uplink capacity | 3.0× | 2.6× | 1.2× | 1.2× | 2.0× | 1.1× |
| Home: unsent backlog at slot end (MB) | 266 | 405 | 54 | 108 | 275 | 66 |
| Supernode: unsent backlog at slot end (MB) | 358 | 337 | 233 | 248 | 137 | 110 |

Delays are from publish, unless the row says otherwise. Link use and MB rows are
for the 12 s of slot 3, per node.

### Per slot (slots 0–5)

| Home up/down, nodes, aggregators, D | AC votes in by 6 s | Home backlog at slot end (MB) |
|---|---|---|
| 25/50, 48 home / 52 super, 64 agg, D=8 | 93, 64, 50, 42, 52, 55% | 34, 114, 187, 266, 363, 452 |
| 50/100, 79 home / 21 super, 64 agg, D=8 | 100, 90, 67, 71, 75, 69% | 57, 169, 275, 405, 533, 673 |
| 25/50, 48 home / 52 super, 64 agg, D=2 | 97, 62, 52, 47, 55, 56% | 12, 28, 38, 54, 79, 101 |
| 50/100, 79 home / 21 super, 64 agg, D=2 | 100, 69, 47, 41, 46, 46% | 34, 69, 87, 108, 138, 164 |
| 50/100, 79 home / 21 super, 32 agg, D=8 | 100, 94, 88, 81, 79, 82% | 45, 115, 191, 275, 355, 434 |
| 50/100, 79 home / 21 super, 32 agg, D=2 | 100, 87, 71, 53, 60, 59% | 25, 40, 50, 66, 80, 90 |

### Missing arrivals, all 6 slots

| | 25/50<br>48 home / 52 super<br>64 agg, D=8 | 50/100<br>79 home / 21 super<br>64 agg, D=8 | 25/50<br>48 home / 52 super<br>64 agg, D=2 | 50/100<br>79 home / 21 super<br>64 agg, D=2 | 50/100<br>79 home / 21 super<br>32 agg, D=8 | 50/100<br>79 home / 21 super<br>32 agg, D=2 |
|---|---|---|---|---|---|---|
| PTC votes | 14,077 | 0 | 33,734 | 1,980 | 0 | 0 |
| FC attestations | 32,781 | 1,876 | 7,227 | 0 | 104 | 0 |
| FC aggregates | 5,580 | 15 | 1,494 | 1 | 1 | 0 |
| AC votes | 1,892 | 142 | 2,387 | 0 | 0 | 0 |
| Columns | 5 | 0 | 82 | 3 | 0 | 0 |
| Blocks / payloads | 0 | 0 | 2 / 2 | 0 | 0 | 0 |
| Result | FAIL | FAIL | FAIL | FAIL | FAIL | OK |

The 50/100, 32-aggregator, D=2 run is OK only because every message arrives. It does not arrive on time: 53% of
AC votes are in by 6 s in slot 3.

### Findings

1. **Home uplinks cannot carry what GossipSub queues.** In slot 3 a home node
   queues 1.1–3.0× its uplink capacity. At 25/50, the votes alone (FC
   attestations, AC votes and PTC votes) are 1.7× the uplink at D=8.
2. **The backlog grows each slot.** No run reaches a steady state. With D=8 it
   grows by 70–140 MB per slot.
3. **Votes wait behind aggregates.** The send queue is first in, first out. AC
   votes in by 6 s fall from 93–100% at slot 0 to 41–81% at slot 3.
4. **Most aggregate bytes are duplicates.** At 50/100 a home node receives each
   aggregate 4.8–7.6 times. The bytes received follow the link capacity, not
   the need: 25/50 receives less because it delivers less.
5. **32 aggregators are better than 64,** but the backlog still grows: 275 MB
   (D=8) and 66 MB (D=2) at the end of slot 3.
6. **D=2 cuts the backlog by 3.8–4.9× but slows small messages.** AC votes in by
   6 s fall from 70.7% to 40.5% (64 aggregators).
7. **FC inclusion at 25/50, 64 aggregators, D=2 is 47 / 1,941.** Not investigated.

### Limits of these runs

- go-libp2p-pubsub sends every queued copy. It does not remove a queued copy
  when IDONTWANT arrives, does not drop old copies, and asks every peer that
  sends IHAVE with IWANT. rust-libp2p 0.50 and nim-libp2p remove queued copies
  on IDONTWANT and limit IWANT; rust-libp2p also drops a forward that waits
  more than 1 s. These runs do not show those behaviors.
- The per-peer queue is 20,000 RPCs. With the go default (32), a node drops new
  messages when the queue is full, and does not build a backlog.

## Attestations only

- 100 nodes in one attestation subnet. 2,000 validators, 20 per node (uniform,
  as in the full-slot runs). Each sends
  one XMSS attestation (2,404 B signature) per slot. 8 slots.
- 20 supernodes, 80 home nodes at 50/100.
- No other traffic. There is no block, so all 2,000 attestations go out in one
  burst at 4 s into the slot.
- Both runs: all 1,584,000 expected arrivals, 0 missing.

| Delay (ms) | 50/100<br>80 home / 20 super<br>D=2 (2/3) | 50/100<br>80 home / 20 super<br>D=8 (6/12) |
|---|---|---|
| p50 | 1,221 | 515 |
| p90 | 2,741 | 2,036 |
| p99 | 3,984 | 3,945 |
| max | 7,455 | 8,684 |
