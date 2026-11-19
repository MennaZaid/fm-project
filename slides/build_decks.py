"""Build both decks, following the course slide outline for Option 3.

    python slides/build_decks.py PATH/TO/tests/fm/visible

Writes slides/slides.html (full deck) and slides/presentation.html (talk).
Every hypergraph figure, gain, bucket and cut is computed by fm.py; every
result is a measured number from experiments/ or the grader.
"""

import csv
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import fm  # noqa: E402
from build_presentation import (  # noqa: E402
    CSS, BG, BG2, IVORY, IVORY2, CYAN, STEEL, GRAY, CORAL, P_COL, MONO, SANS, esc,
    hypergraph_svg, pass_states, cover_svg, graph_vs_hyper_svg, gain_cases_svg,
    buckets_svg, trace_svg, scaling_svg)

REPO = "github.com/MennaZaid/fm-project"
MACHINE = "Intel Core i5-1235U · 16 GB · Windows 11 · Python 3.13"
SCALING = [(250, 0.004, 0.008), (500, 0.009, 0.033), (1000, 0.023, 0.108),
           (2000, 0.039, 0.390), (4000, 0.089, 1.503)]
ALT = [  # method, part40, gen100, gen200, gen500, gen1000  (cut, seconds)
    ("FM, 100 starts (run.py)", (5, .16), (2, .48), (2, 1.07), (5, 3.47), (22, 7.84)),
    ("FM, 1 start", (5, .00), (9, .00), (9, .01), (13, .03), (26, .11)),
    ("Kernighan–Lin, clique graph", (5, .00), (17, .00), (8, .01), (32, .12), None),
    ("Spectral (Fiedler vector)", (30, .22), (19, .02), (25, .02), (19, .14), (25, .56)),
    ("Spectral + FM refinement", (6, .02), (6, .02), (3, .03), (4, .15), (9, .56)),
    ("Simulated annealing", (6, .01), (2, .01), (4, .03), (11, .09), (48, .18)),
]
ALT_N = [40, 100, 200, 500, 1000]


# ------------------------------------------------------------------ extra figures

def bisection_svg(w=520, h=380):
    """Min-cut placement: recursive bisection of the die, cut lines numbered."""
    o = [f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">']
    x0, y0, x1, y1 = 20, 20, w - 20, h - 40
    o.append(f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="{BG2}" stroke="{IVORY2}"/>')
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    lines = [((mx, y0, mx, y1), "1", CORAL, 2.4),
             ((x0, my, mx, my), "2", CYAN, 1.8), ((mx, my, x1, my), "2", CYAN, 1.8),
             (((x0 + mx) / 2, y0, (x0 + mx) / 2, my), "3", STEEL, 1.2),
             (((x0 + mx) / 2, my, (x0 + mx) / 2, y1), "3", STEEL, 1.2),
             (((mx + x1) / 2, y0, (mx + x1) / 2, my), "3", STEEL, 1.2),
             (((mx + x1) / 2, my, (mx + x1) / 2, y1), "3", STEEL, 1.2)]
    for (a, b, c, d), lab, col, sw in lines:
        o.append(f'<line x1="{a}" y1="{b}" x2="{c}" y2="{d}" stroke="{col}" stroke-width="{sw}"/>')
        o.append(f'<text x="{(a+c)/2+6}" y="{(b+d)/2-6}" font-family="{MONO}" font-size="13" fill="{col}">{lab}</text>')
    rng = random.Random(1)
    for _ in range(46):
        x, y = rng.uniform(x0 + 12, x1 - 12), rng.uniform(y0 + 12, y1 - 12)
        o.append(f'<rect x="{x-4}" y="{y-3}" width="8" height="6" fill="none" stroke="{IVORY2}" stroke-opacity="0.6"/>')
    o.append(f'<text x="{w/2}" y="{h-12}" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{IVORY2}">min-cut placement: cut 1, then 2, then 3 … each cut is a bipartition</text>')
    o.append("</svg>")
    return "\n".join(o)


def alt_plot_svg(w=620, h=360):
    pad_l, pad_r, pad_t, pad_b = 72, 24, 20, 48
    xmax, ymax = 1000, 50
    X = lambda n: pad_l + n / xmax * (w - pad_l - pad_r)
    Y = lambda v: pad_t + (ymax - v) / ymax * (h - pad_t - pad_b)
    cols = [CYAN, STEEL, IVORY2, GRAY, CORAL, "#c9a6ff"]
    o = [f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">']
    for t in (0, 10, 20, 30, 40, 50):
        o.append(f'<line x1="{pad_l}" y1="{Y(t):.1f}" x2="{w-pad_r}" y2="{Y(t):.1f}" stroke="{GRAY}" stroke-opacity="0.35"/>')
        o.append(f'<text x="{pad_l-10}" y="{Y(t)+4:.1f}" text-anchor="end" font-family="{MONO}" font-size="12" fill="{IVORY2}">{t}</text>')
    for n in (100, 200, 500, 1000):
        o.append(f'<text x="{X(n):.1f}" y="{h-pad_b+20}" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{IVORY2}">{n}</text>')
    o.append(f'<text x="{(pad_l+w-pad_r)/2}" y="{h-6}" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{IVORY2}">cells (gen100 … gen1000)</text>')
    o.append(f'<text x="16" y="{(pad_t+h-pad_b)/2}" text-anchor="middle" transform="rotate(-90 16 {(pad_t+h-pad_b)/2})" font-family="{MONO}" font-size="12" fill="{IVORY2}">hypergraph cut (nets)</text>')
    for k, (name, *vals) in enumerate(ALT):
        pts = [(n, v[0]) for n, v in zip(ALT_N[1:], vals[1:]) if v is not None]
        col = cols[k]
        sw = 2.6 if k in (0, 4) else 1.4
        o.append(f'<polyline points="{" ".join(f"{X(n):.1f},{Y(c):.1f}" for n, c in pts)}" fill="none" stroke="{col}" stroke-width="{sw}"/>')
        for n, c in pts:
            o.append(f'<circle cx="{X(n):.1f}" cy="{Y(c):.1f}" r="3.5" fill="{col}"/>')
        o.append(f'<text x="{pad_l+12}" y="{pad_t+14+k*16}" font-family="{MONO}" font-size="11" fill="{col}">— {esc(name)}</text>')
    o.append("</svg>")
    return "\n".join(o)


def white_card(svg_text):
    return f'<div class="fig" style="background:#fff; border-radius:2px; padding:10px">{svg_text}</div>'


# ------------------------------------------------------------------ deck assembly

EXTRA_CSS = """
.repo { font-family: 'IBM Plex Mono', monospace; font-size: 11pt; color: #5fe3ff; letter-spacing: 0.06em; }
.bk { font-family: 'IBM Plex Mono', monospace; font-size: 10pt; color: #ff7a55; letter-spacing: 0.18em; }
.cmd { font-family: 'IBM Plex Mono', monospace; font-size: 12pt; color: #f2ede3; background: #111a2e;
       border-left: 3px solid #5fe3ff; padding: 8px 12px; }
.mach { font-family: 'IBM Plex Mono', monospace; font-size: 9.5pt; color: #8a93a6; margin-top: 6px; }
ol.ref li { font-size: 12.5pt; line-height: 1.45; margin: 0 0 0.09in 0.25in; color: #f2ede3; }
ol.ref li i { color: #b9b4aa; }
"""


def foot(i, total, section):
    return (f'<div class="foot"><span>Hypergraph Bipartitioning · M. Zaid</span>'
            f'<span>{esc(section)}</span><span>{i:02d} / {total:02d}</span></div>')


def page(title, slides):
    total = len(slides)
    out = ['<!DOCTYPE html><html><head><meta charset="utf-8">', f'<title>{esc(title)}</title>',
           '<link rel="preconnect" href="https://fonts.googleapis.com">',
           '<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">',
           f"<style>{CSS}{EXTRA_CSS}</style></head><body>"]
    for i, (section, body, cls) in enumerate(slides, 1):
        f = "" if cls == "cover" else foot(i, total, section or "")
        out.append(f'<section class="s {cls}">{body}{f}</section>')
    out.append("</body></html>")
    return "\n".join(out)


def build(tests):
    cells, nets, init = fm.parse_netlist(os.path.join(tests, "pass1.txt"))
    states = pass_states(cells, nets, init)
    trace = [s["cut"] for s in states]
    best_len = trace.index(min(trace))
    s0 = states[0]
    final, _ = fm.fm_pass(cells, nets, {c: (0 if c in init else 1) for c in cells})
    p0 = " ".join(sorted(c for c in cells if final[c] == 0))
    p1 = " ".join(sorted(c for c in cells if final[c] == 1))

    with open(os.path.join(HERE, "..", "experiments", "results", "pass_trace.csv")) as f:
        tr40 = [int(r["cut"]) for r in csv.DictReader(f)]
    keep40 = tr40.index(min(tr40))

    # report 2 / 3: measured now, on part40
    c40, n40, _ = fm.parse_netlist(os.path.join(tests, "part40.txt"))
    rng = random.Random(11)
    hists = []
    t = time.perf_counter()
    for _ in range(20):
        h = []
        fm.fm_run(c40, n40, fm.random_balanced(c40, rng), history=h)
        hists.append(h)
    t20 = time.perf_counter() - t
    finals = sorted(h[-1] for h in hists)
    med = (finals[9] + finals[10]) / 2
    rng = random.Random(3)
    t = time.perf_counter()
    f10 = sorted(fm.fm_run(c40, n40, fm.random_balanced(c40, rng))[1] for _ in range(10))
    t10 = time.perf_counter() - t
    med10 = (f10[4] + f10[5]) / 2
    multi = max(hists, key=len)

    part40_svg = open(os.path.join(HERE, "figs", "part40.svg")).read()
    pass1_svg = open(os.path.join(HERE, "figs", "pass1.svg")).read()
    part40_out = open(os.path.join(HERE, "figs", "part40.out")).read().split("\n") if os.path.exists(os.path.join(HERE, "figs", "part40.out")) else None

    # ----------------------------------------------------------- shared slide bodies
    S = {}
    S["cover"] = f"""
<div class="l">
  <div class="meta">CSCE 3304 · Digital Design II<br>Project 2 · Option 3</div>
  <div>
    <div class="t">HYPERGRAPH<br>BIPARTITIONING</div>
    <div class="st">The Fiduccia–Mattheyses Algorithm</div>
  </div>
  <div class="meta"><b>MENNATALLAH ZAID</b><br><span class="repo">{REPO}</span></div>
</div>
<div class="r">{cover_svg()}</div>"""

    S["why"] = f"""
<div class="kick">01 / Why partitioning matters</div>
<h2>Partitioning decides which cells end up <em>near each other</em>.</h2>
<div class="body">
  <div class="col" style="flex:1.1"><div class="fig">{bisection_svg()}</div></div>
  <div class="col" style="justify-content:center">
    <div class="pt"><span class="k">HIERARCHICAL PLACEMENT</span>Min-cut placers bisect the die again and again; each step is a balanced bipartition of the netlist.</div>
    <div class="pt"><span class="k">MULTI-CHIP</span>A design too large for one die is split; every cut net needs package pins and an off-chip wire.</div>
    <div class="pt"><span class="k">FPGA PARTITIONING</span>Emulation and prototyping map a design onto several FPGAs with a hard I/O budget per device.</div>
    <div class="pt"><span class="k c">IN ALL THREE</span>Cut nets cost wire length, delay, pins and routing tracks.</div>
  </div>
</div>"""

    S["problem"] = f"""
<div class="kick">01 / The problem</div>
<h2>Minimize the <em>cut nets</em>; keep each side within 40–60%.</h2>
<div class="body">
  <div class="col" style="flex:1.05"><div class="fig">{hypergraph_svg(cells, nets, s0["side"], w=400, h=400)}</div>
    <p class="note">pass1.txt at its .init partition: all 7 nets cut (coral).</p></div>
  <div class="col" style="flex:1.3; justify-content:center">
    <div class="eq" style="font-size:13.5pt">H = (V, E), each net e &sube; V<br>
      <span class="c">cut</span> = |{{ e &isin; E : e <span class="sym">&cap;</span> P<sub>0</sub> &ne; &empty; &and; e <span class="sym">&cap;</span> P<sub>1</sub> &ne; &empty; }}|<br>
      <span class="o">balance</span>: &lfloor;0.4n&rfloor; &le; |P<sub>0</sub>|, |P<sub>1</sub>| &le; &lceil;0.6n&rceil;</div>
    <div style="display:flex; gap:0.3in; margin-top:0.18in">
      <div style="flex:1"><span class="note" style="color:{CYAN}">INPUT</span><pre style="font-size:11pt">.cells c1 c2 …
.net NAME c1 c2 …
.init c1 c2 …  # pass only</pre></div>
      <div style="flex:1"><span class="note" style="color:{CYAN}">OUTPUT (sorted names)</span><pre style="font-size:11pt">CUT k
PART0 a b …
PART1 c d …</pre></div>
    </div>
    <p class="note">Commands: run.py pass FILE · part FILE · draw FILE PARTITION. Standard library only, 120 s per run.</p>
  </div>
</div>"""

    S["clique"] = f"""
<div class="kick">01 / Nets are not edges</div>
<h2>One net with k cells is cut <em>once</em> — its clique, up to &lfloor;k/2&rfloor;&middot;&lceil;k/2&rceil; times.</h2>
<div class="body" style="flex-direction:column; gap:0.15in">
  <div class="fig">{graph_vs_hyper_svg()}</div>
  <div style="display:flex; gap:0.5in">
    <div class="pt" style="flex:1"><span class="k">HYPEREDGE</span>A net is one wire: cut or not cut, cost 1.</div>
    <div class="pt" style="flex:1"><span class="k c">CLIQUE</span>k(k&minus;1)/2 edges. A 6-pin net split 3|3 cuts 9 edges.</div>
    <div class="pt" style="flex:1"><span class="k">EFFECT</span>The graph model over-protects big nets (measured: slide on report 4).</div>
  </div>
</div>"""

    S["onepic"] = f"""
<div class="kick">02 / FM in one picture</div>
<h2>Gain, move, lock: the first move of pass1.txt drops the cut <em>7 &rarr; 5</em>.</h2>
<div class="body" style="gap:0.3in">
  <div class="col"><div class="fig">{hypergraph_svg(cells, nets, states[0]['side'], w=330, h=400, gains=states[0]['gain'], small=True)}</div>
    <p class="note">Before: gains as tags; b, c, e, h tie at +2 &rarr; b (smallest name).</p></div>
  <div class="col"><div class="fig">{hypergraph_svg(cells, nets, states[1]['side'], w=330, h=400, gains=states[1]['gain'], locked=states[1]['locked'], moved='b', small=True)}</div>
    <p class="note">After: b in P0, locked; neighbours' gains updated; cut 5.</p></div>
  <div class="col" style="flex:1.15">{white_card(pass1_svg)}
    <p class="note" style="margin-top:6px">run.py draw on the output of run.py pass pass1.txt (cut 3).</p></div>
</div>"""

    S["ds"] = f"""
<div class="kick">02 / Data structures</div>
<h2>Three tables make every gain an <em>O(1) lookup</em> per net.</h2>
<div class="body">
  <div class="col" style="flex:1.2"><pre><span class="g"># fm.py · FMState</span>
<span class="c">nets_of</span>[cell] = [n1, n6]          <span class="g"># cell &rarr; nets</span>
<span class="c">nets</span>[net]     = [a, b, c]         <span class="g"># net &rarr; cells</span>
<span class="c">count</span>[net]    = [n0, n1]          <span class="g"># cells per side</span>
<span class="c">side</span>[cell]    = 0 | 1
<span class="c">gain</span>[cell], size = [|P0|, |P1|], cut

<span class="g"># gain of v on side s, from the counts</span>
for e in nets_of[v]:
    if count[e][s]   == 1: g += 1   <span class="g"># FS</span>
    if count[e][1-s] == 0: g -= 1   <span class="g"># TE</span></pre></div>
  <div class="col" style="justify-content:center">
    <div class="pt"><span class="k">BUILD</span>One sweep over all pins: O(P).</div>
    <div class="pt"><span class="k">CUT</span>A net is cut &hArr; both counts &gt; 0. Kept incrementally: cut &larr; cut &minus; gain(v).</div>
    <div class="pt"><span class="k c">1-PIN NETS</span>Skipped: they can never be cut.</div>
  </div>
</div>"""

    S["update"] = f"""
<div class="kick">02 / Initial gains and updates</div>
<h2>Only <em>critical nets</em> change a neighbour's gain.</h2>
<div class="body">
  <div class="col" style="flex:1.3"><table>
    <tr><th>moving v from F to T, per net e</th><th>effect on free cells of e</th></tr>
    <tr><td>before: count_T(e) = 0</td><td>all free cells +1</td></tr>
    <tr><td>before: count_T(e) = 1</td><td>that T cell &minus;1</td></tr>
    <tr><td>after: count_F(e) = 0</td><td>all free cells &minus;1</td></tr>
    <tr><td>after: count_F(e) = 1</td><td>that F cell +1</td></tr>
    <tr class="co"><td>otherwise</td><td>no change</td></tr>
  </table>
  <p class="note" style="margin-top:0.12in">F = v's side before the move, T = after. These are the FM (1982) update rules.</p></div>
  <div class="col" style="justify-content:center">
    <div class="pt"><span class="k">INITIAL</span>gain(v) = FS(v) &minus; TE(v) from the counts, for every cell: O(P).</div>
    <div class="pt"><span class="k c">THIS IMPLEMENTATION</span>After a move, recomputes the gain of every cell sharing a net with v — the same result as the table, simpler code; only the changed gains are re-bucketed.</div>
    <div class="pt"><span class="k">VERIFIED</span>The final cut of every pass equals a full recount, and the bucket and recompute paths agree move for move, on 300 random netlists.</div>
  </div>
</div>"""

    S["buckets"] = f"""
<div class="kick">02 / Choosing the next cell</div>
<h2>Gain buckets, a <em>name</em> tie-break, and a balance check per side.</h2>
<div class="body">
  <div class="col" style="flex:1.2"><div class="fig">{buckets_svg(s0, cells)}</div>
    <p class="note">pass1.txt before the first move (computed). Top buckets: c, e (P0) and b, h (P1), all +2 &rarr; <span style="color:{CORAL}">b</span>.</p></div>
  <div class="col" style="justify-content:center">
    <div class="pt"><span class="k">BUCKET[s][g]</span>Unlocked cells on side s with gain g; pointer to the highest non-empty g.</div>
    <div class="pt"><span class="k">BALANCE</span>A side may give a cell only if afterwards both sides stay in [&lfloor;0.4n&rfloor;, &lceil;0.6n&rceil;].</div>
    <div class="pt"><span class="k">TIE RULE</span>Highest gain first; equal gain &rarr; smallest name (string order), across both sides.</div>
    <div class="pt"><span class="k c">CHECK</span>Bucket pass = plain-scan pass on 300 random netlists (same moves, same cuts).</div>
  </div>
</div>"""

    rows = []
    for i, st in enumerate(states):
        cls = ' class="hl"' if i == best_len else (' class="co"' if i > best_len else "")
        mv = "—" if i == 0 else f"{st['moved']} → P{st['side'][st['moved']]}"
        g = "" if i == 0 else f"{st['g']:+d}"
        rows.append(f"<tr{cls}><td>{i}</td><td>{mv}</td><td>{g}</td><td>{st['cut']}</td><td>{st['size'][0]} / {st['size'][1]}</td></tr>")
    S["pass"] = f"""
<div class="kick">02 / One pass · pass1.txt</div>
<h2>Every cell moves once; only the <em>best prefix</em> is kept.</h2>
<div class="body">
  <div class="col"><table><tr><th>move</th><th>cell</th><th>gain</th><th>cut</th><th>|P0| / |P1|</th></tr>{''.join(rows)}</table></div>
  <div class="col" style="justify-content:center">
    <div class="fig" style="max-height:2.4in">{trace_svg(trace, w=520, h=240, mark=best_len)}</div>
    <div class="pt"><span class="k">BEST PREFIX</span>Cut 3 first reached at move 3, tied through move 6 &rarr; keep the shortest: 3 moves. Moves 4–8 undone.</div>
    <div class="pt" style="font-family:{MONO}; font-size:12pt; line-height:1.55"><span class="k">run.py pass pass1.txt</span>CUT 3 · PART0 {p0} · PART1 {p1} <span style="color:{CYAN}">= expected</span></div>
  </div>
</div>"""

    panels = []
    for k in range(0, 4):
        st = states[k]
        ttl = "start" if k == 0 else f"move {k}: {st['moved']} (g = {st['g']:+d})"
        panels.append(f"""<div class="col"><div class="fig">{hypergraph_svg(cells, nets, st['side'], w=320, h=400, gains=st['gain'], locked=st['locked'], moved=st['moved'], small=True)}</div>
<div class="stat" style="border-color:{CORAL if k==best_len else IVORY}"><span class="mono" style="font-size:22pt">cut {st['cut']}</span>
<div class="l">{esc(ttl)} · |P0| = {st['size'][0]}</div></div></div>""")
    S["panels"] = f"""
<div class="kick">02 / Worked example · pass1.txt, moves 0–3</div>
<h2>Three moves take the cut from <em>7 to 3</em>.</h2>
<div class="body" style="gap:0.25in; margin-top:0.2in">{''.join(panels)}</div>
<p class="note" style="margin-top:0.1in">Tags = gain of each unlocked cell. Coral ring = cell just moved; dashed = locked.</p>"""

    S["many"] = f"""
<div class="kick">02 / Many passes, many starts</div>
<h2>Stop when a pass <em>stops improving</em>; restart from 100 random splits.</h2>
<div class="body">
  <div class="col"><pre><span class="c">partition</span>(V, E):                <span class="g"># run.py part</span>
    rng &larr; Random(seed = 1)
    <span class="c">repeat</span> 100 times:           <span class="g"># or 30 s budget</span>
        side &larr; shuffle V, split n/2 : n/2
        <span class="c">repeat</span>:
            side', c' &larr; fm_pass(side)
            <span class="c">if</span> c' &ge; cut: <span class="c">break</span>    <span class="g"># no improvement</span>
            side, cut &larr; side', c'
        keep the best (side, cut)</pre></div>
  <div class="col" style="justify-content:center">
    <div class="pt"><span class="k">WHEN TO STOP</span>A pass never worsens the cut (best prefix may be empty), so stop at the first pass with no gain.</div>
    <div class="pt"><span class="k">STARTS</span>Exactly balanced random splits; FM then uses the full 40–60% band. Fixed seed &rarr; repeatable output.</div>
    <div class="pt"><span class="k c">WHY MANY</span>One start = one local minimum. On part40 single runs end at 5, 6 or 7.</div>
  </div>
</div>"""

    S["complexity"] = f"""
<div class="kick">02 / Complexity of one pass</div>
<h2>Buckets make a pass close to <em>linear</em> in the pins.</h2>
<div class="body">
  <div class="col" style="flex:1.2"><table>
    <tr><th>step</th><th>cost</th></tr>
    <tr><td>side counts + initial gains</td><td>O(P)</td></tr>
    <tr><td>pick best cell (buckets)</td><td>O(p<sub>max</sub>) + bucket</td></tr>
    <tr class="co"><td>pick best cell (scan)</td><td>O(n) &rarr; O(n&sup2;)/pass</td></tr>
    <tr><td>update after a move (FM rules)</td><td>O(pins of v's nets)</td></tr>
    <tr><td>update (this code: recompute)</td><td>&times; degree of neighbours</td></tr>
    <tr><td>rollback</td><td>O(n)</td></tr>
  </table>
  <p class="note" style="margin-top:0.15in">P = total pins, n = cells, p<sub>max</sub> = most nets on one cell. FM (1982): O(P) per pass.</p></div>
  <div class="col" style="justify-content:center">
    <div class="pt"><span class="k">PER PASS (BUCKETS)</span>&asymp; O(P &middot; d) for net size &le; d: linear for bounded nets.</div>
    <div class="pt"><span class="k c">PER PASS (SCAN)</span>O(n&sup2;): each of n moves scans all unlocked cells.</div>
    <div class="pt"><span class="k">MEASURED</span>See report 5: &times;2 cells &rarr; &asymp;&times;2 time with buckets, &asymp;&times;4 with a scan.</div>
  </div>
</div>"""

    S["r1"] = f"""
<div class="kick">03 / Report 1 · part40.txt</div>
<h2>One pass: cut 64 &rarr; <em>7</em> after {keep40} of 40 moves; the rest is undone.</h2>
<div class="body"><div class="col"><div class="fig">{trace_svg(tr40, w=1000, h=380, mark=keep40, label_every=5)}</div>
  <p class="note">part40.txt, one pass from a random balanced start (seed 7). <span style="color:{CYAN}">Shaded: kept prefix</span>; <span style="color:{CORAL}">coral: moves undone</span>.</p></div></div>"""

    hist_rows = "".join(f"<tr><td>{i+1}</td><td>{' → '.join(map(str, h))}</td><td>{len(h)-1}</td></tr>" for i, h in enumerate(hists[:10]))
    S["r2"] = f"""
<div class="kick">03 / Report 2 · part40.txt</div>
<h2>Runs converge in <em>one or two</em> improving passes.</h2>
<div class="body">
  <div class="col" style="flex:1.2"><table><tr><th>start</th><th>cut after each pass</th><th>improving passes</th></tr>{hist_rows}</table>
    <p class="note" style="margin-top:6px">First 10 of 20 runs (seed 11). Each run then makes one more pass with no gain, and stops.</p></div>
  <div class="col" style="justify-content:center">
    <div class="stat"><div class="mono" style="font-size:30pt">{' → '.join(map(str, multi))}</div><div class="l">longest run of the 20</div></div>
    <div class="pt" style="margin-top:0.2in"><span class="k">READING</span>The first pass removes ~90% of the random start's cut; a second pass sometimes polishes the boundary.</div>
  </div>
</div>"""

    S["r3"] = f"""
<div class="kick">03 / Report 3 · part40.txt</div>
<h2>20 random starts: best <em>{finals[0]}</em>, median {med:g}, worst {finals[-1]}.</h2>
<div class="body" style="align-items:center">
  <div class="col"><div class="stat"><div class="big c">{finals[0]}</div><div class="l">best cut</div></div></div>
  <div class="col"><div class="stat"><div class="big">{med:g}</div><div class="l">median cut</div></div></div>
  <div class="col"><div class="stat"><div class="big o">{finals[-1]}</div><div class="l">worst cut</div></div></div>
  <div class="col"><div class="stat"><div class="big" style="font-size:44pt">{t20*1000:.0f} ms</div><div class="l">all 20 runs</div></div></div>
</div>
<p class="note">Final cuts: {' '.join(map(str, finals))}. Reference cut 5, bound 6. Only {sum(1 for c in finals if c==5)} of 20 starts reach 5 &rarr; run.py uses 100 starts.</p>
<p class="mach">Measured on {MACHINE}.</p>"""

    S["r4"] = f"""
<div class="kick">03 / Report 4 · nets as graph edges</div>
<h2>Partitioning the clique graph costs up to <em>60% more</em> real cut nets.</h2>
<div class="body">
  <div class="col" style="flex:1.3"><table>
    <tr><th>netlist</th><th>hypergraph FM</th><th>graph FM · edges cut</th><th>graph FM · nets cut</th></tr>
    <tr><td>part40</td><td>5</td><td>10</td><td>5</td></tr>
    <tr><td>gen100</td><td>2</td><td>11</td><td>2</td></tr>
    <tr><td>gen200</td><td>2</td><td>3</td><td>2</td></tr>
    <tr class="co"><td>gen500</td><td>5</td><td>19</td><td>8</td></tr>
    <tr class="co"><td>gen1000</td><td>22</td><td>98</td><td>28</td></tr>
  </table>
  <p class="note" style="margin-top:0.15in">Same FM code, nets replaced by all pairs. genN = clustered netlists from experiments/gen.py (seed 3), 2–6-pin nets.</p></div>
  <div class="col" style="justify-content:center">
    <div class="pt"><span class="k">PART40</span>Same cut: the netlist is small and well separated.</div>
    <div class="pt"><span class="k c">WHY IT DIFFERS</span>Edge-cut of a k-pin net = |e<sub>0</sub>|&middot;|e<sub>1</sub>|: cutting a big net costs many edges, so the graph partitioner prefers cutting several small nets — each one a real wire.</div>
  </div>
</div>"""

    S["r5"] = f"""
<div class="kick">03 / Report 5 · 250 to 4000 cells</div>
<h2>At 1000 cells a pass takes <em>23 ms</em> with buckets, 108 ms with a scan.</h2>
<div class="body">
  <div class="col"><table>
    <tr><th>cells</th><th>pins</th><th>buckets</th><th>scan</th></tr>
    {''.join(f'<tr{" class=hl" if n==1000 else ""}><td>{n}</td><td>{p}</td><td>{b:.3f} s</td><td>{s:.3f} s</td></tr>' for (n,b,s),p in zip(SCALING,(1324,2603,5220,10343,20657)))}
  </table><p class="note" style="margin-top:0.12in">One pass, random start, generated netlists (experiments/gen.py, seed 5).</p>
  <p class="mach">{MACHINE}</p></div>
  <div class="col"><div class="fig">{scaling_svg(SCALING, w=560, h=340)}</div>
    <p class="note">Doubling n: buckets &asymp;&times;2 (linear), scan &asymp;&times;4 (quadratic). 4000 cells: 17&times; faster.</p></div>
</div>"""

    S["public"] = f"""
<div class="kick">03 / Results on the public cases</div>
<h2>The reference cut on every public case, each in <em>under 1 s</em>.</h2>
<div class="body">
  <div class="col" style="flex:1.2"><table>
    <tr><th>case</th><th>check / bound</th><th>result</th><th>time</th></tr>
    <tr><td>pass1</td><td>exact match</td><td>CUT 3 ✓</td><td>0.4 s</td></tr>
    <tr><td>pass2</td><td>exact match</td><td>CUT 4 ✓</td><td>0.5 s</td></tr>
    <tr><td>part12</td><td>ref 2, cut &le; 3</td><td>2</td><td>0.4 s</td></tr>
    <tr><td>part40</td><td>ref 5, cut &le; 6</td><td>5</td><td>0.7 s</td></tr>
    <tr><td>part12 draw</td><td>valid SVG</td><td>12/12 names</td><td></td></tr>
    <tr class="hl"><td>grade.py fm</td><td></td><td>50 / 50</td><td></td></tr>
  </table><p class="mach">Wall-clock incl. Python start-up · {MACHINE}</p></div>
  <div class="col" style="justify-content:center">
    <div class="pt"><span class="k c">NOT YET</span>Random starts scale poorly (22 vs 9 for spectral + FM at 1000 cells).</div>
    <div class="pt"><span class="k c">NOT YET</span>Gain update recomputes neighbours, not the per-net critical rules.</div>
    <div class="pt"><span class="k c">UNKNOWN</span>Hidden cases (16, 55, 200 cells) cannot be run locally; a generated 200-cell netlist takes &lt; 1 s.</div>
  </div>
</div>"""

    S["read1"] = f"""
<div class="kick">04 / Reading · move-based methods</div>
<h2>Kernighan–Lin swaps pairs; FM moves <em>single cells</em> on hyperedges.</h2>
<div class="body">
  <div class="col"><div class="pt"><span class="k">KERNIGHAN &amp; LIN 1970</span>Graph bisection. D<sub>v</sub> = external &minus; internal cost. Repeatedly swap the pair (a &isin; A, b &isin; B) with the largest D<sub>a</sub> + D<sub>b</sub> &minus; 2w<sub>ab</sub>, lock both, keep the best prefix. Exact balance; O(n&sup2;) per swap, edges only.</div></div>
  <div class="col"><div class="pt"><span class="k">FIDUCCIA &amp; MATTHEYSES 1982</span>Single-cell moves with a balance tolerance, nets kept whole, gain buckets and per-net critical updates &rarr; O(P) per pass. The method of run.py.</div>
    <div class="pt"><span class="k">SIMULATED ANNEALING (KIRKPATRICK ET AL. 1983)</span>Random single moves; accept a worse move with probability e<sup>g/T</sup>, lower T slowly. General, but needs many moves.</div></div>
</div>"""

    S["read2"] = f"""
<div class="kick">04 / Reading · global methods</div>
<h2>Spectral and multilevel methods see the <em>whole</em> netlist at once.</h2>
<div class="body">
  <div class="col"><div class="pt"><span class="k">SPECTRAL (POTHEN, SIMON &amp; LIOU 1990; HAGEN &amp; KAHNG 1992)</span>Relax the cut to x<sup>T</sup>Lx with L = D &minus; W (clique weights 1/(k&minus;1)). The eigenvector of the 2nd-smallest eigenvalue — the Fiedler vector — orders the cells; split at the median.</div></div>
  <div class="col"><div class="pt"><span class="k">MULTILEVEL: hMETIS (KARYPIS ET AL. 1997), KaHyPar (2016)</span>Coarsen by merging strongly connected cells, partition the small hypergraph, then uncoarsen with FM refinement at every level. State of the art; a Non-goal for run.py.</div></div>
</div>"""

    S["alt1"] = f"""
<div class="kick">04 / Alternatives built · experiments/alternatives.py</div>
<h2>Three alternatives, all scored by the <em>same hypergraph cut</em>.</h2>
<div class="body">
  <div class="col">
    <div class="pt"><span class="k">KL ON THE CLIQUE GRAPH</span>Unit-weight clique expansion, numpy n&times;n matrix of pair gains, passes until no positive prefix.</div>
    <div class="pt"><span class="k">SPECTRAL BISECTION</span>Weighted Laplacian; Fiedler vector by power iteration on cI &minus; L, projecting out the all-ones vector (3000 iterations); median split.</div>
  </div>
  <div class="col">
    <div class="pt"><span class="k">SPECTRAL + FM</span>The spectral split as the start of an FM run.</div>
    <div class="pt"><span class="k">SIMULATED ANNEALING</span>Single-cell moves with FM's bookkeeping; T<sub>0</sub> = 2, &times;0.95 every n moves, 200 moves per cell.</div>
    <div class="pt"><span class="k c">FM VARIANTS</span>Gain buckets vs plain scan; 1 start vs 100 starts.</div>
  </div>
</div>"""

    S["alt2"] = f"""
<div class="kick">04 / How they were run</div>
<h2>Same inputs for every method: <em>part40</em> plus generated netlists up to 1000 cells.</h2>
<div class="body">
  <div class="col">
    <div class="cmd">python experiments/report.py tests/fm/visible/part40.txt</div>
    <div class="pt" style="margin-top:0.15in"><span class="k">INPUTS</span>part40.txt and gen100/200/500/1000 from experiments/gen.py: clusters of ~20 cells, 2–6-pin nets, 12% crossing nets, shuffled names, seed 3.</div>
    <div class="pt"><span class="k">METRIC</span>fm.cut_size on the real nets, balance checked; wall-clock time of the method only.</div>
  </div>
  <div class="col">
    <div class="pt"><span class="k">OUTPUT</span>experiments/results/: summary.md, pass_trace.csv, alternatives.png, pass_scaling.png.</div>
    <div class="pt"><span class="k c">LIMIT</span>KL skipped at 1000 cells (dense matrix too slow). numpy/matplotlib allowed only in experiments/.</div>
    <p class="mach">{MACHINE}</p>
  </div>
</div>"""

    alt_rows = []
    for k, (name, *vals) in enumerate(ALT):
        cls = ' class="hl"' if k == 0 else (' class="co"' if k == 4 else "")
        cells_ = "".join(f"<td style='white-space:nowrap'>{v[0]} · {v[1]:.2f}s</td>" if v else "<td>—</td>" for v in vals)
        alt_rows.append(f"<tr{cls}><td>{esc(name)}</td>{cells_}</tr>")
    S["compare"] = f"""
<div class="kick">04 / Comparison · cut / seconds</div>
<h2>FM leads up to 200 cells; <em>spectral + FM</em> leads from 500.</h2>
<div class="body">
  <div class="col" style="flex:1.9"><table style="font-size:10pt"><tr><th>method</th><th>part40</th><th>gen100</th><th>gen200</th><th>gen500</th><th>gen1000</th></tr>{''.join(alt_rows)}</table>
    <p class="mach">{MACHINE}</p></div>
  <div class="col"><div class="fig">{alt_plot_svg(w=540, h=360)}</div></div>
</div>"""

    S["why_win"] = f"""
<div class="kick">04 / Why the winner wins</div>
<h2>FM is a superb <em>local</em> refiner; large netlists need a good <em>global</em> start.</h2>
<div class="body">
  <div class="col">
    <div class="pt"><span class="k">FM WINS SMALL</span>It optimizes the true cut, and restarts are cheap, so 100 starts sample many local minima.</div>
    <div class="pt"><span class="k c">KL LOSES</span>Wrong objective (clique edges) and O(n&sup2;) per swap.</div>
    <div class="pt"><span class="k c">SPECTRAL ALONE LOSES</span>Right global shape, rough boundary: cut 19–30.</div>
  </div>
  <div class="col">
    <div class="pt"><span class="k">SPECTRAL + FM WINS LARGE</span>The Fiedler order finds the global structure random starts miss; FM cleans the boundary: 9 vs 22 at 1000 cells.</div>
    <div class="pt"><span class="k c">WHERE FM LOSES</span>Random starts get worse as n grows: the space of starts explodes.</div>
    <div class="pt"><span class="k">CONSTRAINT</span>run.py is standard-library only, so the numpy spectral start stays in experiments/.</div>
  </div>
</div>"""

    S["concl"] = f"""
<div class="kick">05 / Conclusions and lessons learned</div>
<h2>Exact rules first, then speed, then quality.</h2>
<div class="body">
  <div class="col">
    <div class="pt"><span class="k">RESULT</span>Exact single pass, gain buckets, multi-pass + multi-start: 50/50 on the public grader, reference cut on part12 and part40.</div>
    <div class="pt"><span class="k">MODEL</span>Keeping nets whole matters: the clique model cut 21% more nets at 1000 cells.</div>
    <div class="pt"><span class="k">SPEED</span>Buckets turn an O(n&sup2;) pass into a near-linear one (17&times; at 4000 cells).</div>
  </div>
  <div class="col">
    <div class="pt"><span class="k c">LESSON</span>Tie rules and "shortest best prefix" decide exact-match tests — write a slow, obviously-correct version first and compare against it.</div>
    <div class="pt"><span class="k c">LESSON</span>The start matters more than more passes: most runs converge in one or two passes.</div>
    <div class="pt"><span class="k c">NEXT</span>A pure-Python spectral or greedy start for run.py; FM's per-net update rules.</div>
  </div>
</div>"""

    S["refs"] = f"""
<div class="kick">References</div>
<h2>Sources</h2>
<ol class="ref" style="margin-top:0.25in">
<li>B. W. Kernighan and S. Lin, “An efficient heuristic procedure for partitioning graphs,” <i>Bell System Technical Journal</i>, 49(2):291–307, 1970.</li>
<li>C. M. Fiduccia and R. M. Mattheyses, “A linear-time heuristic for improving network partitions,” <i>Proc. 19th Design Automation Conference</i>, pp. 175–181, 1982.</li>
<li>A. Pothen, H. D. Simon and K.-P. Liou, “Partitioning sparse matrices with eigenvectors of graphs,” <i>SIAM J. Matrix Anal. Appl.</i>, 11(3):430–452, 1990.</li>
<li>L. Hagen and A. B. Kahng, “New spectral methods for ratio cut partitioning and clustering,” <i>IEEE Trans. CAD</i>, 11(9):1074–1085, 1992.</li>
<li>S. Kirkpatrick, C. D. Gelatt and M. P. Vecchi, “Optimization by simulated annealing,” <i>Science</i>, 220(4598):671–680, 1983.</li>
<li>G. Karypis, R. Aggarwal, V. Kumar and S. Shekhar, “Multilevel hypergraph partitioning: applications in VLSI domain,” <i>Proc. 34th DAC</i>, pp. 526–529, 1997.</li>
<li>S. Schlag et al., “k-way hypergraph partitioning via n-level recursive bisection,” <i>Proc. ALENEX</i>, 2016 (KaHyPar).</li>
<li>CSCE 3304 Project 2 handout, Option 3, and course test cases (pass1, pass2, part12, part40), Fall 2026.</li>
</ol>"""

    # ---------------------------------------------------------- presentation-only slides
    out40 = part40_out or []
    S["p_problem"] = f"""
<div class="kick">The problem</div>
<h2>Split the cells in two; minimize <em>cut nets</em>; each side 40–60%.</h2>
<div class="body">
  <div class="col" style="flex:1.1"><div class="fig">{hypergraph_svg(cells, nets, s0["side"], w=400, h=400)}</div>
    <p class="note">pass1.txt at its .init partition: 8 cells, 7 nets, all 7 cut.</p></div>
  <div class="col" style="justify-content:center">
    <div class="pt"><span class="k">HYPERGRAPH</span>A net joins 2–6 cells and counts <b>once</b> when cut — not once per pair.</div>
    <div class="pt"><span class="k">CUT</span>Nets with cells on both sides = wires crossing the boundary.</div>
    <div class="pt"><span class="k c">BALANCE</span>&lfloor;0.4n&rfloor; &le; |P<sub>0</sub>|, |P<sub>1</sub>| &le; &lceil;0.6n&rceil; (n = 8 &rarr; 3 to 5).</div>
  </div>
</div>"""

    S["p_gain"] = f"""
<div class="kick">FM · gains and their update</div>
<h2>Gain = how much the cut drops if a cell moves.</h2>
<div class="eq" style="margin-top:0.18in">g(v) = <span class="c">FS(v)</span> &minus; <span class="o">TE(v)</span></div>
<div class="body" style="margin-top:0.05in"><div class="fig">{gain_cases_svg()}</div></div>
<p class="note">After a move, only cells sharing a net with the moved cell can change gain (FM's critical-net rules); my code recomputes exactly those.</p>"""

    S["p_buckets"] = S["buckets"].replace("02 / Choosing the next cell", "FM · gain buckets")
    S["p_prefix"] = f"""
<div class="kick">FM · best prefix, many passes, many starts</div>
<h2>Keep moving through bad moves, then keep only the <em>best prefix</em>.</h2>
<div class="body">
  <div class="col" style="flex:1.4"><div class="fig">{trace_svg(trace, w=720, h=360, mark=best_len)}</div>
    <p class="note">pass1.txt: 7 &rarr; 3 after 3 moves; moves 4–8 undone. Output = expected (exact).</p></div>
  <div class="col" style="justify-content:center">
    <div class="pt"><span class="k">LOCK</span>Each cell moves once per pass.</div>
    <div class="pt"><span class="k">PASSES</span>Repeat until a pass gives no improvement.</div>
    <div class="pt"><span class="k c">STARTS</span>100 random balanced starts, keep the best.</div>
  </div>
</div>"""

    S["p_demo"] = f"""
<div class="kick">Demo · part40.txt</div>
<h2>run.py reaches the reference cut <em>5</em> (bound 6) in 0.7 s.</h2>
<div class="body">
  <div class="col" style="flex:1.5">{white_card(part40_svg)}
    <p class="note" style="margin-top:6px">python run.py draw part40.txt part40.out</p></div>
  <div class="col" style="justify-content:space-between">
    <div class="cmd">python run.py part part40.txt</div>
    <pre style="font-size:9.5pt; line-height:1.45; white-space:pre-wrap">{esc(chr(10).join(out40))}</pre>
    <table>
      <tr><th></th><th>cut</th><th>bound</th></tr>
      <tr class="hl"><td>part40</td><td>5</td><td>5 + max(1, &lfloor;0.75&rfloor;) = 6</td></tr>
      <tr><td>part12</td><td>2</td><td>3</td></tr>
    </table>
    <p class="mach">grade.py: 50 / 50 · {MACHINE}</p>
  </div>
</div>"""

    S["p_trace"] = f"""
<div class="kick">Demo · part40.txt · one pass</div>
<h2>One pass: cut 64 &rarr; <em>7</em> after {keep40} of 40 moves.</h2>
<div class="body"><div class="col"><div class="fig">{trace_svg(tr40, w=1000, h=380, mark=keep40, label_every=5)}</div>
  <p class="note">Random balanced start. <span style="color:{CYAN}">Shaded: kept prefix</span>; <span style="color:{CORAL}">coral: moves undone</span>.</p></div></div>"""

    S["p_starts"] = f"""
<div class="kick">Demo · part40.txt · 10 random starts</div>
<h2>Best <em>{f10[0]}</em>, median {med10:g}, worst {f10[-1]} — so run.py takes 100 starts.</h2>
<div class="body" style="align-items:center">
  <div class="col"><div class="stat"><div class="big c">{f10[0]}</div><div class="l">best</div></div></div>
  <div class="col"><div class="stat"><div class="big">{med10:g}</div><div class="l">median</div></div></div>
  <div class="col"><div class="stat"><div class="big o">{f10[-1]}</div><div class="l">worst</div></div></div>
  <div class="col"><div class="stat"><div class="big" style="font-size:44pt">{t10*1000:.0f} ms</div><div class="l">all 10 runs</div></div></div>
</div>
<p class="note">Final cuts: {' '.join(map(str, f10))} (seed 3). Reference 5, bound 6.</p>
<p class="mach">{MACHINE}</p>"""

    S["p_alt"] = f"""
<div class="kick">Alternatives</div>
<h2>FM beats KL and spectral; <em>spectral + FM</em> wins on large netlists.</h2>
<div class="body">
  <div class="col" style="flex:1.4"><table>
    <tr><th>hypergraph cut</th><th>part40</th><th>gen200</th><th>gen500</th><th>gen1000</th></tr>
    <tr class="hl"><td>FM, 100 starts (run.py)</td><td>5</td><td>2</td><td>5</td><td>22</td></tr>
    <tr><td>Kernighan–Lin, clique graph</td><td>5</td><td>8</td><td>32</td><td>—</td></tr>
    <tr><td>Spectral</td><td>30</td><td>25</td><td>19</td><td>25</td></tr>
    <tr class="co"><td>Spectral + FM</td><td>6</td><td>3</td><td>4</td><td>9</td></tr>
  </table></div>
  <div class="col" style="justify-content:center">
    <div class="pt"><span class="k">FM WINS SMALL</span>True hypergraph cut; KL optimizes clique edges.</div>
    <div class="pt"><span class="k c">FM LOSES LARGE</span>Random starts miss the global structure; the Fiedler vector finds it.</div>
  </div>
</div>"""

    S["p_backup"] = """<div class="rule"></div><div class="giant">Q</div>
<div class="n">QUESTIONS</div><div class="t">Thank you.</div>
<div class="sub">Backup slides follow: worked example, data structures, complexity, the report items and the full comparison.</div>"""

    # ---------------------------------------------------------- full deck (outline order)
    full = [
        (None, S["cover"], "cover"),                       # 1 title
        ("01 / Problem", S["why"], ""),                     # 2
        ("01 / Problem", S["problem"], ""),                 # 3
        ("01 / Problem", S["clique"], ""),                  # 4
        ("02 / Solution", S["onepic"], ""),                 # 5
        ("02 / Solution", S["ds"], ""),                     # 6
        ("02 / Solution", S["update"], ""),                 # 7
        ("02 / Solution", S["buckets"], ""),                # 8
        ("02 / Solution", S["pass"], ""),                   # 9
        ("02 / Solution", S["panels"], ""),                 # 9b
        ("02 / Solution", S["many"], ""),                   # 10
        ("02 / Solution", S["complexity"], ""),             # 11
        ("03 / Results", S["r1"], ""),                      # 12
        ("03 / Results", S["r2"], ""),                      # 13
        ("03 / Results", S["r3"], ""),                      # 14
        ("03 / Results", S["r4"], ""),                      # 15
        ("03 / Results", S["r5"], ""),                      # 16
        ("03 / Results", S["public"], ""),                  # 17
        ("04 / Alternatives", S["read1"], ""),              # 18
        ("04 / Alternatives", S["read2"], ""),              # 19
        ("04 / Alternatives", S["alt1"], ""),               # 20
        ("04 / Alternatives", S["alt2"], ""),               # 21
        ("04 / Alternatives", S["compare"], ""),            # 22
        ("04 / Alternatives", S["why_win"], ""),            # 23
        ("05 / Conclusions", S["concl"], ""),               # 24
        ("References", S["refs"], ""),                      # 25
    ]
    talk = [
        (None, S["cover"], "cover"),
        ("1 min · Problem", S["p_problem"], ""),
        ("3 min · FM", S["p_gain"], ""),
        ("3 min · FM", S["p_buckets"], ""),
        ("3 min · FM", S["p_prefix"], ""),
        ("3 min · Demo", S["p_demo"], ""),
        ("3 min · Demo", S["p_trace"], ""),
        ("3 min · Demo", S["p_starts"], ""),
        ("1 min · Alternatives", S["p_alt"], ""),
        ("Questions", S["p_backup"], "div"),
        ("Backup", S["panels"], ""),
        ("Backup", S["update"], ""),
        ("Backup", S["clique"], ""),
        ("Backup", S["r4"], ""),
        ("Backup", S["r5"], ""),
        ("Backup", S["compare"], ""),
    ]
    with open(os.path.join(HERE, "slides.html"), "w", encoding="utf-8") as fh:
        fh.write(page("Hypergraph Bipartitioning — Full Deck", full))
    with open(os.path.join(HERE, "presentation.html"), "w", encoding="utf-8") as fh:
        fh.write(page("Hypergraph Bipartitioning — Presentation", talk))
    print("full deck:", len(full), "slides; presentation:", len(talk), "slides (9 main + backups)")


if __name__ == "__main__":
    build(sys.argv[1])
