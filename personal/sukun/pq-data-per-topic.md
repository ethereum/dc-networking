# PQ data per topic

Aim: find the size of each gossip message and the data that one node receives
per slot, for each topic.

## Rules

- The configuration is the one in [pq-dc-simple.md](pq-dc-simple.md), with all
  of its values and overrides: 32-slot rounds, 16 FG committees per slot, no
  head votes in blocks, FG aggregation copied from PQ-Gasper.
- The only change is the pin. All sources are now `pq` at `241e84f19`
  (2026-11-29). This commit adds EIP-8453 decoupled consensus on top of PQ, in
  `specs/_features/eip8453/`.
- The fork stack is `gloas` → `eip8483` → `pq` → `eip8453`. `heze` is not in
  it, thus there is no `inclusion_list` topic.
- Sizes are the SSZ `encode_bytes()` of the `eip8453` mainnet pyspec, built
  from `241e84f19`.
- 1 MB = 1,000,000 B. 12 s slots. κ = copies of each message that a node
  receives (gossip duplicates), 2–3, as in pq-dc-simple.md.

## Parameters added to pq-dc-simple.md

| Name | Value | Source |
|---|---|---|
| Blobs per block | 21 | `BLOB_SCHEDULE` max, configs/mainnet.yaml:278 |
| Custody columns per node | 4–8 | `CUSTODY_REQUIREMENT`, `VALIDATOR_CUSTODY_REQUIREMENT`, configs/mainnet.yaml:244, 246 |
| Bids per slot | 10–100 | **Assumption.** A node forwards a bid only if it is the highest value bid for the slot and parent (`pq` p2p-interface.md:627). The limit is 1 bid per ETH of builder balance (`gloas` p2p-interface.md:359) |
| Proposer preferences per slot | 1 | One for each proposal slot, first valid one only |

## Data per slot, one node

| Topic | Message type | Size | Count | Unique MB | κ = 2 | κ = 3 |
|---|---|---|---|---|---|---|
| `attestation_{subnet_id}`, 2 subnets | `SingleAttestation` | 2,509 B | 1,953 per subnet | 9.80 | 19.6 | 29.4 |
| `head_vote` | `HeadVoteMessage` | 3,477 B | 1,024 | 3.56 | 7.12 | 10.7 |
| `payload_attestation_message` | `PayloadAttestationMessage` | 2,454 B | 512 | 1.26 | 2.51 | 3.77 |
| `attestation_aggregate` | `SignedAggregateAndProof` (copied from `pq`) | 303,018 B | 16–64 | 4.85–19.4 | 9.70–38.8 | 14.5–58.2 |
| `beacon_block` | `SignedBeaconBlock` | 311,593–316,901 B | 1 | 0.31–0.32 | 0.62–0.63 | 0.93–0.95 |
| `execution_payload` | `SignedExecutionPayloadEnvelope` | 500 KB (assumption) | 1 | 0.50 | 1.00 | 1.50 |
| `execution_payload_bid` | `SignedExecutionPayloadBid` | 3,640 B | 10–100 | 0.04–0.36 | 0.07–0.73 | 0.11–1.09 |
| `proposer_preferences` | `SignedProposerPreferences` | 2,480 B | 1 | < 0.01 | < 0.01 | 0.01 |
| `data_column_sidecar_{subnet_id}` | `DataColumnSidecar` | 44,072 B | 4–8 | 0.18–0.35 | 0.35–0.71 | 0.53–1.06 |
| **Total, no columns** | | | | **20.3–35.2** | **40.6–70.4** | **61.0–106** |
| **Total** | | | | **20.5–35.6** | **41.0–71.1** | **61.5–107** |
| **Total, Mbit/s (down ≈ up)** | | | | **13.7–23.7** | **27.3–47.4** | **41.0–71.1** |
| **Share of a 50 Mbit/s link** | | | | **27–47%** | **55–95%** | **82–142%** |

A node also sends about what it receives, because each copy that a node
receives, another node sent. Gossip control messages (`IHAVE`, `IWANT`,
`IDONTWANT`) and req/resp are not counted.

### Sizes

- `SingleAttestation` = 8 + 8 + 81 (data) + 2,404 (XMSS) + 8 (round).
  `eip8453` beacon-chain.md:705; XMSS size `pq` beacon-chain.md:401.
- `HeadVoteMessage` = 8 + 41 (data) + 2,404 (XMSS) + 1,024 (`VRFProof`).
  `eip8453` beacon-chain.md:778.
- `PayloadAttestationMessage` = 8 + 42 + 2,404.
- FG aggregate: `eip8453` has only a TODO for this topic (p2p-interface.md:588).
  The size is `pq` `SignedAggregateAndProof` (validator.md:114) with the
  `eip8453` `Attestation` of one committee (1,953 bits, 594 B), a 300,000 B
  proof and a 2,404 B XMSS signature. With the `pq` `Attestation` it is
  302,803 B.
- Block: an empty `SignedBeaconBlock` is 6,325 B (it has a 1,024 B
  `randao_reveal` and a 2,404 B signature). Add one merged 300,000 B proof, the
  bid with 21 blob commitments, and the FG attestations of slot − 2. The lower
  value is 1 attestation for all 16 committees. The upper value is 16
  attestations, one for each committee. No head votes (override).
- Bid = 2,632 B + 48 B for each blob commitment.
- Column = 21 × (2,048 B cell + 48 B proof) + 56 B + offsets.

## Topics with no load

| Topic | Status | Source |
|---|---|---|
| `beacon_attestation_{subnet_id}`, `beacon_aggregate_and_proof` | Deprecated. Replaced by `attestation_{subnet_id}`, `attestation_aggregate` | `eip8453` p2p-interface.md:306, 463 |
| `head_vote_aggregate` | New, TODO. Not used: head votes are not aggregated (override) | `eip8453` p2p-interface.md:579 |
| `voluntary_exit` | Removed. Exits are EL requests | `pq` p2p-interface.md:476 |
| `bls_to_execution_change` | Removed | `pq` p2p-interface.md:235 |
| `sync_committee_*`, light client topics | Removed with sync committees | `pq` p2p-interface.md:43, 541 |
| `proposer_slashing` | Rare. 5,032 B | |
| `attester_slashing` | Rare. 631,466 B with two one-committee attestations and their proofs. Cap 4,194,506 B | `eip8453` p2p-interface.md:69 |

## Changes from pq-dc-simple.md

- **Head votes are 1,024 B larger.** `HeadVoteMessage` now has a `VRFProof`.
  This adds 1.05 MB unique per slot.
- **Head-vote committee is 512 in the spec** (`eip8453` beacon-chain.md:438).
  This file keeps 1,024 from pq-dc-simple.md. With 512, head votes are 1.78 MB
  unique.
- **New rows:** bids, proposer preferences and data columns.
- **Block:** computed, 0.31–0.32 MB. pq-dc-simple.md has ~0.32 MB.
- **Total without columns:** 20.3–35.2 MB unique. pq-dc-simple.md has
  19.2–33.8 MB.
