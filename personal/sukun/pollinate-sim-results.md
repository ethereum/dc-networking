# Pollinate simulation results

Aim: compare Pollinate with GossipSub for PQ attestations in one subnet, with
home nodes at 25/50 and at 50/100 Mbit/s.

## Setup

- eth-slot-sim on Shadow, one process per node. 100 nodes, 30 peers each,
  country-pair latencies, 12 s slots, 8 slots.
- 20 supernodes at 1,024/1,024 Mbit/s. 80 home nodes at 25/50 or 50/100 Mbit/s
  (up/down).
- All 100 nodes are in one attestation subnet. 2,000 validators, 20 per node.
  Each sends one XMSS attestation (2,404 B signature) per slot.
- No other traffic. There is no block, so all 2,000 attestations go out in one
  burst at 4 s into the slot.
- GossipSub: go-libp2p-pubsub v0.17.1, D=8 (6/12) or D=2 (2/3), D_lazy 6,
  heartbeat 700 ms, no flood publish.
- Pollinate: go-waggle `pollinate/`, over waggle on QUIC (quic-go v0.60).
  `REQUEST_TIMEOUT` 500 ms, `D_PUBLISH` 8, `D_FORWARD` 1, `D_MD` 10,
  `MD_TICK` 50 ms, `D_SYNC` 1, sync tick 500 ms, 2 attestations per message,
  send queue 2.
- One run for each column. All values are the mean of slots 2–7. Slots 0–1 are
  warm-up.

## Measures

- Delay = arrival time − publish time, over all (node, attestation) pairs.
- Last arrival = the largest delay in a slot: the time at which the last node
  has all attestations.
- Node complete = the time at which one node has all attestations of the slot.
- Bytes = bytes on the attestation topic in the 12 s after the first publish
  of the slot. For Pollinate this includes `available`, `requests` and sync
  messages.
- Minimum: each node must receive about 5 MB per slot, thus about 500 MB in
  total.

## Home nodes at 25/50

| | GossipSub D=8 | GossipSub D=2 | Pollinate |
|---|---|---|---|
| Delay p50 (s) | 2.10 | 1.79 | 0.70 |
| Delay p99 (s) | 10.30 | 6.93 | 1.80 |
| Last arrival, mean (s) | 15.10 | 9.31 | 2.15 |
| Last arrival, worst slot (s) | 17.65 | 10.95 | 2.19 |
| Median home node complete (s) | 6.30 | 6.06 | 1.95 |
| Median supernode complete (s) | 3.28 | 4.71 | 1.69 |
| Total sent per slot (MB) | 4,235 | 3,067 | 746 |
| Median home node receives (MB) | 48.29 | 33.26 | 7.62 |
| Median home node sends (MB) | 34.36 | 27.02 | 5.79 |

## Home nodes at 50/100

| | GossipSub D=8 | GossipSub D=2 | Pollinate |
|---|---|---|---|
| Delay p50 (s) | 0.49 | 1.05 | 0.47 |
| Delay p99 (s) | 2.91 | 3.05 | 1.07 |
| Last arrival, mean (s) | 4.18 | 3.64 | 1.40 |
| Last arrival, worst slot (s) | 4.43 | 3.96 | 1.49 |
| Median home node complete (s) | 1.77 | 2.58 | 1.19 |
| Median supernode complete (s) | 1.17 | 2.01 | 1.10 |
| Total sent per slot (MB) | 3,658 | 2,299 | 639 |
| Median home node receives (MB) | 36.89 | 23.18 | 6.40 |
| Median home node sends (MB) | 34.52 | 21.93 | 5.93 |

## Findings

- At 25/50, the last arrival with Pollinate is 7.0× sooner than with D=8 and
  4.3× sooner than with D=2. GossipSub D=8 does not complete in the 12 s slot.
- At 50/100, the median delay is the same as D=8. The gain is in the tail: the
  last arrival is 3.0× sooner than with D=8 and 2.6× sooner than with D=2.
- Pollinate sends 1.3–1.5× the minimum number of bytes. GossipSub sends
  4.6–8.5×.
- A home node sends 5.8–5.9 MB per slot with Pollinate and 22–34 MB with
  GossipSub.

## Limits

- One run and one topology for each column.
- All nodes are in the subnet, and 80% of them are home nodes.
- 20 validators on each node, home nodes included. A real home node has 1–3.
