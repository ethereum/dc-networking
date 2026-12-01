#!/usr/bin/env python3
"""Where the validators are in the PQ Gasper one-subnet study (2,048 hosts): read-only tables.

Reads run.json of one run per seed and the validator_count column of the crawl CSV. Writes nothing.
Run from the project directory:
    taskset -c 48-95 nice -n 19 python3 -I .amp-out/scratch/validator_distribution.py
"""
import csv
import json
import math
import statistics
import sys

RUNS = {1: "runs/Q2048x20-m400-bpdi-hold-s1/run.json", 2: "runs/Q2048x20-m400-bpdi-hold-s2/run.json"}
CRAWL = "data/f9ba162f-nodes.csv"
EXPECT = {1: dict(cloud=742, x25=976, x15=330, validators=126255, with_validators=1639),
          2: dict(cloud=722, x25=997, x15=329)}

LINKS = [("cloud", "1 Gbit"), ("50x25", "50/25"), ("50x15", "50/15")]
BUCKETS = [("0", 0, 0), ("1", 1, 1), ("2-3", 2, 3), ("4-8", 4, 8), ("9-16", 9, 16), ("17-64", 17, 64),
           ("65-256", 65, 256), ("257-1,024", 257, 1024), (">1,024", 1025, math.inf)]
CITIES = ["us-east", "us-west", "lon", "fra", "ams", "par", "hel", "tyo", "sin", "sel", "syd", "gru"]
CONTINENTS = [("North America", ["us-east", "us-west"]), ("Europe", ["lon", "fra", "ams", "par", "hel"]),
              ("Asia", ["tyo", "sin", "sel"]), ("Oceania", ["syd"]), ("South America", ["gru"])]


def pct(a, b):
    return f"{100 * a / b:.1f} %" if b else "-"


def table(head, rows):
    rows = [[f"{c:,}" if isinstance(c, int) else str(c) for c in r] for r in rows]
    w = [max(len(r[i]) for r in [head] + rows) for i in range(len(head))]
    line = lambda r: "  ".join(c.ljust(w[i]) if i == 0 else c.rjust(w[i]) for i, c in enumerate(r))
    print(line(head))
    print("  ".join("-" * x for x in w))
    for r in rows:
        print(line(r))
    print()


def buckets(counts, fast=None):
    """Table 3. counts: validators per host; fast: parallel list of bools (host on 1 Gbit) or None."""
    H, V = len(counts), sum(counts)
    head = ["validators/host", "hosts", "% hosts", "validators", "% validators"] + (["hosts on 1 Gbit"] if fast else [])
    rows = []
    for name, lo, hi in BUCKETS:
        idx = [i for i, v in enumerate(counts) if lo <= v <= hi]
        r = [name, len(idx), pct(len(idx), H), sum(counts[i] for i in idx), pct(sum(counts[i] for i in idx), V)]
        rows.append(r + ([sum(fast[i] for i in idx)] if fast else []))
    rows.append(["total", H, pct(H, H), V, pct(V, V)] + ([sum(fast)] if fast else []))
    table(head, rows)


def concentration(counts):
    H, V = len(counts), sum(counts)
    s = sorted(counts, reverse=True)
    rows = []
    for p in (1, 5, 10, 20):
        k = math.ceil(H * p / 100)
        rows.append([f"largest {p} % of hosts", k, sum(s[:k]), pct(sum(s[:k]), V), s[k - 1]])
    table(["hosts (all hosts, zero included)", "hosts", "validators", "% validators", "smallest host in it"], rows)
    pos = sorted(v for v in counts if v)
    p90 = pos[math.ceil(0.9 * len(pos)) - 1]  # nearest rank
    print(f"hosts with validators: {len(pos):,}; validators per such host: median {statistics.median(pos):g}, "
          f"90th percentile {p90:,} (nearest rank), mean {V / len(pos):.1f}, max {pos[-1]:,}\n")


def seed_report(seed, path):
    cfg = json.load(open(path))
    nodes = cfg["nodes"]
    print("=" * 100)
    print(f"SEED {seed}: {path}")
    print("=" * 100)
    print("keys of one node entry:", ", ".join(sorted(nodes[0].keys())))
    print("config: seed={seed} links={links} links_novalidator={links_novalidator} fast_share={fast_share} "
          "fast_above={fast_above} validators_csv={validators_csv}\n".format(**{k: cfg.get(k) for k in (
              "seed", "links", "links_novalidator", "fast_share", "fast_above", "validators_csv")}))
    for n in nodes:  # the fields the tables rely on must agree with each other
        assert n["cls"] == n["link"] and n["city"] == n["region"], n["id"]
        assert (n["link"] == "cloud") == (n["down"] == "1 Gbit" and n["up"] == "1 Gbit") == ("access" not in n), n["id"]
        assert n["link"] in dict(LINKS) and n["city"] in CITIES, n["id"]
    vc = [n["vcount"] for n in nodes]
    H, V = len(nodes), sum(vc)
    W = sum(1 for v in vc if v)
    fast = [n["link"] == "cloud" for n in nodes]

    print(f"--- 1. Totals (seed {seed})")
    table(["", "count", "share"], [["hosts", H, pct(H, H)], ["hosts with >= 1 validator", W, pct(W, H)],
                                   ["hosts with no validator", H - W, pct(H - W, H)], ["validators", V, ""]])

    print(f"--- 2. By link class (seed {seed})")
    head = ["link class", "hosts", "% hosts", "hosts with validators", "% of class", "validators", "% validators"]
    rows = []

    def row(name, sel):
        h, w, v = len(sel), sum(1 for n in sel if n["vcount"]), sum(n["vcount"] for n in sel)
        rows.append([name, h, pct(h, H), w, pct(w, h), v, pct(v, V)])
    for key, name in LINKS:
        sel = [n for n in nodes if n["link"] == key]
        row(name, sel)
        if key == "cloud":
            row("  1 Gbit, > 8 validators", [n for n in sel if n["vcount"] > 8])
            row("  1 Gbit, <= 8 validators", [n for n in sel if n["vcount"] <= 8])
            row("    of which 1-8", [n for n in sel if 1 <= n["vcount"] <= 8])
            row("    of which 0", [n for n in sel if n["vcount"] == 0])
    row("total", nodes)
    table(head, rows)
    slow_big = [n for n in nodes if n["link"] != "cloud" and n["vcount"] > 8]
    print(f"hosts not on 1 Gbit with more than 8 validators: {len(slow_big)}; "
          f"largest host not on 1 Gbit: {max(n['vcount'] for n in nodes if n['link'] != 'cloud')} validators\n")
    print(f"home access technology of the hosts not on 1 Gbit (seed {seed})")
    rows = []
    for acc in ("fiber", "cable", "dsl"):
        sel = [n for n in nodes if n.get("access") == acc]
        rows.append([acc, len(sel), pct(len(sel), H), sum(1 for n in sel if n["vcount"]),
                     sum(n["vcount"] for n in sel), pct(sum(n["vcount"] for n in sel), V)])
    table(["access", "hosts", "% hosts", "hosts with validators", "validators", "% validators"], rows)

    print(f"--- 3. By validators per host (seed {seed})")
    buckets(vc, fast)

    print(f"--- 4. By city (seed {seed})")
    head = ["", "hosts", "% hosts", "hosts on 1 Gbit", "hosts with validators", "validators", "% validators"]

    def geo(name, cities):
        sel = [n for n in nodes if n["city"] in cities]
        v = sum(n["vcount"] for n in sel)
        return [name, len(sel), pct(len(sel), H), sum(1 for n in sel if n["link"] == "cloud"),
                sum(1 for n in sel if n["vcount"]), v, pct(v, V)]
    table(["city"] + head[1:], [geo(c, [c]) for c in CITIES] + [geo("total", CITIES)])
    table(["continent"] + head[1:], [geo(f"{name} ({', '.join(cs)})", cs) for name, cs in CONTINENTS]
          + [geo("total", CITIES)])

    print(f"--- 5. Concentration (seed {seed})")
    concentration(vc)
    top = sorted(nodes, key=lambda n: (-n["vcount"], n["id"]))[:10]
    table(["host index", "validators", "% validators", "city", "link class", "client"],
          [[str(n["id"]), n["vcount"], pct(n["vcount"], V), n["city"], dict(LINKS)[n["link"]], n.get("client", "-")]
           for n in top])
    print(f"the 10 largest hosts together: {sum(n['vcount'] for n in top):,} validators, "
          f"{pct(sum(n['vcount'] for n in top), V)}\n")

    print(f"--- Check against the expected figures (seed {seed})")
    got = dict(cloud=sum(fast), x25=sum(n["link"] == "50x25" for n in nodes),
               x15=sum(n["link"] == "50x15" for n in nodes), validators=V, with_validators=W)
    ok = True
    for k, want in EXPECT[seed].items():
        ok &= got[k] == want
        print(f"  {k}: got {got[k]:,}, expected {want:,} -> {'OK' if got[k] == want else 'MISMATCH'}")
    print(f"  seed {seed}: {'all expected figures match' if ok else 'MISMATCH, see above'}\n")
    return vc


def crawl_report(samples):
    csv.field_size_limit(sys.maxsize)
    with open(CRAWL, newline="") as f:
        counts = [int(r["validator_count"]) for r in csv.DictReader(f)]  # this one column only
    print("=" * 100)
    print(f"CRAWL: {CRAWL}, validator_count column, {len(counts):,} rows")
    print("=" * 100)
    H, V, W = len(counts), sum(counts), sum(1 for v in counts if v)
    print(f"--- 6a. Totals (crawl)")
    table(["", "count", "share"], [["hosts", H, pct(H, H)], ["hosts with >= 1 validator", W, pct(W, H)],
                                   ["hosts with no validator", H - W, pct(H - W, H)], ["validators", V, ""]])
    print(f"--- 6b. By validators per host (crawl)")
    buckets(counts)
    print(f"--- 6c. Concentration (crawl)")
    concentration(counts)
    print("--- 6d. Sample against crawl")
    rows = []
    for name, c in [("crawl", counts)] + [(f"seed {s}", c) for s, c in samples.items()]:
        h, v, s = len(c), sum(c), sorted(c, reverse=True)
        top = lambda p: pct(sum(s[:math.ceil(h * p / 100)]), v)
        rows.append([name, h, pct(sum(1 for x in c if x), h), v, f"{v / h:.1f}", s[0], top(1), top(5), top(10), top(20)])
    table(["", "hosts", "with validators", "validators", "validators/host", "largest host",
           "top 1 %", "top 5 %", "top 10 %", "top 20 %"], rows)


samples = {seed: seed_report(seed, path) for seed, path in RUNS.items()}
crawl_report(samples)
