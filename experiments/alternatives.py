"""Alternatives to FM for the alternatives study (numpy allowed here, not in run.py).

  kl_partition       Kernighan-Lin (1970) on the clique-expanded graph
  spectral_partition spectral bisection with the Fiedler vector (power iteration)
  sa_partition       simulated annealing over single-cell moves

Every method returns side[cell] in {0, 1}; quality is always measured as the
*hypergraph* cut with fm.cut_size, so all methods are compared on the same metric.
"""

import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import fm  # noqa: E402


# ---------------------------------------------------------------- graph helpers

def clique_nets(nets):
    """Replace every net by 2-pin nets between all pairs of its cells."""
    out = {}
    for name, members in nets.items():
        for i in range(len(members)):
            for j in range(i + 1, len(members)):
                out[f"{name}:{members[i]}:{members[j]}"] = [members[i], members[j]]
    return out


def weight_matrix(cells, nets, weighting="unit"):
    """Adjacency matrix of the clique expansion.

    unit:  every pair in a net gets weight 1 (what plain KL sees)
    clique: every pair gets 1/(k-1), the usual weighting for a k-pin net
    """
    idx = {c: i for i, c in enumerate(cells)}
    W = np.zeros((len(cells), len(cells)))
    for members in nets.values():
        k = len(members)
        if k < 2:
            continue
        w = 1.0 if weighting == "unit" else 1.0 / (k - 1)
        for a in range(k):
            for b in range(a + 1, k):
                i, j = idx[members[a]], idx[members[b]]
                W[i, j] += w
                W[j, i] += w
    return W


# ---------------------------------------------------------------- Kernighan-Lin

def kl_pass(W, part):
    """One KL pass: swap pairs (a in A, b in B) of best gain, lock them,
    then keep the best prefix of swaps. part is a numpy 0/1 array."""
    n = len(part)
    part = part.copy()
    same = (part[:, None] == part[None, :])
    # D = external - internal cost of each vertex
    D = np.where(same, -W, W).sum(axis=1)
    locked = np.zeros(n, dtype=bool)
    swaps, gains = [], []
    for _ in range(min((part == 0).sum(), (part == 1).sum())):
        A = np.where((part == 0) & ~locked)[0]
        B = np.where((part == 1) & ~locked)[0]
        if len(A) == 0 or len(B) == 0:
            break
        G = D[A][:, None] + D[B][None, :] - 2 * W[np.ix_(A, B)]
        k = np.argmax(G)
        a, b = A[k // len(B)], B[k % len(B)]
        swaps.append((a, b))
        gains.append(G.flat[k])
        locked[a] = locked[b] = True
        # update D of unlocked vertices as if a and b had swapped
        sa = np.where(part == 0, 1.0, -1.0)      # +1 on a's side, -1 on b's side
        D += 2 * W[:, a] * sa - 2 * W[:, b] * sa
        part[a], part[b] = 1, 0
    if not gains:
        return part, 0.0
    prefix = np.cumsum(gains)
    best = int(np.argmax(prefix))
    if prefix[best] <= 1e-12:
        best = -1
    result = part.copy()
    for a, b in swaps[best + 1:]:                 # undo swaps after the best prefix
        result[a], result[b] = 0, 1
    return result, max(0.0, float(prefix[best])) if best >= 0 else 0.0


def kl_partition(cells, nets, seed=0, starts=1, weighting="unit"):
    rng = random.Random(seed)
    W = weight_matrix(cells, nets, weighting)
    best_side, best_cut = None, None
    for _ in range(starts):
        init = fm.random_balanced(cells, rng)
        part = np.array([init[c] for c in cells])
        while True:
            part, g = kl_pass(W, part)
            if g <= 1e-12:
                break
        side = {c: int(part[i]) for i, c in enumerate(cells)}
        cut = fm.cut_size(side, nets)
        if best_cut is None or cut < best_cut:
            best_side, best_cut = side, cut
    return best_side


# ---------------------------------------------------------------- spectral

def fiedler_power(L, iters=3000, seed=0):
    """Second-smallest eigenvector of L by power iteration on (c*I - L),
    projecting out the all-ones vector (the smallest eigenvector) each step."""
    n = L.shape[0]
    c = 2 * L.diagonal().max() + 1e-9                     # >= largest eigenvalue
    M = c * np.eye(n) - L
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(n)
    ones = np.ones(n) / math.sqrt(n)
    for _ in range(iters):
        x -= ones * (ones @ x)
        x = M @ x
        x /= np.linalg.norm(x)
    return x


def spectral_partition(cells, nets, refine=False):
    """Split at the median of the Fiedler vector (exactly balanced).
    refine=True follows with FM passes from that start."""
    W = weight_matrix(cells, nets, weighting="clique")
    L = np.diag(W.sum(axis=1)) - W
    x = fiedler_power(L)
    order = np.argsort(x, kind="stable")
    side = {}
    for rank, i in enumerate(order):
        side[cells[i]] = 0 if rank < len(cells) // 2 else 1
    if refine:
        side, _ = fm.fm_run(cells, nets, side)
    return side


# ---------------------------------------------------------------- simulated annealing

def sa_partition(cells, nets, seed=0, moves_per_cell=200, t0=2.0, alpha=0.95):
    rng = random.Random(seed)
    side = fm.random_balanced(cells, rng)
    st = fm.FMState(cells, nets, side)
    lo, hi = fm.balance_range(len(cells))
    best, best_cut = dict(st.side), st.cut
    T = t0
    total = moves_per_cell * len(cells)
    steps_per_T = max(1, len(cells))
    for step in range(total):
        c = rng.choice(cells)
        s = st.side[c]
        if st.size[s] - 1 < lo or st.size[1 - s] + 1 > hi:
            continue
        g = st.gain[c]
        if g >= 0 or rng.random() < math.exp(g / T):
            st.move(c)
            if st.cut < best_cut:
                best, best_cut = dict(st.side), st.cut
        if step % steps_per_T == 0:
            T = max(T * alpha, 0.02)
    return best
