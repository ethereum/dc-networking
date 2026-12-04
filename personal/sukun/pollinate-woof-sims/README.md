---
provenance: agent
---

Written 2026-12-04 by an agent at Sukun's request, from four eth-slot-sim runs. Not reviewed by a
person.

# Pollinate and woof simulation results

## Aggregates: gossipsub against woof

| Home node | Aggregates on | Aggregate p50 | Aggregate p99 | Aggregate max | Bytes sent | Missing |
|---|---|---|---|---|---|---|
| 50/100 | gossipsub | 2,254 ms | 11,255 ms | 15,901 ms | 56.7 GB | 0 |
| 50/100 | woof | 1,757 ms | 2,298 ms | 2,823 ms | 9.8 GB | 0 |
| 25/50 | gossipsub | 10,508 ms | 36,272 ms | 80,268 ms | 30.7 GB | 13 |
| 25/50 | woof | 3,175 ms | 7,652 ms | 9,315 ms | 11.0 GB | 0 |

## Votes on Pollinate, with the aggregates on woof

| Home node | Kind | Missing | p50 | p99 | max | Expired requests |
|---|---|---|---|---|---|---|
| 50/100 | Finality attestations | 0 | 236 ms | 600 ms | 960 ms | 176 |
| 50/100 | AC votes | 0 | 348 ms | 773 ms | 1,228 ms | 3,184 |
| 50/100 | PTC votes | 0 | 324 ms | 708 ms | 1,073 ms | 874 |
| 25/50 | Finality attestations | 0 | 615 ms | 1,824 ms | 3,332 ms | 306,159 |
| 25/50 | AC votes | 0 | 843 ms | 2,403 ms | 3,717 ms | 155,017 |
| 25/50 | PTC votes | 0 | 670 ms | 1,640 ms | 2,470 ms | 82,473 |
