"""Fastest-path dispatch totals for the make.fun road-networks bounty.

Every test file holds up to 32 directed maps.  A map names its dispatch
hubs and its one-way roads; the answer for that map is the size of the
reachable set together with the sum of nearest-hub distances over it.

Three exact engines share the work, chosen per map from its shape:

* dense maps (at most as many node pairs as roads) collapse parallel
  roads into a cheapest-edge grid and settle nodes by repeated minimum
  scans, which avoids heap traffic when the node set is tiny;
* maps whose longest road is at most 32 settle through Dial's circular
  buckets, located with a bitmask so empty distances cost one integer
  operation instead of a scan;
* every other map runs multi-source Dijkstra over a binary heap whose
  entries pack distance and node into a single integer.

Roads are stored as packed integers too (target in the high bits, length
in the low twenty), self-loops are dropped because a non-negative loop
can never shorten a route, and totals accumulate as nodes settle so no
final sweep over the distance array is needed.
"""

import os
import sys

try:
    from _heapq import heapify, heappop, heappush
except ImportError:  # pragma: no cover - CPython always ships _heapq
    from heapq import heapify, heappop, heappush

_BIG = 1 << 62
_NO_ROAD = 1 << 30
_LENGTH_MASK = (1 << 20) - 1
_NODE_MASK = (1 << 13) - 1


def _dense_total(n, hubs, sources, targets, lengths):
    grid = [_NO_ROAD] * (n * n)
    for u, v, w in zip(sources, targets, lengths):
        if u != v:
            slot = u * n + v
            if w < grid[slot]:
                grid[slot] = w

    dist = [_BIG] * n
    for hub in hubs:
        dist[hub] = 0
    settled = bytearray(n)
    reached = 0
    total = 0
    for _ in range(n):
        best = min(dist)
        if best >= _BIG:
            break
        node = dist.index(best)
        settled[node] = 1
        reached += 1
        total += best
        dist[node] = _BIG
        base = node * n
        for target, length in enumerate(grid[base:base + n]):
            if length != _NO_ROAD and not settled[target]:
                candidate = best + length
                if candidate < dist[target]:
                    dist[target] = candidate
    return reached, total


def _bucket_total(n, hubs, adjacency, longest):
    span = longest + 1
    buckets = [[] for _ in range(span)]
    dist = [_BIG] * n
    opening = buckets[0]
    for hub in hubs:
        if dist[hub]:
            dist[hub] = 0
            opening.append(hub)
    mask = 1 if opening else 0
    reached = 0
    total = 0
    current = 0
    slot = 0
    while mask:
        shifted = mask >> slot
        if shifted:
            jump = (shifted & -shifted).bit_length() - 1
        else:
            jump = (span - slot) + ((mask & -mask).bit_length() - 1)
        current += jump
        slot += jump
        if slot >= span:
            slot -= span
        bucket = buckets[slot]
        while bucket:
            node = bucket.pop()
            if dist[node] != current:
                continue
            reached += 1
            total += current
            if reached == n:
                return reached, total
            for code in adjacency[node]:
                target = code >> 20
                candidate = current + (code & _LENGTH_MASK)
                if candidate < dist[target]:
                    dist[target] = candidate
                    landing = candidate % span
                    buckets[landing].append(target)
                    mask |= 1 << landing
        mask &= ~(1 << slot)
        slot += 1
        current += 1
        if slot >= span:
            slot = 0
    return reached, total


def _heap_total(n, hubs, adjacency):
    dist = [_BIG] * n
    heap = []
    for hub in hubs:
        if dist[hub]:
            dist[hub] = 0
            heap.append(hub)
    heapify(heap)
    reached = 0
    total = 0
    while heap:
        key = heappop(heap)
        node = key & _NODE_MASK
        distance = key >> 13
        if distance != dist[node]:
            continue
        reached += 1
        total += distance
        if reached == n:
            break
        for code in adjacency[node]:
            target = code >> 20
            candidate = distance + (code & _LENGTH_MASK)
            if candidate < dist[target]:
                dist[target] = candidate
                heappush(heap, (candidate << 13) | target)
    return reached, total


def solve(data):
    numbers = list(map(int, data.split()))
    if not numbers:
        return b""
    lines = []
    pos = 1
    for _ in range(numbers[0]):
        n = numbers[pos]
        m = numbers[pos + 1]
        s = numbers[pos + 2]
        pos += 3
        hubs = numbers[pos:pos + s]
        pos += s
        end = pos + 3 * m
        sources = numbers[pos:end:3]
        targets = numbers[pos + 1:end:3]
        lengths = numbers[pos + 2:end:3]
        pos = end

        if n * n <= m:
            reached, total = _dense_total(n, hubs, sources, targets, lengths)
        else:
            adjacency = [[] for _ in range(n)]
            for u, v, w in zip(sources, targets, lengths):
                if u != v:
                    adjacency[u].append((v << 20) | w)
            longest = max(lengths) if lengths else 0
            if longest <= 32:
                reached, total = _bucket_total(n, hubs, adjacency, longest)
            else:
                reached, total = _heap_total(n, hubs, adjacency)
        lines.append(f"{reached} {total}")
    return ("\n".join(lines) + "\n").encode()


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        names = [name for name in os.listdir(input_dir) if name.endswith(".in")]
    except OSError:
        names = []
    if not names:
        sys.stdout.buffer.write(solve(sys.stdin.buffer.read()))
        return
    names.sort()
    os.makedirs(output_dir, exist_ok=True)
    for name in names:
        with open(os.path.join(input_dir, name), "rb") as handle:
            payload = handle.read()
        with open(os.path.join(output_dir, name[:-3] + ".out"), "wb") as handle:
            handle.write(solve(payload))


if __name__ == "__main__":
    main()
