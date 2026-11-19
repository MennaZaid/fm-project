"""Generate clustered random netlists in the project's input format.

    python experiments/gen.py N [SEED] > netlist.txt

Cells are split into clusters of about 20; most nets stay inside one cluster and
a few cross between clusters, so a good partition exists but is not obvious.
Cell names are shuffled so they say nothing about the structure.
"""

import random
import sys


def make_netlist(n, seed=0, cluster=20, nets_per_cell=1.3, cross=0.12, max_pins=6):
    rng = random.Random(seed)
    names = [f"c{i:05d}" for i in range(n)]
    rng.shuffle(names)
    clusters = [names[i:i + cluster] for i in range(0, n, cluster)]
    nets = []
    for i in range(int(n * nets_per_cell)):
        k = rng.randint(2, max_pins)
        home = rng.randrange(len(clusters))
        pool = list(clusters[home])
        if rng.random() < cross:
            # neighbour cluster in a ring, so the netlist has some global shape
            pool += clusters[(home + rng.choice((-1, 1))) % len(clusters)]
        k = min(k, len(pool))
        nets.append((f"n{i:05d}", rng.sample(pool, k)))
    return names, nets


def write(names, nets, out):
    out.write(f"# generated: {len(names)} cells, {len(nets)} nets\n")
    out.write(".cells " + " ".join(sorted(names)) + "\n")
    for name, members in nets:
        out.write(f".net {name} " + " ".join(members) + "\n")


if __name__ == "__main__":
    n = int(sys.argv[1])
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    write(*make_netlist(n, seed), sys.stdout)
