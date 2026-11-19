"""Produce every number and plot the handout's "Report" section asks for,
plus the alternatives comparison.

    python experiments/report.py PATH/TO/part40.txt

Writes into experiments/results/: CSV files, PNG plots and summary.md.
"""

import os
import statistics
import sys
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import fm            # noqa: E402
import alternatives as alt  # noqa: E402
import gen           # noqa: E402

OUT = os.path.join(HERE, "results")
lines = []


def say(s=""):
    print(s)
    lines.append(s)


def timed(f, *a, **k):
    t = time.perf_counter()
    r = f(*a, **k)
    return r, time.perf_counter() - t


def from_gen(n, seed):
    names, netlist = gen.make_netlist(n, seed)
    return sorted(names), {name: m for name, m in netlist}


# ---------------------------------------------------------------- report items on part40

def item1_move_trace(cells, nets):
    import random
    side = fm.random_balanced(cells, random.Random(7))
    trace = []
    _, best = fm.fm_pass(cells, nets, side, trace=trace)
    keep = trace.index(min(trace))
    plt.figure(figsize=(7, 3.5))
    plt.plot(range(len(trace)), trace, marker=".", lw=1)
    plt.axvline(keep, color="red", ls="--", label=f"kept prefix: {keep} moves, cut {best}")
    plt.xlabel("moves in the pass")
    plt.ylabel("cut")
    plt.title("part40: cut after every move of one FM pass")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "pass_trace.png"), dpi=150)
    plt.close()
    with open(os.path.join(OUT, "pass_trace.csv"), "w") as f:
        f.write("move,cut\n" + "".join(f"{i},{c}\n" for i, c in enumerate(trace)))
    say(f"1. One pass from a random start: cut {trace[0]} -> {best}, "
        f"best prefix = {keep} of {len(trace) - 1} moves (pass_trace.png)")


def item2_pass_history(cells, nets):
    import random
    hist = []
    fm.fm_run(cells, nets, fm.random_balanced(cells, random.Random(7)), history=hist)
    say(f"2. Cut after each pass of one run: {' -> '.join(map(str, hist))}")


def item3_random_starts(cells, nets, k=20):
    import random
    rng = random.Random(11)
    cuts, times = [], []
    for _ in range(k):
        (_, cut), dt = timed(fm.fm_run, cells, nets, fm.random_balanced(cells, rng))
        cuts.append(cut)
        times.append(dt)
    say(f"3. {k} random balanced starts: best {min(cuts)}, median {statistics.median(cuts)}, "
        f"worst {max(cuts)}; mean time per start {1000 * statistics.mean(times):.1f} ms, "
        f"total {sum(times):.2f} s")


def item4_graph_vs_hyper(cells, nets):
    hyper_side, hyper_cut = fm.partition(cells, nets, seed=1)
    gnets = alt.clique_nets(nets)
    g_side, g_edges = fm.partition(cells, gnets, seed=1)
    g_hyper = fm.cut_size(g_side, nets)
    say(f"4. Hypergraph FM: {hyper_cut} cut nets.  Graph FM on the clique expansion: "
        f"{g_edges} cut edges, which is {g_hyper} cut nets of the real netlist.")
    say("   The graph model charges a k-pin net up to floor(k/2)*ceil(k/2) times, so it "
        "prefers to keep big nets whole even when cutting one big net would save several small ones.")


def item5_scaling():
    say("5. Pass time, gain buckets vs plain scan (one pass from a random start):")
    say("   | cells | pins | buckets (s) | scan (s) |")
    say("   |---|---|---|---|")
    import random
    rows = []
    for n in (250, 500, 1000, 2000, 4000):
        cells, nets = from_gen(n, 5)
        side = fm.random_balanced(cells, random.Random(1))
        pins = sum(len(m) for m in nets.values())
        _, tb = timed(fm.fm_pass, cells, nets, side, use_buckets=True)
        _, ts = timed(fm.fm_pass, cells, nets, side, use_buckets=False)
        rows.append((n, tb, ts))
        say(f"   | {n} | {pins} | {tb:.3f} | {ts:.3f} |")
    plt.figure(figsize=(6, 3.5))
    plt.loglog([r[0] for r in rows], [r[1] for r in rows], "o-", label="gain buckets")
    plt.loglog([r[0] for r in rows], [r[2] for r in rows], "s-", label="plain scan")
    plt.xlabel("cells")
    plt.ylabel("seconds per pass")
    plt.title("FM pass time")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "pass_scaling.png"), dpi=150)
    plt.close()


# ---------------------------------------------------------------- alternatives study

def alternatives(part40):
    methods = {
        "FM (multi-start)": lambda c, n: fm.partition(c, n, seed=1)[0],
        "FM (1 start)": lambda c, n: fm.partition(c, n, starts=1, seed=1)[0],
        "KL on clique graph": lambda c, n: alt.kl_partition(c, n, starts=1),
        "Spectral": lambda c, n: alt.spectral_partition(c, n),
        "Spectral + FM": lambda c, n: alt.spectral_partition(c, n, refine=True),
        "Simulated annealing": lambda c, n: alt.sa_partition(c, n),
    }
    cases = [("part40", *part40)] + [(f"gen{n}", *from_gen(n, 3)) for n in (100, 200, 500, 1000)]
    say("Alternatives: hypergraph cut (time in s)")
    say("| method | " + " | ".join(c[0] for c in cases) + " |")
    say("|---|" + "---|" * len(cases))
    data = {}
    for mname, f in methods.items():
        row = []
        for cname, cells, nets in cases:
            if mname.startswith("KL") and len(cells) > 500:
                row.append("skipped")
                continue
            side, dt = timed(f, cells, nets)
            lo, hi = fm.balance_range(len(cells))
            n0 = sum(1 for c in cells if side[c] == 0)
            ok = lo <= n0 <= hi
            cut = fm.cut_size(side, nets)
            data.setdefault(mname, []).append((len(cells), cut, dt))
            row.append(f"{cut} ({dt:.2f})" + ("" if ok else " UNBALANCED"))
        say(f"| {mname} | " + " | ".join(row) + " |")
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
    for mname, pts in data.items():
        xs = [p[0] for p in pts]
        ax[0].plot(xs, [p[1] for p in pts], "o-", label=mname)
        ax[1].loglog(xs, [max(p[2], 1e-4) for p in pts], "o-", label=mname)
    ax[0].set(xlabel="cells", ylabel="hypergraph cut", title="Quality")
    ax[1].set(xlabel="cells", ylabel="seconds", title="Run time")
    ax[0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "alternatives.png"), dpi=150)
    plt.close(fig)


def main():
    os.makedirs(OUT, exist_ok=True)
    cells, nets, _ = fm.parse_netlist(sys.argv[1])
    say("# Report results (part40)")
    say()
    item1_move_trace(cells, nets)
    item2_pass_history(cells, nets)
    item3_random_starts(cells, nets)
    item4_graph_vs_hyper(cells, nets)
    item5_scaling()
    say()
    alternatives((cells, nets))
    with open(os.path.join(OUT, "summary.md"), "w") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
