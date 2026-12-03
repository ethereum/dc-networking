# Posts

Write-ups meant to be shared. Each is one Markdown file that GitHub renders as it is, with its figures in [`charts/`](charts/). A post is an overview that is quick to read: the detailed findings of a study stay in its folder under [`research/`](../research/), and the post links to them.

| Post | What it says | Behind it |
|---|---|---|
| [PQ Gasper - Possible Avenues / Compromises](pq-gasper-avenues.md) | A short list of changes that might make PQ Gasper work, each with its cost. | Yann's [HackMD note](https://notes.ethereum.org/_rGnW7YuRWurwyA8zFhsog), copied on 2026-11-24 |
| [Can PQ Gasper run on gossipsub?](pq-gasper-on-gossipsub.md) | Not at 1,600 signatures per subnet per slot: EIP-7870 nodes keep up with about 300, and with 400 to 600 with disciplined IWANT and batch publishing. | [`research/pq-gasper/gossipsub/`](../research/pq-gasper/gossipsub/README.md) |
| [What does a node need to carry one PQ Gasper subnet?](pq-gasper-subnet-specs.md) | About 100 Mbit/s of download and 75 to 100 of upload, on a line that loses almost no packets. With disciplined IWANT and batch publishing, 50 of upload and a line that loses about 0.02 %. | The study's reports for [2,048](../research/pq-gasper/gossipsub/results/pq-gasper-subnet-specs.md) and [1,024 nodes](../research/pq-gasper/gossipsub/results/pq-gasper-subnet-specs-1024.md), and the [report on the two changes](../research/pq-gasper/gossipsub/results/pq-gasper-batch-iwant.md) |
| [Which nodes can carry a PQ Gasper subnet?](pq-gasper-which-nodes.md) | The nodes on data-centre lines. With EIP-7870's bandwidth per validator and the two changes, smaller nodes pass from 3 validators on loss-free lines, and none with the usual packet loss. The 1 Gbit nodes carry the subnet when the others only publish, and the nodes that fail hold few validators. | The study's [findings in full](../research/pq-gasper/gossipsub/results/pq-gasper-which-nodes.md), with every table and run |
| [Where are the validators in the simulated network?](pq-gasper-simulated-network.md) | Explainer: 97.5 % of the validators are on the 1 Gbit nodes, and their geography follows a few large nodes. | [`validator-distribution.txt`](../research/pq-gasper/gossipsub/p2psims/analysis/out/validator-distribution.txt) |
| [Multi-subnet aggregation for PQ Gasper](pq-gasper-multi-subnet-aggregation.md) | The spec's 64 aggregators tolerate more when no two of them prove the same votes: about 35 or 43 floods at once to halt finality, instead of 24. Fewer aggregators need more of them to be honest. | [`research/pq-gasper/multi-subnet-aggregation.md`](../research/pq-gasper/multi-subnet-aggregation.md), written by an agent |
| [Emergency PQ Consensus Could Rely on Builders](pq-gasper-builders.md) | An exploration: for one fork, the proposers of the last few slots, or their builders, publish each slot's aggregate for EIP-7870 nodes. | [`research/pq-gasper/builders/sim/`](../research/pq-gasper/builders/sim/) |

## Research questions on PQ Gasper over gossipsub

The gossipsub posts are organised by question. One PQ Gasper subnet carries 1,600 signatures per slot, and every node in it must hold all of them 4 s after publishing begins.

| Question | Answer so far | Where |
|---|---|---|
| Can gossipsub carry one PQ Gasper subnet when most nodes are on EIP-7870 links? | No. EIP-7870 nodes keep up with about 300 signatures per subnet per slot. | [How many signatures per slot can EIP-7870 nodes carry?](pq-gasper-on-gossipsub.md#how-many-signatures-per-slot-can-eip-7870-nodes-carry) |
| Do disciplined IWANT and batch publishing change the answer? | They raise the limit to 400 to 600, and 1,600 still fails. A node then needs 50 Mbit/s of upload instead of 75 to 100. Batch publishing finds few attestations to batch. | [Load](pq-gasper-on-gossipsub.md#do-disciplined-iwant-and-batch-publishing-change-the-answer) and [link](pq-gasper-subnet-specs.md#do-disciplined-iwant-and-batch-publishing-lower-the-requirement) |
| What link does a node need to carry the subnet? | About 100 Mbit/s down and 75 to 100 up, on a line that loses about 0.01 % of its packets. | [What does a node need to carry one PQ Gasper subnet?](pq-gasper-subnet-specs.md) |
| Does the number of nodes change the results? | Not between 512 and 2,048 nodes: every configuration run at more than one size gets the same verdict, three of them at all three sizes. Larger networks do not fit the machine. | [Overview](pq-gasper-which-nodes.md#does-the-number-of-nodes-change-the-results) and [link by link](pq-gasper-subnet-specs.md#does-the-number-of-nodes-change-the-results) |
| Where are the validators in the simulated network? | 97.5 % are on the 1 Gbit nodes. EIP-7870 nodes are 64 % of the nodes and hold 2.5 %. | [Explainer](pq-gasper-simulated-network.md) |
| What if every node has EIP-7870's bandwidth per validator it hosts? | On loss-free lines and with the two changes, nodes pass from 3 validators (150/75 Mbit/s); nodes with 2 (100/50) are three nodes short of the bar, and nodes with 0 or 1 fail on a full uplink. With the usual packet loss no class of EIP-7870 nodes passes: nodes with 2 to 8 validators reach 70 to 87 %. At 600 signatures per slot the rule gains nothing. | [What if bandwidth scales with the validators a node hosts?](pq-gasper-which-nodes.md#what-if-bandwidth-scales-with-the-validators-a-node-hosts) |
| What if EIP-7870 nodes only fan out their own attestations, and only high-bandwidth nodes gossip? | Then the 1 Gbit nodes carry the subnet: they hold every signature in time (99.5 % in the worst slot, 99.1 % with disciplined IWANT), and every signature of an EIP-7870 node reaches them. EIP-7870 nodes then hold no signatures. | [What if EIP-7870 nodes only publish, and only 1 Gbit nodes gossip?](pq-gasper-which-nodes.md#what-if-eip-7870-nodes-only-publish-and-only-1-gbit-nodes-gossip) |
| Can more low-bandwidth nodes halt the network? | Not in any run so far. With 20 % to 90 % of the nodes below 1 Gbit of upload, at least 98.4 % of the validators sit on nodes that hold every signature, on average over a run's slots. In a diagnostic, nodes that never forward do cost the fast nodes; consensus itself is not simulated. | [Can more low-bandwidth nodes halt the network?](pq-gasper-which-nodes.md#can-more-low-bandwidth-nodes-halt-the-network) |

## Charts and HackMD

[`charts/generate_charts.py`](charts/generate_charts.py) draws the charts of the gossipsub posts and of the post on multi-subnet aggregation, and those of the third post's [findings in full](../research/pq-gasper/gossipsub/results/pq-gasper-which-nodes.md). [`builders_overview.py`](../research/pq-gasper/builders/sim/builders_overview.py) draws `builders-overview.svg` for the builders post, which embeds the PNG next to it.

### Pasting a post into HackMD

HackMD cannot follow relative links or load relative images. Print the post with absolute ones and paste that:

```sh
# from the repository root; before a merge: REPO=yannvon/dc-networking REF=<branch>
REPO=ethereum/dc-networking REF=main
RAW=https://raw.githubusercontent.com/$REPO/$REF BLOB=https://github.com/$REPO/blob/$REF
sed -E -e "s#\]\(charts/([^)]*\.(svg|png))\)#]($RAW/posts/charts/\1)#g" \
       -e "s#\]\((charts/|[a-z0-9-]+\.md)#]($BLOB/posts/\1#g" \
       -e "s#\]\(\.\./#]($BLOB/#g" posts/pq-gasper-on-gossipsub.md
```
