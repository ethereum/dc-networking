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

### p50 / p95 delay (ms), slots 0–5

| Message | 25/50<br>48 home / 52 super<br>64 agg, D=8 | 50/100<br>79 home / 21 super<br>64 agg, D=8 | 25/50<br>48 home / 52 super<br>64 agg, D=2 | 50/100<br>79 home / 21 super<br>64 agg, D=2 | 50/100<br>79 home / 21 super<br>32 agg, D=8 | 50/100<br>79 home / 21 super<br>32 agg, D=2 |
|---|---|---|---|---|---|---|
| Consensus block | 328 / 9,019 | 726 / 3,721 | 1,072 / 11,695 | 1,565 / 5,653 | 516 / 2,698 | 1,278 / 3,886 |
| Payload | 758 / 10,393 | 1,526 / 5,132 | 1,492 / 12,716 | 2,292 / 6,085 | 1,391 / 4,139 | 2,226 / 5,170 |
| Column | 129 / 287 | 137 / 268 | 585 / 1,164 | 628 / 1,764 | 136 / 255 | 552 / 1,337 |
| AC vote | 2,321 / 21,978 | 1,859 / 8,221 | 1,850 / 19,018 | 3,423 / 8,188 | 1,484 / 6,539 | 2,639 / 6,940 |
| PTC vote | 1,161 / 11,876 | 1,344 / 5,121 | 1,649 / 12,982 | 2,742 / 6,396 | 1,212 / 4,876 | 2,421 / 5,669 |
| FC attestation | 3,047 / 37,368 | 1,992 / 8,579 | 2,116 / 22,628 | 3,543 / 9,071 | 1,760 / 6,977 | 2,844 / 7,292 |
| FC aggregate | 4,350 / 50,650 | 8,217 / 23,499 | 4,038 / 47,860 | 7,654 / 18,109 | 4,500 / 13,458 | 4,547 / 11,650 |
| Missing arrivals | 54,335 | 2,033 | 44,928 | 1,984 | 105 | 0 |

### p50 / p95 delay (ms), slot 3 only

| Message | 25/50<br>48 home / 52 super<br>64 agg, D=8 | 50/100<br>79 home / 21 super<br>64 agg, D=8 | 25/50<br>48 home / 52 super<br>64 agg, D=2 | 50/100<br>79 home / 21 super<br>64 agg, D=2 | 50/100<br>79 home / 21 super<br>32 agg, D=8 | 50/100<br>79 home / 21 super<br>32 agg, D=2 |
|---|---|---|---|---|---|---|
| Consensus block | 470 / 10,992 | 1,254 / 3,521 | 1,488 / 12,942 | 2,616 / 5,892 | 938 / 3,119 | 2,462 / 4,280 |
| Payload | 466 / 12,140 | 2,007 / 6,080 | 1,444 / 15,388 | 2,943 / 6,198 | 1,427 / 4,105 | 2,543 / 5,921 |
| Column | 135 / 271 | 134 / 233 | 711 / 1,368 | 778 / 2,269 | 129 / 221 | 730 / 1,618 |
| AC vote | 4,426 / 22,711 | 2,290 / 9,949 | 4,891 / 23,089 | 4,406 / 8,639 | 1,890 / 7,087 | 3,517 / 7,922 |
| PTC vote | 2,106 / 14,201 | 1,629 / 5,638 | 1,716 / 14,232 | 3,072 / 6,498 | 1,472 / 5,335 | 2,845 / 6,187 |
| FC attestation | 5,340 / 42,963 | 2,822 / 10,172 | 3,552 / 26,162 | 4,398 / 9,923 | 2,306 / 8,160 | 3,525 / 8,060 |
| FC aggregate | 4,198 / 38,953 | 9,951 / 28,795 | 3,370 / 48,017 | 9,500 / 20,867 | 5,347 / 17,538 | 5,760 / 13,369 |

Delays grow from slot to slot: home nodes queue more than their uplink can
send (1.1–3.0× in slot 3), and the send queue is first in, first out.

## Attestations only

- 100 nodes in one attestation subnet. 2,000 validators, 20 per node. Each sends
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
