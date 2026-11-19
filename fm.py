"""Fiduccia-Mattheyses hypergraph bipartitioning.

A partition is a dict side[cell] -> 0 or 1.  Nets are kept whole (hyperedges):
a net is cut when its cells are on both sides.
"""

import math
import random


# ---------------------------------------------------------------- input / output

def read_tokens(path):
    """Yield the tokens of each non-empty line, with # comments removed."""
    with open(path) as f:
        for line in f:
            line = line.split("#", 1)[0].split()
            if line:
                yield line


def parse_netlist(path):
    """Return (cells, nets, init).

    cells: list of cell names in file order
    nets:  dict net name -> list of distinct cell names
    init:  set of cells listed on .init (empty if there is none)
    """
    cells, nets, init = [], {}, set()
    for tok in read_tokens(path):
        kind = tok[0]
        if kind == ".cells":
            cells.extend(tok[1:])
        elif kind == ".net":
            nets[tok[1]] = list(dict.fromkeys(tok[2:]))   # drop repeated pins
        elif kind == ".init":
            init.update(tok[1:])
    return cells, nets, init


def parse_partition(path):
    """Read a file in our own output format and return side[cell]."""
    side = {}
    for tok in read_tokens(path):
        if tok[0] == "PART0":
            for c in tok[1:]:
                side[c] = 0
        elif tok[0] == "PART1":
            for c in tok[1:]:
                side[c] = 1
    return side


def format_partition(side, nets):
    part0 = sorted(c for c in side if side[c] == 0)
    part1 = sorted(c for c in side if side[c] == 1)
    return "\n".join([
        f"CUT {cut_size(side, nets)}",
        " ".join(["PART0"] + part0),
        " ".join(["PART1"] + part1),
    ])


# ---------------------------------------------------------------- basic metrics

def balance_range(n):
    return math.floor(0.4 * n), math.ceil(0.6 * n)


def is_cut(net_cells, side):
    first = side[net_cells[0]]
    return any(side[c] != first for c in net_cells)


def cut_size(side, nets):
    return sum(1 for cells in nets.values() if is_cut(cells, side))


def cell_nets(cells, nets):
    """Map cell -> list of the nets it is on."""
    table = {c: [] for c in cells}
    for name, members in nets.items():
        for c in members:
            table[c].append(name)
    return table


# ---------------------------------------------------------------- one FM pass

class FMState:
    """Partition plus per-net side counts, so gains update incrementally.

    count[net][s] = number of the net's cells on side s.
    gain(c) = sum over c's nets of  (+1 if c is alone on its side)
                                    (-1 if the whole net is on c's side)
    """

    def __init__(self, cells, nets, side):
        self.cells = cells
        self.nets = nets
        self.side = dict(side)
        self.nets_of = cell_nets(cells, nets)
        self.count = {}
        for name, members in nets.items():
            k = [0, 0]
            for c in members:
                k[self.side[c]] += 1
            self.count[name] = k
        self.size = [0, 0]
        for c in cells:
            self.size[self.side[c]] += 1
        self.cut = sum(1 for k in self.count.values() if k[0] and k[1])
        self.gain = {c: self._gain(c) for c in cells}

    def _gain(self, c):
        s = self.side[c]
        g = 0
        for name in self.nets_of[c]:
            k = self.count[name]
            if len(self.nets[name]) < 2:
                continue                    # a 1-pin net can never be cut
            if k[s] == 1:
                g += 1
            if k[1 - s] == 0:
                g -= 1
        return g

    def move(self, c):
        """Move c to the other side and update cut, counts and gains."""
        frm = self.side[c]
        to = 1 - frm
        self.cut -= self.gain[c]
        touched = set()
        for name in self.nets_of[c]:
            k = self.count[name]
            k[frm] -= 1
            k[to] += 1
            touched.update(self.nets[name])
        self.side[c] = to
        self.size[frm] -= 1
        self.size[to] += 1
        # Only cells sharing a net with c can change gain.
        changed = []
        for d in touched:
            g = self._gain(d)
            if g != self.gain[d]:
                changed.append((d, self.gain[d], g))
                self.gain[d] = g
        return changed


class GainBuckets:
    """FM gain-bucket structure, one per side.

    bucket[s][g] is the set of unlocked cells on side s with gain g, and
    maxg[s] is an upper bound on the highest non-empty gain on side s.
    Gains lie in [-pmax, +pmax] (pmax = most nets on any one cell), so finding
    the best cell walks down at most 2*pmax+1 buckets. Within a bucket the
    smallest name is taken, as the tie-break rule requires.
    """

    def __init__(self, cells, side, gain, pmax):
        self.pmax = pmax
        self.bucket = [{}, {}]
        self.maxg = [-pmax, -pmax]
        for c in cells:
            self.add(c, side[c], gain[c])

    def add(self, c, s, g):
        self.bucket[s].setdefault(g, set()).add(c)
        if g > self.maxg[s]:
            self.maxg[s] = g

    def remove(self, c, s, g):
        b = self.bucket[s][g]
        b.discard(c)
        if not b:
            del self.bucket[s][g]

    def best(self, s):
        """Return (gain, cell) of the best unlocked cell on side s, or None."""
        g = self.maxg[s]
        while g >= -self.pmax:
            b = self.bucket[s].get(g)
            if b:
                self.maxg[s] = g
                return g, min(b)
            g -= 1
        self.maxg[s] = -self.pmax
        return None


def _pick_scan(st, unlocked, lo, hi):
    """Plain scan over all unlocked cells: O(n) per move."""
    pick = None
    for c in unlocked:
        s = st.side[c]
        if st.size[s] - 1 < lo or st.size[1 - s] + 1 > hi:
            continue
        if pick is None or st.gain[c] > st.gain[pick] or (
                st.gain[c] == st.gain[pick] and c < pick):
            pick = c
    return pick


def _pick_bucket(st, buckets, lo, hi):
    """Best legal cell from the gain buckets of the sides that may give a cell."""
    best = None
    for s in (0, 1):
        if st.size[s] - 1 < lo or st.size[1 - s] + 1 > hi:
            continue
        cand = buckets.best(s)
        if cand is None:
            continue
        g, c = cand
        if best is None or g > best[0] or (g == best[0] and c < best[1]):
            best = (g, c)
    return None if best is None else best[1]


def fm_pass(cells, nets, side, trace=None, use_buckets=True):
    """Run one FM pass from `side`. Return (new side dict, cut).

    Picks the unlocked cell with the highest gain whose move keeps both sides
    in the balance range (ties -> smallest name), locks it, and repeats until no
    unlocked cell can move. Then keeps the prefix of moves with the smallest
    cut (shortest prefix on a tie). If `trace` is a list, the cut after every
    move is appended to it (trace[0] is the starting cut).
    use_buckets=False selects the plain O(n) scan instead of gain buckets.
    """
    st = FMState(cells, nets, side)
    lo, hi = balance_range(len(cells))
    unlocked = set(cells)
    buckets = None
    if use_buckets:
        pmax = max((len(v) for v in st.nets_of.values()), default=0)
        buckets = GainBuckets(cells, st.side, st.gain, pmax)
    moves = []
    best_cut, best_len = st.cut, 0
    if trace is not None:
        trace.append(st.cut)

    while True:
        if buckets is None:
            pick = _pick_scan(st, unlocked, lo, hi)
        else:
            pick = _pick_bucket(st, buckets, lo, hi)
        if pick is None:
            break
        if buckets is not None:
            buckets.remove(pick, st.side[pick], st.gain[pick])
        changed = st.move(pick)
        unlocked.discard(pick)
        if buckets is not None:
            for d, old, new in changed:
                if d in unlocked:
                    s = st.side[d]
                    buckets.remove(d, s, old)
                    buckets.add(d, s, new)
        moves.append(pick)
        if trace is not None:
            trace.append(st.cut)
        if st.cut < best_cut:            # strict: keeps the shortest prefix on ties
            best_cut, best_len = st.cut, len(moves)

    result = dict(side)
    for c in moves[:best_len]:
        result[c] = 1 - result[c]
    return result, best_cut


# ---------------------------------------------------------------- full partitioner

def random_balanced(cells, rng):
    order = list(cells)
    rng.shuffle(order)
    half = len(order) // 2
    return {c: (0 if i < half else 1) for i, c in enumerate(order)}


def fm_run(cells, nets, side, history=None, use_buckets=True):
    """Repeat passes until the cut stops improving."""
    cut = cut_size(side, nets)
    if history is not None:
        history.append(cut)
    while True:
        new_side, new_cut = fm_pass(cells, nets, side, use_buckets=use_buckets)
        if new_cut >= cut:
            return side, cut
        side, cut = new_side, new_cut
        if history is not None:
            history.append(cut)


def partition(cells, nets, starts=None, seed=1, time_budget=None):
    """Multi-start FM: best result over several random balanced starts."""
    import time
    rng = random.Random(seed)
    if starts is None:
        starts = 100
    t0 = time.time()
    best_side, best_cut = None, None
    for i in range(starts):
        side, cut = fm_run(cells, nets, random_balanced(cells, rng))
        if best_cut is None or cut < best_cut:
            best_side, best_cut = side, cut
        if time_budget is not None and time.time() - t0 > time_budget:
            break
    return best_side, best_cut
