# PQ-DC simulation results

Aim: measure message delays for PQ decoupled consensus on GossipSub, with full
slots and with attestations only.

## Setup

- eth-slot-sim on Shadow, one process per node, go-libp2p-pubsub v0.17.1.
  100 nodes, 50–78 peers each, country-pair latencies, 12 s slots.
- Supernodes: 1,024/1,024 Mbit/s. Home nodes: 25/50 or 50/100 Mbit/s (up/down).
- GossipSub D=8 (6/12) or D=2 (1/3 full slots, 2/3 attestations only).
  D_lazy 6, heartbeat 700 ms, IDONTWANT above 1 KB, no flood publish.
- Delay = arrival time − publish time, over all arrivals.

## Full slots

- 16,000 validators, spread uniformly (160 per node, home nodes included; not
  realistic, a home node has 1–3).
- Per slot: about 2,000 FC attestations (2,509 B) sent 0–6 s into the slot;
  1,024 AC votes (2,453 B) at 3 s; 512 PTC votes (2,454 B); consensus block,
  500 KB payload, 128 columns.
- 32 or 64 FC aggregators per slot. Each proves at 8.04 s for 1.6 s, then
  sends a 300,000 B aggregate on one global topic, to every node.
- 6 slots.

### p50 / p90 delay (ms), slots 0–5

| Message | 25/50<br>48 home / 52 super<br>64 agg, D=8 | 50/100<br>79 home / 21 super<br>64 agg, D=8 | 25/50<br>48 home / 52 super<br>64 agg, D=2 | 50/100<br>79 home / 21 super<br>64 agg, D=2 | 50/100<br>79 home / 21 super<br>32 agg, D=8 | 50/100<br>79 home / 21 super<br>32 agg, D=2 |
|---|---|---|---|---|---|---|
| Consensus block | 328 / 7,026 | 726 / 3,153 | 1,072 / 9,144 | 1,565 / 4,483 | 516 / 2,249 | 1,278 / 3,329 |
| Payload | 758 / 8,547 | 1,526 / 4,063 | 1,492 / 10,337 | 2,292 / 5,264 | 1,391 / 3,222 | 2,226 / 4,581 |
| Column | 129 / 215 | 137 / 223 | 585 / 912 | 628 / 1,264 | 136 / 218 | 552 / 987 |
| AC vote | 2,321 / 16,599 | 1,859 / 6,367 | 1,850 / 15,014 | 3,423 / 7,052 | 1,484 / 5,252 | 2,639 / 5,911 |
| PTC vote | 1,161 / 8,247 | 1,344 / 4,211 | 1,649 / 9,884 | 2,742 / 5,529 | 1,212 / 3,954 | 2,421 / 4,874 |
| FC attestation | 3,047 / 26,877 | 1,992 / 6,678 | 2,116 / 17,324 | 3,543 / 7,532 | 1,760 / 5,725 | 2,844 / 6,302 |
| FC aggregate | 4,350 / 33,638 | 8,217 / 18,798 | 4,038 / 34,426 | 7,654 / 15,783 | 4,500 / 11,651 | 4,547 / 10,080 |
| Missing arrivals | 54,335 | 2,033 | 44,928 | 1,984 | 105 | 0 |

### p50 / p90 delay (ms), slot 3 only

| Message | 25/50<br>48 home / 52 super<br>64 agg, D=8 | 50/100<br>79 home / 21 super<br>64 agg, D=8 | 25/50<br>48 home / 52 super<br>64 agg, D=2 | 50/100<br>79 home / 21 super<br>64 agg, D=2 | 50/100<br>79 home / 21 super<br>32 agg, D=8 | 50/100<br>79 home / 21 super<br>32 agg, D=2 |
|---|---|---|---|---|---|---|
| Consensus block | 470 / 9,484 | 1,254 / 3,317 | 1,488 / 10,316 | 2,616 / 5,447 | 938 / 2,811 | 2,462 / 3,809 |
| Payload | 466 / 9,413 | 2,007 / 5,360 | 1,444 / 11,296 | 2,943 / 5,469 | 1,427 / 3,439 | 2,543 / 5,151 |
| Column | 135 / 211 | 134 / 204 | 711 / 959 | 778 / 1,492 | 129 / 199 | 730 / 1,333 |
| AC vote | 4,426 / 18,633 | 2,290 / 7,833 | 4,891 / 18,969 | 4,406 / 7,368 | 1,890 / 5,794 | 3,517 / 6,880 |
| PTC vote | 2,106 / 10,803 | 1,629 / 4,790 | 1,716 / 11,604 | 3,072 / 5,669 | 1,472 / 4,548 | 2,845 / 5,424 |
| FC attestation | 5,340 / 28,692 | 2,822 / 7,834 | 3,552 / 21,490 | 4,398 / 7,989 | 2,306 / 6,441 | 3,525 / 6,904 |
| FC aggregate | 4,198 / 31,524 | 9,951 / 23,219 | 3,370 / 40,780 | 9,500 / 17,999 | 5,347 / 13,797 | 5,760 / 11,557 |

Delays grow from slot to slot: home nodes queue more than their uplink can
send (1.1–3.0× in slot 3), and the send queue is first in, first out.

## Attestations only

- 100 nodes in one attestation subnet. 2,000 validators (20 per node). Each
  sends one XMSS attestation per slot, all at 4 s (no block). 8 slots.
- 50/100, 80 home / 20 super.
- Both runs: 0 missing arrivals.

| Message | 50/100<br>80 home / 20 super<br>D=2 (2/3) | 50/100<br>80 home / 20 super<br>D=8 (6/12) |
|---|---|---|
| Attestation | 1,221 / 2,741 | 515 / 2,036 |
