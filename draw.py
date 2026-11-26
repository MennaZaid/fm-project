"""SVG picture of a bipartition: two regions, every cell named, nets as stars."""

import math
from xml.sax.saxutils import escape

import fm

CELL_R = 14
GAP = 52          # distance between cell centres in the grid
MARGIN = 40
TITLE_H = 60
LEGEND_H = 50
REGION_GAP = 80


def _grid(names, x0, y0, cols):
    pos = {}
    for i, c in enumerate(names):
        r, k = divmod(i, cols)
        pos[c] = (x0 + GAP / 2 + k * GAP, y0 + GAP / 2 + r * GAP)
    return pos


def to_svg(cells, nets, side):
    part = [sorted(c for c in cells if side.get(c) == 0),
            sorted(c for c in cells if side.get(c) == 1)]
    cols = max(2, math.ceil(math.sqrt(max(len(part[0]), len(part[1]), 1))))
    rows = max(1, math.ceil(max(len(part[0]), len(part[1])) / cols))
    region_w = cols * GAP
    region_h = rows * GAP
    top = MARGIN + TITLE_H
    x_regions = [MARGIN, MARGIN + region_w + REGION_GAP]
    width = 2 * region_w + REGION_GAP + 2 * MARGIN
    height = top + region_h + LEGEND_H + MARGIN

    pos = {}
    for s in (0, 1):
        pos.update(_grid(part[s], x_regions[s], top, cols))

    cut = fm.cut_size(side, nets)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'viewBox="0 0 {width} {height}" font-family="sans-serif">',
           f'<rect x="0" y="0" width="{width}" height="{height}" fill="white"/>',
           f'<text x="{width / 2}" y="{MARGIN}" text-anchor="middle" font-size="18" '
           f'font-weight="bold">FM bipartition: cut = {cut}, |PART0| = {len(part[0])}, '
           f'|PART1| = {len(part[1])}</text>']

    # regions
    fills = ["#e3efff", "#fff1dc"]
    for s in (0, 1):
        out.append(f'<rect x="{x_regions[s]}" y="{top}" width="{region_w}" height="{region_h}" '
                   f'fill="{fills[s]}" stroke="#555" rx="8"/>')
        out.append(f'<text x="{x_regions[s] + region_w / 2}" y="{top - 8}" text-anchor="middle" '
                   f'font-size="14">PART{s}</text>')

    # nets: uncut first so cut nets are drawn on top
    ordered = sorted(nets.items(), key=lambda kv: fm.is_cut(kv[1], side))
    for name, members in ordered:
        pts = [pos[c] for c in members if c in pos]
        if not pts:
            continue
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        cut_net = fm.is_cut(members, side)
        color, w = ("#d62728", 2.2) if cut_net else ("#999", 1)
        for x, y in pts:
            out.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{x:.1f}" y2="{y:.1f}" '
                       f'stroke="{color}" stroke-width="{w}" opacity="0.8"/>')
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="3" fill="{color}">'
                   f'<title>{escape(name)}</title></circle>')

    # cells
    for c in cells:
        if c not in pos:
            continue
        x, y = pos[c]
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{CELL_R}" fill="white" stroke="#222"/>')
        out.append(f'<text x="{x:.1f}" y="{y + 4:.1f}" text-anchor="middle" font-size="10">'
                   f'{escape(c)}</text>')

    # legend
    ly = height - MARGIN
    out += [f'<line x1="{MARGIN}" y1="{ly}" x2="{MARGIN + 30}" y2="{ly}" stroke="#d62728" stroke-width="2.2"/>',
            f'<text x="{MARGIN + 36}" y="{ly + 4}" font-size="12">cut net</text>',
            f'<line x1="{MARGIN + 110}" y1="{ly}" x2="{MARGIN + 140}" y2="{ly}" stroke="#999"/>',
            f'<text x="{MARGIN + 146}" y="{ly + 4}" font-size="12">uncut net (star from net centre)</text>',
            f'<circle cx="{MARGIN + 380}" cy="{ly}" r="7" fill="white" stroke="#222"/>',
            f'<text x="{MARGIN + 392}" y="{ly + 4}" font-size="12">cell</text>',
            '</svg>']
    return "\n".join(out)
