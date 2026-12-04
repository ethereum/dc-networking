# DC Networking - Strawman proposal and intuitions

## Finality Gadget

**Main ideas**:

1. We design a regular path that is a) fault tolerant and b) efficient. The regular path is what determines rewards, incentives, leaking, etc., both for the proposer and the validators. We design it with 32 slot rounds in mind - this can later be optimized progressively, as we improve our networking stack, consolidation, etc. 
2. On top of this regular path, we can consider the option of a fast path, where validators can voluntarily participate in sharing their attestations to move across heights faster. This is left for future work, but we will take care that this is compatible with this design. The key mechanism to make this possible, is to consider the target based on the height finalized in the previous block (Mikhail's optimistic height advancement discussed in Cambridge).
3. The regular path maintains Gasper's fundamental structure around splitting validators across time and subnets. The other contender is attestation broadcast followed by aggregation and aggregation broadcast (though an analysis of this approach would be very interesting). This approach has the following advantages:
    a) It allows pipelining
    b) It allows even use of ressources across the round, which simplifies other parts of the system (e.g., provisioning blobs and payload sizes)
    c) It allows a natural fallback path
    d) It fits future lower latency consensus designs with prefix consensus and moving targets.

The rest of the document goes into the ingredients and how they differ from :

### Attestation Broadcast


- We care less about latency of a single attestation, but instead about total throughput of attestations and fault tolerance. 
- Whether we parametrize Gossipsub differently or use a new primitive + primitive developement is currently done by Sukun

Approach: POLLINATE - or tuned gossipsub

### Aggregation Broadcast

- We care less about the latency of a single aggregate, but instead about total throughput of aggregations and their fault tolerance. 

Approach: WOOF?

Alternative: Aggregators propagate blobs (see ongoing work below).

### Aggregation Strategy

Approach: Call it WEAVE? 


### Suggested DC round structure

Strawman: 
- 64 subnets (Future research: consider 256)
- 

Design changes:

1. Rounds are split into subrounds. Subrounds overlap, and are pipelined. A subround consists of attestation broadcast followed by leaf aggregation. 
2. How is the tree constructed?
    - Option 1: 64 subnets, height 3: 1 interwoven intermediate aggregate per subnet per RANDAO selection - 64 intermediate aggregates in global topic to proposer - Closer to PQ Gasper - but better (see Weave)
    - Option 2: height 4: 16 subnet aggregators are put into 16 aggregation subnets: each agg subnet spans all committees. the proposer can listen to just one - or all 16 for best possible aggregate. Additionally: global aggregation topic for the best possible aggregate of the past 16 aggregates: DoS prevention is done by allowing only the 16 + 8 past proposers.
4. Subrounds do not match slots? (Good to open a research direction on this) 
    - We want to make slots arbitrarily shorter. Attestations make up a large part of revenue (see builder post). Hence alternating slots that can contain 1 with slots that can contain 2 subrounds might be unfortunate. 
    - If subrounds match slot length, we cannot pipeline the first and last subround of the regular path - but only in the case where finality didn't advance before the end of the regular round.
    - In the case where we lean into the fast path through voluntary aggregation (see below) - perhaps we can lean into subround = 2*slot?
    - Shorter subrounds, means more continuous broadcasting / less timing games? 
5. Instead they are chosen such that  Only subrounds that fully completed before the end of a slot are up for rewards by the proposer. This makes sure as many attestations as possible are included - and optimistic progress is not at the detriment of fairness.
6. Final aggregates are allowed an attestation data and bitfield of up to say `max (8 * 128kB / subslots_per_round, 16kB)`(compressed) (exact number TBD - link to bitfiled compression research here). The idea is that it should easily contain all attestations that can be rewarded (for all subrounds that happened in the meantime). Intermediate aggregates bitfield + attestation_data might be constrained further, say 16kB.
    a) Format TBD, maybe something like (subround, committee) for a given committe, (subround) for a full subround bitvector, and (round) for a full round bitvector
    b) The max could be set intentionally thight, such that round progress only happens if a large majority of votes was collected. (The closer the bitfield is to 100%, the smaller). 
    c) In general, this  should always comfortably all new subrounds across all subnets, with at least 8 different targets. As well as picking up older attestations. 
    d) In the worst case, this flexibility also allows many different targets per committee (~512 ? vs 8 today) - (perhaps we might want to restrict this to lower worst case computation load?) 
2. Woven aggregations (see research direction) - honest intermediate aggregators are adding more than 1 subnet - perhaps along a structure (or random)
    a) advantages: higher fault tolerance
    b) drawback: less duplicates that can be removed - but it might not be bad to match worse case with common case in this part of the system, to avoid negative feedback loops
2. Voluntary aggregations - direct consequences of flexibility in attestation_data and bitfields - aggregators can add any attestations they want
    a) leverage that we can aggregate across duplicates, unlike BLS
    b) leverage that many aggregators are in multiple subnets - they can increase fault tolerance of the system
    
    
    
**Ongoing work**:

0. (Formal) Properties of all different components / design prompts
    1. Bandwidth usage
    2. Latency (not important anymore )
    3. DoS resilience
    4. Resilience to slow nodes
1. Fast path / Fallback / Resilience maxing: Lane relying on builders (link to write-up)
    2. actually makes a lot of sense - a validator might be incentivized to share their attestation ahead of time in a say 10Gbit/s fast path subnet, in order to guarantee their transaction gets in in time - so fast path is also incentive aligned
3. Using blobs to propagate attestations
    a) reason 1: can be aggregated by next proposer and discarded
    b) reason 2: DoS resilience
    c) reason 3: natural choice by proposer
3. Comparison to Barnabé's suggested "all at once" approach
    a) drawbacks: no pipelining; first attestgation broadcast, then CPU - then aggregate (uneven slots) - perhaps less optimal
    b) advantages: faster in best case presumably

## Available Chain

### Attestation broadcast

- Low latency
- 512 to all
- Making sure that this traffic has priority / isn't impacted by other traffic
- VRF proof

### View merge

- TODO check current status

<!-- Yann's updated write-up of 2026-12-03, "DC Networking - Strawman proposal and intuitions", as he sent it in the Amp thread https://ampcode.com/threads/T-01a2394f-9c04-71d1-ba56-f40e0ffe8bdc at 23:07 UTC, word for word above this comment, typos included. research/strawman/README.md quotes it by line as "W2 L<n>". His first version is write-up-as-sent.md ("W L<n>"). The version that the repository keeps, reworked at his request, is overview.md at the top level. -->
