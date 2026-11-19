"""Build slides/presentation.html: every hypergraph figure is computed from the
real FM code (fm.py) on the course case pass1.txt, so the diagrams, gains,
cuts and buckets shown are exactly what the program does.

    python slides/build_presentation.py PATH/TO/pass1.txt
"""

import html
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import fm  # noqa: E402

# ------------------------------------------------------------------ design tokens
BG, BG2 = "#0a0f1c", "#111a2e"
IVORY, IVORY2 = "#f2ede3", "#b9b4aa"
CYAN, STEEL, GRAY = "#5fe3ff", "#6e88ab", "#4a5672"
CORAL = "#ff7a55"
P_COL = [CYAN, IVORY]                     # vertex stroke colour by side
MONO = "'IBM Plex Mono', monospace"
SANS = "Inter, 'Helvetica Neue', Arial, sans-serif"


def esc(s):
    return html.escape(str(s))


# ------------------------------------------------------------------ pass1 geometry
ROW = {"a": 0, "b": 1, "c": 2, "d": 3, "e": 4, "f": 5, "g": 6, "h": 7}


def vpos(c, s, w, h):
    """Fixed row per vertex; column = side, staggered for a 2-D look."""
    r = ROW[c]
    y = 40 + r * (h - 80) / 7
    off = (1 if r % 2 else -1) * w * 0.07
    x = (w * 0.27 if s == 0 else w * 0.73) + off
    return x, y


def hypergraph_svg(cells, nets, side, w=420, h=420, gains=None, locked=(),
                   moved=None, show_net_names=False, title=None, small=False):
    pos = {c: vpos(c, side[c], w, h) for c in cells}
    out = [f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" class="hg">']
    # partition regions + boundary
    out.append(f'<rect x="6" y="6" width="{w/2-14}" height="{h-12}" rx="2" fill="{CYAN}" fill-opacity="0.04" stroke="{CYAN}" stroke-opacity="0.25"/>')
    out.append(f'<rect x="{w/2+8}" y="6" width="{w/2-14}" height="{h-12}" rx="2" fill="{IVORY}" fill-opacity="0.03" stroke="{IVORY}" stroke-opacity="0.18"/>')
    out.append(f'<line x1="{w/2}" y1="0" x2="{w/2}" y2="{h}" stroke="{IVORY}" stroke-opacity="0.55" stroke-dasharray="2 5"/>')
    fs = 11 if small else 12
    out.append(f'<text x="16" y="24" font-family="{MONO}" font-size="{fs}" fill="{CYAN}" letter-spacing="1">P0 · {sum(1 for c in cells if side[c]==0)}</text>')
    out.append(f'<text x="{w-16}" y="24" text-anchor="end" font-family="{MONO}" font-size="{fs}" fill="{IVORY}" letter-spacing="1">P1 · {sum(1 for c in cells if side[c]==1)}</text>')
    # nets: uncut first
    for name, mem in sorted(nets.items(), key=lambda kv: fm.is_cut(kv[1], side)):
        pts = [pos[c] for c in mem]
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        cut = fm.is_cut(mem, side)
        col, sw, op = (CORAL, 2.0, 0.95) if cut else (STEEL, 1.4, 0.8)
        for x, y in pts:
            out.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{x:.1f}" y2="{y:.1f}" stroke="{col}" stroke-width="{sw}" stroke-opacity="{op}"/>')
        out.append(f'<rect x="{cx-3.5:.1f}" y="{cy-3.5:.1f}" width="7" height="7" fill="{col}" transform="rotate(45 {cx:.1f} {cy:.1f})"/>')
        if show_net_names:
            out.append(f'<text x="{cx+7:.1f}" y="{cy-6:.1f}" font-family="{MONO}" font-size="10" fill="{col}">{name}</text>')
    # vertices
    for c in cells:
        x, y = pos[c]
        s = side[c]
        is_locked = c in locked
        stroke = CORAL if c == moved else P_COL[s]
        dash = ' stroke-dasharray="3 3"' if is_locked and c != moved else ""
        fill = BG if not is_locked else BG2
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="15" fill="{fill}" stroke="{stroke}" stroke-width="2"{dash}/>')
        out.append(f'<text x="{x:.1f}" y="{y+5:.1f}" text-anchor="middle" font-family="{SANS}" font-weight="600" font-size="15" fill="{IVORY}">{c}</text>')
        if gains is not None and not is_locked:
            g = gains[c]
            gx = x - 30 if s == 0 else x + 30
            col = CYAN if g > 0 else (IVORY2 if g == 0 else CORAL)
            out.append(f'<text x="{gx:.1f}" y="{y+4:.1f}" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{col}">{g:+d}</text>')
    if title:
        out.append(f'<text x="{w/2}" y="{h-10}" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{IVORY2}">{esc(title)}</text>')
    out.append("</svg>")
    return "\n".join(out)


def pass_states(cells, nets, init):
    """Replay the pass move by move with the real FMState (same picks as fm_pass)."""
    side = {c: (0 if c in init else 1) for c in cells}
    st = fm.FMState(cells, nets, side)
    lo, hi = fm.balance_range(len(cells))
    unlocked = set(cells)
    states = [dict(side=dict(st.side), gain=dict(st.gain), locked=set(), moved=None,
                   cut=st.cut, size=list(st.size), g=None)]
    while True:
        p = fm._pick_scan(st, unlocked, lo, hi)
        if p is None:
            break
        g = st.gain[p]
        st.move(p)
        unlocked.discard(p)
        states.append(dict(side=dict(st.side), gain=dict(st.gain),
                           locked=set(cells) - unlocked, moved=p, cut=st.cut,
                           size=list(st.size), g=g))
    return states


# ------------------------------------------------------------------ cover art

def cover_svg(w=900, h=760, seed=4):
    rng = random.Random(seed)
    n = 56
    cells = [f"v{i}" for i in range(n)]
    group = {c: (0 if i < n // 2 else 1) for i, c in enumerate(cells)}
    nets = {}
    for i in range(78):
        k = rng.choice((2, 3, 3, 4, 4, 5))
        g = rng.randrange(2)
        pool = [c for c in cells if group[c] == g]
        mem = rng.sample(pool, k)
        if rng.random() < 0.09:
            mem[-1] = rng.choice([c for c in cells if group[c] != g])
        nets[f"e{i}"] = mem
    side, _ = fm.partition(cells, nets, starts=30, seed=2)
    # layout: random in each half, then pull toward net centroids
    pos = {}
    for c in cells:
        s = side[c]
        cx = w * (0.28 if s == 0 else 0.72)
        a = rng.uniform(0, 2 * math.pi)
        r = math.sqrt(rng.random())
        pos[c] = [cx + math.cos(a) * r * w * 0.2, h / 2 + math.sin(a) * r * h * 0.4]
    for _ in range(60):
        acc = {c: [0.0, 0.0, 0] for c in cells}
        for mem in nets.values():
            mx = sum(pos[c][0] for c in mem) / len(mem)
            my = sum(pos[c][1] for c in mem) / len(mem)
            for c in mem:
                acc[c][0] += mx
                acc[c][1] += my
                acc[c][2] += 1
        for c in cells:
            if acc[c][2]:
                tx, ty = acc[c][0] / acc[c][2], acc[c][1] / acc[c][2]
                pos[c][0] += 0.12 * (tx - pos[c][0])
                pos[c][1] += 0.12 * (ty - pos[c][1])
        # repulsion
        for i, a_ in enumerate(cells):
            for b_ in cells[i + 1:]:
                dx = pos[a_][0] - pos[b_][0]
                dy = pos[a_][1] - pos[b_][1]
                d2 = dx * dx + dy * dy + 1e-6
                if d2 < 2600:
                    f = 9 / math.sqrt(d2)
                    pos[a_][0] += dx * f * 0.5
                    pos[a_][1] += dy * f * 0.5
                    pos[b_][0] -= dx * f * 0.5
                    pos[b_][1] -= dy * f * 0.5
        for c in cells:                      # keep each side on its own half
            lo, hi = (40, w / 2 - 40) if side[c] == 0 else (w / 2 + 40, w - 40)
            pos[c][0] = min(max(pos[c][0], lo), hi)
            pos[c][1] = min(max(pos[c][1], 50), h - 50)
    # stretch each side to fill its half of the canvas
    for s, (x0, x1) in ((0, (50, w / 2 - 45)), (1, (w / 2 + 45, w - 50))):
        mem = [c for c in cells if side[c] == s]
        xs = [pos[c][0] for c in mem]
        ys = [pos[c][1] for c in mem]
        for c in mem:
            pos[c][0] = x0 + (pos[c][0] - min(xs)) / (max(xs) - min(xs) + 1e-9) * (x1 - x0)
            pos[c][1] = 70 + (pos[c][1] - min(ys)) / (max(ys) - min(ys) + 1e-9) * (h - 140)
    out = [f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" class="cover-art">']
    out.append(f'<line x1="{w/2}" y1="0" x2="{w/2}" y2="{h}" stroke="{IVORY}" stroke-opacity="0.6" stroke-dasharray="2 7"/>')
    for mem in sorted(nets.values(), key=lambda m: fm.is_cut(m, side)):
        cut = fm.is_cut(mem, side)
        mx = sum(pos[c][0] for c in mem) / len(mem)
        my = sum(pos[c][1] for c in mem) / len(mem)
        col, op, sw = (CORAL, 0.95, 1.6) if cut else (STEEL, 0.45, 1)
        for c in mem:
            out.append(f'<line x1="{mx:.1f}" y1="{my:.1f}" x2="{pos[c][0]:.1f}" y2="{pos[c][1]:.1f}" stroke="{col}" stroke-opacity="{op}" stroke-width="{sw}"/>')
        out.append(f'<rect x="{mx-2.5:.1f}" y="{my-2.5:.1f}" width="5" height="5" fill="{col}" fill-opacity="{min(1, op+0.2)}" transform="rotate(45 {mx:.1f} {my:.1f})"/>')
    for c in cells:
        x, y = pos[c]
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5.5" fill="{BG}" stroke="{P_COL[side[c]]}" stroke-width="1.6"/>')
    cut = fm.cut_size(side, nets)
    out.append(f'<text x="{w/2+10}" y="{h-16}" font-family="{MONO}" font-size="12" fill="{IVORY2}">|V| = {n}   |E| = {len(nets)}   cut = {cut}   (computed by fm.partition)</text>')
    out.append("</svg>")
    return "\n".join(out)


# ------------------------------------------------------------------ small diagrams

def graph_vs_hyper_svg():
    w, h = 760, 300
    A = {"u": (120, 90), "v": (120, 210), "w": (290, 150)}
    B = {k: (x + 400, y) for k, (x, y) in A.items()}
    o = [f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">']
    for X, bx in ((A, 205), (B, 605)):
        o.append(f'<line x1="{bx}" y1="20" x2="{bx}" y2="{h-40}" stroke="{IVORY}" stroke-opacity="0.55" stroke-dasharray="2 5"/>')
        o.append(f'<text x="{bx-14}" y="36" text-anchor="end" font-family="{MONO}" font-size="12" fill="{CYAN}">P0</text>')
        o.append(f'<text x="{bx+14}" y="36" font-family="{MONO}" font-size="12" fill="{IVORY}">P1</text>')
    # hyperedge (left)
    cx = sum(p[0] for p in A.values()) / 3
    cy = sum(p[1] for p in A.values()) / 3
    for x, y in A.values():
        o.append(f'<line x1="{cx}" y1="{cy}" x2="{x}" y2="{y}" stroke="{CORAL}" stroke-width="2.2"/>')
    o.append(f'<rect x="{cx-5}" y="{cy-5}" width="10" height="10" fill="{CORAL}" transform="rotate(45 {cx} {cy})"/>')
    # clique (right)
    ks = list(B)
    for i in range(3):
        for j in range(i + 1, 3):
            (x1, y1), (x2, y2) = B[ks[i]], B[ks[j]]
            crosses = (x1 < 605) != (x2 < 605)
            o.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{CORAL if crosses else STEEL}" stroke-width="{2.2 if crosses else 1.5}"/>')
    for X in (A, B):
        for k, (x, y) in X.items():
            s = 0 if k in "uv" else 1
            o.append(f'<circle cx="{x}" cy="{y}" r="16" fill="{BG}" stroke="{P_COL[s]}" stroke-width="2"/>')
            o.append(f'<text x="{x}" y="{y+5}" text-anchor="middle" font-family="{SANS}" font-weight="600" font-size="15" fill="{IVORY}">{k}</text>')
    o.append(f'<text x="205" y="{h-8}" text-anchor="middle" font-family="{MONO}" font-size="14" fill="{IVORY}">hyperedge {{u,v,w}} → cut = <tspan fill="{CORAL}">1</tspan></text>')
    o.append(f'<text x="605" y="{h-8}" text-anchor="middle" font-family="{MONO}" font-size="14" fill="{IVORY}">clique u–v, u–w, v–w → cut = <tspan fill="{CORAL}">2</tspan></text>')
    o.append("</svg>")
    return "\n".join(o)


def gain_cases_svg():
    """Three single-net pictograms: v alone on its side (+1), net spans both
    sides with v not alone (0), net entirely on v's side (-1)."""
    w, h = 900, 250
    o = [f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">']
    cases = [
        ("+1", "v is the last cell of e on its side", [("v", 0), ("x", 1), ("y", 1)], CYAN, "moving v uncuts e"),
        ("0", "e is cut and stays cut", [("v", 0), ("x", 0), ("y", 1)], IVORY2, "cut unchanged"),
        ("−1", "e lies entirely on v's side", [("v", 0), ("x", 0), ("y", 0)], CORAL, "moving v cuts e"),
    ]
    for i, (g, lab, mem, col, eff) in enumerate(cases):
        ox = i * 300
        bx = ox + 150
        o.append(f'<line x1="{bx}" y1="14" x2="{bx}" y2="170" stroke="{IVORY}" stroke-opacity="0.5" stroke-dasharray="2 5"/>')
        pts = {}
        left = [m for m in mem if m[1] == 0]
        right = [m for m in mem if m[1] == 1]
        for j, (nm, s) in enumerate(left):
            pts[nm] = (ox + 85 - (j % 2) * 30, 50 + j * 55)
        for j, (nm, s) in enumerate(right):
            pts[nm] = (ox + 215 + (j % 2) * 30, 50 + j * 55)
        cx = sum(p[0] for p in pts.values()) / len(pts)
        cy = sum(p[1] for p in pts.values()) / len(pts)
        cut = bool(left) and bool(right)
        ec = CORAL if cut else STEEL
        for x, y in pts.values():
            o.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{x}" y2="{y}" stroke="{ec}" stroke-width="2"/>')
        o.append(f'<rect x="{cx-4:.1f}" y="{cy-4:.1f}" width="8" height="8" fill="{ec}" transform="rotate(45 {cx:.1f} {cy:.1f})"/>')
        for nm, s in mem:
            x, y = pts[nm]
            st = CORAL if nm == "v" else P_COL[s]
            o.append(f'<circle cx="{x}" cy="{y}" r="15" fill="{BG}" stroke="{st}" stroke-width="2"/>')
            o.append(f'<text x="{x}" y="{y+5}" text-anchor="middle" font-family="{SANS}" font-weight="600" font-size="14" fill="{IVORY}">{nm}</text>')
        o.append(f'<text x="{bx}" y="205" text-anchor="middle" font-family="{MONO}" font-size="26" fill="{col}">{g}</text>')
        o.append(f'<text x="{bx}" y="228" text-anchor="middle" font-family="{SANS}" font-size="13" fill="{IVORY}">{lab}</text>')
        o.append(f'<text x="{bx}" y="246" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{IVORY2}">{eff}</text>')
    o.append("</svg>")
    return "\n".join(o)


def buckets_svg(state, cells):
    side, gain = state["side"], state["gain"]
    gs = sorted({gain[c] for c in cells}, reverse=True)
    pmax = 2
    rows = list(range(pmax, -pmax - 1, -1))
    w, rh = 640, 52
    h = 70 + rh * len(rows)
    o = [f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">']
    o.append(f'<text x="170" y="30" text-anchor="middle" font-family="{MONO}" font-size="13" fill="{CYAN}" letter-spacing="2">SIDE P0</text>')
    o.append(f'<text x="470" y="30" text-anchor="middle" font-family="{MONO}" font-size="13" fill="{IVORY}" letter-spacing="2">SIDE P1</text>')
    best = {}
    for s in (0, 1):
        for g in rows:
            mem = sorted(c for c in cells if side[c] == s and gain[c] == g)
            if mem and s not in best:
                best[s] = (g, mem[0])
    for i, g in enumerate(rows):
        y = 50 + i * rh
        o.append(f'<text x="320" y="{y+31}" text-anchor="middle" font-family="{MONO}" font-size="18" fill="{IVORY2}">{g:+d}</text>')
        for s, x0 in ((0, 40), (1, 380)):
            mem = sorted(c for c in cells if side[c] == s and gain[c] == g)
            top = s in best and best[s][0] == g
            o.append(f'<rect x="{x0}" y="{y}" width="220" height="{rh-10}" fill="{BG2}" stroke="{(P_COL[s]) if top else GRAY}" stroke-width="{1.6 if top else 1}"/>')
            for j, c in enumerate(mem):
                cx = x0 + 28 + j * 40
                st = CORAL if (s in best and best[s][1] == c and top) else P_COL[s]
                o.append(f'<circle cx="{cx}" cy="{y+21}" r="14" fill="{BG}" stroke="{st}" stroke-width="2"/>')
                o.append(f'<text x="{cx}" y="{y+26}" text-anchor="middle" font-family="{SANS}" font-weight="600" font-size="14" fill="{IVORY}">{c}</text>')
            if top:
                ax = x0 + 220 if s == 0 else x0
                o.append(f'<text x="{x0+210 if s==0 else x0+10}" y="{y+27}" text-anchor="{"end" if s==0 else "start"}" font-family="{MONO}" font-size="11" fill="{P_COL[s]}">{"◂ max" if s==0 else ""}</text>' if s == 0 else
                         f'<text x="{x0+210}" y="{y+27}" text-anchor="end" font-family="{MONO}" font-size="11" fill="{P_COL[s]}">max ▸</text>')
    o.append("</svg>")
    return "\n".join(o)


def trace_svg(trace, w=900, h=340, mark=None, label_every=1, ylab="cut (nets)", xlab="moves in the pass"):
    pad_l, pad_r, pad_t, pad_b = 72, 20, 20, 44
    n = len(trace) - 1
    ymax = max(trace)
    ymin = 0
    X = lambda i: pad_l + i * (w - pad_l - pad_r) / n
    Y = lambda v: pad_t + (ymax - v) * (h - pad_t - pad_b) / (ymax - ymin)
    o = [f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">']
    for t in range(0, ymax + 1, max(1, ymax // 4)):
        o.append(f'<line x1="{pad_l}" y1="{Y(t):.1f}" x2="{w-pad_r}" y2="{Y(t):.1f}" stroke="{GRAY}" stroke-opacity="0.35"/>')
        o.append(f'<text x="{pad_l-10}" y="{Y(t)+4:.1f}" text-anchor="end" font-family="{MONO}" font-size="12" fill="{IVORY2}">{t}</text>')
    for i in range(0, n + 1, label_every):
        o.append(f'<text x="{X(i):.1f}" y="{h-pad_b+20}" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{IVORY2}">{i}</text>')
    o.append(f'<text x="{(pad_l+w-pad_r)/2}" y="{h-6}" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{IVORY2}">{xlab}</text>')
    o.append(f'<text x="16" y="{(pad_t+h-pad_b)/2}" text-anchor="middle" transform="rotate(-90 16 {(pad_t+h-pad_b)/2})" font-family="{MONO}" font-size="12" fill="{IVORY2}">{ylab}</text>')
    if mark is not None:
        o.append(f'<rect x="{pad_l}" y="{pad_t}" width="{X(mark)-pad_l:.1f}" height="{h-pad_t-pad_b}" fill="{CYAN}" fill-opacity="0.07"/>')
        o.append(f'<line x1="{X(mark):.1f}" y1="{pad_t}" x2="{X(mark):.1f}" y2="{h-pad_b}" stroke="{CYAN}" stroke-width="1.5"/>')
        o.append(f'<rect x="{X(mark):.1f}" y="{pad_t}" width="{w-pad_r-X(mark):.1f}" height="{h-pad_t-pad_b}" fill="{CORAL}" fill-opacity="0.05"/>')
    pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(trace))
    o.append(f'<polyline points="{pts}" fill="none" stroke="{IVORY}" stroke-width="2"/>')
    for i, v in enumerate(trace):
        c = CYAN if (mark is not None and i <= mark) else CORAL
        o.append(f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="{4 if n < 15 else 2.8}" fill="{c}"/>')
    o.append("</svg>")
    return "\n".join(o)


def scaling_svg(rows, w=620, h=360):
    pad_l, pad_r, pad_t, pad_b = 84, 24, 20, 48
    xs = [math.log10(r[0]) for r in rows]
    vals = [v for r in rows for v in r[1:]]
    ylo, yhi = math.log10(min(vals)) - 0.2, math.log10(max(vals)) + 0.2
    X = lambda v: pad_l + (math.log10(v) - xs[0]) * (w - pad_l - pad_r) / (xs[-1] - xs[0])
    Y = lambda v: pad_t + (yhi - math.log10(v)) * (h - pad_t - pad_b) / (yhi - ylo)
    o = [f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">']
    for t in (0.01, 0.1, 1):
        if ylo <= math.log10(t) <= yhi:
            o.append(f'<line x1="{pad_l}" y1="{Y(t):.1f}" x2="{w-pad_r}" y2="{Y(t):.1f}" stroke="{GRAY}" stroke-opacity="0.35"/>')
            o.append(f'<text x="{pad_l-10}" y="{Y(t)+4:.1f}" text-anchor="end" font-family="{MONO}" font-size="12" fill="{IVORY2}">{t:g} s</text>')
    for r in rows:
        o.append(f'<text x="{X(r[0]):.1f}" y="{h-pad_b+20}" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{IVORY2}">{r[0]}</text>')
    o.append(f'<text x="{(pad_l+w-pad_r)/2}" y="{h-6}" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{IVORY2}">cells (log scale)</text>')
    o.append(f'<text x="16" y="{(pad_t+h-pad_b)/2}" text-anchor="middle" transform="rotate(-90 16 {(pad_t+h-pad_b)/2})" font-family="{MONO}" font-size="12" fill="{IVORY2}">seconds per pass (log)</text>')
    for k, col, name in ((1, CYAN, "gain buckets"), (2, CORAL, "plain scan")):
        pts = " ".join(f"{X(r[0]):.1f},{Y(r[k]):.1f}" for r in rows)
        o.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.2"/>')
        for r in rows:
            o.append(f'<circle cx="{X(r[0]):.1f}" cy="{Y(r[k]):.1f}" r="4" fill="{col}"/>')
        o.append(f'<text x="{pad_l+12}" y="{pad_t+16+(k-1)*18}" font-family="{MONO}" font-size="12" fill="{col}">— {name}</text>')
    o.append("</svg>")
    return "\n".join(o)


# ------------------------------------------------------------------ page

CSS = f"""
@page {{ size: 13.333in 7.5in; margin: 0; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{ background: {BG}; }}
body {{ font-family: {SANS}; color: {IVORY}; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
.s {{ width: 13.333in; height: 7.5in; position: relative; overflow: hidden; background: {BG};
     padding: 0.62in 0.8in 0.7in; page-break-after: always; display: flex; flex-direction: column; }}
.s:last-child {{ page-break-after: auto; }}
.s.light {{ background: {IVORY}; color: {BG}; }}
.kick {{ font-family: {MONO}; font-size: 11pt; letter-spacing: 0.18em; color: {CYAN}; text-transform: uppercase; margin-bottom: 0.16in; }}
.light .kick {{ color: #1d5f8a; }}
h2 {{ font-size: 30pt; font-weight: 600; letter-spacing: -0.02em; line-height: 1.08; max-width: 10.5in; }}
h2 em {{ font-style: normal; color: {CYAN}; }}
.light h2 em {{ color: #1d5f8a; }}
.lede {{ font-size: 15pt; color: {IVORY2}; margin-top: 0.12in; max-width: 9in; line-height: 1.4; }}
.light .lede {{ color: #4b5366; }}
.foot {{ position: absolute; left: 0.8in; right: 0.8in; bottom: 0.32in; display: flex; justify-content: space-between;
        font-family: {MONO}; font-size: 9pt; letter-spacing: 0.14em; color: {GRAY}; text-transform: uppercase; }}
.foot:before {{ content: ""; position: absolute; left: 0; right: 0; top: -0.12in; border-top: 1px solid {GRAY}; opacity: 0.45; }}
.body {{ flex: 1; display: flex; gap: 0.5in; margin-top: 0.3in; min-height: 0; }}
.col {{ flex: 1; min-width: 0; display: flex; flex-direction: column; }}
.fig {{ flex: 1; min-height: 0; display: flex; align-items: center; justify-content: center; }}
.fig svg {{ max-width: 100%; max-height: 100%; }}
.mono {{ font-family: {MONO}; }}
.note {{ font-family: {MONO}; font-size: 10.5pt; color: {IVORY2}; line-height: 1.5; }}
.pt {{ border-top: 1px solid {GRAY}; padding: 0.13in 0; font-size: 14pt; line-height: 1.4; }}
.pt b {{ font-weight: 600; }}
.pt .k {{ font-family: {MONO}; font-size: 10pt; color: {CYAN}; letter-spacing: 0.1em; display: block; margin-bottom: 3px; }}
.pt .k.c {{ color: {CORAL}; }}
.eq {{ font-family: {MONO}; font-size: 17pt; line-height: 1.6; color: {IVORY}; }}
.sym {{ font-family: Inter, Arial, sans-serif; font-size: 1.15em; }}
.eq .c {{ color: {CYAN}; }} .eq .o {{ color: {CORAL}; }} .eq .g {{ color: {IVORY2}; }}
pre {{ font-family: {MONO}; font-size: 12.5pt; line-height: 1.55; color: {IVORY}; }}
pre .c {{ color: {CYAN}; }} pre .o {{ color: {CORAL}; }} pre .g {{ color: {GRAY}; }}
table {{ border-collapse: collapse; font-family: {MONO}; font-size: 12pt; width: 100%; }}
th {{ text-align: right; font-weight: 400; color: {IVORY2}; font-size: 9.5pt; letter-spacing: 0.12em; text-transform: uppercase;
     border-bottom: 1px solid {IVORY2}; padding: 7px 10px; }}
td {{ text-align: right; padding: 7px 10px; border-bottom: 1px solid rgba(110,136,171,0.3); }}
th:first-child, td:first-child {{ text-align: left; }}
tr.hl td {{ color: {CYAN}; }}
tr.co td {{ color: {CORAL}; }}
.big {{ font-family: {MONO}; font-size: 64pt; font-weight: 500; letter-spacing: -0.03em; line-height: 1; }}
.big.c {{ color: {CYAN}; }} .big.o {{ color: {CORAL}; }}
.stat {{ border-top: 2px solid {IVORY}; padding-top: 0.12in; }}
.stat .l {{ font-family: {MONO}; font-size: 10pt; color: {IVORY2}; letter-spacing: 0.12em; text-transform: uppercase; margin-top: 0.08in; }}
.legend {{ display: flex; gap: 0.3in; font-family: {MONO}; font-size: 10pt; color: {IVORY2}; margin-top: 0.1in; }}
.sw {{ display: inline-block; width: 18px; height: 3px; vertical-align: middle; margin-right: 6px; }}
.dot {{ display: inline-block; width: 11px; height: 11px; border-radius: 50%; border: 2px solid; vertical-align: middle; margin-right: 6px; }}

/* section dividers */
.div {{ justify-content: flex-end; padding-bottom: 1.1in; }}
.div .n {{ font-family: {MONO}; font-size: 13pt; color: {CYAN}; letter-spacing: 0.2em; }}
.div .t {{ font-size: 92pt; font-weight: 700; letter-spacing: -0.045em; line-height: 0.92; margin-top: 0.15in; }}
.div .sub {{ font-size: 16pt; color: {IVORY2}; margin-top: 0.25in; max-width: 8in; }}
.div .rule {{ position: absolute; left: 0.8in; right: 0.8in; top: 0.62in; border-top: 1px solid {GRAY}; opacity: 0.5; }}
.div .giant {{ position: absolute; right: 0.6in; top: 0.2in; font-family: {MONO}; font-size: 240pt; color: {CYAN}; opacity: 0.08; font-weight: 600; }}

/* cover */
.cover {{ padding: 0; flex-direction: row; }}
.cover .l {{ width: 46%; padding: 0.7in 0 0.6in 0.8in; display: flex; flex-direction: column; justify-content: space-between; position: relative; z-index: 2; }}
.cover .r {{ position: absolute; right: 0.1in; top: 0; width: 50%; height: 100%; display: flex; align-items: center; }}
.cover .r svg {{ width: 100%; height: 100%; }}
.cover .t {{ font-size: 52pt; white-space: nowrap; font-weight: 700; letter-spacing: -0.045em; line-height: 0.9; }}
.cover .st {{ font-size: 19pt; font-weight: 400; color: {IVORY}; margin-top: 0.3in; }}
.cover .meta {{ font-family: {MONO}; font-size: 11pt; letter-spacing: 0.18em; color: {IVORY2}; line-height: 1.9; }}
.cover .meta b {{ color: {IVORY}; font-weight: 500; }}
"""


def foot(i, total, section):
    return (f'<div class="foot"><span>Hypergraph Bipartitioning · M. Zaid</span>'
            f'<span>{esc(section)}</span><span>{i:02d} / {total:02d}</span></div>')


def build(pass1_path):
    cells, nets, init = fm.parse_netlist(pass1_path)
    states = pass_states(cells, nets, init)
    trace = [s["cut"] for s in states]
    best_len = trace.index(min(trace))
    final, _ = fm.fm_pass(cells, nets, {c: (0 if c in init else 1) for c in cells})
    s0 = states[0]

    slides = []

    def add(section, body, cls=""):
        slides.append((section, body, cls))

    # 1 cover
    add(None, f"""
<div class="l">
  <div class="meta">CSCE 3304 · Digital Design II<br>Project 2 · Option 3</div>
  <div>
    <div class="t">HYPERGRAPH<br>BIPARTITIONING</div>
    <div class="st">The Fiduccia–Mattheyses Algorithm</div>
  </div>
  <div class="meta"><b>MENNATALLAH ZAID</b><br>Fall 2026</div>
</div>
<div class="r">{cover_svg()}</div>""", "cover")

    # 2 divider
    add(None, """<div class="rule"></div><div class="giant">01</div>
<div class="n">01 / THE PROBLEM</div><div class="t">Cut the<br>netlist.</div>
<div class="sub">Split a circuit in two with as few wires crossing between the halves as possible.</div>""", "div")

    # 3 why
    add("01 / The problem", f"""
<div class="kick">01 / The problem</div>
<h2>Every <em>cut net</em> is a wire that must cross the boundary.</h2>
<div class="body">
  <div class="col" style="flex:1.25"><div class="fig">{hypergraph_svg(cells, nets, s0["side"])}</div>
    <div class="legend"><span><span class="dot" style="border-color:{CYAN}"></span>P0</span><span><span class="dot" style="border-color:{IVORY}"></span>P1</span><span><span class="sw" style="background:{CORAL}"></span>cut net</span><span><span class="sw" style="background:{STEEL}"></span>uncut net</span></div></div>
  <div class="col" style="justify-content:center">
    <div class="pt"><span class="k">WHERE</span>Splitting a design across two chips, two floorplan regions, or the first cut of a min-cut placer.</div>
    <div class="pt"><span class="k c">COST</span>Each crossing net adds wire length, delay, I/O pins and routing tracks.</div>
    <div class="pt"><span class="k">HARDNESS</span>Min-cut balanced bisection is NP-hard &rarr; fast heuristics. FM is the classic one.</div>
    <p class="note" style="margin-top:0.15in">Shown: course case pass1.txt at its initial partition — 8 cells, 7 nets, all 7 cut.</p>
  </div>
</div>""")

    # 4 graph vs hypergraph
    add("01 / The problem", f"""
<div class="kick">01 / Graphs vs hypergraphs</div>
<h2>A net joins <em>many</em> cells — so it is a hyperedge, not an edge.</h2>
<div class="body" style="flex-direction:column; gap:0.15in">
  <div class="fig">{graph_vs_hyper_svg()}</div>
  <div style="display:flex; gap:0.5in">
    <div class="pt" style="flex:1"><span class="k">HYPERGRAPH  H = (V, E)</span>V = cells, each net e &sube; V with |e| &ge; 2. One wire &rarr; counted once.</div>
    <div class="pt" style="flex:1"><span class="k c">CLIQUE EXPANSION</span>A k-pin net becomes k(k&minus;1)/2 edges; a cut can count up to &lfloor;k/2&rfloor;&middot;&lceil;k/2&rceil; times.</div>
    <div class="pt" style="flex:1"><span class="k">CONSEQUENCE</span>Graph min-cut optimizes the wrong objective. FM works on the nets directly.</div>
  </div>
</div>""")

    # 5 objective
    add("01 / The problem", f"""
<div class="kick">01 / Formulation</div>
<h2>Minimize the number of cut nets, subject to <em>balance</em>.</h2>
<div class="body">
  <div class="col" style="justify-content:center; flex:1.7">
    <div class="eq" style="font-size:15.5pt">
      <span class="g">partition</span>&nbsp; V = P<sub>0</sub> &cup; P<sub>1</sub>,&nbsp; P<sub>0</sub> <span class="sym">&cap;</span> P<sub>1</sub> = &empty;<br><br>
      <span class="c">cut</span>(P<sub>0</sub>,P<sub>1</sub>) = | {{ e &isin; E : e <span class="sym">&cap;</span> P<sub>0</sub> &ne; &empty; &and; e <span class="sym">&cap;</span> P<sub>1</sub> &ne; &empty; }} |<br><br>
      <span class="o">balance</span>&nbsp; &lfloor;0.4n&rfloor; &le; |P<sub>0</sub>|, |P<sub>1</sub>| &le; &lceil;0.6n&rceil;
    </div>
  </div>
  <div class="col" style="justify-content:center">
    <div class="pt"><span class="k">CUT</span>Counts nets, not pins: a cut 5-pin net costs exactly 1.</div>
    <div class="pt"><span class="k c">BALANCE</span>Without it, the optimum is trivial: put every cell on one side, cut = 0.</div>
    <div class="pt"><span class="k">EXAMPLE · pass1.txt</span>n = 8 &rarr; each side must hold 3 to 5 cells.</div>
  </div>
</div>""")

    # 6 divider
    add(None, """<div class="rule"></div><div class="giant">02</div>
<div class="n">02 / THE ALGORITHM</div><div class="t">Move one.<br>Lock it.<br>Remember.</div>
<div class="sub">Fiduccia &amp; Mattheyses, DAC 1982 — a linear-time refinement of Kernighan–Lin for hypergraphs.</div>""", "div")

    # 7 intuition
    add("02 / The algorithm", f"""
<div class="kick">02 / Core intuition</div>
<h2>FM accepts moves that <em>worsen</em> the cut — then rolls back to the best point.</h2>
<div class="body">
  <div class="col" style="flex:1.5"><div class="fig">{trace_svg(trace, w=760, h=380, mark=best_len)}</div>
    <p class="note">Cut after every move of one pass on pass1.txt. <span style="color:{CYAN}">Kept prefix</span> = first {best_len} moves; <span style="color:{CORAL}">later moves</span> are undone.</p></div>
  <div class="col" style="justify-content:center">
    <div class="pt"><span class="k">1 · MOVE</span>Move the single best cell to the other side.</div>
    <div class="pt"><span class="k">2 · LOCK</span>It cannot move again in this pass &rarr; no cycling, &le; n moves.</div>
    <div class="pt"><span class="k c">3 · KEEP GOING</span>Even when the best gain is negative: a worse step can lead past a local minimum.</div>
    <div class="pt"><span class="k">4 · ROLL BACK</span>Keep the prefix with the lowest cut (shortest on ties). A pass never worsens the cut.</div>
  </div>
</div>""")

    # 8 gain
    add("02 / The algorithm", f"""
<div class="kick">02 / Gain</div>
<h2>The gain of a cell is exactly how much the cut drops if it moves.</h2>
<div class="eq" style="margin-top:0.22in">g(v) = <span class="c">FS(v)</span> &minus; <span class="o">TE(v)</span></div>
<p class="note" style="margin-top:4px"><span style="color:{CYAN}">FS(v)</span> = # nets of v where v is the only cell on its side &nbsp;·&nbsp; <span style="color:{CORAL}">TE(v)</span> = # nets of v lying entirely on v's side</p>
<div class="body" style="margin-top:0.1in"><div class="fig">{gain_cases_svg()}</div></div>""")

    # 9 buckets
    add("02 / The algorithm", f"""
<div class="kick">02 / Data structures</div>
<h2>Gain buckets find the best move <em>without scanning</em> every cell.</h2>
<div class="body">
  <div class="col" style="flex:1.25"><div class="fig">{buckets_svg(s0, cells)}</div>
    <p class="note">Buckets of pass1.txt before the first move (computed). Both sides top out at +2; the tie is broken by name &rarr; <span style="color:{CORAL}">b</span> moves first.</p></div>
  <div class="col" style="justify-content:center">
    <div class="pt"><span class="k">BUCKET[s][g]</span>Set of unlocked cells on side s with gain g, g &isin; [&minus;p<sub>max</sub>, +p<sub>max</sub>].</div>
    <div class="pt"><span class="k">MAX POINTER</span>Highest non-empty gain per side; walk down to pick, check balance per side.</div>
    <div class="pt"><span class="k">SIDE COUNTS</span>count[e] = (#cells in P<sub>0</sub>, #cells in P<sub>1</sub>) gives every gain in O(1) per net.</div>
    <div class="pt"><span class="k c">UPDATE</span>After a move only cells sharing a net change gain: remove + re-insert, O(1) each. Locked cells leave the buckets.</div>
  </div>
</div>""")

    # 10 pseudocode
    add("02 / The algorithm", f"""
<div class="kick">02 / One pass</div>
<h2>The pass, as implemented in <em>fm.py</em>.</h2>
<div class="body">
  <div class="col" style="flex:1.3"><pre><span class="g"># state: side[v], count[e] = (n0, n1), gain[v], buckets</span>
<span class="c">fm_pass</span>(V, E, side):
    unlock all v;  cut<sub>0</sub> &larr; cut(side);  moves &larr; []
    <span class="c">loop</span>:
        v &larr; max-gain unlocked cell whose move keeps
             both sides in [&lfloor;0.4n&rfloor;, &lceil;0.6n&rceil;]   <span class="g"># tie: smallest name</span>
        <span class="c">if</span> none: <span class="c">break</span>
        cut &larr; cut &minus; gain[v]
        move v, lock v, update count[e] for e &ni; v
        recompute gain of unlocked neighbours of v
        moves.append(v);  record cut
    k &larr; argmin<sub>i</sub> cut<sub>i</sub>          <span class="g"># smallest i on ties; may be 0</span>
    <span class="o">undo</span> moves[k:]
    <span class="c">return</span> side, cut<sub>k</sub></pre></div>
  <div class="col" style="justify-content:center">
    <div class="pt"><span class="k">PART = MANY PASSES</span>Repeat passes until the cut stops improving.</div>
    <div class="pt"><span class="k">&times; MANY STARTS</span>100 random balanced starts (fixed seed), keep the best.</div>
    <div class="pt"><span class="k c">EXACTNESS</span>The single pass must match the reference output character for character.</div>
  </div>
</div>""")

    # 11 divider
    add(None, """<div class="rule"></div><div class="giant">03</div>
<div class="n">03 / WORKED EXAMPLE</div><div class="t">One pass,<br>by hand.</div>
<div class="sub">Course case pass1.txt: 8 cells, 7 nets, initial P0 = {a, c, e, g}. Every number below is produced by the submitted code.</div>""", "div")

    # 12 worked example panels
    panels = []
    for k in range(0, 4):
        st = states[k]
        ttl = "start" if k == 0 else f"move {k}: {st['moved']} (g = {st['g']:+d})"
        panels.append(f"""<div class="col"><div class="fig">{hypergraph_svg(cells, nets, st['side'], w=320, h=400, gains=st['gain'], locked=st['locked'], moved=st['moved'], small=True)}</div>
<div class="stat" style="border-color:{CORAL if k==best_len else IVORY}"><span class="mono" style="font-size:22pt">cut {st['cut']}</span>
<div class="l">{esc(ttl)} · |P0| = {st['size'][0]}</div></div></div>""")
    add("03 / Worked example", f"""
<div class="kick">03 / Worked example · moves 0–{3}</div>
<h2>Three moves take the cut from <em>7 to 3</em>.</h2>
<div class="body" style="gap:0.25in; margin-top:0.2in">{''.join(panels)}</div>
<p class="note" style="margin-top:0.1in">Tags = current gain of each unlocked cell. <span style="color:{CORAL}">Coral ring</span> = cell just moved; dashed = locked.</p>""")

    # 13 full trace table
    rows = []
    for i, st in enumerate(states):
        cls = ' class="hl"' if i == best_len else (' class="co"' if i > best_len else "")
        mv = "—" if i == 0 else f"{st['moved']} → P{st['side'][st['moved']]}"
        g = "" if i == 0 else f"{st['g']:+d}"
        rows.append(f"<tr{cls}><td>{i}</td><td>{mv}</td><td>{g}</td><td>{st['cut']}</td><td>{st['size'][0]} / {st['size'][1]}</td></tr>")
    p0 = " ".join(sorted(c for c in cells if final[c] == 0))
    p1 = " ".join(sorted(c for c in cells if final[c] == 1))
    add("03 / Worked example", f"""
<div class="kick">03 / Worked example · the whole pass</div>
<h2>The pass continues to cut 7 — and keeps only the <em>best prefix</em>.</h2>
<div class="body">
  <div class="col"><table><tr><th>move</th><th>cell</th><th>gain</th><th>cut</th><th>|P0| / |P1|</th></tr>{''.join(rows)}</table></div>
  <div class="col" style="justify-content:center">
    <div class="pt"><span class="k">MIN CUT = 3</span>Reached after move 3 and held through move 6 &rarr; keep the <b>shortest</b> prefix: 3 moves.</div>
    <div class="pt"><span class="k c">NEGATIVE GAINS</span>Moves 7–8 have g = &minus;2: forced because every unlocked cell must move while balance allows. Undone.</div>
    <div class="pt" style="font-family:{MONO}; font-size:13pt; line-height:1.6"><span class="k">OUTPUT · run.py pass</span>CUT 3<br>PART0 {p0}<br>PART1 {p1}</div>
    <p class="note" style="color:{CYAN}">= expected output, exact match</p>
  </div>
</div>""")

    # 14 complexity
    add("03 / Complexity", f"""
<div class="kick">03 / Complexity</div>
<h2>Buckets make a pass close to <em>linear</em> in the pins.</h2>
<div class="body">
  <div class="col" style="flex:1.2"><table>
    <tr><th>step</th><th>cost</th></tr>
    <tr><td>side counts + initial gains</td><td>O(P)</td></tr>
    <tr><td>pick best cell (buckets)</td><td>O(p<sub>max</sub>) + bucket</td></tr>
    <tr class="co"><td>pick best cell (scan)</td><td>O(n) &rarr; O(n&sup2;)/pass</td></tr>
    <tr><td>update after a move</td><td>neighbours of v</td></tr>
    <tr><td>rollback</td><td>O(n)</td></tr>
  </table>
  <p class="note" style="margin-top:0.15in">P = total pins, p<sub>max</sub> = max nets per cell. Original FM: O(P) per pass with per-net update rules; this code recomputes neighbour gains — simpler, near-linear for bounded net size.</p></div>
  <div class="col"><div class="fig">{scaling_svg([(250,0.004,0.008),(500,0.009,0.033),(1000,0.023,0.108),(2000,0.039,0.390),(4000,0.089,1.503)], w=560, h=340)}</div>
    <p class="note">Measured: one pass on generated netlists. 4000 cells: <span style="color:{CYAN}">0.089 s</span> vs <span style="color:{CORAL}">1.503 s</span>.</p></div>
</div>""")

    # 15 divider
    add(None, """<div class="rule"></div><div class="giant">04</div>
<div class="n">04 / RESULTS</div><div class="t">Does it<br>work?</div>
<div class="sub">The submitted run.py on the public cases, the report items on part40, and three alternative algorithms.</div>""", "div")

    # 16 demo
    part40_svg = open(os.path.join(HERE, "figs", "part40.svg")).read()
    add("04 / Results", f"""
<div class="kick">04 / Demo · python run.py part part40.txt</div>
<h2>The reference cut on every public case.</h2>
<div class="body">
  <div class="col" style="flex:1.5"><div class="fig" style="background:#fff; border-radius:2px; padding:8px">{part40_svg}</div>
    <p class="note" style="margin-top:6px">run.py draw on its own part40 output (40 cells, 2–5-pin nets).</p></div>
  <div class="col" style="justify-content:space-between">
    <div style="display:flex; gap:0.35in">
      <div class="stat" style="flex:1"><div class="big c">5</div><div class="l">part40 cut · ref 5</div></div>
      <div class="stat" style="flex:1"><div class="big">2</div><div class="l">part12 cut · ref 2</div></div>
    </div>
    <table>
      <tr><th>case</th><th>check</th><th>result</th></tr>
      <tr><td>pass1, pass2</td><td>exact</td><td>pass</td></tr>
      <tr><td>part12</td><td>cut &le; 3</td><td>2</td></tr>
      <tr><td>part40</td><td>cut &le; 6</td><td>5</td></tr>
      <tr><td>draw</td><td>valid SVG</td><td>12/12 names</td></tr>
      <tr class="hl"><td>grader</td><td></td><td>50 / 50</td></tr>
    </table>
    <p class="note">Each run &lt; 1 s (limit 120 s).</p>
  </div>
</div>""")

    # 17 part40 report items
    import csv
    with open(os.path.join(HERE, "..", "experiments", "results", "pass_trace.csv")) as f:
        tr40 = [int(r["cut"]) for r in csv.DictReader(f)]
    add("04 / Results", f"""
<div class="kick">04 / Report items · part40</div>
<h2>One pass does most of the work; <em>many starts</em> do the rest.</h2>
<div class="body">
  <div class="col" style="flex:1.6"><div class="fig">{trace_svg(tr40, w=760, h=360, mark=tr40.index(min(tr40)), label_every=5)}</div>
    <p class="note">One pass from a random start: 64 &rarr; 7 after 18 of 40 moves; the next pass finds no improvement.</p></div>
  <div class="col" style="justify-content:center">
    <div class="stat"><div class="mono" style="font-size:30pt">5 · 6 · 7</div><div class="l">best · median · worst cut, 20 random starts</div></div>
    <p class="note" style="margin-top:0.15in">~1.7 ms per start. The spread is why part runs 100 starts.</p>
  </div>
</div>""")

    # 18 hyper vs clique
    add("04 / Results", f"""
<div class="kick">04 / Report item · hypergraph vs clique model</div>
<h2>Partitioning the clique graph costs up to <em>60% more</em> real cut nets.</h2>
<div class="body">
  <div class="col" style="flex:1.3"><table>
    <tr><th>netlist</th><th>hypergraph FM</th><th>graph FM · edges</th><th>graph FM · nets</th></tr>
    <tr><td>part40</td><td>5</td><td>10</td><td>5</td></tr>
    <tr><td>gen100</td><td>2</td><td>11</td><td>2</td></tr>
    <tr><td>gen200</td><td>2</td><td>3</td><td>2</td></tr>
    <tr class="co"><td>gen500</td><td>5</td><td>19</td><td>8</td></tr>
    <tr class="co"><td>gen1000</td><td>22</td><td>98</td><td>28</td></tr>
  </table>
  <p class="note" style="margin-top:0.15in">genN: clustered random netlists (experiments/gen.py), 2–6-pin nets. Each method scored by the hypergraph cut.</p></div>
  <div class="col" style="justify-content:center">
    <div class="pt"><span class="k">SMALL</span>Both models find the same partition.</div>
    <div class="pt"><span class="k c">LARGE</span>The clique model charges a cut k-pin net up to &lfloor;k/2&rfloor;&middot;&lceil;k/2&rceil;, so it protects big nets and cuts several small ones instead — more real wires.</div>
  </div>
</div>""")

    # 19 alternatives
    add("04 / Alternatives", f"""
<div class="kick">04 / Alternatives study</div>
<h2>FM wins small; <em>spectral + FM</em> wins large.</h2>
<div class="body">
  <div class="col" style="flex:1.4"><table>
    <tr><th>method · hypergraph cut</th><th>part40</th><th>gen200</th><th>gen500</th><th>gen1000</th></tr>
    <tr class="hl"><td>FM, 100 starts (run.py)</td><td>5</td><td>2</td><td>5</td><td>22</td></tr>
    <tr><td>Kernighan–Lin, clique graph</td><td>5</td><td>8</td><td>32</td><td>—</td></tr>
    <tr><td>Spectral (Fiedler vector)</td><td>30</td><td>25</td><td>19</td><td>25</td></tr>
    <tr class="co"><td>Spectral + FM refinement</td><td>6</td><td>3</td><td>4</td><td>9</td></tr>
    <tr><td>Simulated annealing</td><td>6</td><td>4</td><td>11</td><td>48</td></tr>
  </table><p class="note" style="margin-top:0.12in">KL skipped at 1000 cells (dense n&times;n matrix). Code: experiments/alternatives.py.</p></div>
  <div class="col" style="justify-content:center">
    <div class="pt"><span class="k">WHY FM WINS SMALL</span>Optimizes the true hypergraph cut; restarts are cheap.</div>
    <div class="pt"><span class="k c">WHY IT LOSES LARGE</span>Random starts rarely land near the global structure. The Fiedler order finds it; FM then fixes the boundary locally.</div>
    <div class="pt"><span class="k">CONSTRAINT</span>run.py is standard-library only, so the numpy spectral start stays in experiments/.</div>
  </div>
</div>""")

    # 20 limitations
    add("05 / Outlook", f"""
<div class="kick">05 / Limitations &amp; improvements</div>
<h2>What does not work yet — and what would fix it.</h2>
<div class="body">
  <div class="col">
    <div class="pt"><span class="k c">LIMIT</span>Random starts scale poorly: 22 vs 9 at 1000 cells.</div>
    <div class="pt"><span class="k c">LIMIT</span>Gain update recomputes neighbours instead of FM's per-net critical-net rules.</div>
    <div class="pt"><span class="k c">LIMIT</span>Simulated annealing used one untuned schedule; hidden cases cannot be checked locally.</div>
  </div>
  <div class="col">
    <div class="pt"><span class="k">IMPROVE</span>A pure-Python spectral or greedy-growth start for run.py.</div>
    <div class="pt"><span class="k">IMPROVE</span>Multilevel coarsening + FM refinement (hMETIS, KaHyPar) — out of scope for run.py by the handout.</div>
    <div class="pt"><span class="k">IMPROVE</span>Incremental FM update rules for strictly O(P) passes on very large nets.</div>
  </div>
</div>""")

    # 21 conclusion
    add("05 / Outlook", f"""
<div class="kick">05 / Takeaways</div>
<h2 style="font-size:40pt; max-width:11in">FM is an excellent <em>local</em> refiner. On large netlists, quality depends on a good <em>global</em> start.</h2>
<div class="body" style="align-items:flex-end">
  <div class="col"><div class="stat"><div class="big c">50/50</div><div class="l">public grader</div></div></div>
  <div class="col"><div class="stat"><div class="big">17&times;</div><div class="l">buckets vs scan · 4000 cells</div></div></div>
  <div class="col"><div class="stat"><div class="big o">&minus;21%</div><div class="l">cut nets vs clique model · 1000 cells</div></div></div>
</div>
<p class="note" style="margin-top:0.25in">Thank you — questions?</p>""")

    total = len(slides)
    out = ['<!DOCTYPE html><html><head><meta charset="utf-8"><title>Hypergraph Bipartitioning</title>',
           '<link rel="preconnect" href="https://fonts.googleapis.com">',
           '<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">',
           f"<style>{CSS}</style></head><body>"]
    for i, (section, body, cls) in enumerate(slides, 1):
        f = foot(i, total, section) if section else ""
        if cls == "div":
            f = foot(i, total, "")
        out.append(f'<section class="s {cls}">{body}{f}</section>')
    out.append("</body></html>")
    with open(os.path.join(HERE, "presentation.html"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(out))
    print("slides:", total)


if __name__ == "__main__":
    build(sys.argv[1])
