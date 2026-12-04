---
provenance: agent
---

Written 2026-12-04 by an agent at Sukun's request, from two eth-slot-sim runs. Not reviewed by a
person.

# Pollinate and woof simulation results

- Sent: bytes that one node sends on the topic in one slot (mean of 100 nodes), control messages
  included. It counts the 12 s after the first publish of the slot on the topic.
- Delay (p50, p95): arrival time − publish time, over all arrivals of the slot.

## Home nodes at 25/50

![Delays in slot 3, home nodes at 25/50](delays-slot3-h25.png)

The plot shows slot 3. Box: p25–p75. Black line: p50. Whiskers: p5–p95.

### Slot 0

| Topic | Transport | Sent | p50 | p95 |
|---|---|---|---|---|
| Consensus block | gossipsub | 0.0 MB | 215 ms | 326 ms |
| Execution payload | gossipsub | 4.5 MB | 1,503 ms | 2,168 ms |
| Data columns (128 topics) | gossipsub | 1.6 MB | 160 ms | 379 ms |
| Finality attestations | Pollinate | 6.2 MB | 310 ms | 625 ms |
| AC votes | Pollinate | 2.5 MB | 563 ms | 976 ms |
| PTC votes | Pollinate | 1.5 MB | 390 ms | 668 ms |
| Finality aggregates | woof | 20.1 MB | 3,951 ms | 5,888 ms |
| **Total** |  | **36.5 MB** |  |  |

### Slot 1

| Topic | Transport | Sent | p50 | p95 |
|---|---|---|---|---|
| Consensus block | gossipsub | 0.1 MB | 427 ms | 927 ms |
| Execution payload | gossipsub | 7.4 MB | 3,360 ms | 4,741 ms |
| Data columns (128 topics) | gossipsub | 1.7 MB | 107 ms | 213 ms |
| Finality attestations | Pollinate | 7.8 MB | 752 ms | 1,710 ms |
| AC votes | Pollinate | 3.9 MB | 1,408 ms | 2,447 ms |
| PTC votes | Pollinate | 1.9 MB | 748 ms | 1,451 ms |
| Finality aggregates | woof | 17.4 MB | 3,095 ms | 4,908 ms |
| **Total** |  | **40.2 MB** |  |  |

### Slot 2

| Topic | Transport | Sent | p50 | p95 |
|---|---|---|---|---|
| Consensus block | gossipsub | 3.4 MB | 2,072 ms | 3,975 ms |
| Execution payload | gossipsub | 6.4 MB | 2,329 ms | 4,358 ms |
| Data columns (128 topics) | gossipsub | 1.7 MB | 130 ms | 217 ms |
| Finality attestations | Pollinate | 7.3 MB | 642 ms | 1,365 ms |
| AC votes | Pollinate | 3.0 MB | 793 ms | 1,482 ms |
| PTC votes | Pollinate | 1.9 MB | 746 ms | 1,368 ms |
| Finality aggregates | woof | 19.8 MB | 3,350 ms | 6,934 ms |
| **Total** |  | **43.5 MB** |  |  |

### Slot 3

| Topic | Transport | Sent | p50 | p95 |
|---|---|---|---|---|
| Consensus block | gossipsub | 4.0 MB | 2,004 ms | 5,272 ms |
| Execution payload | gossipsub | 6.9 MB | 2,866 ms | 5,460 ms |
| Data columns (128 topics) | gossipsub | 1.7 MB | 133 ms | 234 ms |
| Finality attestations | Pollinate | 7.7 MB | 764 ms | 1,539 ms |
| AC votes | Pollinate | 3.2 MB | 932 ms | 1,673 ms |
| PTC votes | Pollinate | 2.0 MB | 780 ms | 1,446 ms |
| Finality aggregates | woof | 18.3 MB | 3,256 ms | 6,883 ms |
| **Total** |  | **43.8 MB** |  |  |

### Slot 4

| Topic | Transport | Sent | p50 | p95 |
|---|---|---|---|---|
| Consensus block | gossipsub | 3.9 MB | 1,971 ms | 5,496 ms |
| Execution payload | gossipsub | 7.1 MB | 2,607 ms | 6,657 ms |
| Data columns (128 topics) | gossipsub | 1.7 MB | 108 ms | 216 ms |
| Finality attestations | Pollinate | 7.5 MB | 704 ms | 1,476 ms |
| AC votes | Pollinate | 3.1 MB | 882 ms | 1,610 ms |
| PTC votes | Pollinate | 2.0 MB | 720 ms | 1,388 ms |
| Finality aggregates | woof | 18.2 MB | 3,149 ms | 6,884 ms |
| **Total** |  | **43.5 MB** |  |  |

### Slot 5

| Topic | Transport | Sent | p50 | p95 |
|---|---|---|---|---|
| Consensus block | gossipsub | 4.1 MB | 1,997 ms | 5,570 ms |
| Execution payload | gossipsub | 6.9 MB | 2,663 ms | 6,085 ms |
| Data columns (128 topics) | gossipsub | 1.7 MB | 177 ms | 271 ms |
| Finality attestations | Pollinate | 7.4 MB | 695 ms | 1,449 ms |
| AC votes | Pollinate | 3.1 MB | 849 ms | 1,539 ms |
| PTC votes | Pollinate | 2.0 MB | 764 ms | 1,389 ms |
| Finality aggregates | woof | 16.4 MB | 2,831 ms | 4,161 ms |
| **Total** |  | **41.6 MB** |  |  |

## Home nodes at 50/100

![Delays in slot 3, home nodes at 50/100](delays-slot3-h50.png)

The plot shows slot 3. Box: p25–p75. Black line: p50. Whiskers: p5–p95.

### Slot 0

| Topic | Transport | Sent | p50 | p95 |
|---|---|---|---|---|
| Consensus block | gossipsub | 0.0 MB | 193 ms | 270 ms |
| Execution payload | gossipsub | 4.0 MB | 1,006 ms | 1,488 ms |
| Data columns (128 topics) | gossipsub | 1.7 MB | 141 ms | 283 ms |
| Finality attestations | Pollinate | 6.3 MB | 235 ms | 478 ms |
| AC votes | Pollinate | 2.2 MB | 346 ms | 600 ms |
| PTC votes | Pollinate | 1.5 MB | 273 ms | 510 ms |
| Finality aggregates | woof | 17.7 MB | 1,861 ms | 2,184 ms |
| **Total** |  | **33.3 MB** |  |  |

### Slot 1

| Topic | Transport | Sent | p50 | p95 |
|---|---|---|---|---|
| Consensus block | gossipsub | 0.1 MB | 141 ms | 213 ms |
| Execution payload | gossipsub | 4.0 MB | 799 ms | 1,412 ms |
| Data columns (128 topics) | gossipsub | 1.7 MB | 102 ms | 200 ms |
| Finality attestations | Pollinate | 6.3 MB | 233 ms | 484 ms |
| AC votes | Pollinate | 2.3 MB | 363 ms | 653 ms |
| PTC votes | Pollinate | 1.5 MB | 293 ms | 529 ms |
| Finality aggregates | woof | 15.6 MB | 1,708 ms | 2,025 ms |
| **Total** |  | **31.3 MB** |  |  |

### Slot 2

| Topic | Transport | Sent | p50 | p95 |
|---|---|---|---|---|
| Consensus block | gossipsub | 2.3 MB | 529 ms | 1,196 ms |
| Execution payload | gossipsub | 3.8 MB | 659 ms | 1,193 ms |
| Data columns (128 topics) | gossipsub | 1.7 MB | 121 ms | 193 ms |
| Finality attestations | Pollinate | 6.3 MB | 235 ms | 508 ms |
| AC votes | Pollinate | 2.3 MB | 336 ms | 630 ms |
| PTC votes | Pollinate | 1.5 MB | 344 ms | 613 ms |
| Finality aggregates | woof | 17.6 MB | 1,837 ms | 2,164 ms |
| **Total** |  | **35.5 MB** |  |  |

### Slot 3

| Topic | Transport | Sent | p50 | p95 |
|---|---|---|---|---|
| Consensus block | gossipsub | 2.3 MB | 675 ms | 1,106 ms |
| Execution payload | gossipsub | 4.0 MB | 765 ms | 1,695 ms |
| Data columns (128 topics) | gossipsub | 1.8 MB | 121 ms | 198 ms |
| Finality attestations | Pollinate | 6.3 MB | 241 ms | 511 ms |
| AC votes | Pollinate | 2.3 MB | 355 ms | 663 ms |
| PTC votes | Pollinate | 1.5 MB | 360 ms | 629 ms |
| Finality aggregates | woof | 16.2 MB | 1,775 ms | 2,126 ms |
| **Total** |  | **34.4 MB** |  |  |

### Slot 4

| Topic | Transport | Sent | p50 | p95 |
|---|---|---|---|---|
| Consensus block | gossipsub | 2.2 MB | 650 ms | 1,133 ms |
| Execution payload | gossipsub | 3.9 MB | 649 ms | 1,413 ms |
| Data columns (128 topics) | gossipsub | 1.7 MB | 110 ms | 205 ms |
| Finality attestations | Pollinate | 6.3 MB | 238 ms | 506 ms |
| AC votes | Pollinate | 2.3 MB | 371 ms | 693 ms |
| PTC votes | Pollinate | 1.5 MB | 358 ms | 634 ms |
| Finality aggregates | woof | 16.1 MB | 1,738 ms | 2,054 ms |
| **Total** |  | **34.1 MB** |  |  |

### Slot 5

| Topic | Transport | Sent | p50 | p95 |
|---|---|---|---|---|
| Consensus block | gossipsub | 2.1 MB | 575 ms | 1,228 ms |
| Execution payload | gossipsub | 3.5 MB | 782 ms | 1,495 ms |
| Data columns (128 topics) | gossipsub | 1.7 MB | 174 ms | 243 ms |
| Finality attestations | Pollinate | 6.3 MB | 233 ms | 492 ms |
| AC votes | Pollinate | 2.3 MB | 321 ms | 603 ms |
| PTC votes | Pollinate | 1.5 MB | 335 ms | 594 ms |
| Finality aggregates | woof | 14.7 MB | 1,623 ms | 1,938 ms |
| **Total** |  | **32.1 MB** |  |  |
