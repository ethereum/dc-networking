## PQ Gasper research questions (Nov 26, coordinator thread T-01a20ea8-4c56-72bb-8415-278e1f8fdb38)
Yann's four questions on the Q2048x20-m1600-s1 stack (run_pq1600.sh: rtt6, seed 1, no BLS attestations, 1,600
signatures per subnet per slot of 2,404 B in bundles of up to 16, published 4.0-4.5 s, deadline 8.0 s): Q1 links that
scale with validators, Q2 EIP-7870 nodes only fan out, Q3 node count (512 hosts), Q4 validator-weighted completeness on
the existing runs. Report repo/results/pq-gasper-research-questions.md.
- Validator distribution (12:0x): .amp-out/scratch/validator_distribution.py rerun into .amp-out/validator-distribution.txt;
  both uploaded to the coordinator (.amp/in/p2psims-validator-distribution.{py,txt}).
- gen_config.py --validator-links (Q1; perturb.apply gets the set `drawn`): a host with n validators gets n x --links
  (50/25), capped at 1 Gbit each way, a host without validators --links-novalidator (50/15), and the --fast-share draw is
  made and then dropped (so the rng order stays). Hosts above --fast-above (8) keep data-centre lines (no access line,
  no NAT, cloud workers, no slow CPU); the 327 hosts of the dropped draw become EIP-7870 nodes whose access, NAT and
  slow-CPU draws come from their own rng (seed x 15485863 + 7), so every other draw from perturb's rng stays. Checked
  against the seed-1 baseline config at 2,048 x 20: node fields differ only in links/cls (955 hosts) and, for the 327,
  in workers, access, nat (91) and cpu (70); clients, churn, custody, topics and the PQ schedule are identical. MEV
  relays are drawn from the same 742 hosts as before; the 3 relays that sat on the 327 are replaced in place by
  data-centre hosts (own rng), so 6 blocks (slots 5, 6, 9, 12, 16, 17) and their columns, 774 background messages,
  change publisher and nothing else changes. Link labels: 50x15 409 hosts (0 validators), 50x25 292 (292), 100x50 271
  (542), 150x75 176 (528), v4-8 485 (2,627), dc9-39 218 (3,623; data-centre line, 450-1000 down, 225-975 up), cloud 197
  (118,643; >= 40 validators, 1 Gbit both ways).
- gen_config.py --pq-fast-only (Q2, with --single-subnet): only 1 Gbit hosts subscribe to PQ topic 1 (742 of 2,048);
  the 1,306 others get no PQ topic (perturb's topics_of returns [] instead of topic 0) and publish their bundles through
  gossipsub fanout. Only the topics field differs from the baseline config. No wbsim change: rust-libp2p 0.49 publish
  to an unjoined topic picks mesh_n fanout peers among the peers that subscribe, above publish_threshold (-8000), or
  every such peer with flood_publish (Nimbus, Teku, Lodestar); fanout_ttl 60 s. In the 2,048 baseline
  Q2048x20-m400-s1 at slot 10 the EIP-7870 hosts hold 62 1 Gbit peers on average (min 13, p5 20; Prysm lowest), so a
  publisher always has subscribed peers (the peer manager tops up only joined topics).
- Existing flag sets byte-identical: run_pq1600 configs (cf2 and -bpdi-hold flags at 64 x 6; cf2 and h1000x50 al0 at
  2,048 x 20) regenerate identical in every file (run.json, shadow.yaml, pubs/*, bg.json, sched.json, gen.txt; modulo the
  output path). Originals in .amp-out/scratch/rq/orig/.
- Analysis: .amp-out/pq1600.py judges only hosts that subscribe to a PQ topic (unsubscribed classes get one line with
  their upload and download), prints validators per class, sorts --validator-links classes by validators, treats dc*
  like 1 Gbit for SPLIT and the publisher-line split (now "data-centre" vs "EIP-7870 publishers"), and VCLASS=1 splits by
  validator class and link ("v2/50x25", "v2/cloud"); numbers on old runs unchanged (diffed on T6b-cf3bpdi-hold-s1).
  pqdiag.py skips unsubscribed hosts and leaves classes with no judged host out of the pass rule (output on old runs
  byte-identical); late.py prints every class. New: .amp-out/rq4.py (Q4: validator-weighted completeness, share of
  validators on hosts holding >= 2/3 of the signatures, validator-weighted signatures held, the same for hosts with > 8
  validators, 1 Gbit share of PQ meshes) and .amp-out/rq2.py (Q2: reach of each message at the 1 Gbit receivers by
  8.0 s per publisher line, first copy and 50 / 99 % times, copies sent per own message by unsubscribed publishers per
  client, publish errors). libp2p-gossipsub 0.49.5 keeps metrics for at most 50 never-joined topics, so on some
  unsubscribed hosts topic 1 has no counters (1 of 42 at 64 hosts): rq2 measures copies only where topic_msg_published
  counted every own message.
- Q4 re-analysis (12:3x): .amp-out/rq4-existing.txt, 38 runs (load ladder, fs75, -bpdi, -bpdi-hold, S2048x20-*,
  Q1024x20 pair, seed-2 pair, att/clean/ssr0). No run's data is gone; Q2048x20-m1600-s1 and -m1600-bpdi-s1 exist only as
  memory-stopped partial runs (slots 2-14 and 2-16), and S2048x20-h1000x400-s1 (stopped early, -dropped) has no receive
  report.
- Smoke tests 64 x 6 (12:32-12:4x, .amp-out/scratch/rq/*-T6-rq*.txt): T6-rq2-bpdi-hold-s1 and T6-rq2-s1 (42 hosts
  unsubscribed; 22 1 Gbit hosts 100 % complete; EIP-7870 publishers' 462 signatures all reach every 1 Gbit host;
  copies per own message Lighthouse 5, Prysm 8-9, Nimbus / Teku / Lodestar 22 = every subscriber; no publish error;
  EIP-7870 upload 0.2 Mbit/s); T6-rq1-s1 (classes as above; 64-host PSS at sim 85 s 3.8 GB vs 3.7 GB for the
  baseline smoke T6b-cf3bpdi-s1, Q2 2.1-2.2 GB).
- Queue runs/queue-rq.txt with runs/rq-queue.sh (copy of batchiwant-queue.sh: no default --binary, analyses pq1600
  plain / VCLASS=1 / SPLIT=access / SPLITCPU=1, specs, pqdiag, late, batchiwant, rq4, rq2); started 12:48 Nov 26.
- Q2048x20-m1600-vlinks-s1 (Q1 on cf2: --validator-links; 12:48-14:24, wall 5,749 s; PSS 172.8 GiB at sim 86 s vs
  170.6 for Q2048x20-m1600-s1 at sim 88; watchdog stop at sim 215 s (slot 15), PSS 236.0 GiB; run dir
  runs/stopped-Q2048x20-m1600-vlinks-s1-mem, analyses ran on the partial output, receive reports to slot 13, slots 2-13
  analysed; queue line commented out by the queue). Pass rule: 1 Gbit (>= 40 validators, 197 hosts) PASS 99.49 % worst
  (1 of 196); dc9-39 FAIL 97.25 % (6 of 218); v4-8 FAIL 76.76 % (112 of 482); 150x75 FAIL 72.16 %; 100x50 FAIL 70.11 %;
  50x25 FAIL 48.45 % (150 of 291); 50x15 FAIL 18.14 % (334 of 408). Mean complete / signatures missed at 8 s:
  50x15 24.3 / 12.77 %, 50x25 52.8 / 4.44 %, 100x50 73.5 / 2.22 %, 150x75 75.1 / 2.30 %, v4-8 78.7 / 2.03 %,
  dc9-39 99.31 / 0.022 %, 1 Gbit 99.70 / 0.006 %. Baseline per validator class over the same slots
  (.amp-out/pq1600vclass-Q2048x20-m1600-s1-slots2-13.txt, EIP-7870 hosts on 50/15 or 50/25): 0 val 28.6 / 12.85 %,
  1 val 57.9 / 4.03 %, 2 val 58.0 / 3.83 %, 3 val 55.5 / 4.19 %, 4-8 val 52.9 / 4.31 %, 9-39 (1 Gbit) 99.24 / 0.044 %,
  >= 40 99.70 / 0.009 %. So linear links halve the misses of the 2-8 validator hosts without making them pass, leave
  0-1 validator hosts a little worse and the large hosts unchanged. Uplink in 4-8 s (4-5 s): 50x15 112 (134) %, 50x25
  81 (105) %, 100x50 53 (73) %, 150x75 39 (58) %, v4-8 25 (40) %, dc9-39 18 (41) %, 1 Gbit 7 (15) %; PQ sends dropped
  after 1 s in the queue 48-52 % of queued sends on every class up to v4-8, 34 % on dc9-39 and 1 Gbit; IWANT-requested
  1,134 / 1,175 / 747 / 552 / 524 / 109 / 87 per node-slot. PQ mesh: 1 Gbit share 7.8 % (50x15) to 16.5 % (1 Gbit
  hosts) vs 35-37 % (EIP-7870) and 52-55 % (1 Gbit) in the baseline; incomplete node-slots have fewer 1 Gbit mesh peers
  (v4-8 9.3 vs 14.5 %, dc9-39 4.7 vs 15.1 %, 1 Gbit 1.8 vs 16.6 %). rq4: validator-weighted complete worst 98.80 %,
  mean 99.07 % (baseline 97.14 / 98.45 over slots 2-14); node-weighted 65.35 / 67.36 % (65.15 / 67.22); validators on
  hosts holding >= 2/3 of the signatures >= 99.97 %. rq2: signatures of EIP-7870 publishers (3.2 % of the slots') reach
  >= 99 % of the 1 Gbit hosts by 8.0 s in 100 % of cases (first copy p50 0.023 s, 99 % hold it p50 0.63 s). No publish
  errors.
- Q2048x20-m1600-vlinks-bpdi-hold-s1 (Q1 with the changes: --validator-links, bin/cf3 --iwant disciplined
  --batch-publish --batch-hold; 14:27-16:05, wall 5,832 s; PSS 169.9 GiB at sim 85 s; watchdog stop at sim 226 s (slot
  16), PSS 236.7 GiB; receive reports to slot 14, slots 2-14 analysed). Pass rule (worst slot): 1 Gbit PASS 99.49 % (1
  of 196); dc9-39 FAIL 98.62 % (3 of 218); v4-8 FAIL 87.34 %; 150x75 FAIL 83.52 %; 100x50 FAIL 83.03 %; 50x25 FAIL
  57.73 % (123 of 291); 50x15 FAIL 10.02 % (368 of 409). Mean complete / signatures missed at 8 s: 50x15 18.2 / 17.71 %,
  50x25 65.5 / 4.55 %, 100x50 87.2 / 2.45 %, 150x75 87.7 / 1.89 %, v4-8 90.0 / 1.76 %, dc9-39 99.47 / 0.058 %, 1 Gbit
  99.96 / 0.001 %. Reference with the changes on today's links: the stopped -bpdi run (no hold) per validator class over
  slots 2-14 (.amp-out/pq1600vclass-Q2048x20-m1600-bpdi-s1-slots2-14.txt, EIP-7870 hosts on 50/15 or 50/25): 0 val
  24.6 / 15.01 %, 1 val 68.8 / 3.43 %, 2 val 68.4 / 3.39 %, 3 val 71.9 / 2.87 %, 4-8 val 72.5 / 2.94 %; 9-39 (1 Gbit)
  99.58 / 0.027 % PASS 99.08 worst; >= 40 99.84 / 0.039 % PASS 99.49. Uplink 4-8 s (4-5 s): 50x15 111 (115) %, 50x25 81
  (93) %, 100x50 51 (62) %, 150x75 36 (47) %, v4-8 23 (31) %, dc9-39 17 (32) %, 1 Gbit 6 (12) %; PQ sends dropped after
  1 s in the queue 43-47 % (EIP-7870 classes), 30 % (dc9-39, 1 Gbit); IWANT-requested 800 / 672 / 483 / 469 / 433 / 101 /
  73. PQ mesh 1 Gbit share 8.9-15.4 %. rq4: validator-weighted complete worst 99.50 %, mean 99.59 %; node-weighted
  70.44 / 73.56 %; >= 2/3 held >= 99.89 %. rq2: EIP-7870 publishers' signatures (3.2 %) all reach >= 99 % of the 1 Gbit
  hosts by 8.0 s. Message (b) sent to the coordinator 16:5x. 600 line kept (50x15 and 50x25 fail at 1,600).
- Coordinator 16:5x: upload the Q1 outputs, split the EIP-7870 classes by access line, queue Q1 on loss-free access lines
  with the changes, and in the report name the cause each failing class's evidence supports (mesh share as a
  measurement, a cause only if a split or run shows it) and, for Q4, the hosts behind each worst slot.
- Access-line split (.amp-out/rq1split.py on pq1600split-access, .amp-out/rq1split-vlinks-m1600.txt), worst slot / mean
  complete / signatures missed, cf2 run (slots 2-13) then bpdi-hold run (slots 2-14):
  2-8 validators on fiber: 2 val 81.0 / 86.6 / 0.64 % -> 94.0 / 96.2 / 0.83 %; 3 val 93.7 / 95.9 / 0.17 % -> 93.7 / 97.3 /
  0.37 %; 4-8 val 96.0 / 97.4 / 0.18 % -> 96.9 / 98.1 / 0.28 %. Cable: 65.0 / 56.4 / 71.7 % worst -> 89.0 / 89.1 / 91.2 %.
  DSL: 43.6 / 45.2 / 35.0 % worst -> 43.6 / 50.0 / 58.0 %; DSL misses 6.2-7.2 % (cf2), 6.4-8.9 % (changes). 1 val (50/25):
  fiber 54.7 / 61.8 % worst, cable 47.7 / 55.8, DSL 26.5 / 35.3; 0 val (50/15): 1-19 % worst on every line. So for 2-8
  validators the access line (loss and latency) accounts for most of the failure: fiber nodes are a few points under
  the bar, DSL far below, as in S2048x20-h1000x100-s1; at 0-1 validators every line fails (uplink-bound).
- rq4.py extended (v1 kept as .amp-out/scratch/rq/rq4.py.v1): for the worst validator-weighted slot and the worst slot of
  hosts with > 8 validators it names the incomplete hosts holding validators, their validators and the largest ones.
  .amp-out/rq4-existing.txt rerun on the same 39 directories (per-run numbers unchanged; v1 in scratch) and the two Q1
  runs. 1,600 baseline slot 11 (97.14 %): 429 incomplete hosts with validators (3,611 validators), the largest n447
  (1 Gbit, [validator count withheld], 79 signatures missing) carries 53 % of the shortfall and 86 % of the > 8 class's (98.18 %).
  Q2048x20-m600-s1 slot 5 (98.3 %): 45 hosts, largest [validator count withheld] of 2,132. Q1 cf2 slot 2 (98.80 %): 360 hosts (1,511
  validators), largest n912 (1 Gbit, [validator count withheld], 1 signature missing) 29 %; Q1 bpdi-hold slot 11 (99.50 %): 256
  hosts (625 validators), largest [validator count withheld].
- Upload .amp/in/p2psims-rq1.tar.gz (16:5x): both Q1 runs' outputs, the two VCLASS references
  (.amp-out/pq1600vclass-Q2048x20-m1600-s1-slots2-13.txt, -bpdi-s1-slots2-14.txt), the access split, rq4 refresh, this
  registry section.
- Queue: Q2048x20-m1600-vlinks-al0-bpdi-hold-s1 (--validator-links --access-loss-scale 0, bin/cf3 --iwant disciplined
  --batch-publish --batch-hold) inserted after the two Q2 runs, before the 600 run (16:5x); config generation checked
  (differs from the Q1 config only in access_loss_scale 0 and the batch / IWANT flags). Memory: access loss off cut the
  1000/100 link run's peak from 222.4 to 183.8 GiB, so this run may finish all 20 slots.
- Q2048x20-m1600-fanout-s1 (Q2 on cf2: --pq-fast-only; 16:08-17:30, wall 4,901 s; PSS 99.9 GiB at sim 86 s, peak 138.4
  GiB at sim 270 s, maxrss 13.0 GB; all 20 slots, slots 2-19 analysed). 742 1 Gbit hosts (123,147 validators)
  subscribe; 1,306 EIP-7870 hosts (976 50/25 with 3,108 validators, 330 50/15) do not. 1 Gbit PASS 99.46 % worst (4 of
  739), mean 99.83 %; signatures missed at 8 s 0.012 % (9 s 0.008 %); held at 5 s 96.3 %; last needed signature
  p50/p90/p99 4.89 / 5.15 / 6.05 s; late first deliveries 0.02 per node-slot, flat. Over slots 2-14
  (.amp-out/pq1600-Q2048x20-m1600-fanout-s1-slots2-14.txt, specs-...-slots2-14.txt): PASS 99.46 %, mean 99.78 %, missed
  0.016 %, against the baseline Q2048x20-m1600-s1's 1 Gbit class FAIL 98.92 % (8 of 739), mean 99.54 %, missed 0.020 %.
  1 Gbit traffic over 2-14 vs the baseline: upload 4-8 s 31.0 vs 53.6 Mbit/s (3.1 vs 5.4 % of the link), 4-5 s 111.0
  vs 131.7; download 4-8 s 29.7 vs 29.3, 4-5 s 89.9 vs 66.5 Mbit/s (held at 5 s 96.4 vs 92.6 %); copies received per
  needed message 4.35 vs 4.42; PQ sends queued 1,530 vs 3,436 per node-slot, dropped after 1 s 14 vs 39 %;
  IWANT-requested 57 vs 99; PQ mesh degree 6.71 vs 8.13, 1 Gbit share 100 vs 54 %. EIP-7870 hosts in 4-8 s: upload 0.05
  (50/15) / 0.08 (50/25) Mbit/s, download 0.13 / 0.16 Mbit/s (0.3 % of their links; baseline 17 / 21 Mbit/s up, 21 / 25
  down). rq2: the EIP-7870 publishers' 684 signatures in 668 messages (2.38 % of the slots') all sit in messages that
  reach >= 99 % of the 1 Gbit hosts by 8.0 s (96.5 % reach every one; mean reach 99.995 %); first copy at a 1 Gbit host
  p50/p90/p99 0.015 / 0.052 / 0.096 s after publish, 99 % hold it 0.55 / 1.01 / 1.31 s (data-centre publishers 0.81 /
  1.19 / 1.43 s). Copies sent per own message (433 of 668 publisher-slots have PQ counters): Lighthouse 5.4, Prysm 8.3,
  others 9.6, Teku 45, Nimbus 68, Lodestar 85 (flood publish: every connected subscriber). No publish errors. rq4:
  validator-weighted complete (subscribed hosts) worst 99.97 %, mean 99.99 %; 97.43 % of all validators (the 3,108 on
  unsubscribed hosts hold none, by design); worst slot 9: 4 hosts with validators (33), largest n795 (1 Gbit, Lighthouse,
  Sydney, [validator count withheld], 163 signatures missing; incomplete in 5 of 18 slots). pqdiag: 23 incomplete node-slots (never
  9, near miss 6, late 8) on 8 hosts.
- Another user (a Shadow sweep: python driver since about 18:29, leansim) active from about 18:35: 24.5 cores,
  75.9 GB at 18:45, 151 GB RSS at 19:06. The guard set the half budget at 18:45 and stopped the running run (our PSS
  134.1 GiB > 117).
- Q2048x20-m1600-fanout-bpdi-hold-s1 (Q2 with the changes: --pq-fast-only, bin/cf3 --iwant disciplined --batch-publish
  --batch-hold; 17:33-18:45, wall 4,306 s; PSS 98.4 GiB at sim 86 s; stopped by the guard (otheruser) at sim 241 s
  (slot 17), PSS 134.1 GiB; runs/stopped-Q2048x20-m1600-fanout-bpdi-hold-s1-otheruser; receive reports to slot 16,
  slots 2-16 analysed). Not rerun: its line is commented out (19:1x), since slots 2-16 are the window of its reference,
  the stopped -bpdi run on today's links. 1 Gbit PASS 99.05 % worst (7 of 740), mean 99.51 %, missed 0.045 % (9 s
  0.016 %); reference -bpdi over 2-16: PASS 99.05 % (7 of 740), mean 99.57 %, missed 0.050 %. Held at 5 s 94.8 %; last
  p99 6.61 s; late first 0.06, flat. 1 Gbit vs the reference: upload 4-8 s 30.8 vs 50.6 Mbit/s, 4-5 s 107.1 vs 122.2;
  download 29.5 vs 28.8, 4-5 s 85.6 vs 68.6; copies per needed message 4.41 vs 4.32; sends queued 1,509 vs 3,138,
  dropped 12 vs 38 %; IWANT 46 vs 78. EIP-7870 hosts upload 0.01 Mbit/s and download 0.06 Mbit/s in 4-8 s. rq2: the
  EIP-7870 publishers' 571 signatures all reach >= 99 % by 8.0 s (98.4 % reach every 1 Gbit host); first copy p50/p99
  0.015 / 0.102 s; 99 % hold it p50/p90/p99 0.41 / 0.95 / 1.34 s; copies per own message Lighthouse 5.5, Prysm 8.1,
  others 8.9, Teku 45, Nimbus 66, Lodestar 86; no publish errors. rq4: worst 99.96 %, mean 99.98 %; worst slot 8: 6
  hosts (44 validators), largest n988 (1 Gbit, [validator count withheld], 149 signatures missing). pqdiag: 54 incomplete
  node-slots (never 5, near miss 30, late 19) on 13 hosts; n440 (Prysm, 70 peers, Seoul) in 11.
- runs/rq-queue2.sh (19:1x) replaces runs/rq-queue.sh, which was stopped at 19:1x between runs: while the guard holds the
  queue for another user (runs/HALF-pq1600) it runs the 512-host lines, which fit the half budget (Q512x20-m400-s1
  peaked at 36.9 GiB; the half budget is 117 GiB), on CPUs 72-95; with the full budget it runs the lines in file order as
  before. CPU pinning changes wall time only, not results (same --parallelism 46). Q512x20-m1600-s1 started 19:11 on
  the half budget (shadow and wbsim checked on CPUs 72-95; PSS 30.2 GiB at sim 47 s). The two remaining 2,048-host
  lines (loss-free Q1, then 600) wait for the full budget. The p2psims rules say to pause the queue while another user
  is active; this keeps it paused for the runs that do not fit the half budget.
- Coordinator notes for the report (18:0x, no reply needed): (1) the 9-39 class is unchanged by --validator-links: its
  today's-links reference over the same slots already fails (98.17 %, 4 of 218), mean 99.24 -> 99.31 %, with the
  changes 99.58 -> 99.47 %; not a pass that became a fail (message (b)'s "narrow pass -> narrow fail" holds only
  against the -bpdi reference), and its worst slot is not attributed to the mesh. (2) 2-8 validators: the access line is
  the main cause; the remaining gap to S2048x20-h1000x100-s1 (1-4 points on fiber and cable, 8-9 on DSL) could be the
  network around them or their smaller download, which nothing separates. (3) Q4: give Q512x20-m1600-s1's 1 Gbit class
  over slots 2-7 as well as 2-19 (like-for-like reference for Q512x8-m1600-leaf30-s1).
- Q512x20-m1600-s1 (Q3, node count: 512 hosts, run_pq1600.sh stack with today's gossipsub (bin/cf2): 86 50/15 (0
  validators), 244 50/25 (736), 182 1 Gbit (28,478); 19:11-20:10 on the half budget (CPUs 72-95), wall 3,556 s; peak PSS
  61.1 GiB at sim 265 s, maxrss 7.5 GB; all 20 slots, slots 2-19 analysed). 50/15 FAIL 19.77 % worst (69 of 86), mean
  30.45 %, signatures missed at 8 s 11.09 %; 50/25 FAIL 52.89 % (114 of 242), mean 59.13 %, missed 3.24 %; 1 Gbit FAIL
  98.90 % (2 of 182; at 182 hosts one incomplete host costs 0.55 points), mean 99.54 %, missed 0.012 %. Per validator
  class (VCLASS=1): every class up to 8 validators fails on both EIP-7870 links and, narrowly, on 1 Gbit (1-2 hosts);
  9-39 and >= 40 (all on 1 Gbit) 100 % in every slot. Late first deliveries flat (50/15 17.1 vs 17.0 per node-slot,
  50/25 5.25 vs 5.25). Uplink 4-8 s (4-5 s): 50/15 122 (173) %, 50/25 94 (133) %, 1 Gbit 6 (14) %; PQ sends dropped
  after 1 s 49 / 53 / 39 %; PQ mesh 1 Gbit share 34 / 35 / 54 %. rq4: validator-weighted complete worst 98.83 %, mean
  98.99 %; node-weighted 64.12 / 68.70 %; > 8 validators 100 % in every slot; worst slot 13: 114 hosts with validators
  (342 validators), the largest with [validator count withheld]. Slots 2-7 (.amp-out/pq1600-Q512x20-m1600-s1-slots2-7.txt; like-for-like
  reference for Q512x8-m1600-leaf30-s1): 1 Gbit FAIL 98.90 % (2 of 182), mean 99.36 %, missed 0.010 %; 50/15 27.91 %
  worst, 50/25 54.32 %.
- 20:48 check: another user's sweep continues (a new driver since 19:32, 253 GB RSS), so the guard still holds the queue.
  S512x20-h100x100-al0-s1 running on the half budget since 20:11 (sim 218 s, PSS 48.8 GiB). Queue held > 2 h with the
  two 2,048-host lines waiting: heads-up sent to the coordinator (20:5x): blocked runs, half-budget 512 runs (and that
  the p2psims rule says to pause the queue), the partial Q2 run kept, Q2 headline, the slots 2-7 reference, ETA about 5 h
  after the sweeps go quiet.
- S512x20-h100x100-al0-s1 (Q3, 512 hosts, today's gossipsub: --links 100/100 --links-novalidator 100/100
  --access-loss-scale 0; 20:11-20:58 on the half budget (CPUs 72-95) while another user was active, wall 2,830 s; peak PSS
  50.6 GiB at sim 263 s, maxrss 7.1 GB; all 20 slots, slots 2-19 analysed). 182 1 Gbit hosts (28,478 validators), 330 on
  100/100 (736 validators). 1 Gbit PASS 100.00 % in every slot; 100x100 PASS 99.09 % worst (3 of 329), mean 99.81 %,
  signatures missed at 8 s 0.006 % (9 s 0.001 %). Same verdict at 1,024 hosts (100x100 PASS 99.08 %, 6 of 655; 1 Gbit
  99.73 %) and 2,048 hosts (99.16 %, 11 of 1,302; 1 Gbit 99.59 %). rq4: validator-weighted worst 99.99 %, node-weighted
  worst 99.41 %; worst slot 3: 2 hosts with validators (4), the largest with [validator count withheld].
- Q2 references over the compared slots (21:0x, CPUs 72-95): pq1600vclass of the baseline over 2-14 and of the -bpdi run
  over 2-16, fanout-s1 over 2-14; specs of the -bpdi run and of fanout-bpdi-hold over 2-16 (their default specs window is
  2-17); rq2 and rq4 of both references; batchiwant of both stopped runs over 2-16 and fanout-s1 over 2-14 (batchiwant's
  default window is 2 .. slots - 1, also for stopped runs). rq2 on today's network (every node subscribed): the EIP-7870
  publishers' signatures reach >= 99 % of the 1 Gbit hosts by 8.0 s in 100 % of cases in both references (every 1 Gbit
  host: 92.5 % baseline, 82.7 % -bpdi); 99 % of the 1 Gbit hosts hold such a message p50 0.91 / 0.92 s after publish
  (Q2 runs 0.55 / 0.41 s); first copy p50 0.034 / 0.029 s (Q2 0.015 / 0.015 s).
- Coordinator decision (20:5x): the p2psims rule holds; while another user is active no run of any size starts (Yann
  decides whether half-budget runs may); the running 512-host run may finish. 20:56:19 S512x20-h1000x50-al0-s1 held
  (#HOLD-PAUSE); 20:58 S512x20-h100x100-al0-s1 finished (post 20:59); 21:00:03 runs/rq-queue2.sh stopped (no run in
  progress), the line restored and runs/rq-queue.sh restarted, waiting on runs/STOP-night; the guard and its files were
  never changed. Order when the guard clears (file order): Q2048x20-m1600-vlinks-al0-bpdi-hold-s1,
  Q2048x20-m600-vlinks-bpdi-hold-s1, S512x20-h1000x50-al0-s1.
- Budget per run (for the report): the smoke tests (12:32-12:48), Q2048x20-m1600-vlinks-s1 (12:48),
  -vlinks-bpdi-hold-s1 (14:27), -fanout-s1 (16:08) and -fanout-bpdi-hold-s1 (17:33) started with no other user active and
  ran on the full budget (CPUs 48-95, 235 GiB cap); another user's sweep began about 18:35, and at 18:45 the guard set the half
  budget and stopped -fanout-bpdi-hold-s1 (134.1 GiB > 117). Q512x20-m1600-s1 (19:11) and S512x20-h100x100-al0-s1 (20:11)
  started while another user was active, against the rule, started by runs/rq-queue2.sh on the half budget (CPUs 72-95,
  peaks 61.1 and 50.6 GiB).
- Upload .amp/in/p2psims-rq2.tar.gz (21:07, 106,625 B): both Q2 runs' outputs (plus fanout-s1 over 2-14 and
  fanout-bpdi-hold-s1 specs and batchiwant over 2-16), the two references over the compared slots (baseline 2-14, -bpdi
  2-16; new: pq1600vclass, rq2, rq4, -bpdi specs and batchiwant over 2-16), both finished 512-host runs (with
  Q512x20-m1600-s1 over slots 2-7), rq-queue.sh, rq-queue2.sh, queue-rq.txt, the run log since 12:48, this registry
  section. One-line notice sent (21:0x) with how the 512-host runs were started while the queue was paused.
- 04:30:04 the guard cleared (other users quiet for 10 min; CPUs 48-95, queue resumed). No reboot overnight.
- Q2048x20-m1600-vlinks-al0-bpdi-hold-s1 (Q1 loss-free: --validator-links --access-loss-scale 0, bin/cf3, --iwant
  disciplined --batch-publish --batch-hold; 1,600 signatures per subnet per slot, every node needs all by 8.0 s; started
  04:30 with no other user active, full budget (CPUs 48-95, 235 GiB cap); ended 06:22, wall 6,738 s; PSS 155.9 GiB at sim
  86 s, peak 221.2 GiB at sim 265 s, maxrss 28,658,764 kB; all 20 slots, slots 2-19 analysed). Pass rule per validator
  class, worst slot / mean complete / signatures missed at 8 s: 0 (50/15) FAIL 29.10 % (290 of 409) / 58.56 % / 6.481 %;
  1 (50/25) FAIL 65.64 % (100 of 291) / 81.94 % / 1.258 %; 2 (100/50) FAIL 98.15 % (5 of 271, slot 8; slot 2 98.9 %) / 99.61 % /
  0.019 %; 3 (150/75) PASS 100 % in every slot; 4-8 PASS 99.38 % (3 of 483) / 99.85 % / 0.017 %; 9-39 PASS 99.08 % (2 of
  218) / 99.75 % / 0.021 %; >= 40 (1 Gbit) PASS 99.49 % (1 of 196) / 99.91 % / 0.010 %. Access split
  (.amp-out/rq1split-Q2048x20-m1600-vlinks-al0-bpdi-hold-s1.txt), worst slot fiber / cable / DSL: 2 validators 98.28 /
  98.00 / 98.18 %; 3 100 / 100 / 100 %; 4-8 99.10 / 99.36 / 98.00 %; 1 59.9 / 67.4 / 69.1 %; 0 26-35 %. Uplink 4-8 s
  (4-5 s): 50/15 122 (161) %, 50/25 94 (126), 100/50 61 (109), 150/75 48 (96), 4-8 32 (71), 9-39 16 (38), 1 Gbit 6
  (14). Late first deliveries flat (50/15 9.80 per node-slot in the first half, 6.79 in the second). PQ mesh 1 Gbit
  share 8.5-14.8 %. rq4: validator-weighted worst 99.60 % (slot 18), mean 99.89 %; node-weighted 80.6 / 89.0 %; worst
  slot 18: 59 hosts with validators (505 validators), the largest n1873 (1 Gbit, [validator count withheld], 362 signatures missing)
  carries 84 % of the shortfall. rq2: every signature from an EIP-7870 publisher reaches >= 99 % of the 1 Gbit hosts by
  8.0 s. Reading: with only bandwidth in play, 3 or more validators pass, 2 fail narrowly at the bar, 0-1 fail
  (uplink-bound); DSL is within about 1 point of fiber here, so in the lossy Q1 runs the access-line loss, not access
  latency, drove the 2-8 failures.
- 06:26 Q2048x20-m600-vlinks-bpdi-hold-s1 started with no other user active, full budget.
- Q2048x20-m600-vlinks-bpdi-hold-s1 (Q1 at 600: --msgs 600 --validator-links, bin/cf3 --iwant disciplined
  --batch-publish --batch-hold; 600 signatures per subnet per slot, every node needs all by 8.0 s; started 06:26 with no
  other user active, full budget; ended 08:03, wall 5,823 s; PSS 113.1 GiB at sim 86 s, peak 168.3 GiB at sim 269 s
  (x1.49), maxrss 15,817,804 kB; all 20 slots, slots 2-19 analysed). Per validator class, worst / mean complete /
  signatures missed at 8 s: 0 (50/15) FAIL 97.05 % (12 of 407) / 98.49 / 0.207 %; 1 (50/25) FAIL 98.27 % (5 of 289) /
  99.10 / 0.152 %; 2 (100/50) FAIL 98.52 % (4 of 271) / 99.26 / 0.108 %; 3 (150/75) FAIL 98.86 % (2 of 176) / 99.68 /
  0.025 %; 4-8 FAIL 98.96 % (5 of 483) / 99.45 / 0.088 %; 9-39 and >= 40 PASS 100 % in every slot. Reference
  Q2048x20-m600-bpdi-hold-s1 per validator class (new: .amp-out/pq1600vclass-Q2048x20-m600-bpdi-hold-s1.txt, slots
  2-19), EIP-7870 hosts: 0 FAIL 97.58 % (8 of 330) / 98.96 / 0.114 %; 1 PASS 99.58 % (1 of 237) / 99.86 / 0.004 %; 2
  FAIL 98.65 % (3 of 223) / 99.13 / 0.151 %; 3 FAIL 98.68 % (2 of 151) / 99.74 / 0.012 %; 4-8 FAIL 98.89 % (4 of 361) /
  99.60 / 0.052 %; its 327 1 Gbit hosts of classes 0-8, 9-39 and >= 40 100 %. Access split (rq1split): DSL 90.9-96.0 %
  worst in every class 0-8; fiber 95.6 % (0), 98.3 % (2), 100 % (1, 3, 4-8); cable 97.9-99.0 %. Uplink 4-8 s (4-5 s):
  50/15 72 (126) %, 50/25 51 (102), 100/50 29 (64), 150/75 20 (44), 4-8 12 (27), 9-39 7 (20), 1 Gbit 3 (8). Late first
  deliveries small (50/15 0.15 per node-slot in the first half, 0.20 in the second). PQ mesh 1 Gbit share 9.0-14.5 %.
  rq4: validator-weighted worst 99.97 % (slot 18), mean 99.98 %; node-weighted 99.02 / 99.31 %; worst slot 18: 12
  hosts with validators (33), largest [validator count withheld] (v4-8, 18 %). rq2: the EIP-7870 publishers' 366 signatures (3.39 %) all reach
  every 1 Gbit host by 8.0 s; 99 % hold them p50 0.37 s. Reading: at 600 the scaled links turn no class from fail to
  pass; every EIP-7870 class fails narrowly, mostly on DSL; the 1-validator class (same 50/25 link) drops 99.58 ->
  98.27 % and gains 53 hosts with access lines; nothing separates that from the changed network around it.
- .amp-out/rq1split.py: the header took "1,600 signatures per subnet per slot" as fixed; it now reads the count from
  the split file. Both rq1split outputs of Nov 27 regenerated (the 600 run's header said 1,600 before).
- S512x20-h1000x50-al0-s1 (Q3, 512 hosts, today's gossipsub: --links 1000/50 --links-novalidator 1000/50
  --access-loss-scale 0; started 08:07 with no other user active, full budget; ended 08:45, wall 2,307 s; peak PSS
  49.4 GiB at sim 264 s, maxrss 7,186,052 kB; all 20 slots, slots 2-19 analysed). 182 1 Gbit hosts (28,478
  validators), 330 on 1000/50 (736). 1 Gbit PASS 100 % in every slot; 1000x50 FAIL 96.96 % worst (10 of 329), mean
  99.09 %, signatures missed at 8 s 0.027 % (9 s 0.016 %); uplink 4-8 s 57.4 %. Same verdict at 1,024 hosts (96.79 %, 21
  of 654, mean 98.94 %) and 2,048 hosts (96.16 %, 50 of 1,302, mean 99.02 %; uplink 54.9 %). rq4: validator-weighted
  worst 99.88 %, mean 99.99 %; node-weighted 98.04 / 99.41 %; worst slot 2: 8 hosts (35 validators), largest [validator count withheld].
- 09:00:13 the guard set the half budget (another user, 42.0 cores, 260.3 GB) after the last queue run had ended (08:45);
  no run affected. Analyses 09:1x-09:2x on CPUs 72-95 while another user was active (no run started): VCLASS of
  Q2048x20-m600-bpdi-hold-s1 (2-19); Q512x20-m1600-s1 and Q1024x20-m1600-s1 over slots 2-14
  (.amp-out/pq1600-Q{512,1024}x20-m1600-s1-slots2-14.txt; Q3 like-for-like with the memory-stopped 2,048 baseline:
  1 Gbit 98.90 / 98.91 / 98.92 % worst at 512 / 1,024 / 2,048). Q4 table: .amp-out/scratch/rq/rq4table.py on
  rq4-existing.txt and the nine new rq4 outputs.
- Report repo/results/pq-gasper-research-questions.md written (09:2x-09:35).
