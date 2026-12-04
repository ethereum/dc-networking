# dc-networking

Cross-team tracker for the networking side of
[decoupled consensus](https://ethresear.ch/t/unblocking-faster-finality-with-decoupled-consensus/24527)
with post-quantum signatures (PQ-DC): delivering and aggregating hash-based
AC (available-chain) and FG (finality-gadget) votes at validator-set scale.

**2026-11-12:** [ACDC #191](https://forkcast.org/calls/acdc/191) dropped BLS
decoupled consensus; DC work targets PQ from the start. Start at
[`overview.md`](overview.md), the current strawman and why it beats PQ
Gasper, then [`research/pq/`](research/pq/README.md). BLS-era material is kept in
[`bls/`](bls/README.md).

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/dc-animation-dark.svg">
    <img src="assets/dc-animation.svg" width="720" alt="Animated diagram of one decoupled-consensus round: each slot a new block joins the available chain and a small sampled committee confirms the head; the full validator set, split into 8 cohorts, casts finality votes on the target over the round's 8 slots, after which the target and its prefix are justified.">
  </picture>
</p>

## Layout

| Path | What |
|---|---|
| [`properties/`](properties/README.md) | What we want from the p2p layer (draft); each property comes with a proposal. Two lines of properties: [attestation broadcast](properties/attestation-broadcast.md) and [aggregation broadcast](properties/aggregation-broadcast.md), and a [formal model](properties/formal/README.md) of aggregation in Lean |
| [`resources.md`](resources.md) | Where to look: the outside sources this repo rests on (specs, the Eth R&D Discord archive, ethresear.ch, EIPs, write-ups), what each is good for and how to read it. [`AGENTS.md`](AGENTS.md) points agents to it and holds the rules they have to keep |
| [`design/`](design/) | [`requirements.md`](design/requirements.md) (binding parameter envelope — changes are decisions, date them; PQ rework next) and [`incentives.md`](design/incentives.md) (reward proposal) |
| [`research/`](research/) | Reasoning behind design decisions and design options: [`open_questions.md`](research/open_questions.md) (settled vs. open tracker), [`strawman/`](research/strawman/README.md) (a strawman for PQ-DC networking, 2026-12-03: one subround per slot, coupled to the slot with k = 3, 32-slot rounds at 10^6 validators, Option 2 with 64 vote subnets and 4 aggregation subnets, rewards on the schedule; five analyses behind it), [`pq/`](research/pq/README.md) (PQ-DC: sources, load and aggregation arithmetic), [`pq-aggregation/`](research/pq-aggregation/README.md) (PQ aggregation strategy: dispersed aggregator assignment, blobs for aggregate propagation, formal framework, [Weave](research/pq-aggregation/weave/README.md), a first aggregation protocol, and [background from public sources](research/pq-aggregation/background/README.md)), [`pq-gasper/`](research/pq-gasper/README.md) (the PQ Gasper alternative: the current spec, aggregator selection, [multi-subnet aggregation](research/pq-gasper/multi-subnet-aggregation.md), and [`gossipsub/`](research/pq-gasper/gossipsub/README.md), Shadow simulations of one PQ Gasper subnet), [`ac/`](research/ac/) (AC slot structure), [`fg/`](research/fg/) (FG round: [`pipelined-units/`](research/fg/pipelined-units/) Q17 — 4 s + 4 s vote units, three per slot; [`staggered-committees/`](research/fg/staggered-committees/) Q18; [`free-running-committees/`](research/fg/free-running-committees/) Q19), [`transitions/`](research/transitions/) (epoch/height transition timing vs. early FG votes), [`consolidation/`](research/consolidation/) (pointer: the note on non-consolidated validators moved to the [fast-finality](https://github.com/ethereum/fast-finality) knowledge base), [`clients/silver/`](research/clients/silver/) (Gattaca's Silver client: gossipsub changes and the 2 Gbit/s claim) |
| [`posts/`](posts/README.md) | Write-ups meant to be shared, so far on PQ Gasper: [avenues and compromises](posts/pq-gasper-avenues.md), [gossipsub](posts/pq-gasper-on-gossipsub.md), [what a node needs for one subnet](posts/pq-gasper-subnet-specs.md), [which nodes can carry a subnet](posts/pq-gasper-which-nodes.md), [where the validators are in the simulated network](posts/pq-gasper-simulated-network.md), [multi-subnet aggregation](posts/pq-gasper-multi-subnet-aggregation.md) and [relying on builders](posts/pq-gasper-builders.md) |
| [`specs/`](specs/) | Exact specifications (to come) — meanwhile [`README.md`](specs/README.md) names the reference: Francesco's executable spec of PQ decoupled consensus (the `pq-dc` branch of `ethlabs-org/consensus-specs`), with its upstream branches, where they differ, and the open pull requests, Justin Traglia's PQ Gasper spec, and the earlier Simplex pyspec |
| [`poc/`](poc/) | Proof of concept: [`poc.md`](poc/poc.md) (Shadow → Prysm-on-Shadow → Kurtosis) |
| [`benchmarking/`](benchmarking/) | Benchmark results, all with BLS votes so far: [`devnet-0/`](benchmarking/devnet-0/) (non-finality devnet) and [`devnet-1/`](benchmarking/devnet-1/) (loaded-run comparison, [dashboard](https://dc-devnet-1-comparison.citrusvole32.chatgpt.site)) |
| [`bls/`](bls/README.md) | BLS-era material, kept for reference: the BLS-era explainer, SSZ byte accounting, early FG notes |
| [`meetings/`](meetings/) | Meeting notes, one file per call: `YYYY-MM-DD.md` |
| `personal/<name>/` | Personal scratchpads — unreviewed |
