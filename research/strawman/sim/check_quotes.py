"""Check that the quotes of research/strawman/README.md and analysis/boundary.md are word for word at the lines they cite.

Run from anywhere:
    python3 research/strawman/sim/check_quotes.py --specs <consensus-specs checkout at c8608e5>

provenance: agent. Written 2026-12-03; the README list was regenerated on 2026-12-04 from the quotes the README has
then, each found in the file it cites. README quotes are read from the working tree; analysis/boundary.md's list,
the one its author (analysis B) checked with, from 5d02de4, the commit the analyses read, and files added since
from the working tree. Whitespace, Markdown marks and links are ignored. Quotes of Yann's messages in the Amp
thread are not in a file, and are not checked here; neither are labels such as "partly".
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
W = "research/strawman/write-up-as-sent.md"
SPEC = "@specs/specs/_features/"  # resolved against --specs
SPEC_ROOT = "@specs/specs/"

README = [
    ('design/requirements.md', 37, 39, "the requirements should be changed because now we're talking about PQ DC, so we're fine with 32-slot rounds, especially for the regular path"),
    ('properties/README.md', 171, 171, 'the fast progress is more like an optimistic thing'),
    (SPEC + 'eip8453/beacon-chain.md', 191, 192, 'in the slot after its voting slot'),
    ('research/strawman/write-up-as-sent.md', 50, 50, 'Subrounds do not match slots? (Good to open a research direction on this)'),
    ('research/strawman/write-up-as-sent.md', 51, 51, 'Attestations make up a large part of revenue (see builder post). Hence alternating slots that can contain 1 with slots that can contain 2 subrounds might be unfortunate.'),
    ('research/strawman/write-up-as-sent.md', 51, 51, 'We want to make slots arbitrarily shorter.'),
    ('research/strawman/write-up-as-sent.md', 52, 52, 'If subrounds match slot length, we cannot pipeline the first and last subround of the regular path'),
    ('research/strawman/write-up-as-sent.md', 53, 53, 'perhaps we can lean into subround = 2*slot?'),
    ('research/strawman/write-up-as-sent.md', 54, 54, 'Shorter subrounds, means more continuous broadcasting / less timing games?'),
    ('research/strawman/write-up-as-sent.md', 55, 55, 'Only subrounds that fully completed before the end of a slot are up for rewards by the proposer.'),
    (SPEC + 'eip8453/beacon-chain.md', 176, 177, 'spread evenly over the slots of a round, moving by at most one slot from round to round'),
    (SPEC + 'eip8453/beacon-chain.md', 222, 222, 'attestation statements followed by head vote statements'),
    ('design/requirements.md', 71, 71, 'The proposer merges published aggregates at slot *i+2*'),
    (SPEC + 'eip8453/validator.md', 381, 383, 'at or after the support cutoff'),
    ('research/strawman/write-up-as-sent.md', 52, 52, "we cannot pipeline the first and last subround of the regular path - but only in the case where finality didn't advance before the end of the regular round"),
    ('research/strawman/write-up-updated.md', 41, 41, '64 subnets (Future research: consider 256)'),
    ('posts/README.md', 8, 8, 'and with 400 to 600 with disciplined IWANT and batch publishing'),
    ('posts/pq-gasper-on-gossipsub.md', 78, 78, 'If EIP-7870 nodes keep joining two backbone subnets as today, the budget per subnet nearly halves.'),
    ('personal/sukun/pollinate-sim-results.md', 78, 78, 'One run and one topology for each column.'),
    ('personal/sukun/pollinate-sim-results.md', 79, 79, 'All nodes are in the subnet, and 80% of them are home nodes.'),
    ('research/strawman/write-up-updated.md', 23, 23, 'Approach: POLLINATE - or tuned gossipsub'),
    ('research/pq-aggregation/weave/README.md', 55, 55, "aggregators don't have higher load then in the current pq gasper specs"),
    ('research/pq-aggregation/background/eth-rnd-discord.md', 191, 191, 'It outputs the union of the signers; if a signer appears twice, they are included and counted only once.'),
    (SPEC + 'pq/beacon-chain.md', 948, 949, 'one proof of the concatenation, in order, of the lists of statements that proofs prove.'),
    (SPEC + 'eip8453/validator.md', 300, 300, 'by committee index'),
    ('research/strawman/write-up-as-sent.md', 49, 49, 'global aggregation topic for the best possible aggregate of the past 16 aggregates: DoS prevention is done by allowing only the 16 + 8 past proposers'),
    ('properties/README.md', 141, 142, "A home staker's proposal should earn about as much as a big operator's."),
    ('research/strawman/write-up-as-sent.md', 57, 57, '(subround, committee) for a given committe, (subround) for a full subround bitvector, and (round) for a full round bitvector'),
    ('research/strawman/write-up-as-sent.md', 58, 58, 'intentionally thight, such that round progress only happens if a large majority of votes was collected'),
    ('research/strawman/write-up-as-sent.md', 55, 55, 'fully completed before the end of a slot'),
    (SPEC + 'eip8453/beacon-chain.md', 191, 192, 'is included promptly, in the slot after its voting slot'),
    ('research/strawman/write-up-as-sent.md', 8, 8, 'This is left for future work, but we will take care that this is compatible with this design.'),
    (SPEC + 'eip8453/validator.md', 549, 549, 'a validator MUST NOT sign two different attestations in the same round'),
    ('research/strawman/write-up-updated.md', 78, 78, 'actually makes a lot of sense - a validator might be incentivized to share their attestation ahead of time in a say 10Gbit/s fast path subnet, in order to guarantee their transaction gets in in time - so fast path is also incentive aligned'),
    ('properties/aggregation-broadcast.md', 35, 35, 'Yes, I think nodes should also go the regular way.'),
    ('properties/aggregation-broadcast.md', 432, 432, "We want to finalize even if 80% of blocks are missing, so I'd say that we need to be able to aggregate all attestations for the last 5 blocks"),
    ('design/requirements.md', 42, 43, '**8-slot rounds are OK** (~96 s at 12 s slots); **4-slot rounds are a stretch goal**, not necessary'),
    ('research/strawman/write-up-as-sent.md', 7, 7, 'We design it with 32 slot rounds in mind - this can later be optimized progressively, as we improve our networking stack, consolidation, etc.'),
    ('properties/README.md', 152, 153, 'fall back to about one epoch to finality, much faster otherwise'),
    ('properties/README.md', 153, 153, 'about one epoch to finality'),
    ('design/requirements.md', 40, 40, 'more like an optimistic thing'),
    ('properties/aggregation-broadcast.md', 36, 36, 'as long as one aggregator is honest, all attestations that were on time are included'),
    ('research/strawman/write-up-as-sent.md', 7, 7, 'We design it with 32 slot rounds in mind'),
    ('research/strawman/write-up-as-sent.md', 48, 48, '64 intermediate aggregates in global topic to proposer'),
    ('research/strawman/write-up-as-sent.md', 53, 53, 'subround = 2*slot'),
    ('research/strawman/write-up-as-sent.md', 54, 54, 'less timing games'),
    ('research/strawman/write-up-as-sent.md', 74, 74, 'Latency (not important anymore )'),
    ('research/strawman/write-up-as-sent.md', 60, 60, '~512 ? vs 8 today'),
    ('research/strawman/write-up-as-sent.md', 49, 49, 'the proposer can listen to just one'),
    ('research/strawman/write-up-as-sent.md', 49, 49, '16 + 8'),
    ('research/strawman/write-up-as-sent.md', 64, 64, 'aggregators can add any attestations they want'),
    ('research/strawman/write-up-as-sent.md', 41, 41, '64 subnets (Weave considers 256)'),
    ('research/strawman/write-up-as-sent.md', 12, 12, 'It allows a natural fallback path'),
    ('research/strawman/write-up-as-sent.md', 15, 15, 'The rest of the document goes into the ingredients and how they differ from :'),
    ('research/strawman/write-up-as-sent.md', 8, 8, 'height finalized'),
    ('research/strawman/write-up-as-sent.md', 97, 97, 'TODO check current status'),
    ('research/strawman/write-up-updated.md', 78, 78, 'guarantee their transaction gets in in time'),
    ('research/strawman/write-up-as-sent.md', 7, 7, 'The regular path is what determines rewards'),
    ('design/requirements.md', 46, 46, 'aggregated in the next slot'),
    ('research/pq-aggregation/background/eth-rnd-discord.md', 193, 193, 'approximately 0.2 seconds, similar to a 2-to-1 recursion step'),
    ('design/requirements.md', 47, 47, 'vote-start offset X ∈ [0 s, 8 s]'),
    ('properties/README.md', 185, 187, 'a market of aggregation builders, so any proposer can always get a bid for the best aggregate'),
    ('properties/aggregation-broadcast.md', 458, 458, 'merges should be on the non-critical path'),
]

BOUNDARY = [
    (W, 52, 52, "If subrounds match slot length, we cannot pipeline the first and last subround of the regular path - but only in the case where finality didn't advance before the end of the regular round"),
    (W, 8, 8, "consider the target based on the height finalized in the previous block"),
    (W, 8, 8, "move across heights faster"),
    (W, 53, 53, "perhaps we can lean into subround = 2*slot?"),
    (W, 7, 7, "We design it with 32 slot rounds in mind"),
    (W, 51, 51, "alternating slots that can contain 1 with slots that can contain 2 subrounds might be unfortunate"),
    (W, 8, 8, "for future work"),
    (W, 8, 8, "we will take care that this is compatible"),
    ("design/requirements.md", 36, 36, "8-slot rounds are OK"),
    ("design/requirements.md", 13, 13, "Changes to this file are decisions"),
    ("design/requirements.md", 65, 66, "The proposer merges published aggregates at slot i+2"),
    ("properties/README.md", 152, 153, "fall back to about one epoch to finality, much faster otherwise"),
    ("properties/README.md", 145, 146, "Votes that arrive late should still count and still pay until the round ends"),
    ("properties/aggregation-broadcast.md", 447, 447, "Yes, I think nodes should also go the regular way."),
    ("research/fg/free-running-committees/README.md", 18, 18, "Mikhail Kalinin: the instant height switch (1532, 1535, 1541)"),
    ("research/fg/free-running-committees/README.md", 242, 242, "floating heights, instant switch (Mikhail)"),
    ("research/fg/free-running-committees/README.md", 242, 242, "block completing the 2/3 quorum (entry)"),
    ("research/fg/free-running-committees/README.md", 242, 242, "at once; previous-target votes keep credit"),
    ("research/fg/free-running-committees/README.md", 140, 140, "Do not sell this on latency"),
    ("research/fg/free-running-committees/README.md", 145, 145, "8.7 % of blocks carry votes of two rounds, which cannot share one aggregate"),
    (SPEC + "eip8453/validator.md", 381, 383, "source from get_ac_frame(store) at or after the support cutoff"),
    (SPEC + "eip8453/fork-choice.md", 24, 26, "the FG confirmation node. It is the deepest viable effective live fast-lock node whose vote slot is at least the current slot minus two"),
    (SPEC + "eip8453/validator.md", 376, 377, "TODO: Specify the FG attestation deadline and source observation for each assigned slot and staggered committee schedule."),
    (SPEC + "eip8453/validator.md", 399, 400, "The candidate finality pairs are read from entry_state, so they do not change while the source stays at the same height"),
    (SPEC + "eip8453/validator.md", 549, 549, "a validator MUST NOT sign two different attestations in the same round"),
    (SPEC + "eip8453/p2p-interface.md", 967, 968, "Each validator may propagate one attestation per round, in the slot of its attestation committee"),
    (SPEC + "eip8453/validator.md", 373, 374, "sends no new attestation"),
    (SPEC + "eip8453/beacon-chain.md", 2231, 2232, "after all of its attestations"),
    (SPEC + "eip8453/beacon-chain.md", 1908, 1909, "The block that moves the chain to a new height is the target of that height"),
    (SPEC + "eip8453/beacon-chain.md", 155, 158, "A quorum of target votes and timeouts also opens the next height, but only TIMEOUT_DELAY_SLOTS slots after the target"),
    (SPEC + "eip8453/beacon-chain.md", 2488, 2489, "the previous height is not justified or is already finalized"),
    (SPEC + "eip8453/beacon-chain.md", 2307, 2308, "Any other attestation is valid only if it earns a reward or records activity for a duty in the reward window."),
    (SPEC + "eip8453/beacon-chain.md", 230, 231, "For now, an aggregate covers one round, since its signers must share an XMSS leaf"),
    (SPEC + "eip8453/beacon-chain.md", 191, 192, "when its attestation is included promptly, in the slot after its voting slot"),
    (SPEC + "eip8453/beacon-chain.md", 198, 199, "decay with each slot of delay and reach zero after FG_REWARD_WINDOW slots"),
    (SPEC + "eip8453/beacon-chain.md", 1989, 1990, "A vote already rewarded for the same target or finality pair carries forward and earns the first-slot reward again each round"),
    (SPEC + "eip8453/beacon-chain.md", 898, 899, "Consecutive votes of a committee are SLOTS_PER_ROUND - 1, SLOTS_PER_ROUND or SLOTS_PER_ROUND + 1 slots apart"),
    (SPEC + "eip8453/p2p-interface.md", 1035, 1035, "MAY be queued until the target block is retrieved"),
    (SPEC + "eip8453/beacon-chain.md", 483, 483, "SLOTS_PER_EPOCH must be a multiple of SLOTS_PER_ROUND"),
]


BASE = "5d02de4"  # the commit the five analyses read; files added since are read from the working tree


def read(specs, path, at_base):
    if path.startswith("@specs/"):
        return (specs / path[len("@specs/"):]).read_text(encoding="utf-8")
    if at_base:
        r = subprocess.run(["git", "-C", str(REPO), "show", f"{BASE}:{path}"], capture_output=True, text=True)
        if r.returncode == 0:
            return r.stdout
    return (REPO / path).read_text(encoding="utf-8")


def norm(s):
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"[`*]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--specs", required=True, help="checkout of ethereum/consensus-specs at c8608e5")
    specs = Path(ap.parse_args().specs)
    bad = 0
    for name, checks, at_base in (("README.md", README, False), ("analysis/boundary.md", BOUNDARY, True)):
        found = 0
        for path, a, b, q in checks:
            lines = read(specs, path, at_base).split("\n")
            if norm(q) in norm(" ".join(lines[a - 1:b])):
                found += 1
            else:
                bad += 1
                print(f"MISSING in {name}: {path} L{a}-L{b}: {q[:70]}")
        print(f"{name}: {found} of {len(checks)} quotes found at the cited lines")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
