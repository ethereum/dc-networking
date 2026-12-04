---
title: Audit of Yann's write-up of 2026-12-03 against the property set and the evidence
part: E (audit), for the PQ-DC networking strawman
date: 2026-12-03
provenance: agent
---

> **Provenance: agent.** Written 2026-12-03 by a subagent, for part E of the strawman work that the parent agent integrates. Asked for: go through Yann's new write-up claim by claim and check it against the property set and the repo's evidence; rank what blocks a strawman that satisfies the properties. Read-only review: nothing in the repo was changed. No person has reviewed this report. What a source means for the write-up is the agent's reading, and every piece of arithmetic is marked as the agent's.

**How things are cited.**

- **W** is Yann's write-up of 2026-12-03, [`research/strawman/write-up-as-sent.md`](../write-up-as-sent.md), word for word as he sent it, cited as `W L<n>`. Quotes keep its typos and double spaces.
- **Repo files** are read at `5d02de4` (HEAD; the working tree is clean apart from that copy), cited as `path L<a>–L<b>`.
- **Reference spec**: `ethereum/consensus-specs`, branch `pq`, at `c8608e5` (`c8608e56d554b7e445bb85f0f5ca9972108376f7`), read in `/home/user/workspace/refs/cs-c8608e5`. It is cited as `eip8453/<file>.md L..` or `pq/<file>.md L..`, under `specs/_features/`. The tip `66f143e` has no change under `eip8453/`: `git diff --stat c8608e5 66f143e -- specs/_features/eip8453` is empty.
- Quotes are word for word. Markdown marks (`**`, backticks) are dropped. A script checked every quote against its cited lines (last section).
- Origin tags are given as the property files have them: `human`, `human-inspired`, `agent-inspired`, `agent`, `external`.

> **Where it sits.** Part E, the audit of the write-up, of the five analyses behind [the strawman](../README.md). It was moved here on 2026-12-03 from the agent's working folder. Its links and file names were updated, and nothing else was changed.

## Verdict

The write-up's frame fits the property set: a regular path that sets rewards, a fast path on top, and fault tolerance first. On two points it is ahead of older material in the repo, and that material should give way (see [Where the write-up is right](#where-the-write-up-is-right-and-the-repo-is-outdated)). Three things block a strawman that satisfies the properties:

1. **B1. 32-slot rounds.** They conflict with `design/requirements.md` and with the reference's `SLOTS_PER_ROUND` = 8. The reference also signs one FG vote per validator per round, at one XMSS leaf. So no fast path can bring finality under about one round, 6.4 min at 32 slots. Fast progress in good conditions (`human`) then cannot be met by a fast path that is "left for future work" (W L8) alone. The reference's 16-slot reward window would also end in the middle of a 32-slot round.
2. **B2. The round structure is undefined.** The slots-vs-subrounds contradiction dissolves once a subround's cadence and its duration are kept apart (Part 2). Item 5's reward rule then needs a reward key that the reference does not have: pay should follow the subround's scheduled inclusion, not the slot after the voting slot.
3. **B3. Option 1's tree does not fit a block under the reference as written.** The reference's merge concatenates proofs, and a block holds 16 aggregates. A home proposer also cannot merge 64 proofs within a slot.

## Ranked list

One line each, with the quote pair that decides it. Details and the smallest fix follow in Parts 1 to 5.

**Blocking**

- **B1. 32-slot rounds.** `W L7` "We design it with 32 slot rounds in mind" vs `design/requirements.md L36–L37` "Budget: 8-slot rounds are OK (~96 s at 12 s slots); 4-slot rounds are a stretch goal, not necessary". Also vs `eip8453/beacon-chain.md L859–L860` "Each validator uses one attestation leaf per round and attests in its committee's slot.", which puts a floor of about one round under finality on any path. That breaks `properties/README.md L165–L166` "When most votes arrive early, finality should follow quickly."
- **B2. Round structure and item 5's reward key.** `W L55` "Only subrounds that fully completed before the end of a slot are up for rewards by the proposer." vs `properties/README.md L138–L139` "Rewards shouldn't depend on location or on which unit you vote in." The reference pays by `eip8453/beacon-chain.md L190–L192` "when its attestation is included promptly, in the slot after its voting slot".
- **B3. Option 1's tree under the reference.** `W L48` "64 intermediate aggregates in global topic to proposer" vs `pq/beacon-chain.md L948–L949` "Return one proof of the concatenation, in order, of the lists of statements that proofs prove." (block limit 16, `pq/beacon-chain.md L467`). Also vs `properties/aggregation-broadcast.md L387` "even a low bandwidth proposer should ideally get to include a good aggregate".

**Should fix**

- **S1. Latency framing.** `W L74` "Latency (not important anymore )" vs `properties/attestation-broadcast.md L32` "A vote sent on time reaches the aggregators of its subnet before they cut off." Pay also decays per slot of delay (`eip8453/beacon-chain.md L198–L199`).
- **S2. Voluntary aggregation vs Sybil resilience.** `W L64` "aggregators can add any attestations they want" vs `properties/aggregation-broadcast.md L427` "if everyone can permissionlessly become an aggregator that wouldn't work" and L198 "So a small sender set needs a budget of messages per sender next to it."
- **S3. Tight cap on final aggregates.** `W L58` "The max could be set intentionally thight, such that round progress only happens if a large majority of votes was collected." vs `properties/README.md L150–L151` "Under bad network conditions we should slow down, not stall." and `properties/aggregation-broadcast.md L213` "Finality progress (> 2/3 attestations collected in a round / slot)".
- **S4. Many targets per committee.** `W L60` "many different targets per committee (~512 ? vs 8 today)" vs `properties/README.md L125–L126` "so gossip validation never needs a state regeneration". The reference pays or records only the 17 duty rows of the reward window (`eip8453/beacon-chain.md L269`, L2307–L2308).
- **S5. 64 subnets.** `W L41` "64 subnets (Weave considers 256)" vs `properties/aggregation-broadcast.md L51` "not a property, but design choice - that depends on security property dicating how many subnets are safe". The load evidence: `posts/pq-gasper-on-gossipsub.md L5` "Gossipsub delivered to every class up to 300 signatures per subnet per slot".
- **S6. One aggregation subnet per proposer.** `W L49` "the proposer can listen to just one" vs `properties/aggregation-broadcast.md L215` "Fairness (as long as one aggregator is honest, all attestations that were on time are included)". On load: `research/pq/README.md L73` "64 leaf proofs × 209 KiB = 13 MiB per slot".
- **S7. Size of the networking change.** `W L21` "use a new primitive", together with WOOF, blobs, 16 aggregation subnets and a new bitfield format, vs `properties/README.md L101–L102` "DC is already a big consensus change, so networking shouldn't become the critical path." It also reopens `research/open_questions.md L9` "No bespoke path".
- **S8. Blobs.** `W L31` "Alternative: Aggregators propagate blobs" vs `properties/README.md L111` "Every vote and every aggregate is post-quantum." and `research/pq-aggregation/blob-propagation/README.md L51` "KZG commitments and cell proofs rest on pairings."
- **S9. Fallback.** `W L12` "It allows a natural fallback path" vs `properties/aggregation-broadcast.md L423` "Today's stack has this fallback, and a PQ stack loses it unless it adds one" and L426 "With acceptance gated to assigned aggregators a fallback covers nothing".
- **S10. "Better" than PQ Gasper.** `W L48` "Closer to PQ Gasper - but better (see Weave)" vs `research/pq-aggregation/weave/README.md L76` "It saves nothing for a single vote." and `properties/aggregation-broadcast.md L338` "it gains nothing: a blind adversary has to silence every node on a subnet whatever the assignment".
- **S11. Anonymity enhancing is unaddressed.** `properties/README.md L175–L176` "If a node only sends in subnets it is subscribed to anyway, its own votes look like relaying" vs `W L66` "many aggregators are in multiple subnets" and the builders lane `W L77`.
- **S12. Low fork dependence of bitlists is unaddressed.** `properties/README.md L123–L126` "Forks and reorgs shouldn't force us to redo RANDAO, committee assignment and bitlists." vs `W L57` "(subround, committee) for a given committe", which names no index set.
- **S13. Fair vote timing is unaddressed.** `properties/README.md L132–L134` "A validator should not be forced to send at a bad time, e.g. right before a deadline." vs `W L50` "Subrounds do not match slots?", which comes with no rotation of in-slot positions.
- **S14. DoS regime and Q24.** `W L48` "per RANDAO selection" (a public draw, so known aggregators) vs `properties/aggregation-broadcast.md L297` "Knowing the aggregators in advance reduces security".
- **S15. Q23, the leaf per round.** `eip8453/validator.md L645–L647` "attestations cast in different rounds cannot, since their signers sign at different XMSS leaves" vs `W L56` "for all subrounds that happened in the meantime" and `W L57` "(round) for a full round bitvector".
- **S16. Q16, transition timing.** `eip8453/validator.md L376–L377` "Specify the FG attestation deadline and source observation for each assigned slot and staggered committee schedule." vs `W L46` "Subrounds overlap, and are pipelined.", which does not say when a subround reads its target.
- **S17. Fair rewards for proposers.** `W L49` "or all 16 for best possible aggregate" vs `properties/README.md L141–L143` "A home staker's proposal should earn about as much as a big operator's."

**Minor**

- **M1. Requirements timing invariant.** `design/requirements.md L40` "Invariant: a subround's votes are aggregated in the next slot" vs `W L46` "A subround consists of attestation broadcast followed by leaf aggregation." A decision to date. Requirements is BLS-era here.
- **M2. One-shot "faster".** `W L84` "faster in best case presumably" vs `meetings/2026-10-27.md L98` "Sukun suggested that simultaneous publishing could be faster in aggregate despite losing uniform throughput". It is not measured, and the drawbacks leave out `meetings/2026-10-27.md L90` "Yann Vonlanthen expressed worry about skewed rewards for large entities like Binance or Lido".
- **M3. Revenue and alternation.** `W L51` "Attestations make up a large part of revenue (see builder post)" is true for Gasper today (`posts/pq-gasper-builders.md L20`). But the alternation that it argues against comes from a non-integer cadence: `research/fg/free-running-committees/README.md L126` "Every block carries three committees."
- **M4. Prefix consensus.** `W L13` "It fits future lower latency consensus designs with prefix consensus and moving targets." The repo has this untested (`research/fg/free-running-committees/README.md` §5).
- **M5. Even use of resources.** `W L11` "It allows even use of ressources across the round" holds per round, not within the slot: `meetings/2026-10-27.md L74` "with FFG votes fitting around them rather than receiving guaranteed bandwidth".
- **M6. Builders lane.** `W L77` "Lane relying on builders" vs `posts/pq-gasper-builders.md L13` "It has to last one fork only." and L29 "Enshrining something we probably do not want long term."
- **M7. Safety gadget.** "Enables a safety gadget" (`human`, `properties/README.md L170–L171`) is unaddressed. `research/fg/staggered-committees/README.md L430` "Any gadget that reads partial tallies".
- **M8. Exact bitfields and backlog.** Compression must stay lossless (Accountable), slashing evidence must keep full size (Q25), and the cap has to hold a backlog: `properties/aggregation-broadcast.md L432` "we need to be able to aggregate all attestations for the last 5 blocks".
- **M9. Undefined terms.** Undefined terms, numbering and an unfinished sentence (Part 5): `W L15` "how they differ from :".
- **M10. Two meanings of "fairness".** `W L55` "optimistic progress is not at the detriment of fairness" is reward fairness, while `properties/aggregation-broadcast.md L215` "Fairness" is an inclusion guarantee.
- **M11. Height advancement.** `W L8` "the target based on the height finalized in the previous block" vs the reference, where the height opens on justification: `eip8453/beacon-chain.md L155–L156` "A quorum of target votes justifies the target and opens the next height."
- **M12. Available chain.** `W L91` "512 to all" and `W L93` "VRF proof" agree with the reference: a 512 committee (`eip8453/beacon-chain.md L490`) and a hash-tree VRF (`eip8453/validator.md L344`). `W L92` on priority stays a research item (`meetings/2026-10-27.md` L32, Aligned).

---

## Part 1. Inconsistencies with `human` properties and with requirements.md

### B1. "32 slot rounds" (blocking)

- **The write-up.** "The regular path is what determines rewards, incentives, leaking, etc., both for the proposer and the validators. We design it with 32 slot rounds in mind - this can later be optimized progressively, as we improve our networking stack, consolidation, etc." (W L7). And: "On top of this regular path, we can consider the option of a fast path, where validators can voluntarily participate in sharing their attestations to move across heights faster. This is left for future work" (W L8).
- **requirements.md.** "Budget: 8-slot rounds are OK (~96 s at 12 s slots); 4-slot rounds are a stretch goal, not necessary" (design/requirements.md L36–L37), and "Changes to this file are decisions — date them" (design/requirements.md L13–L14).
- **Reference.** `SLOTS_PER_ROUND` = 8 (eip8453/beacon-chain.md L479). "Each validator uses one attestation leaf per round and attests in its committee's slot." (eip8453/beacon-chain.md L859–L860). "It is signed at the leaf of attestation.round, so a validator MUST NOT sign two different attestations in the same round" (eip8453/validator.md L548–L549). "Each validator may propagate one attestation per round, in the slot of its attestation committee." (eip8453/p2p-interface.md L967–L968).
- **`human` properties hit.**
  - Fast progress in good conditions: "When most votes arrive early, finality should follow quickly." (properties/README.md L165–L166).
  - Degrades gracefully, whose proposal reads "fall back to about one epoch to finality, much faster otherwise" (properties/README.md L152–L153).
  - Uses the whole round: "Votes that arrive late should still count and still pay until the round ends." (properties/README.md L145–L146).
- **Why it blocks** (the agent's arithmetic, from the rules quoted above).
  - Finalizing a height takes two votes from each of two thirds of stake: a target vote for height h, then a later attestation that carries the finality pair for h. With one leaf per round, a validator's second vote falls in a later round than its first. So finality takes at least about one round on any path, fast or regular. At 32-slot rounds that is about 384 s.
  - The regular path with committees spread over the round needs about 2 × (2/3 of a round + inclusion delay): about 46 slots, roughly 9 min, at 32-slot rounds. At 8-slot rounds it is about 2.7 min.
  - So a fast path at 32-slot rounds can win at most about a third, and "much faster otherwise" (properties/README.md L153) cannot happen without shorter rounds or a second leaf per round. A second leaf breaks the reference's "MUST NOT sign two different attestations in the same round" (eip8453/validator.md L549). It also undoes "one unit's voters should share an index for aggregation" (research/open_questions.md L42).
  - Rewards: `FG_REWARD_WINDOW` is `Slot(16)` (eip8453/beacon-chain.md L449), and "Any other attestation is valid only if it earns a reward or records activity for a duty in the reward window." (eip8453/beacon-chain.md L2307–L2308). In a 32-slot round, the votes of the first 16 slots stop paying before the round ends, against Uses the whole round. `TIMEOUT_DELAY_SLOTS` is `SLOTS_PER_ROUND` (L448), so a timed-out height takes at least 32 slots.
- **Where the write-up has a case** (skeptic's note).
  - requirements.md predates PQ. Its round budget was set for BLS ("Phase-1 wire format: BLS12-381", design/requirements.md L55). `research/pq/README.md` L91 says that requirements.md "is next: votes & crypto, aggregation, PQ-forwardness".
  - The volume argument favours 32: "An 8-slot round carries 4× what Gasper's 32-slot epoch carries." (research/pq/README.md L53). Q22 lists round length as the first lever (research/open_questions.md L41).
  - At 32 slots a round is an epoch. The open question of the incentives proposal disappears then: "How this fits rounds shorter than an epoch" (design/incentives.md L34).
  - The Degrades-gracefully fallback, "about one epoch to finality" (properties/README.md L153), is about what a 32-slot regular path gives.
- **Smallest fix (M).** Either:
  - keep 8-slot rounds and lower per-slot load by cadence, subnets and consolidation; or
  - record a dated decision in requirements.md, with Q22 as the reason; scale `FG_REWARD_WINDOW` and `TIMEOUT_DELAY_SLOTS` with the round; and say plainly that fast progress then needs shorter rounds later, not only a fast path. Ask Yann to re-tier "Fast progress in good conditions" if he accepts that.

### B2. Item 5's reward rule, and Fair rewards for validators (blocking)

- **The write-up.** "5. Instead they are chosen such that  Only subrounds that fully completed before the end of a slot are up for rewards by the proposer. This makes sure as many attestations as possible are included - and optimistic progress is not at the detriment of fairness." (W L55).
- **`human` properties.**
  - Fair rewards for validators: "Rewards shouldn't depend on location or on which unit you vote in." (properties/README.md L138–L139).
  - Uses the whole round (above).
  - Fairness: "Fairness (as long as one aggregator is honest, all attestations that were on time are included)" (properties/aggregation-broadcast.md L215).
- **Reference.** "An attester can earn up to FG_ATTESTER_WEIGHT / WEIGHT_DENOMINATOR of its base reward per duty when its attestation is included promptly, in the slot after its voting slot." (eip8453/beacon-chain.md L190–L192). "The payments to the attester and the including proposer decay with each slot of delay and reach zero after FG_REWARD_WINDOW slots." (L198–L199).
- **The conflicts** (the agent's reading).
  - **With Fair rewards for validators.** When subrounds do not line up with slots, the time from a subround's completion to the next block depends on the subround's phase. Q17 found exactly that: "Within a slot, a unit landing at +12 s has today's 4 s margin to the next block while one landing at +4 s has 12 s, so the risk of missing the next block differs by unit." (research/fg/pipelined-units/README.md L120). Under the reference's decay, a missed block costs a slot of pay, so pay depends on "which unit you vote in" (properties/README.md L139). It evens out only if positions rotate (Q19's free-running clock evens in-slot effects within 0.21 h, research/fg/free-running-committees/README.md L123). That is fairness over hours, not per round.
  - **With the reference's accounting.** The reference pays whoever includes first, from the voting slot. Item 5 pays the proposer only for completed subrounds. Under the reference, a vote that an "optimistic" proposer includes early gets its flag in that block. The proposer that includes the completed subround is then not paid for it. So item 5 needs rewards for both attester and proposer to be keyed to the subround's scheduled completion, not to the actual first inclusion. The write-up's own main idea 1 asks for this: "The regular path is what determines rewards" (W L7).
  - **With Uses the whole round.** There is no direct conflict, and item 5 is silent on late pay. The conflict through the 16-slot window is under B1.
- **Smallest fix (M).**
  - Fix the cadence at slot/k, for a whole number k (Part 2). k = 1 needs no rotation for this effect and matches the reference, which spreads committees one block per slot.
  - Key both rewards to the subround's scheduled inclusion slot.
  - State what an early, partial inclusion earns: nothing extra, and it does not move the flag.

### B3. Option 1's tree under the reference, and Fair to proposers (blocking for Option 1)

- **The write-up.** "Option 1: 64 subnets, height 3: 1 interwoven intermediate aggregate per subnet per RANDAO selection - 64 intermediate aggregates in global topic to proposer - Closer to PQ Gasper - but better (see Weave)" (W L48).
- **Reference.**
  - The proposer's merge: "Return one proof of the concatenation, in order, of the lists of statements that proofs prove." (pq/beacon-chain.md L948–L949).
  - A block's proof follows the attestations "and, within each, by committee index" (eip8453/validator.md L298–L301).
  - A block holds at most 16 aggregates: `MAX_ATTESTATIONS_PQ` = 16 (pq/beacon-chain.md L467).
  - A subnet is `committee_index % ATTESTATION_SUBNET_COUNT_PQ` (eip8453/validator.md L575), with 16 subnets (pq/p2p-interface.md L52).
- **Evidence.**
  - Weave found that this merge cannot unite woven proofs: "It needs proofs that can be united. leanVM's merge unites them. The reference spec's merge, as it is written, does not, and under it one slot's votes fill a block." (research/pq-aggregation/weave/README.md L80). That was written against Francesco's branch. The c8608e5 text above reads the same.
  - For a home proposer: "A merger has up to 64 proofs: 5 merges in 2 levels, 3.2 to 6.4 s on the benchmark machines and 11.0 to 20.0 s on a staking machine." (research/pq-aggregation/weave/draft-v0.md L245).
- **`human` properties hit.**
  - Fair to proposers: "the proposer properties should include fairness (even a low bandwidth proposer should ideally get to include a good aggregate)" (properties/aggregation-broadcast.md L387). It may be relaxed by builders (L390).
  - Tolerates asynchrony: "the final aggregate should be able to accurately represent almost all votes, even under forks (up to an extent)" (properties/aggregation-broadcast.md L267). One vote value taking all 16 places leaves no room for a second value.
- **Smallest fix (M, a spec dependency).** State that the strawman needs a merge that unites, as leanVM's does, or committees of a subnet that are neighbours in index order (Weave draft v0 L111). Give the proposer at most one merge of at most 16 children, with mergers or builders doing the rest.

### S1. "Latency (not important anymore )" and "We care less about latency" (should fix)

- **The write-up.** "We care less about latency of a single attestation, but instead about total throughput of attestations and fault tolerance." (W L20); "We care less about the latency of a single aggregate, but instead about total throughput of aggregations and their fault tolerance." (W L27); "2. Latency (not important anymore )" (W L74).
- **`human` properties.**
  - Timely: "A vote sent on time reaches the aggregators of its subnet before they cut off." (properties/attestation-broadcast.md L32), with "Every voter keeps the propagation budget it has today, wherever it is" (L33).
  - Fast path, in Yann's words: "fast path, means something like allowing validators to share votes in a seperate way to other entities, in a way where collaction and propagation can happen much faster due to optimistic conditions, such as bigger machines" (properties/aggregation-broadcast.md L439).
  - Fast progress (B1).
- **What is right in the claim.** FG votes do not feed fork choice in the reference. The store's handlers are `on_tick`, `on_block`, `on_execution_payload_envelope`, `on_payload_attestation_message` and `on_head_vote_message` (eip8453/fork-choice/local-store.md L399, L447, L532, L572, L629). So latency to all nodes does not matter. The 12-02 deck says the same: "Latency is not important anymore: finality votes do not play into fork choice in DC, so their deadline is a proposer's and merges are off the critical path." (personal/yann/2026-12-02-aggregation-strategy.html L184).
- **What is not.** Latency to two deadlines still matters:
  - the aggregator's cutoff (Timely);
  - the inclusion slot that rewards key on: pay decays "with each slot of delay" (eip8453/beacon-chain.md L198–L199), and one slot late leaves the attester 7/8 (properties/aggregation-broadcast.md L464, the agent's arithmetic there).

  Item 5 is itself a latency rule (W L55).
- **Smallest fix (S).** Keep latency as a constraint, not a metric to optimise: the regular path must meet the aggregators' cutoff and the inclusion slot that rewards are keyed to.

### S2. Voluntary aggregation and Sybil resilience (should fix; blocking if the senders are open)

- **The write-up.** "2. Voluntary aggregations - direct consequences of flexibility in attestation_data and bitfields - aggregators can add any attestations they want" (W L64); "In the case where we lean into the fast path through voluntary aggregation (see below)" (W L53).
- **Properties.**
  - Sybil resilience, `agent-inspired`, taken up by Yann: "On every topic, what an honest node forwards and verifies per slot stays under a bound that nobody can raise by creating identities" (properties/aggregation-broadcast.md L194), and "So a small sender set needs a budget of messages per sender next to it." (L198).
  - It pulls against Sybil resilience, `human-inspired`: "if everyone can permissionlessly become an aggregator that wouldn't work" (L427).
- **The reading.** If "aggregators" means the assigned ones, as "many aggregators are in multiple subnets" (W L66) suggests, the sender set is bounded. What is missing is the per-sender budget: any subset of votes is another valid proof. Also missing is "No displacement": a voluntary superset must not crowd out an honest proof, and the superset rule ignores only what one seen aggregate covers (properties/aggregation-broadcast.md L245–L246). If it means anyone may publish, it contradicts Yann's own sentence above.
- **Supported part.** "leverage that we can aggregate across duplicates, unlike BLS" (W L65) holds for leanVM's merge (properties/aggregation-broadcast.md L98). It does not hold for the reference's merge, which concatenates (B3). The deck's count, "Nothing may count on additions; the guarantee stays one honest aggregator of the 4 assigned." (personal/yann/2026-12-02-aggregation-strategy.html L279), is for PQ Gasper.
- **Smallest fix (S).** Voluntary aggregates come only from assigned or staked senders, one per sender and subround, forwarded only when they add signers.

### S3. "The max could be set intentionally thight" (should fix)

- **The write-up.** "b) The max could be set intentionally thight, such that round progress only happens if a large majority of votes was collected. (The closer the bitfield is to 100%, the smaller). " (W L58).
- **`human` properties.**
  - Finality progress: "Finality progress (> 2/3 attestations collected in a round / slot)" (properties/aggregation-broadcast.md L213).
  - Degrades gracefully: "Under bad network conditions we should slow down, not stall." (properties/README.md L150–L151).
  - Reliable (L154–L155).
- **Why.** A cap on compressed size fits near-full bitfields and rejects sparse ones. So room on chain shrinks exactly when participation drops. Read literally, that is a liveness rule above 2/3. It also pulls against the write-up's own aim in 2b (I3 in Part 2).
- **Smallest fix (S).** Size the cap for the worst case: two thirds of the votes, D vote values, and a backlog of 5 blocks. Drop "intentionally thight" (W L58) as a progress gate.

### S4. Flexible attestation data, "~512" targets (should fix)

- **The write-up.** "In general, this  should always comfortably all new subrounds across all subnets, with at least 8 different targets." (W L59); "In the worst case, this flexibility also allows many different targets per committee (~512 ? vs 8 today) - (perhaps we might want to restrict this to lower worst case computation load?) " (W L60).
- **V is a parameter** (`human`): "here current is 8 different attestation data par block, might change, to reach better properties?" (properties/aggregation-broadcast.md L276). No conflict on raising V, but the units differ: Yann's 8 is per block; W's ~512 is per committee. In the reference, a block takes up to 16 aggregates of one data each (eip8453/validator.md L270–L276; pq/beacon-chain.md L467), and 8 is `MAX_HEAD_VOTES` (eip8453/beacon-chain.md L554).
- **Low fork dependence of bitlists** (`human`): "Ideally many forks share the same bitlist for a long time, so gossip validation never needs a state regeneration." (properties/README.md L124–L126). Each distinct target needs its own committee epoch: "Its committee epoch must match the epoch of that target." (eip8453/beacon-chain.md L2306). It also needs its own state check, and "Valid votes can overload as well" (properties/attestation-broadcast.md L61).
- **What the chain can use.**
  - "A live attestation names the current target, or the previous target with a pending finality pair." (eip8453/beacon-chain.md L2305–L2306). Every other attestation is valid only for a duty in the reward window (L2307–L2308).
  - That window is "The current voting slot and the preceding 16 voting slots." (L269), each row with one target.
  - So on one chain at most 17 targets earn or record anything. A ~512 encoding only adds verification work.
- **Encoding independent of the topology** (`human`): "Bitlists and on-chain objects do not depend on who aggregated what" (properties/aggregation-broadcast.md L514). W's "(subround, committee)" keys (W L57) are assignment-based, so they are compatible, as long as "committee" is the attestation committee and not a woven aggregator's coverage set.
- **Smallest fix (S).** Bound the vote values per block to what can count or pay. Reject other targets in gossip before any state lookup. W L60 already suspects this.

### S5. "64 subnets (Weave considers 256)" (should fix)

- **Model** (`human`): "The number of subnets is not fixed. It follows from the aggregation strategy, so everything is stated in parameters." (properties/aggregation-broadcast.md L49). And: "not a property, but design choice - that depends on security property dicating how many subnets are safe" (L51).
- **The write-up picks 64 without naming that property.**
- **For 64.**
  - It keeps today's nodes per subnet (properties/attestation-broadcast.md L22).
  - Per-node load falls with more subnets at a fixed j: "On 16 subnets it would be 72–90 Mbit/s." (research/pq/README.md L69), against 18–22 at 64 (L68).
  - The reference keeps the 64-bit `attnets` field: "Attnets keeps its length of ATTESTATION_SUBNET_COUNT bits, so MetaData and the attnets ENR entry are unchanged" (eip8453/p2p-interface.md L976–L978).
- **Against, or not yet shown** (the agent's arithmetic).
  - 800,000 / 32 / 64 ≈ 390 votes per subnet per slot (488 at 1M).
  - The Shadow study: "Gossipsub delivered to every class up to 300 signatures per subnet per slot; beyond that, forwarding fills home uplinks." (posts/pq-gasper-on-gossipsub.md L5). And: "If home nodes keep joining two backbone subnets as today, the budget per subnet nearly halves." (L34).
  - So 64 subnets at 32-slot rounds fit home nodes only if a subround's votes are spread over the slot, or the cadence is a third of a slot (about 130 per subnet per 4 s). That is an extrapolation from bursts sent 4.0–4.5 s into the slot.
  - 256 subnets would quarter the nodes per subnet. "Nothing sets a floor under N" (properties/attestation-broadcast.md L24).
- **Smallest fix (S).** Name the property: a floor on nodes per subnet, plus per-node load at the chosen V and cadence. Show that 64 holds.

### S6 and S17. Option 2: one aggregation subnet per proposer; proposers' rewards (should fix)

- **The write-up.** "Option 2: height 4: 16 subnet aggregators are put into 16 aggregation subnets: each agg subnet spans all committees. the proposer can listen to just one - or all 16 for best possible aggregate. Additionally: global aggregation topic for the best possible aggregate of the past 16 aggregates: DoS prevention is done by allowing only the 16 + 8 past proposers." (W L49).
- **Fairness** (`human`, L215): a proposer that listens to one aggregation subnet holds a vote only if that subnet's aggregator for the vote is honest. "One aggregator is honest" then is not enough unless the global topic's best aggregate reaches that proposer in time. By Yann's answer, Fairness ends where a proposer holds the vote (properties/aggregation-broadcast.md L216).
- **Load** (the agent's reading). One aggregation subnet that "spans all committees" (W L49) carries one leaf proof per subnet, if read that way, which is 64. "64 leaf proofs × 209 KiB = 13 MiB per slot: 9 Mbit/s per copy, 37–46 Mbit/s at 4–5 copies" (research/pq/README.md L73). That is the load that note says "cannot all go global" (L72).
- **Fair rewards for proposers** (`human`): "A home staker's proposal should earn about as much as a big operator's. It's unfair if most of the rewards stay among the big stakers because they aggregate their own votes." (properties/README.md L141–L143). A proposer that listens to "all 16" (W L49) holds better aggregates than one that listens to one. With pay per vote included, that pays the big operator more. The repo's counter is "Proposal: cap inclusion rewards per proposal" (properties/README.md L144), which the write-up does not take up.
- **Smallest fix (S).**
  - Say what one aggregation subnet carries.
  - Make the global topic, or builders, the path that gives every proposer the same best aggregate. That is the `human` relaxation at L390.
  - Cap or flatten proposer pay per completed subround.

### S7. Small networking change (should fix)

- **`human`**: "DC is already a big consensus change, so networking shouldn't become the critical path." (properties/README.md L101–L102). Its note that starts "Was: the conservative delta" (properties/README.md L103) already concedes "Under PQ one layer doesn't carry the load" (L105).
- **The write-up adds, all at once:**
  - "Tuned gossipsub or Buzz?" (W L23) and "a new primitive" (W L21);
  - "WOOF?" (W L29);
  - blobs (W L31, L78–L81);
  - a height-3 or height-4 tree (W L48–L49), with 16 aggregation subnets and a restricted global topic;
  - a compressed multi-target bitfield format (W L56–L60);
  - voluntary aggregation (W L64);
  - a builders lane (W L77).
- **A settled item it reopens.** "Propagation path (voters → aggregators): the standard gossip vertical as of H* (Heze), including whatever updates land by then. No bespoke path" (research/open_questions.md L9, settled 2026-07-20). That was settled before PQ, and the gossipsub evidence (S5) is a reason to reopen it.
- **Smallest fix (S).** Name the minimal regular path. Mark everything else as optional, and record the reopening.

### S8. PQ from day one, and blobs (should fix)

- **`human`**: "Every vote and every aggregate is post-quantum." (properties/README.md L111) and "No BLS dependencies: selection proofs, RANDAO reveals, VRF duties" (L112–L113).
- **Blobs** (W L31, W L78–L81).
  - "KZG commitments and cell proofs rest on pairings." (research/pq-aggregation/blob-propagation/README.md L51).
  - The verdict there: "Today's blobs (reading 1) do not fit, on KZG and on capacity." (L34), and "not a design for the first PQ-DC fork" (L175).
  - On raw votes: "about 52 signatures of 2.4 KB fit in a blob, so a slot's 100,000 votes would take about 1,900 blobs (arithmetic)" (personal/yann/2026-12-02-aggregation-strategy.html L288). At 32-slot rounds that is still about 480 blobs per slot against 21 per block (the agent's arithmetic).
- **"per RANDAO selection" (W L48) and "VRF proof" (W L93) are PQ in the reference.** "Its RANDAO reveal is the secret for the slot with the leaf's Merkle branch, a VRFProof" (pq/beacon-chain.md L189–L190). Head votes carry `compute_vrf_proof(vrf_seed, slot)` (eip8453/validator.md L344).
- **Smallest fix (S).** Move blobs to future work. Name the hash-tree VRF and RANDAO explicitly.

---

## Part 2. Internal contradictions

### I1. Slots vs subrounds: which statements pull which way, and whether they conflict

Definitions used here:

- **Cadence** c: how often a subround starts.
- **Duration** d: how long a subround lasts, from its first vote to the end of its leaf aggregation (W L46).
- **k** = slot / c: how many subrounds start, and so complete, per slot.

| Statement | Pulls towards | What it actually needs |
|---|---|---|
| "Hence alternating slots that can contain 1 with slots that can contain 2 subrounds might be unfortunate." (W L51) | matching | k a whole number. Completions are starts shifted by d, so a block sees ⌊k⌋ or ⌈k⌉ of them, and they alternate only when 1 < k < 2. That is a cadence property, whatever d is. |
| "It allows even use of ressources across the round" (W L11) | matching | the same: constant completions per slot. Within the slot it also needs send times spread out (M5). |
| "Subrounds overlap, and are pipelined." (W L46) | decoupling | d > c. It holds at k = 1 too, with d = 2 slots: requirements' "vote in slot i, aggregate in i+1, include in i+2" (design/requirements.md L65–L66). |
| "If subrounds match slot length, we cannot pipeline the first and last subround of the regular path - but only in the case where finality didn't advance before the end of the regular round." (W L52) | decoupling | neither. The stall comes from the target dependency at a height change, not from subround length (below). |
| "Shorter subrounds, means more continuous broadcasting / less timing games? " (W L54) | decoupling | a shorter cadence, or spread send times within a slot-long subround. A shorter duration would break Timely (Part 3). |
| "perhaps we can lean into subround = 2*slot?" (W L53) | either | As a duration with cadence = slot, it is matching plus pipelining. As a cadence, it gives k = 1/2, so blocks alternate 0 and 1: the very alternation W L51 rejects. |
| Item 5 (W L55) | a patch for decoupling | It is needed only when completions fall off the slot grid. With k whole and completions on the grid, it holds by construction. |
| "We want to make slots arbitrarily shorter." (W L51) | the real tension | d is fixed in seconds by broadcast and proving. If c tracks the slot, more subrounds are in flight as slots shrink. If c is fixed in seconds, slot lengths must stay multiples of it. |

**On W L52** (the agent's reading of the evidence).

- In the BLS-era spec, the boundary cost came from a round-start freeze: "All eight cohorts freeze their FG fields (height, target, finality pair) at the round's first-slot deadline" (research/transitions/boundary-pipelining.md L56–L57). It was latency, not a stall: "below 76.2%, the cost is one round of height latency, not a stall" (L30).
- The reference has no freeze. Each slot's voters read their target from their own source at the support cutoff (eip8453/validator.md L381–L390).
- A validator that already voted for the current target sends nothing new (`get_height_vote`, L452–L454), and "A vote already rewarded for the same target or finality pair carries forward and earns the first-slot reward again each round." (eip8453/beacon-chain.md L1989–L1990).
- So in the reference, the first subround after a stalled round has nothing new to sign. Its members' next-height votes wait a round because of the leaf per round (B1). That holds whether or not subrounds match slots.

**Do they conflict once cadence and duration are apart? No.**

- Every pull towards matching concerns cadence. Every pull towards decoupling concerns duration, or the target at a height change.
- One design satisfies all of them:
  - the cadence is slot/k for a whole number k;
  - the duration is m cadences, m ≥ 2, fixed by broadcast plus proving;
  - send times are spread within a cadence;
  - positions rotate across rounds, as the reference already does for committees, "moving by at most one slot from round to round" (eip8453/beacon-chain.md L177).
- Q19 showed this with k = 3: "Every block carries three committees." (research/fg/free-running-committees/README.md L126).
- Q17's 2-vs-3 unevenness came from making the round close inside itself, dropping the 24th unit (research/fg/pipelined-units/README.md L24), not from decoupling.
- What is left is a real choice of k, with these trade-offs:
  - **k = 1** (subrounds match slots in cadence). Every subround has the same margin to the next block. Item 5 holds by construction. It is the reference's shape. Its cohorts are larger: about 390 votes per subnet per slot at 32-slot rounds, 64 subnets and 800k validators (S5).
  - **k = 3.** Cohorts are a third the size, which the gossipsub evidence favours. It needs rotation for fair pay (B2), and per-round aggregates at round boundaries: "8.7 % of blocks carry votes of two rounds, which cannot share one aggregate." (research/fg/free-running-committees/README.md L145). With slot-aligned rounds that are a multiple of k long, round starts cause no unevenness.
- People who weighed this before:
  - Sukun, 26 Oct: "Sukun Tarachandani argued that if Friendly Finality Gadget throughput remains stable over 12 seconds, fairness should be maintained" (meetings/2026-10-26-breakout.md L140).
  - Roberto, same day: "Roberto Saltini warned that decoupling risks sacrificing proposer reward fairness, which could provoke strong opinions among participants" (L140).
  - The group aligned on "adopting the default solution of staggering for the specification as soon as possible" (L34). That is k = 1 with send times spread within the slot.

### Other internal contradictions

- **I2.** "It allows even use of ressources across the round" (W L11) vs "alternating slots that can contain 1 with slots that can contain 2 subrounds" (W L51). They conflict only for 1 < k < 2 (I1).
- **I3.** "it might not be bad to match worse case with common case in this part of the system, to avoid negative feedback loops" (W L63) vs "The max could be set intentionally thight" (W L58). A cap on compressed size makes the bad case, lower participation and bigger bitfields, the one with less room: a negative feedback loop. The deck's numbers back W L63 itself: when a third of 64 aggregators fail, "16 proofs travel aligned, 24 woven on 64 subnets and 34 woven on 256" (personal/yann/2026-12-02-aggregation-strategy.html L256). Woven load rises exactly under failure unless every aggregator always publishes.
- **I4.** The fast path is "left for future work" (W L8), but it shows up three times:
  - as a design change: "2. Voluntary aggregations" (W L64);
  - in "In the case where we lean into the fast path through voluntary aggregation (see below)" (W L53);
  - as "Fast path / Fallback / Resilience maxing: Lane relying on builders" (W L77).

  These are two mechanisms, voluntary aggregation and a builders lane, under one name, and both come before the fast path is defined.
- **I5.** "We care less about latency" (W L20, L27, L74) vs a fast path "to move across heights faster" (W L8), "Shorter subrounds" (W L54) and item 5's slot-end rule (W L55).
- **I6.** All-at-once is faulted for "(uneven slots)" (W L83). The decoupled design gets the same unevenness at a fractional cadence (W L51).
- **I7.** "The other contender is attestation broadcast followed by aggregation and aggregation broadcast" (W L9) describes the regular path's own subround as well (W L46). Read with "all at once" (W L82), that is what tells them apart, and W L9 leaves it out.
- **I8.** The subnet count.
  - "64 subnets (Weave considers 256)" (W L41) vs Option 2, which gives no subnet count (W L49).
  - Weave v0 runs on the reference's 16 subnets, with 256 leaf aggregators and 64 units per slot (research/pq-aggregation/weave/draft-v0.md L120–L121). The deck's "256 subnets" (personal/yann/2026-12-02-aggregation-strategy.html L253) is a PQ Gasper count from a branch: "34 woven on 256" (L256).
- **I9.** "The regular path is what determines rewards" (W L7) vs pay that then depends on how many aggregation subnets a proposer follows (W L49) (S17).
- **I10. Numbering.**
  - The design changes run 1, 2, 4, 5, 6, 2, 2 (W L46–L66), and 3 is missing.
  - Item 5 starts "Instead they are chosen such that" (W L55) without saying what is chosen.
  - The strawman list has an empty bullet (W L42).

---

## Part 3. Intuitions that the evidence contradicts or does not support

| Claim | Verdict | Evidence |
|---|---|---|
| "Attestations make up a large part of revenue (see builder post)." (W L51) | **Supported for Gasper today, plausible for the reference. The conclusion drawn from it does not follow.** | "Including one slot's votes pays the proposer 0.051 ETH" and "95 % of winning bids are below that." (posts/pq-gasper-builders.md L20). In the reference's weights, FG inclusion is 6 of a proposer's 10 weight units, out of the "4 + 4 + 2 * (24 + 3) = 62" (eip8453/beacon-chain.md L432–L433; the agent's split). Alternation comes from a fractional cadence (I1). It is variance, not unfairness in expectation, and Q17 decided "Decision: accept the variance for now" (research/fg/pipelined-units/README.md L120). |
| "Shorter subrounds, means more continuous broadcasting / less timing games? " (W L54) | **More continuous broadcasting: yes, as cadence. Less timing games: not supported.** | A shorter duration breaks P1: "No phase is shortened to gain throughput: the unit is 4 s + 4 s, never 2 s + 2 s." (research/fg/pipelined-units/README.md L32). Timely builds on P1 (properties/attestation-broadcast.md L32). On timing games: an FG vote names no head, so today's reason to wait is gone, and the reference does not tell an early vote from a late one within its slot (properties/aggregation-broadcast.md L376). More subrounds also mean more phase boundaries, which Q15 lists: "votes timed at phase boundaries to force timeouts" (research/open_questions.md L34). |
| "It allows a natural fallback path" (W L12) | **Not supported under PQ.** | "Today's stack has this fallback, and a PQ stack loses it unless it adds one" and "Under PQ it takes the raw signatures and a prover." (properties/aggregation-broadcast.md L423). "With acceptance gated to assigned aggregators a fallback covers nothing" (L426). A sweep by later aggregators "is not designed: Weave v0 names a sweep and leaves it out." (personal/yann/2026-12-02-aggregation-strategy.html L420). A sweep also cannot cross a round, since "an aggregate holds the signatures of one round" (eip8453/validator.md L275–L276). |
| "advantages: faster in best case presumably" for all-at-once (W L84) | **Unmeasured; the listed costs are incomplete.** | For: "Sukun suggested that simultaneous publishing could be faster in aggregate despite losing uniform throughput" (meetings/2026-10-27.md L98). Against: "Csaba Kiraly and Barnabé Monnot expressed concerns about potential congestion collapse and nonlinear slowdowns when flooding the network with data simultaneously" (meetings/2026-10-27.md L98). Yann's own concern is missing from W L83: "Yann Vonlanthen expressed worry about skewed rewards for large entities like Binance or Lido" (meetings/2026-10-27.md L90). A study is "testing a whole round signed at once and sent slowly, by paced pull, on 512 nodes and one seed." (personal/yann/2026-12-02-aggregation-strategy.html L437). Under B1's floor, all-at-once can at best reach that floor of about one round. |
| "Closer to PQ Gasper - but better (see Weave)" (W L48) | **Better only for finality under DoS with known aggregators.** | "Against baseline 1, weaving saves a quarter where finality is the measure." (research/pq-aggregation/weave/README.md L75); "It saves nothing for a single vote." (L76); with secret aggregators "it gains nothing" (properties/aggregation-broadcast.md L338). It needs a merge that unites (B3). It sends more proofs under failure (I3). An aggregator on 4 subnets "joins about four times as many topics per duty, which gives a watcher more to see" (L338). |
| "the proposer can listen to just one" (W L49) | **Contradicted on load and on Fairness** (S6). | research/pq/README.md L73; properties/aggregation-broadcast.md L215–L216. On the other hand: "Being on the topic is not holding the aggregate" (L393). |
| "It allows pipelining" (W L10) | **Supported**, with the caveat of per-round aggregates. | "the sub-round design maps better to post-quantum requirements because it naturally incorporates a delay of one extra sub-round before inclusion" (meetings/2026-10-26-breakout.md L76); eip8453/validator.md L645–L647. |
| "It allows even use of ressources across the round, which simplifies other parts of the system (e.g., provisioning blobs and payload sizes)" (W L11) | **Per round: yes. That it simplifies blobs and payload sizes: not shown.** | "Roberto Saltini expressed concern over goldfish votes and the lack of prioritization, noting that sub-round network loads balance finality but not the available chain" (meetings/2026-10-26-breakout.md L120); "with FFG votes fitting around them rather than receiving guaranteed bandwidth" (meetings/2026-10-27.md L74). |
| "It fits future lower latency consensus designs with prefix consensus and moving targets." (W L13) | **Untested in the repo.** | "Prefix counting is faster (184 s), but its finalization is untested." (research/fg/free-running-committees/README.md L54); "Prefix counting is faster, but its round-aligned finalization breaks at p = 0.7, and its k ≤ 2 variant and its safety are untested." (L291). |
| "If subrounds match slot length, we cannot pipeline the first and last subround" (W L52) | **Not specific to matching** (I1). | research/transitions/boundary-pipelining.md L30; eip8453/validator.md L381–L390. |
| "a) advantages: higher fault tolerance" and "b) drawback: less duplicates that can be removed" (W L62–L63) | **Supported**, for finality, and the deck's numbers back 2b. | research/pq-aggregation/weave/README.md L75; personal/yann/2026-12-02-aggregation-strategy.html L256. |
| Blobs: "reason 2: DoS resilience" (W L80) | **Only against losing cells, not against spam.** | Senders are bounded by fees, or by tickets in a draft, and "The ticket adds a BLS key and a BLS signature" (research/pq-aggregation/blob-propagation/README.md L160). |
| "Lane relying on builders" (W L77) | **The source scopes it to one PQ Gasper fork.** | "It has to last one fork only." (posts/pq-gasper-builders.md L13); "Enshrining something we probably do not want long term." (L29); cost: "vote inclusion and liveness depend on a few builders (vote censorship, incentives, not CROPS)" (posts/pq-gasper-avenues.md L24). |

---

## Part 4. Properties the write-up does not address

Which of them a strawman must still answer:

| Property or question | Tag | What the strawman must answer | Must? |
|---|---|---|---|
| Anonymity enhancing (properties/README.md L173–L179) | `human` | Multi-subnet aggregators (W L66), woven ones and a builders or fast lane all show which node runs which validator. The fast-path item names that cost: "aggregators learn which IP runs which validator, not permissionless, changes security assumptions" (properties/aggregation-broadcast.md L452). requirements.md accepted "Phase 1 is explicitly non-private" (design/requirements.md L76) before the property was set on 2026-10-20. | **Yes** |
| Low fork dependence of bitlists (properties/README.md L123–L131) | `human` | The index set behind W L56–L57's bitfields. The reference lays bits "in the committees of the target's epoch" (eip8453/beacon-chain.md L181–L182). The repo's proposal is a daily set. | **Yes** |
| Fair vote timing (properties/README.md L132–L137) | `human` | How in-slot position rotates for k > 1, or how sends are spread for k = 1 (I1). | **Yes** |
| DoS resilience regimes (properties/aggregation-broadcast.md L295–L297) and Q24 (research/open_questions.md L43) | `human` / open question | "per RANDAO selection" (W L48) means a public draw, so known aggregators. The reference draws them "sampled by effective balance without duplicates" from a RANDAO seed (eip8453/beacon-chain.md L929–L934). A private lottery under PQ has only the hash-tree building block (properties/aggregation-broadcast.md L299). | **Yes** |
| Q23, XMSS key-index budget (research/open_questions.md L42) | open question | The leaf is per round (B1, S15). Subrounds that straddle a round need two aggregates. A fast path must reuse the same signature. Is "(round) for a full round bitvector" (W L57) one proof per round? | **Yes** |
| Q16, transition timing (research/open_questions.md L35) | open question | When a pipelined subround reads its target relative to the block that advances the height. The reference leaves it as a TODO (eip8453/validator.md L376–L377). | **Yes** |
| Enables a safety gadget (properties/README.md L170–L172) | `human` | Whether any rule reads per-subround tallies: "Any gadget that reads partial tallies — a stabilization gadget, or a fast-confirmation rule over the last k units — turns cohorts back into a security unit" (research/fg/staggered-committees/README.md L430). | Should |
| Censorship resistance (properties/aggregation-broadcast.md L342) | `human` | Option 2 and voluntary aggregation change who must collude. | Should |
| Incentive compatibility, "no incentive for timing games (ideal)" (properties/attestation-broadcast.md L51) | `human` | There is no aggregator reward, and the reference has none either (properties/aggregation-broadcast.md L376). Item 5 may also remove the proposer's reason to propose late, if "the end of a slot" (W L55) is the end of the slot before the block (question 10). | Should |
| Few aggregators / Low aggregation cost / the bar of 64 (properties/aggregation-broadcast.md L489, L494, L499) | `human` | Leaf aggregators per subnet. If Option 2 means 16 per subnet, every vote is proved 16 times. Option 1's 64 on the global topic sits exactly at the bar. | Should |
| Accountable, Tolerates missed proposals, Equivocation evidence travels | `external`, kept by Yann | The compression must be lossless. The cap must hold 5 blocks of backlog. A second distinct vote must be forwarded. | Should |
| Q14, transition from today's pipeline; Q25, on-chain objects and evidence | open questions | Slashing evidence must keep full size: "Slashing evidence must keep full size" (research/fg/staggered-committees/README.md L405). | Later |

---

## Part 5. Questions for Yann: undefined terms and ambiguities

1. **"subslots_per_round"** (W L56). Is it the number of subrounds per round? Then with 32-slot rounds and k = 1, `8 * 128kB / 32` = 32 kB. What V does 128 kB assume (2^20 bits, about 1M validators)?
2. **"WOOF"** (W L29) and **"Buzz"** (W L23). Neither appears anywhere in the repo (searched). Is Buzz the "new primitive" that Sukun is investigating (W L21)? Is WOOF an aggregation-broadcast protocol, and is it related to SEACAST?
3. **"Lane relying on builders (link to write-up)"** (W L77). Is the lane the fast path, the fallback, or both? Is the write-up `posts/pq-gasper-builders.md`, which is scoped to PQ Gasper?
4. **"16 + 8 past proposers"** (W L49). The 8 match the builders note's "The proposers of the last k slots, say k = 8" (posts/pq-gasper-builders.md L51). Who are the 16: the senders of the 16 aggregation subnets, or 16 further proposers?
5. **"per RANDAO selection"** (W L48). One intermediate aggregate per subnet for each aggregator drawn from RANDAO, so public? Or per RANDAO epoch?
6. **"16 subnet aggregators"** (W L49). 16 per subnet or 16 in all? What does one aggregation subnet carry per slot?
7. **"height 3" / "height 4"** (W L48–L49). Which levels are counted: votes, leaf, intermediate, global, proposer?
8. **Numbering** (W L46–L66). Is there a missing item 3? Should the two later items numbered 2 (W L61, W L64) be 7 and 8? Do woven and voluntary aggregation belong to the round structure or to the aggregation strategy (W L35)?
9. **"The rest of the document goes into the ingredients and how they differ from :"** (W L15). Differ from what: Gasper today, PQ Gasper (baseline 1), or the reference?
10. **Item 5** (W L55).
    - What does "Instead they are chosen such that" choose?
    - Is "the end of a slot" the end of the slot before the proposer's block?
    - Is the proposer paid per vote or per completed subround?
    - Does the attester's pay follow the same key?
11. **"subround = 2*slot"** (W L53) and **"Shorter subrounds"** (W L54). Cadence or duration (I1)?
12. **"Weave considers 256"** (W L41). 256 what? Weave v0 has 16 subnets, 64 units and 256 leaf aggregators per slot. The deck's 256 subnets is a PQ Gasper count.
13. **"8 today" and "~512"** (W L60). Per block or per committee? Is 8 `MAX_ATTESTATIONS_ELECTRA` or the reference's `MAX_HEAD_VOTES`? The reference has 16 FG aggregates per block.
14. **"at least 8 different targets"** (W L59). Per committee, per subround, or per final aggregate?
15. **"(compressed)"** (W L56). Lossless? Which code: the unpublished gap code of the deck? Who produces final aggregates?
16. **"Mikhail's optimistic height advancement discussed in Cambridge"** (W L8). The repo only has "noting Mikhail's suggestion to advance the next height after two-thirds of votes are collected" (meetings/2026-10-06.md L59), deferred to a whiteboard session in Cambridge. Is "finalized" (W L8) meant, or justified, as in the reference (M11)? How does it differ from the reference, where voters read the target from their source's state (eip8453/validator.md L387)?
17. **"fairness"** (W L55). Reward fairness, or the `human` property Fairness (M10)?
18. **"regular round"** (W L52). Is it the 32-slot round of the regular path, as against a fast-path round?
19. **"View merge"** (W L95), **"TODO check current status"** (W L97). Q1 (research/open_questions.md L20) is the matching item.

---

## Where the write-up is right and the repo is outdated

- **Rewards follow the regular path** (W L7, W L55). The reference pays in full only "in the slot after its voting slot" (eip8453/beacon-chain.md L191–L192). A PQ regular path does not reach that: Weave v0 includes at f = 2, and "By the reference's rewards its newly payable votes would then be one slot late" (properties/aggregation-broadcast.md L465). Under the reference, then, full pay goes to whoever has a fast path. That is against Fair inclusion and rewards (L455), and against the write-up's own main idea 1. On this point the reference should change, not the write-up.
- **FG latency to all nodes no longer matters** (S1). Q17's 4 s and Q19's 2 s aggregation phases assumed BLS speed: "The sub-round unit's 2 s final aggregation at +10 s assumes BLS-speed aggregation" (research/fg/free-running-committees/README.md L24).
- **requirements.md is BLS-era** on crypto, aggregation depth and timing. research/pq/README.md L91 already lists it to update. Its conflicts with W count as decisions to date, not as vetoes. The round budget is the one line that matters, and it is B1.
- **The boundary-pipelining note** analysed a round-start freeze that the reference no longer has (I1).
- **The settled propagation path** (research/open_questions.md L9) predates PQ. The Shadow study's verdict, "Not at 1,600 signatures per subnet." (posts/pq-gasper-on-gossipsub.md L5), supports looking at a new primitive (W L21).
- **Some property items quote Francesco's `pq-dc`.** For example, the Model's "Reference spec: a round has 8 slots" (properties/aggregation-broadcast.md L61) and the merge note at L99. Every reference claim in this report was re-read at `c8608e5`.

## What was checked, and what was not

- **Read in full.**
  - W;
  - `properties/README.md`, `properties/attestation-broadcast.md`;
  - every heading and every `human`, `human-inspired` and `agent-inspired` item of `properties/aggregation-broadcast.md`, with its sections read through;
  - `design/requirements.md`, `design/incentives.md`, `research/open_questions.md`;
  - Q17 (`research/fg/pipelined-units/README.md`);
  - `research/transitions/boundary-pipelining.md`, `research/pq/README.md`;
  - Weave's README;
  - `posts/pq-gasper-builders.md`, `posts/pq-gasper-avenues.md`;
  - the two meetings, without image data;
  - the slide text of the 12-02 deck.
- **Read in part.** Q18 and Q19 (headings, TL;DR and the sections cited); Weave draft v0 and the blob note (sections cited); `posts/pq-gasper-subnet-specs.md` and `posts/pq-gasper-on-gossipsub.md` (summary and the lines cited); `resources.md` (headings and a search). `research/pq-aggregation/README.md` was not read beyond what the property files cite from it.
- **Reference at c8608e5.**
  - `eip8453/beacon-chain.md`: L146–L233, constants L404–L500, L855–L970, the reward functions L1740–L1830 and L1987–L2000, and `process_attestation`'s preamble L2301–L2313.
  - `eip8453/validator.md`: L266–L305, L370–L480, L544–L600 and L635–L735.
  - `eip8453/p2p-interface.md`: L590–L600 and L964–L979.
  - `pq/beacon-chain.md`: L185–L190 and L925–L966.
  - `eip8453/fork-choice/local-store.md`: the handlers.
- **Arithmetic.** All of it is the agent's and is labelled where it appears. This covers the finality floor, the per-subnet loads, the blob counts and the reward-weight split. The extrapolation of the Shadow study from bursts to spread-out sends is not measured.
- **Not verified.**
  - What WOOF, Buzz and "Mikhail's optimistic height advancement" are.
  - Whether ROUND_REWARD_FACTOR makes PQ-DC proposer revenue comparable to the builders post's 0.051 ETH.
  - Whether `process_attestation` at c8608e5 accepts two attestations in one block that share signers. That bears on what "aggregate across duplicates" means under the reference's merge.
- **Quote check.** A script, run from stdin with no file written, extracted every double-quoted fragment followed by a citation in this report. It compared each, after the same normalisation as `research/pq-aggregation/background/check_citations.py`, against the cited lines ± 1. The result is reported in the final message.
