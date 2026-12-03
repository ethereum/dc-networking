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
