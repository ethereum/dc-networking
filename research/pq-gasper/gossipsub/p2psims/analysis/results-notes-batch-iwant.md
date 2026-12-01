## PQ Gasper batch publish + disciplined IWANT (Nov 24; coordinator T-01a20ea8 for Yann): one attestation subnet, 1,600 signatures per subnet per slot unless --msgs says otherwise; every node needs all of them by 8.0 s
- Implementation: repo/sim/gossipsub-0.49.5-batch-iwant.patch (applies on 0.49.5 + lazy-queue + sim-scoring and reproduces
  repo/sim/wbsim/gossipsub; 5 new unit tests, 156 pass with and without --features metrics, logs
  .amp-out/scratch/cf3/unit-tests*.log; each of 7 mutants fails at least one new test). gen_config.py --iwant
  {all,disciplined} (default all) and --batch-publish; main.rs GsCfg.iwant_disciplined, RunCfg.batch_publish
  (Action::PubBatch, 'pubbatch' events), pull_* counters in the ticks. bin/cf3/wbsim sha256 19ac0a8f8180b076, source
  bin/cf3/main.rs; bin/cf2 unchanged (5d44d2d8, source copy bin/cf2/main.rs). Deviations from jvm-libp2p 9949de48,
  accepted by the coordinator (20:1x): a new announcer is asked at once once the newest ask is past 200 ms (Anton gates on
  retryAt, which his sweep sets to never when no offer is left, so such an announcer waits); the sweep parks every broken
  ask's peer before choosing next announcers, skips disconnected offerers and sends one IWANT per peer; an id left unasked
  by max_ihave_length is swept at once.
- bin/cf4/wbsim (20:11, sha256 20448464cafedf86, build-target-cf4): cf3 plus GsCfg pull_asks / pull_retry_ms /
  pull_broken_ms / pull_park_ms and gen_config --pull-asks / --pull-retry-ms / --pull-broken-ms / --pull-park-ms (unset =
  jvm-libp2p 1 / 200 / 400 / 30,000 ms; logged as score_cfg "pull" when set; no config changes when unset). Built for the
  coordinator's fallback (512-host pull-parameter test if run 1 regressed); not smoke-tested, not used so far.
- Validation, 64 x 6, slots 2-5 (.amp-out/scratch/cf3/pq1600-T6*.txt, batchiwant-T6*.txt): a rerun of the same config is
  byte-identical; cf3 with both off vs cf2 byte-identical on 64 of 64 hosts with model_unblocked_syscall_latency false
  (T6nl-*), diverging like a seed change with it true (as for lazy-queue). T6b-* (9 50/15, 33 50/25, 22 1 Gbit), complete /
  signatures missed: cf2 22.2 / 9.56 and 51.9 / 4.94 %; cf3 off 30.6 / 11.80, 50.4 / 5.19; di 11.1 / 30.47, 42.8 / 10.07;
  bp 16.7 / 11.22, 58.8 / 4.11; bpdi 19.4 / 25.46, 48.9 / 7.80; 1 Gbit 100 % in all. IWANT ids per node-slot 780 / 346 / 73
  (cf2) -> 202 / 165 / 47 (bpdi). 415 batches (4 column batches of 128, 411 aggregate batches of 2-4), 0 of 541 PQ messages.
- Queue runs/queue-batchiwant.txt, runs/batchiwant-queue.sh (run_pq1600.sh stack, rtt6, seed 1, --binary bin/cf3/wbsim;
  analyses pq1600 plain / SPLIT=access / SPLITCPU=1, specs, pqdiag, late, slotcounts, batchiwant). New analysis
  .amp-out/batchiwant.py: IWANT and pull counters per class, peers parked at 4.0 s (parks counted in the 30 s before),
  publish batches by kind, column first arrivals, block and tracked-aggregate arrivals.
- Q2048x20-m400-bpdi-s1 (400 signatures per subnet per slot; baseline Q2048x20-m400-s1; 20:01-21:33 Nov 24, wall 5,311 s
  (baseline 5,400), peak PSS 147.6 GiB (149.7)). 50/15 PASS 99.70 % (1 of 329) vs FAIL 98.48 % (5 of 330); 50/25 PASS
  99.79 % (2 of 974) vs PASS 99.07 % (9 of 970); 1 Gbit 100 vs 100 %. Mean complete 99.81 / 99.96 vs 99.31 / 99.56 %.
  Signatures missed at 8 s 0.021 / 0.009 / 0 vs 0.046 / 0.025 / 0 % (seed spread for scale: S2048x20-h100x100-al0 s1 vs s2
  0.013 vs 0.013 %). Node-slots incomplete at 20 s 1 / 2 vs 8 / 10. Last signature p99 6.99 / 6.47 vs 7.40 / 6.93 s.
  Late first 0.01 / 0.01 vs 0.04 / 0.02. IWANT ids 123 / 88 / 19 vs 169 / 126 / 21; copies per needed message 5.71 / 5.78 /
  5.29 vs 6.02 / 6.03 / 5.31; upload 4-8 s 54.6 / 36.9 vs 55.9 / 38.5 %, 4-5 s 132.3 / 99.1 vs 134.7 / 100.5 %; sends
  dropped after 1 s 161 / 136 / 70 vs 171 / 144 / 72 per node-slot. Pulls per node-slot 50/15 / 50/25 / 1 Gbit: started
  67.7 / 57.0 / 17.1, retries 55.6 / 31.4 / 2.3, answered by an asked peer 16.1 / 14.7 / 2.1, asks broken 27.9 / 13.5 /
  0.5, unfinished 0.97 / 0.40 / 0.02, parks 4.9 / 2.4 / 0.14, offers from parked peers ignored 202 / 94 / 3.9; peers
  parked at 4.0 s mean 10.8 (p50 7, p90 26) / 4.7 (1, 15) / 0.3 of about 165 connected peers. Batch publish: 18 column
  batches of 128 (every proposer a 1 Gbit host), 222 aggregate batches (422 of about 18,400 aggregates), 0 of 2,466 PQ
  messages. Last column's first arrival at any node p50 / p90 / max 152 / 584 / 710 vs 208 / 534 / 637 ms; all custody
  columns held p50 22-28 ms earlier per class, p90 and p99 within +-20 ms; blocks within +-35 ms; aggregates p50 the same,
  p99 40-280 ms later (50/15 1,586 vs 1,305 ms), not from batch publish (2 % of aggregates batched).
  Decision 21:5x: the EIP-7870 classes miss fewer signatures, so the hold is released and runs 2-9 continue (run 2 started
  21:48); the -di attribution is dropped as well; a seed-2 pair at 400 (bpdi, then the cf2 baseline) is queued after run 9.
- S2048x20-h1000x100-bpdi-s1 (every non-1 Gbit host on 1000/100 with the usual access loss, 1,600 signatures per subnet
  per slot; baseline S2048x20-h1000x100-s1; 21:48-23:44 Nov 24, wall 6,747 s (6,971), peak PSS 218.1 GiB (222.4)).
  1000/100 FAIL 92.02 % (104 of 1303) vs FAIL 78.83 % (275 of 1299); mean complete 93.82 vs 80.63 %; 1 Gbit PASS 99.46 %
  (4 of 740) vs 99.59 % (3 of 739). Signatures missed at 8 s 0.942 vs 1.595 % (9 s 0.529 vs 0.861); 1 Gbit 0.015 vs 0.007 %.
  By access (split-access): cable 96.56 % (15 of 436) vs 74.08 % (113), miss 0.358 vs 1.343 %; DSL 70.04 % (83 of 279) vs
  43.37 % (158), miss 3.632 vs 5.175 %; fiber 98.64 % (8 of 589) vs 97.27 % (16 of 587), miss 0.102 vs 0.086 %. Last
  signature p50/p90/p99 5.56 / 6.99 / 10.34 vs 5.68 / 9.10 / 13.42 s; late first 1.76 vs 3.64 per node-slot, still rising
  (first half 1.52, second 1.99; baseline 3.28 / 4.00). IWANT ids 517 vs 643 (1 Gbit 106 vs 124); copies per needed message
  4.53 vs 4.88; upload 4-8 s 24.0 vs 25.6 %, 4-5 s 46.2 vs 49.1 %; download 3.1 vs 3.3 % of 1000 Mbit/s; sends dropped
  after 1 s 980 of 2,004 (49 %) vs 952 of 2,065 (46 %). Pulls per 1000/100 node-slot: started 212.5, retries 316.6,
  answered by an asked peer 75.6, asks broken 218.4, unfinished 18.6, parks 7.55, offers from parked peers ignored 1,368;
  parked at 4.0 s mean 15.0 (p50 10, p90 37) of 163 connections. Batch publish: 2 of 5,413 PQ messages (one batch of 2),
  18 column batches; last column's first arrival p50 150 ms. Reading: the loss-bound case the coordinator expected to gain
  most (download at 3 % of the link, so not bandwidth): the 200 ms retry halves late first deliveries and lifts cable and
  DSL most, but it still fails, DSL far below the bar.
- Q2048x20-m1600-bpdi-s1 (1,600 signatures per subnet per slot on EIP-7870 50/15 and 50/25 links, usual access loss;
  baseline Q2048x20-m1600-s1; 23:44 Nov 24-01:35 Nov 25, wall 6,402 s). Stopped by the watchdog at the 236 GiB cap at sim
  250 s (baseline at 227 s), so receive reports cover slots 2-16 (baseline 2-14); compared over slots 2-14
  (.amp-out/{pq1600,pq1600split-access,specs,batchiwant}-Q2048x20-m1600-bpdi-s1-s2to14.txt; the queue's own outputs
  without the suffix cover 2-16; baseline batchiwant output .amp-out/batchiwant-Q2048x20-m1600-s1.txt, slots 2-14).
  50/15 FAIL 15.15 % (280 of 330) vs 23.33 % (253 of 330); mean complete 24.64 vs 28.51 %; signatures missed at 8 s
  15.01 vs 12.77 %, at 9 s 8.99 vs 9.46 %; held at 5 / 6 / 7 / 8 / 10 / 12 s 21.5 / 52.8 / 73.6 / 85.0 / 94.0 / 96.5 vs
  23.9 / 60.3 / 79.7 / 87.2 / 92.7 / 95.3 %. 50/25 FAIL 62.86 % (361 of 972) vs 53.29 % (455 of 974); mean 70.56 vs
  55.79 %; missed 3.15 vs 4.09 % (9 s 1.42 vs 2.51 %). 1 Gbit PASS 99.05 % (7 of 740) vs FAIL 98.92 % (8 of 739): one
  node; missed 0.049 vs 0.020 %. By access, 50/15 DSL worst 1.41 % (70 of 71) vs 22.54 %, missed 21.90 vs 15.12 %; cable
  13.49 vs 12.78; fiber 12.82 vs 11.60 %. 50/25 cable 2.29 vs 3.85, DSL 7.80 vs 7.93, fiber 1.60 vs 2.47 %. Last
  signature p50 / p90 / p99 50/15 9.07 / 14.15 / 17.70 vs 8.91 / 15.36 / 18.53 s, 50/25 7.19 / 9.23 / 13.45 vs 7.57 /
  11.38 / 16.32 s. Late first deliveries 30.15 vs 26.92 (50/15), 6.47 vs 9.54 (50/25), no build-up in either. Upload
  4-8 s 111.1 vs 114.9 % (50/15), 82.6 vs 85.1 % (50/25); 4-5 s 131.3 vs 144.9, 103.8 vs 109.6 %; download 37.7 vs 41.2,
  51.6 vs 50.2 %. IWANT ids 979 / 809 / 79 vs 1,141 / 1,035 / 99; copies per needed message 3.77 / 4.29 / 4.30 vs 4.20 /
  4.56 / 4.42; sends dropped after 1 s 841 of 1,708 (49 %) vs 883 of 1,809 (49 %) for 50/15, 1,087 of 2,023 (54 %) vs
  1,121 of 2,136 (52 %) for 50/25. Broken scored promises (P7) 64.8 / 3.5 / 0.4 vs 58.1 / 13.3 / 1.5 per node-slot.
  Pulls per node-slot (50/15 / 50/25 / 1 Gbit): started 338 / 274 / 57, retries 754 / 582 / 23, answered by an asked
  peer 26 / 50 / 4, asks broken 705 / 481 / 13, unfinished 166 / 70 / 2.5, parks 22.3 / 17.0 / 0.7, offers from parked
  peers ignored 5,719 / 2,934 / 75; parked at 4.0 s mean 49.7 (p50 50, p90 81) / 35.9 (34, 60) / 1.8 of about 165
  connected peers (30 / 23 / 1 %). Batch publish: 0 of 3,912 PQ messages; 13 column batches of 128. Columns: last
  column's first arrival p50 168 vs 148 ms; all custody columns held p50 296 / 298 / 302 vs 318 / 324 / 331 ms. Blocks
  p50 481 / 403 / 293 vs 444 / 379 / 269 ms; aggregates 50/15 p50 1,002 vs 862 ms, p99 4,820 vs 4,157, missing 429 vs
  765 of 831,395. Reading: on saturated 50/15 uplinks Anton's parameters cost: 30 % of a node's peers parked at 4.0 s,
  half of its pulls end without the message, 17 % more signatures missed at 8 s (DSL 45 % more), caught up by 9-10 s;
  50/25 misses 23 % fewer. Fits the coordinator's park hypothesis (honest answers slower than 400 ms); not tested
  without parking.
- Plan change, 01:5x Nov 25 (coordinator, Yann: "but i want batch publish for the attestations"). gen_config.py
  --batch-hold (needs --batch): every bundle of a publisher in a slot is published when its last signature of the slot
  is ready (same ready times, bundle contents and message count; deadline unchanged at 8.0 s), so with --batch-publish
  bin/cf3 hands them to publish_batch as one batch (main.rs batches every publish of a node due at the same slot and
  ms, of any kind; no new binary). Checks: without the flag the T6b-cf3bpdi-s1 config regenerates byte-identical
  (sched.json, bg.json, 64 pubs files, shadow.yaml; run.json differs only in lever and pub_dir); with it at 2,048 x 20,
  seed 1, 400 and 1,600: bg.json identical, the same (publisher, signatures) bundles in every slot, no bundle earlier,
  messages per slot and PQ messages lost to churn unchanged (5 and 19). Schedule stats (.amp-out/holdstats.py,
  outputs .amp-out/holdstats-m{400,600,800,1600}-s1.txt, slots 2-19; the h-link runs share the m1600 schedule):
  publishers with two or more bundles per slot 3.8 / 5.9 / 9.8 / 23.1 (all on 1 Gbit; no EIP-7870 node ever has two
  bundles); their messages 5.6 / 7.5 / 11.8 / 22.4 % of the slot's, their signatures 20.4 / 27.0 / 35.4 / 55.3 %;
  batch sizes all 2 at 400, max 3 / 4 / 7 (at 1,600: 59 % of batches hold 2 bundles); delay the hold adds per
  signature mean 18 / 31 / 42 / 84 ms over all signatures, 86 / 115 / 120 / 151 ms for publishers with two or more
  bundles, max 310 / 361 / 388 / 442 ms. Without the hold, same-ms bundles of one publisher: 0 at 400, 2 at 1,600 in
  slots 2-19. Queue: old runs 5-9 and the seed-2 pair without the hold dropped (#DROPPED-0155); after run 4 the smoke
  test T6b-cf3bpdi-hold-s1, then (gated until its check) Q2048x20-m400-bpdi-hold-s1 (vs Q2048x20-m400-bpdi-s1),
  S2048x20-h1000x100-bpdi-hold-s1 (vs run 2), m600, h100x100-al0, m800, h1000x200-al02, h50x100-al0 -bpdi-hold-s1
  (vs cf2 baselines), Q2048x20-m400-bpdi-hold-s2 and Q2048x20-m400-s2 (cf2). Run 3 is not repeated with the hold.
- S2048x20-h1000x50-al0-bpdi-s1 (every non-1 Gbit host on 1000/50, access loss off, 1,600 signatures per subnet per
  slot; baseline S2048x20-h1000x50-al0-s1; 01:35-03:24 Nov 25, wall 6,337 s (6,441), peak PSS 199.4 GiB (201.4)).
  1000/50 PASS 99.69 % (4 of 1,299) vs FAIL 96.16 % (50 of 1,302); mean complete 99.87 vs 99.02 %; signatures missed at
  8 s 0.004 vs 0.040 % (9 s 0.001 vs 0.026). The baseline failed in slots 2-4 and 6 (96.2 / 98.7 / 98.6 %, slot 6 98.7 %, else 99.0-99.7);
  with both changes slots 2-4 are 99.8 / 99.9 / 99.8 %, and later slots also miss fewer (0-0.021 vs 0.009-0.069 %). By
  access: cable 99.54 % (2 of 436) vs 96.31 %, DSL 99.28 % (2 of 276) vs 97.85 %, fiber 99.49 % (3 of 589) vs 95.25 %;
  all pass. 1 Gbit 99.73 % (2 of 739) vs 99.59 %. Last signature p99 6.88 vs 7.02 s; late first 0.01 vs 0.08 per node-slot.
  Upload 4-8 s 52.6 vs 54.9 %, 4-5 s 120.5 vs 123.2 %; download 3.5 vs 3.6 % of 1,000 Mbit/s. IWANT ids 210 vs 310 (1 Gbit
  107 vs 125); copies per needed message 4.75 vs 5.00; sends dropped after 1 s 665 of 1,735 (38 %) vs 674 of 1,783 (38 %).
  Pulls per 1000/50 node-slot: started 125, retries 87, answered by an asked peer 11, asks broken 43, unfinished 1.8,
  parks 3.0, parked offers 236; parked at 4.0 s mean 6.7 (p50 3, p90 19) of 163 connections. Batch publish: 2 of 5,413
  PQ messages. Decision 03:5x: a failing link now passes, so S2048x20-h1000x25-al0-bpdi-hold-s1 is queued after pair 2
  to bracket the upload boundary at 1,000 down (no cf2 baseline at 1000/25).
- Smoke test T6b-cf3bpdi-hold-s1 (64 x 6, --iwant disciplined --batch-publish --batch-hold, slots 2-5; 03:24-03:28):
  32 PQ batches (8 per slot) holding 367 of 541 PQ messages (67.8 %; at 64 hosts the big publishers have many more
  bundles than at 2,048), 2-32 messages per batch, all from 1 Gbit publishers; no publish errors. Against
  T6b-cf3bpdi-s1 (no hold): 50/15 worst 11.1 vs 11.1 %, missed 26.6 vs 25.5 %; 50/25 39.4 vs 37.5 %, missed 8.6 vs 7.8 %;
  1 Gbit 100 vs 100 %; last signature p50 11.20 / 7.91 / 5.43 vs 10.18 / 7.66 / 5.30 s; upload 4-5 s 124.7 / 84.8 / 8.6
  vs 137.6 / 105.2 / 9.7 %. Gate released 03:46; Q2048x20-m400-bpdi-hold-s1 started 03:46 (bin/cf3, rtt6); its
  schedule matches .amp-out/holdstats-m400-s1.txt (.amp-out/holdstats-Q2048x20-m400-bpdi-hold-s1.txt).
- Q2048x20-m400-bpdi-hold-s1 (400 signatures per subnet per slot, disciplined IWANT + batch publish + --batch-hold;
  comparison Q2048x20-m400-bpdi-s1, the same flags without the hold; 03:46-05:18 Nov 25, wall 5,291 s, peak PSS
  147.1 GiB). The hold batched 138 of 2,466 PQ messages (5.6 %): 69 batches of 2 (3.8 per slot), all from 1 Gbit
  publishers, as the schedule predicted (.amp-out/holdstats-Q2048x20-m400-bpdi-hold-s1.txt). 50/15 PASS 99.39 % (2 of
  330) vs 99.70 % (1 of 329); missed at 8 s 0.021 vs 0.021 %, 9 s 0.005 vs 0.010 %. 50/25 PASS 99.69 % (3 of 973) vs
  99.79 % (2 of 974); missed 0.019 vs 0.009 % (16 vs 7 incomplete node-slots of 17,510). 1 Gbit 100 vs 100 %. Held at 5 s
  69.4 / 80.4 / 97.7 vs 70.4 / 81.8 / 98.1 %; last signature p99 6.93 / 6.59 / 5.51 vs 6.99 / 6.47 / 5.43 s. Upload
  4-5 s 129.1 / 98.2 / 5.1 vs 132.3 / 99.1 / 5.2 %, 4-8 s 54.2 / 37.0 / 1.6 vs 54.6 / 36.9 / 1.6 %; download 4-5 s
  30.2 / 39.0 vs 30.3 / 39.5 %. IWANT ids 115 / 84 / 19 vs 123 / 88 / 19; copies per needed message 5.71 / 5.80 / 5.34 vs
  5.71 / 5.78 / 5.29; sends dropped after 1 s 157 / 132 / 65 vs 161 / 136 / 70. Pull counters within 10 % of run 1.
  Columns, blocks, aggregates within run-to-run noise (last column's first arrival p50 143 vs 152 ms). Reading: at 400
  the hold changes nothing measurable: differences of one or two nodes, within run-to-run noise; no control run.
- S2048x20-h1000x100-bpdi-hold-s1 (1000/100, usual access loss, 1,600 signatures per subnet per slot, disciplined
  IWANT + batch publish + --batch-hold; comparison S2048x20-h1000x100-bpdi-s1 (no hold), cf2 baseline
  S2048x20-h1000x100-s1; 05:18-07:14 Nov 25, wall 6,772 s, peak PSS 218.7 GiB). 1000/100 FAIL 91.02 % (117 of 1,303) vs
  92.02 % (104 of 1,303) without the hold (cf2 78.83 %); mean complete 92.86 vs 93.82 %; signatures missed at 8 s 1.191
  vs 0.942 % (9 s 0.679 vs 0.529), messages missed 0.709 vs 0.760 %. By access: cable 95.18 vs 96.56 % (missed 0.514 vs
  0.358), DSL 67.03 vs 70.04 % (4.643 vs 3.632), fiber 98.98 vs 98.64 % (0.058 vs 0.102). 1 Gbit PASS 99.32 % (5 of 740) vs
  99.46 % (4 of 740); missed 0.050 vs 0.015 %. Held at 5 s 48.7 vs 56.8 % (1000/100), 87.5 vs 91.7 % (1 Gbit); last
  signature p99 10.53 vs 10.34 s; late first 1.66 vs 1.76. Upload 4-5 s 39.8 vs 46.2 % (1000/100), 13.5 vs 14.6 % (1 Gbit);
  4-8 s 23.2 vs 24.0, 5.2 vs 5.2 %; download 4-5 s 3.7 vs 4.3 %. IWANT ids 458 vs 517 (1 Gbit 88 vs 106); copies per needed
  message 4.81 vs 4.53; sends dropped after 1 s 832 of 1,947 (43 %) vs 980 of 2,004 (49 %). Split by the publisher's
  bundles per slot (.amp-out/holdsplit.py, outputs holdsplit-S2048x20-h1000x100-bpdi-hold-s1.txt and
  holdsplit-Q2048x20-m400-bpdi-hold-s1.txt): messages of publishers with two or more bundles (55 % of signatures) missed
  by 1000/100 nodes 1.427 vs 0.970 %, single bundles 0.502 vs 0.700 %; 1 Gbit 0.064 vs 0.014 % and 0.013 vs 0.011 %.
  At 400 the same pattern on a small scale (50/25: 0.034 vs 0.010 % and 0.009 vs 0.006 %). Reading: the hold makes the
  batched publishers' bundles later and more concentrated, and those miss clearly more while single bundles miss
  less; net more signatures missed. Decision 07:5x (the coordinator's rule: pair 2 differs clearly): control run
  S2048x20-h1000x100-di-hold-s1 (hold without --batch-publish) queued after the 1000/25 run, to separate the round-robin
  order from the later, concentrated publishing.
- S2048x20-h1000x25-al0-bpdi-hold-s1 (every non-1 Gbit host on 1000/25, access loss off, 1,600 signatures per subnet
  per slot, disciplined IWANT + batch publish + hold; no cf2 baseline at 1000/25; neighbours S2048x20-h1000x50-al0-s1
  (cf2, FAIL 96.16 %) and -bpdi-s1 (PASS 99.69 %, no hold); 07:14-09:06 Nov 25, wall 6,454 s, peak PSS 214.7 GiB, no
  memory stop). 1000/25 FAIL 81.41 % (242 of 1,302), mean complete 89.58 %, every slot 81-93 %; signatures missed at
  8 s 0.772 % (12.3 per node-slot), 9 s 0.230 %; messages missed 0.353 %. Access types alike (loss off): cable 80.88,
  DSL 84.23, fiber 80.48 % worst; slow CPUs 78.35 vs 82.07 %. 1 Gbit PASS 99.46 % (4 of 739), missed 0.017 %. Upload
  4-8 s 83.4 % of the uplink (busiest node 173 %, 33 % of node-slots >= 90 %), 4-5 s 150.8 %; download 2.7 %. Last
  signature p50 / p90 / p99 5.56 / 7.99 / 10.45 s; late first 1.00 per node-slot, no build-up (1.11 then 0.89). IWANT ids
  300 / 83; copies per needed message 4.63 / 4.36; sends dropped after 1 s 726 of 1,769 (41 %). Pulls per 1000/25
  node-slot: started 133, retries 175, answered 16, asks broken 125, unfinished 11.7, parks 6.0; parked at 4.0 s mean
  13.9 (p50 9, p90 36) of 163. Hold: 1,210 of 5,413 PQ messages in 415 batches of 2-7, all 1 Gbit. Reading: uplink
  saturation; with both changes the upload boundary at 1,000 down lies between 25 (fail) and 50 Mbit/s (pass, without
  the hold). 1000/50 with the hold not run: run 4 passed with 4 incomplete of the 12 allowed, and the hold cost about a
  quarter more misses at 1000/100.
- S2048x20-h1000x100-di-hold-s1 (control: 1000/100, usual access loss, 1,600 signatures per subnet per slot, disciplined
  IWANT + --batch-hold, no --batch-publish, so held bundles go out as separate publishes at the same ms, no pubbatch
  events; same schedule as S2048x20-h1000x100-bpdi-hold-s1; 09:06-11:02 Nov 25, wall 6,781 s, peak PSS 218.3 GiB).
  Control / hold + batch publish / no hold (S2048x20-h1000x100-bpdi-s1): 1000/100 worst 91.39 % (112 of 1,301) / 91.02 %
  (117 of 1,303) / 92.02 % (104 of 1,303), all FAIL; mean complete 93.13 / 92.86 / 93.82 %; signatures missed at 8 s
  1.148 / 1.191 / 0.942 %, 9 s 0.651 / 0.679 / 0.529 %; access worst cable 96.10 / 95.18 / 96.56, DSL 68.35 / 67.03 /
  70.04, fiber 98.47 / 98.98 / 98.64 %. 1 Gbit PASS 99.46 / 99.32 / 99.46 %, missed 0.044 / 0.050 / 0.015 %. Held at
  5 s 48.5 / 48.7 / 56.8 % (1000/100), 87.0 / 87.5 / 91.7 % (1 Gbit); last signature p99 10.91 / 10.53 / 10.34 s; late
  first 1.60 / 1.66 / 1.76. Upload 4-5 s 40.6 / 39.8 / 46.2 % (1000/100), 13.3 / 13.5 / 14.6 % (1 Gbit). IWANT ids
  454 / 458 / 517; copies per needed message 4.82 / 4.81 / 4.53; sends dropped after 1 s 826 / 832 / 980 per node-slot.
  Split by publisher bundles (.amp-out/holdsplit-S2048x20-h1000x100-di-hold-s1.txt), messages missed by 1000/100
  nodes: publishers with two or more bundles 1.384 / 1.427 / 0.970 %, single bundles 0.480 / 0.502 / 0.700 %; 1 Gbit
  0.057 / 0.064 / 0.014 % and 0.011 / 0.013 / 0.011 %. Reading: the control matches the batch-publish run within
  noise, so batch publish's round-robin order adds nothing measurable here; the cost is the hold itself (the batched
  publishers' bundles leave later, on average 124 ms per bundle, and together, with less time left for loss recovery
  before 8.0 s). Decision 11:5x: S2048x20-h1000x50-al0-bpdi-hold-s1 queued next (after m600), to check the 1000/50 pass
  of run 4 in the configuration Yann asked for.
- Decision 12:xx Nov 25 (coordinator, Yann: "No, keep bundles of 16 and finish the list as planned"): no variant without
  bundles and no additions from Yann; the list continues with the hold. The coordinator's restated list predates my
  11:5x addition (S2048x20-h1000x50-al0-bpdi-hold-s1), which stays in the queue under its earlier latitude to adapt the
  list; it is reported with its reason in the final message.
- Q2048x20-m600-bpdi-hold-s1 (600 signatures per subnet per slot, EIP-7870 50/15 and 50/25, usual access loss,
  disciplined IWANT + batch publish + hold; comparison the cf2 baseline Q2048x20-m600-s1 (no changes); 11:02-12:41 Nov 25,
  wall 5,688 s (5,907), peak PSS 164.0 GiB (167.8)). 50/15 FAIL 97.58 % (8 of 330) vs 90.30 % (32 of 330); mean complete
  98.96 vs 94.20 %; signatures missed at 8 s 0.114 vs 0.400 % (9 s 0.039 vs 0.222). 50/25 PASS 99.28 % (7 of 972) vs FAIL
  95.48 % (44 of 974); mean 99.58 vs 97.01 %; missed 0.057 vs 0.187 %. 1 Gbit PASS 100 % vs 99.86 %. By access: 50/15
  cable 98.28 vs 92.24, DSL 94.37 vs 74.65, fiber 96.50 vs 90.21 %; 50/25 cable PASS 99.69 vs 97.50, DSL 97.10 vs 82.69 %
  (still fails), fiber passes in both. Slow CPUs: 50/15 94.55 %, 50/25 98.30 % (fail), fast-CPU 50/25 99.25 % (pass).
  Last signature p99 7.94 / 7.33 / 5.72 vs 10.68 / 9.23 / 5.74 s; late first 0.08 / 0.05 vs 0.43 / 0.20 per node-slot.
  Upload 4-5 s 133.4 / 102.3 / 6.8 vs 141.0 / 107.2 / 7.3 %, 4-8 s 69.0 / 47.4 / 2.3 vs 71.6 / 50.1 / 2.5 %; download
  4-5 s 31.0 / 40.3 vs 32.4 / 42.0 %. IWANT ids 213 / 157 / 25 vs 318 / 250 / 35; copies per needed message 5.53 / 5.53 /
  5.01 vs 5.79 / 5.81 / 5.09; sends dropped after 1 s 296 / 276 / 151 vs 335 / 317 / 184. Pulls per node-slot (50/15 /
  50/25): started 97 / 84, retries 118 / 74, answered 21.8 / 23.3, asks broken 72.6 / 39.7, unfinished 3.7 / 1.7, parks
  7.9 / 4.1; parked at 4.0 s 17.1 (p90 36) / 8.4 (p90 21) of 165. Hold: 234 of 3,105 PQ messages (7.5 %) in 107 batches
  of 2-3, all 1 Gbit (.amp-out/holdstats-Q2048x20-m600-bpdi-hold-s1.txt). Split (.amp-out/holdsplit-Q2048x20-m600-
  bpdi-hold-s1.txt), messages missed by 50/15: batched publishers 0.178 vs 0.385 %, single bundles 0.043 vs 0.255 %
  (50/25 0.085 vs 0.195, 0.028 vs 0.117): disciplined IWANT lifts both, the held bundles less. Reading: 50/25 now passes
  at 600 (the 2,048-host bar allows 9 incomplete; 7 in the worst slot, so near the bar); 50/15 still fails.
- S2048x20-h1000x50-al0-bpdi-hold-s1 (added 11:5x: every non-1 Gbit host on 1000/50, access loss off, 1,600 signatures
  per subnet per slot, disciplined IWANT + batch publish + hold; comparisons S2048x20-h1000x50-al0-bpdi-s1 (run 4, no
  hold) and the cf2 baseline S2048x20-h1000x50-al0-s1; 12:41-14:29 Nov 25, wall 6,274 s, peak PSS 198.2 GiB). 1000/50
  PASS 99.77 % (3 of 1,302) vs PASS 99.69 % (4 of 1,299) without the hold and FAIL 96.16 % (50 of 1,302) in cf2; mean
  complete 99.89 / 99.87 / 99.02 %; signatures missed at 8 s 0.008 / 0.004 / 0.040 %. Access: cable 99.77, DSL 99.64,
  fiber 99.83 % (all pass); slow CPUs 99.13 % (pass). 1 Gbit PASS 99.73 % (2 of 739), missed 0.003 %. Held at 5 s 72.2 vs
  78.2 % (no hold); last signature p99 6.93 vs 6.88 s; late first 0.01 vs 0.01. Upload 4-5 s 114.0 vs 120.5 (no hold) vs
  123.2 % (cf2), 4-8 s 52.3 / 52.6 / 54.9 %; download 3.4-3.6 % throughout. IWANT ids 162 vs 210 vs 310; copies per needed
  message 5.04 / 4.75 / 5.00; sends dropped after 1 s 517 / 665 / 674. Pulls per 1000/50 node-slot: started 102, retries
  61, answered 8.4, asks broken 28.5, unfinished 1.0, parks 2.5; parked at 4.0 s mean 5.9 (p90 17). Hold: 1,210 of 5,413
  PQ messages in 415 batches, all 1 Gbit. Split (.amp-out/holdsplit-S2048x20-h1000x50-al0-bpdi-hold-s1.txt, three runs),
  messages missed by 1000/50 nodes, batched publishers / single bundles: cf2 0.042 / 0.031 %, no hold 0.004 / 0.002 %,
  hold 0.010 / 0.002 %: the hold costs only on the held bundles, as at 1000/100, from a tiny base. Reading: in Yann's
  configuration (both changes + hold), the upload boundary at 1,000 down lies between 25 (FAIL 81.4 %) and 50 Mbit/s
  (PASS, 3 incomplete of the 13 allowed).
- S2048x20-h100x100-al0-bpdi-hold-s1 (every non-1 Gbit host on 100/100, access loss off, 1,600 signatures per subnet
  per slot, disciplined IWANT + batch publish + hold; comparison the cf2 baseline S2048x20-h100x100-al0-s1 (seed 2 for
  scale: S2048x20-h100x100-al0-s2); 14:29-16:18 Nov 25, wall 6,357 s (6,568), peak PSS 198.5 GiB (203.6)). 100/100 PASS
  99.77 % (3 of 1,302) vs PASS 99.16 % (11 of 1,302; seed 2 99.39 %, 8 of 1,319); mean complete 99.91 vs 99.72 %;
  signatures missed at 8 s 0.007 vs 0.013 % (seed 2 0.013 %). Subgroups that failed in cf2 now pass: DSL 99.64 vs
  98.57 %, fiber 99.66 vs 98.98 %, slow CPUs 99.57 vs 98.70 %; cable 99.77 vs 99.31 %. 1 Gbit PASS 99.73 % (2 of 739) vs
  99.59 %. Held at 5 s 65.1 vs 72.9 % (100/100), 87.1 vs 92.3 % (1 Gbit); last signature p99 6.39 / 5.85 vs 6.67 / 5.73 s;
  late first 0.01 vs 0.03. Upload 4-5 s 63.8 / 14.3 vs 71.4 / 16.2 %, 4-8 s 31.4 / 5.2 vs 33.2 / 5.6 %; download 4-5 s
  53.3 vs 59.8 %, 4-8 s 39.0 vs 41.3 %. IWANT ids 195 / 89 vs 434 / 125; copies per needed message 5.34 / 4.73 vs 5.49 /
  4.74; sends dropped after 1 s 417 / 285 vs 562 / 407. Pulls per 100/100 node-slot: started 125, retries 70, answered
  16.3, asks broken 25.9, unfinished 0.8, parks 3.2; parked at 4.0 s mean 6.5 (p90 15) of 163. Hold: 1,210 of 5,413 PQ
  messages in 415 batches, all 1 Gbit. Split (.amp-out/holdsplit-S2048x20-h100x100-al0-bpdi-hold-s1.txt), messages
  missed by 100/100 nodes, batched publishers / single bundles: 0.009 / 0.002 % vs 0.013 / 0.010 % in cf2.
- Q2048x20-m800-bpdi-hold-s1 (800 signatures per subnet per slot, EIP-7870 50/15 and 50/25, usual access loss,
  disciplined IWANT + batch publish + hold; comparison the cf2 baseline Q2048x20-m800-s1; 16:18-18:03 Nov 25, wall
  6,026 s (6,314), peak PSS 180.8 GiB (185.7)). 50/15 FAIL 89.97 % (33 of 329) vs 77.88 % (73 of 330); mean complete
  94.76 vs 83.18 %; signatures missed at 8 s 0.421 vs 1.295 % (9 s 0.146 vs 0.709). 50/25 FAIL 98.25 % (17 of 973) vs
  90.75 % (90 of 973); mean 98.64 vs 92.34 %; missed 0.181 vs 0.579 %. 1 Gbit PASS 99.86 % (1 of 739) vs 99.59 %. By
  access: 50/15 cable 88.79 vs 79.31, DSL 81.69 vs 56.34, fiber 90.91 vs 81.82 %; 50/25 cable PASS 99.06 vs 91.56 %, DSL
  92.79 vs 69.76 %, fiber passes. Slow CPUs: 50/15 83.64, 50/25 96.59 %; fast-CPU 50/25 98.12 % (fails too). Last
  signature p99 9.06 / 8.08 vs 13.12 / 10.45 s; late first 0.36 / 0.17 vs 1.70 / 0.77 per node-slot, no build-up. Upload
  4-5 s 131.6 / 102.3 / 8.0 vs 140.4 / 107.6 / 8.9 %, 4-8 s 81.3 / 56.7 / 3.0 vs 84.3 / 59.1 / 3.2 %; download 4-5 s 30.1 /
  39.6 vs 32.8 / 42.3 %. IWANT ids 334 / 248 / 34 vs 472 / 414 / 45; copies per needed message 5.28 / 5.34 / 4.86 vs
  5.43 / 5.61 / 4.83; sends dropped after 1 s 432 / 426 / 270 vs 487 / 506 / 353. Pulls per node-slot (50/15 / 50/25):
  started 130 / 115, retries 210 / 136, answered 28.3 / 32.2, asks broken 144 / 83, unfinished 9.1 / 4.7, parks 11.5 /
  6.5; parked at 4.0 s 24.6 (p90 48) / 13.3 (p90 28) of 165 (16 / 9 %). Hold: 430 of 3,656 PQ messages (11.8 %) in 176
  batches of 2-4, all 1 Gbit. Split (.amp-out/holdsplit-Q2048x20-m800-bpdi-hold-s1.txt), messages missed by 50/15,
  batched publishers / single bundles: 0.617 / 0.146 % vs 1.378 / 0.805 % in cf2 (50/25 0.246 / 0.077 vs 0.606 / 0.370).
  Reading: both EIP-7870 classes still fail at 800; misses fall to a third.
- S2048x20-h1000x200-al02-bpdi-hold-s1 (every non-1 Gbit host on 1000/200, access loss at a fifth (--access-loss-scale
  0.2), 1,600 signatures per subnet per slot, disciplined IWANT + batch publish + hold; comparison the cf2 baseline
  S2048x20-h1000x200-al02-s1; 18:03-19:52 Nov 25, wall 6,520 s (6,661), peak PSS 199.1 GiB (200.9)). 1000/200 PASS
  99.39 % (8 of 1,302) vs FAIL 95.16 % (63 of 1,301); mean complete 99.59 vs 96.30 %; signatures missed at 8 s 0.039 vs
  0.153 % (9 s 0.016 vs 0.074). Access: cable PASS 99.54 vs 96.79 %, DSL FAIL 97.49 % (7 of 279) vs 81.36 % (52), fiber
  PASS 99.49 vs 99.32 %. CPU: fast PASS 99.44 vs 95.14 %, slow FAIL 98.70 % (3 of 231) vs 94.81 %. 1 Gbit PASS 99.46 %
  (4 of 739) vs 99.59 % (3); missed 0.013 vs 0.001 % (0.2 vs 0.0 signatures per node-slot). Held at 5 s 71.7 vs 80.0 %
  (1000/200), 88.6 vs 94.1 % (1 Gbit); last signature p99 7.17 / 6.27 vs 9.47 / 5.99 s; late first 0.05 vs 0.32 per
  node-slot (max slot 0.12 vs 0.44), no build-up. Upload 4-5 s 36.1 / 15.3 vs 42.5 / 16.9 %, 4-8 s 15.3 / 5.1 vs 16.5 /
  5.3 %; download 4-5 s 6.3 vs 7.2 %, 4-8 s 3.7 vs 3.9 %. IWANT ids 224 / 91 vs 339 / 141; copies per needed message
  5.32 / 4.81 vs 5.38 / 4.87; sends dropped after 1 s 492 / 290 vs 574 / 348. Pulls per 1000/200 node-slot: started 129,
  retries 95, answered 28.8, asks broken 48.8, unfinished 1.4, parks 2.9; parked at 4.0 s mean 5.8 (p90 17) of 163.
  Hold: 1,210 of 5,413 PQ messages in 415 batches, all 1 Gbit. Split (.amp-out/holdsplit-S2048x20-h1000x200-al02-bpdi-
  hold-s1.txt), messages missed by 1000/200 nodes, batched publishers / single bundles: 0.049 / 0.013 % vs 0.164 /
  0.104 % in cf2 (1 Gbit 0.015 / 0.004 vs 0.001 / 0.001 %). Reading: 1000/200 with a fifth of the access loss now
  passes (8 incomplete, 13 allowed); only its DSL subgroup and slow CPUs still fail. Misses fall to a quarter, which is
  consistent with lost pulls being retried after 200 ms instead of 3 s (not separated by a run).
- S2048x20-h50x100-al0-bpdi-hold-s1 (every non-1 Gbit host on 50/100, access loss off, 1,600 signatures per subnet per
  slot, disciplined IWANT + batch publish + hold; comparison the cf2 baseline S2048x20-h50x100-al0-s1; 19:55-21:44 Nov
  25, wall 6,509 s (7,041), peak PSS 222.2 GiB (227.0), below the cap). 50/100 FAIL 97.70 % (30 of 1,304) vs 77.82 %
  (289 of 1,303); mean complete 98.66 vs 86.37 %; signatures missed at 8 s 0.077 vs 0.283 % (9 s 0.021 vs 0.081).
  Access: cable 97.93 vs 77.01, DSL 94.62 vs 75.27, fiber 98.47 vs 79.63 % (all fail); CPU: fast 97.39 vs 76.77, slow
  97.40 vs 78.88 %. 1 Gbit PASS 99.59 % (3 of 739) vs 99.46 %; missed 0.007 vs 0.013 %. Held at 5 / 6 / 7 s 36.6 / 86.4
  / 99.2 vs 42.7 / 87.1 / 98.4 %; last signature p50 / p90 / p99 6.50 / 7.18 / 8.08 vs 6.78 / 8.21 / 9.79 s; late first
  0.10 vs 0.61 per node-slot (first half 0.14, second 0.06: no build-up). Download 4-8 s 65.5 vs 63.6 % (p90 79.6,
  busiest node 85.1 %), 4-5 s 53.3 vs 62.6 %; upload 4-5 s 37.8 / 11.6 vs 43.4 / 14.1 %, 4-8 s 26.8 / 5.1 vs 30.3 /
  5.4 %. IWANT ids 480 / 78 vs 901 / 107; copies per needed message 5.04 / 4.63 vs 5.21 / 4.68; sends dropped after 1 s
  710 / 632 vs 883 / 1,007. Pulls per 50/100 node-slot: started 190, retries 296, answered 49.5, asks broken 200,
  unfinished 10.4, parks 12.5; parked at 4.0 s mean 25.3 (p90 42) of 163 (16 %, like saturated 50/15 nodes). Hold:
  1,210 of 5,413 PQ messages in 415 batches, all 1 Gbit. Split (.amp-out/holdsplit-S2048x20-h50x100-al0-bpdi-hold-
  s1.txt), messages missed by 50/100 nodes, batched publishers / single bundles: 0.101 / 0.018 % vs 0.294 / 0.187 % in
  cf2. Reading: 50/100 still fails (30 incomplete, 13 allowed), with a quarter of the misses. The 50 Mbit/s downlink
  limits it: about 5 copies of every message arrive, and the downlink runs at 65 % on average over 4-8 s.
- Q2048x20-m400-bpdi-hold-s2 (400 signatures per subnet per slot, EIP-7870 50/15 and 50/25, usual access loss, seed 2,
  disciplined IWANT + batch publish + hold; comparison the cf2 baseline Q2048x20-m400-s2 (next entry), seed 1
  Q2048x20-m400-bpdi-hold-s1; 21:47-23:15 Nov 25, wall 5,243 s, peak PSS 146.1 GiB, maxrss 13.0 GB). Seed 2 hosts: 50/15
  329, 50/25 997, 1 Gbit 722. 50/15 PASS 99.39 % (2 of 327), 50/25 PASS 99.80 % (2 of 990), 1 Gbit 100 %; mean complete
  99.80 / 99.94 %; signatures missed at 8 s 0.031 / 0.005 % (9 s 0.011 / 0.001). Access: 50/15 cable and fiber 100 %,
  DSL FAIL 97.06 % (2 of 68); 50/25 cable and fiber 100 %, DSL PASS 99.10 % (2 of 223). CPU: 50/15 fast PASS 99.30 % (2
  of 286), slow FAIL 97.56 % (1 of 41); 50/25 fast 99.87, slow 99.52 % (both pass). Held at 5 s 70.1 / 80.8 / 98.2 %;
  last signature p99 7.05 / 6.70 / 5.42 s; late first 0.02 / 0.00. Upload 4-5 s 139.1 / 103.8 / 5.4 %, 4-8 s 57.0 / 38.4
  / 1.6 %; download 4-5 s 31.8 / 41.2 %. IWANT ids 116 / 87 / 17; copies per needed message 5.85 / 5.90 / 5.24; sends
  dropped after 1 s 147 / 131 / 66. Pulls per node-slot (50/15 / 50/25 / 1 Gbit): started 64.9 / 54.8 / 15.3, retries
  52.1 / 32.3 / 1.9, answered 15.1 / 14.6 / 1.7, asks broken 26.5 / 14.5 / 0.4, unfinished 1.06 / 0.51 / 0.01, parks 4.7 /
  2.4 / 0.13, parked offers 181 / 102 / 3.7; parked at 4.0 s 10.2 (p90 25) / 4.9 (p90 15) of about 162 (7 / 3 %), as on
  seed 1 (10.7 / 4.7). Hold (.amp-out/holdstats-Q2048x20-m400-bpdi-hold-s2.txt): 92 of 2,445 PQ messages (3.8 %) in 46
  batches of 2 (2.6 per slot), all 1 Gbit publishers; delay per signature mean 9 ms (66 for those publishers), max 279.
  Split (.amp-out/holdsplit-Q2048x20-m400-bpdi-hold-s2.txt), messages missed vs the cf2 baseline, single bundles /
  publishers with two bundles: 50/15 0.015 / 0.047 vs 0.047 / 0.140 %, 50/25 0.002 / 0.002 vs 0.026 / 0.077 %.
  Columns: last column's first arrival p50 / p90 / max 274 / 440 / 518 vs 198 / 1,316 / 1,563 ms in the baseline; all
  custody columns held p50 / p90 / p99 360 / 642 / 903 (50/15), 399 / 689 / 953 (50/25), 412 / 705 / 1,033 (1 Gbit) vs
  369 / 786 / 1,399, 398 / 908 / 1,607, 411 / 1,055 / 1,722 ms. The baseline's tail is the four slots (11, 14, 15, 17) of
  one proposer, n1246 (Prysm, 70 peers, 1 Gbit, Seoul): last column's first arrival 1,563 / 1,316 / 1,316 / 880 ms vs
  518 / 428 / 432 / 438 ms here (bg.json identical in both runs). Seed 1 had no such proposer (slowest slots 637 ms, a
  Lighthouse node with 200 peers in Seoul, and batch publish moved them both ways: 637 -> 710, 515 -> 600, Tokyo
  505 -> 340 ms). Column IWANT ids are 0.25-1.5 per node-slot in both seed-2 runs and the hold moves only PQ publishes at 4.0-4.5 s, so the
  column gain is batch publish's (by reasoning; no run isolates it on seed 2). Blocks p50 within 16 ms; aggregates p50
  within 4 ms, p99 1,609 / 1,365 vs 1,317 / 1,236 ms for 50/15 / 50/25 (later, as in the disciplined seed-1 runs).
- Q2048x20-m400-s2 (cf2 baseline at 400 signatures per subnet per slot, seed 2: the run_pq1600.sh stack with
  --msgs 400 --seed 2 and --binary bin/cf2/wbsim, checked in shadow.yaml (2,048 of 2,048 hosts on cf2); 23:18-00:48 Nov
  25-26, wall 5,401 s (seed 1 5,400), peak PSS 148.2 GiB (149.7), maxrss 14.0 GB). 50/15 FAIL 98.46 % (5 of 325), 50/25
  FAIL 98.79 % (12 of 992; seed 1 PASS 99.07 %, 9 of 970), 1 Gbit 100 %; mean complete 99.13 / 99.34 % (seed 1 99.31 /
  99.56); signatures missed at 8 s 0.085 / 0.049 % (seed 1 0.046 / 0.025), 9 s 0.035 / 0.023 %. Access: 50/15 cable
  PASS 99.12, DSL FAIL 92.65 % (5 of 68), fiber PASS 99.30; 50/25 cable PASS 99.01, DSL FAIL 95.09 % (11 of 224), fiber
  PASS 99.57 %. CPU: 50/15 fast FAIL 98.23 % (5 of 283), slow 97.62 % (1 of 42); 50/25 fast FAIL 98.98 % (8 of 781), slow
  97.13 % (6 of 209). Held at 5 s 72.9 / 81.5 / 98.1 %; last signature p99 7.43 / 7.03 / 5.48 s; late first 0.06 / 0.04
  per node-slot (50/15 first half 0.04, second 0.09; max slot 0.17). Upload 4-5 s 143.4 / 105.2 / 5.6 %, 4-8 s 57.8 /
  39.7 / 1.7 %; download 4-5 s 33.2 / 42.0 %. IWANT ids 173 / 123 / 21; copies per needed message 6.14 / 6.12 / 5.24;
  sends dropped after 1 s 158 / 139 / 67 (21 / 17 / 6 %). Reading: seed 2 is a little harder for the baseline than seed
  1 (twice the misses; 50/25 fails at 400 here); with the three changes both classes pass on both seeds (2 incomplete in
  the worst slot on seed 2, 2-3 on seed 1).
- Study end (01:2x Nov 26). Report repo/results/pq-gasper-batch-iwant.md (final; its tables are generated from the
  analysis outputs, generator and template in the export under scripts/report/). Seed 2 at 400 confirms both verdicts
  (both EIP-7870 classes pass with the three changes on both seeds; the baseline fails 50/15 on both and 50/25 on seed
  2) and changes the column reading: batch publish removed the tail of one slow proposer (n1246, Prysm, 70 peers,
  Seoul), from 0.9-1.6 s to 0.43-0.52 s for the last column's first copy, while on seed 1 it moved columns by tens of ms.
  Export .amp-out/scratch/batchiwant-export.tar.gz (report, patch, sources and diffs, scripts, queue file, unit-test
  logs, smoke outputs, every analysis output of the new runs, this registry section). Scratch build items removed;
  watchdog, memlog, guard and queue script stopped; runs, builds (build-target-cf3, -cf4) and binaries (bin/cf3,
  bin/cf4) kept.
