# Road Networks — largest map in 0.07 s of CPU

[![make.fun](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
[![rank](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/kampungamanah/road-networks-b24/rank.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
[![reward](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/kampungamanah/road-networks-b24/reward.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)

Entry for the make.fun bounty
[32 Road Networks: Fastest Python Shortest Paths](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5):
given up to 32 weighted directed maps, each with up to 10 dispatch hubs,
report for every map how many nodes a hub can reach and the sum of their
shortest distances from the nearest hub. Every hidden test must finish
inside 0.75 s; among the entries that pass, the least CPU time wins.

## Measured speed

Local timings (Python 3.12, child CPU time including interpreter start,
best of repeated runs; the grader runs Python 3.13 on its own hardware):

- Public practice test (20 maps): **0.088 s CPU**.
- A self-made largest-size map (5,000 nodes, 25,000 roads, 10 hubs):
  **0.070 s CPU** end to end, 0.028 s in the solver itself.
- A hidden-test-sized load of roughly 80,000 roads across many maps:
  0.107 s of solver CPU.

All three public examples reproduce their reference outputs byte for byte,
and two consecutive runs of every case write identical bytes.

## How it stays fast

Parsing is a single bulk pass — `list(map(int, data.split()))` — after
which each map's road columns come from C-speed stepped slices of that one
integer list, so no per-line or per-token Python work remains.

The solver then picks one of three exact shortest-path engines per map:

- **Dense maps** (no more node pairs than roads, so parallel roads are
  everywhere) fold every road into a cheapest-edge grid and settle nodes
  by repeated minimum scans over the distance array. With at most about
  158 nodes in this branch, heap bookkeeping would cost more than it
  saves, and the grid quietly discards every dominated parallel road.
- **Short-road maps** (longest road at most 32, which covers the
  zero-length and small-weight families) run Dial's algorithm over a
  circular array of buckets. A bitmask records which buckets hold nodes,
  so jumping to the next live distance is one lowest-set-bit operation
  instead of a scan across empty distances.
- **All other maps** run multi-source Dijkstra from every hub at once
  over a binary heap. Heap entries pack distance and node into a single
  integer (`distance << 13 | node`, valid because nodes number under
  8,192), so heap comparisons never unpack tuples.

Roads themselves are packed the same way — target in the high bits,
length in the low twenty (lengths stay below 2^20) — and self-loops are
dropped while building the adjacency lists, since a non-negative loop
can never improve a route. Reachable counts and distance sums accumulate
as each node settles, which removes the final sweep over the distance
array. The heap comes from the C accelerator module `_heapq` when
available, sparing the compile time of the pure-Python `heapq` wrapper on
the grader's read-only filesystem, with a plain `heapq` fallback.

## Correctness checks

Beyond the three public examples, the solver was fuzzed against a
separate, deliberately plain Dijkstra reference: 942 generated maps in
326 files — tiny and single-node maps, zero-weight and zero-only roads,
duplicate and self-loop roads, disconnected components, chains with
shortcuts, grids, dense parallel-road maps, maps where every node is a
hub, ten-hub maps, and long-road maps whose distances pass 2^32 and
whose sums pass 10^13 — with zero mismatches. A largest-size map
(5,000 nodes, 25,000 roads, 10 hubs) and an 80,000-road multi-map load
also match the reference exactly.

## Running it

Grading runs `python3 -P -s main.py` once per test: the program reads
the case from `/input/<id>.in` and writes one `count sum` line per map to
`/output/<id>.out`. For local checks, point `MAKEFUN_INPUT_DIR` and
`MAKEFUN_OUTPUT_DIR` at scratch folders, or simply pipe a case on stdin
and read the answers on stdout:

```sh
python3 main.py < sample.txt
```

Standard library only; no network, no files besides the input and output
case. MIT licensed — see `LICENSE`.
