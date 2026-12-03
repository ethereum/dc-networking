---
title: PQ Gasper — research notes
status: wip
date: 2026-11-24
provenance: agent
---

# PQ Gasper

PQ Gasper keeps today's Gasper consensus and replaces BLS attestations with post-quantum signatures. Start with Yann's [possible avenues and compromises](../../posts/pq-gasper-avenues.md), which was this page until 2026-11-24 and is now in [`posts/`](../../posts/README.md) with the other write-ups.

- [design.md](design.md): how the current spec works, read from the `pq` branch of consensus-specs.
- [aggregator-selection.md](aggregator-selection.md): 4 RANDAO-drawn aggregators against a VRF lottery, for the avenue "Reduce number of Aggregators". Its scripts are in [`sim/`](sim/).
- [multi-subnet-aggregation.md](multi-subnet-aggregation.md): aggregates that cover more than one subnet, as two ideas of Yann's, behind the post [Multi-subnet aggregation for PQ Gasper](../../posts/pq-gasper-multi-subnet-aggregation.md). It compares every setting: the spec's 64 aggregators aligned on 16 subnets, woven on 64 and woven on 256, each without and with voluntary additions. [woven-aggregation.md](woven-aggregation.md) keeps 64 subnets and has each of the spec's 64 aggregators prove 4 of them. [voluntary-aggregation.md](voluntary-aggregation.md) lets an aggregator prove more than its committee. Their scripts are in [`sim/`](sim/).
- [gossipsub/](gossipsub/README.md): Shadow simulations of one PQ Gasper subnet, behind the posts [Can PQ Gasper run on gossipsub?](../../posts/pq-gasper-on-gossipsub.md), [What does a node need to carry one PQ Gasper subnet?](../../posts/pq-gasper-subnet-specs.md) and [Which nodes can carry a PQ Gasper subnet?](../../posts/pq-gasper-which-nodes.md).
- [builders/sim/](builders/sim/): the scripts behind [Emergency PQ Consensus Could Rely on Builders](../../posts/pq-gasper-builders.md).
