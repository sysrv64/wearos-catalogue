# SPDX-License-Identifier: GPL-3.0-or-later
"""Native WFF4 Capstan from original MIT concept (source/concept/studio.cjs).
Analytic convex circle hull in rotationally-symmetric frame + DP perforations.
Zero chained diamond Reference DAGs (crash-proof on Samsung DWF runtime).
"""
from pathlib import Path
import math, sys, xml.etree.ElementTree as ET

P = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
TAU = '6.283185307179586'
PI = '3.141592653589793'

def fmt(x, p=4):
    s = f'{float(x):.{p}f}'.rstrip('0').rstrip('.')
    return '0' if s in ('', '-0') else s

def N(p, t, **kw):
    return ET.SubElement(p, t, {k: str(v) for k, v in kw.items()})

def tr(p, k, v):
    N(p, 'Transform', target=k, value=v)

def group(p, name, x=0, y=0, w=480, h=480, **attrs):
    return N(p, 'Group', name=name, x=x, y=y, width=w, height=h, **attrs)

def pd(p, w=480, h=480, **attrs):
    return N(p, 'PartDraw', x=0, y=0, width=w, height=h, **attrs)

def prop(p, k, v):
    if isinstance(v, str):
        tr(p, k, v)
    else:
        p.set(k, str(v))

def line(p, x, y, u, v, c, w, cap='BUTT', name=None, bw=480, bh=480):
    q = pd(p, bw, bh, **({'name': name} if name else {}))
    a = N(q, 'Line', startX=0, startY=0, endX=1, endY=1)
    for k, val in [('startX', x), ('startY', y), ('endX', u), ('endY', v)]:
        prop(a, k, val)
    N(a, 'Stroke', color=c, thickness=w, cap=cap)
    return a

def circle(p, x, y, r, c, sw=0, name=None):
    q = pd(p, **({'name': name} if name else {}))
    a = N(q, 'Ellipse', x=0, y=0, width=r*2, height=r*2)
    prop(a, 'x', f'{x}-{r}' if isinstance(x, str) else x-r)
    prop(a, 'y', f'{y}-{r}' if isinstance(y, str) else y-r)
    N(a, 'Stroke', color=c, thickness=sw) if sw else N(a, 'Fill', color=c)
    return a

def C(p, name, expr):
    c = N(p, 'Condition')
    aa = N(c, 'Expressions')
    N(aa, 'Expression', name=name).text = expr
    return N(c, 'Compare', expression=name)

def image(p, resource, x, y, w, h, c=None, **a):
    q = N(p, 'PartImage', x=x, y=y, width=w, height=h, **a, **({'tintColor': c} if c else {}))
    N(q, 'Image', resource=resource)
    return q

def R(n):
    return '[REFERENCE.' + n + ']'

def mod_tau_expr(expr):
    return f'(({expr})+{TAU}*2)%{TAU}'

def mod_tau(x):
    return (x + math.tau * 2) % math.tau

def atan2(y, x, l):
    return f'(({y}) < 0 ? -acos(clamp(({x})/({l}),-1,1)) : acos(clamp(({x})/({l}),-1,1)))'

def sqrt2(x, y):
    return f'sqrt(pow(({x}),2)+pow(({y}),2))'

def split(tree, start, end):
    if end - start == 1:
        return tree[start][1]
    m = (start + end) // 2
    return f'({tree[m][0]}?{split(tree, start, m)}:{split(tree, m, end)})'

def dp_compress(seq, tol=0.85):
    keep = {0, len(seq) - 1}
    stack = [(0, len(seq) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a <= 1:
            continue
        x0, y0 = seq[a]
        x1, y1 = seq[b]
        dx, dy = x1 - x0, y1 - y0
        inv = 1.0 / (b - a)
        best_e, best_i = -1.0, -1
        for i in range(a + 1, b):
            f = (i - a) * inv
            err = math.hypot(seq[i][0] - (x0 + f * dx), seq[i][1] - (y0 + f * dy))
            if err > best_e:
                best_e, best_i = err, i
        if best_e > tol:
            keep.add(best_i)
            stack.extend(((a, best_i), (best_i, b)))
    return sorted(keep)

def path_expr(vals, grid, idx, key):
    out = []
    for a, b in zip(idx, idx[1:]):
        t0, t1 = grid[a], grid[b]
        slope = (vals[b] - vals[a]) / (t1 - t0)
        if abs(slope) < 0.002:
            expr = fmt(vals[a], 1)
        else:
            intercept = vals[a] - slope * t0
            m_str = fmt(abs(slope), 3)
            b_str = fmt(intercept, 2)
            if m_str == '0':
                expr = fmt(vals[a], 1)
            else:
                expr = f'{b_str}{"+" if slope >= 0 else "-"}{m_str}*{key}'
        out.append((f'{key}<{fmt(t0, 2)}', expr))
    return split(out, 0, len(out))

# Analytic rotated-frame geometry (a = 0, delta = radians(ddeg))
radii = [94, 76, 62]
routes = [
    [(1, 2), (2, 0), (0, 1)],
    [(1, 0), (0, 2), (2, 1)],
    [(1, 0), (0, 2), (2, 0), (0, 1)],
    [(1, 0), (0, 1)],
]

def cap_geom_rot(ddeg):
    delta = math.radians(ddeg)
    sep = math.acos(max(-1.0, min(1.0, math.cos(delta))))
    ramp = max(0.0, min(1.0, (sep - 1.0) / 0.7))
    reach = 8.0 + 112.0 * ramp * ramp * (3.0 - 2.0 * ramp)
    dist = -149.0 * max(-1.0, min(1.0, math.cos(delta / 2.0) * 9.0))
    xs = [240.0 + reach, 240.0 + 146.0 * math.cos(delta), 240.0 + dist * math.cos(delta / 2.0)]
    ys = [240.0, 240.0 + 146.0 * math.sin(delta), 240.0 + dist * math.sin(delta / 2.0)]
    e = {}
    for i in range(3):
        for j in range(3):
            if i == j:
                continue
            k = 3 - i - j
            ra, rb, rc = radii[i], radii[j], radii[k]
            dx, dy = xs[j] - xs[i], ys[j] - ys[i]
            d = math.hypot(dx, dy)
            safe = max(1e-6, min(1000.0, d))
            p = math.atan2(dy, dx) - math.acos(max(-1.0, min(1.0, (ra - rb) / safe)))
            ln = math.sqrt(max(0.0, d * d - (ra - rb) ** 2))
            valid = (
                d > abs(ra - rb)
                and (xs[k] - xs[i]) * math.cos(p) + (ys[k] - ys[i]) * math.sin(p) + rc <= ra + 1e-5
            )
            e[(i, j)] = (d, p, ln, valid)
    r_idx = 0 if e[(1, 2)][3] else (1 if e[(0, 2)][3] and e[(2, 1)][3] else (2 if e[(0, 2)][3] else 3))
    return xs, ys, e, r_idx, delta

def belt_points_rot(ddeg):
    xs, ys, e, r_idx, delta = cap_geom_rot(ddeg)
    route = routes[r_idx]
    n = len(route)
    segs, ends, acc = [], [], 0.0
    for k in range(n):
        u, v = route[k]
        nv, nw = route[(k + 1) % n]
        ln = e[(u, v)][2]
        arc = mod_tau(e[(nv, nw)][1] - e[(u, v)][1]) * radii[v]
        segs.append((u, v, ln, arc))
        acc += ln + arc
        ends.append(acc)
    tot = acc
    lu, lv = route[-1]
    ph = (
        sum(ln + arc for _, _, ln, arc in segs[:n - 1])
        + e[(lu, lv)][2]
        + 76.0 * mod_tau(delta - e[(lu, lv)][1])
    ) % tot
    pts = []
    for m in range(60):
        d = (ph + (m / 60.0) * tot) % tot
        for k, (u, v, ln, arc) in enumerate(segs):
            if k == n - 1 or d < ends[k]:
                prev = 0.0 if k == 0 else ends[k - 1]
                loc = d - prev
                p = e[(u, v)][1]
                ra, rb = radii[u], radii[v]
                if loc < ln:
                    px = xs[u] + (ra - 10) * math.cos(p) - loc * math.sin(p)
                    py = ys[u] + (ra - 10) * math.sin(p) + loc * math.cos(p)
                else:
                    th = p + max(0.0, min(math.tau, (loc - ln) / rb))
                    px = xs[v] + (rb - 10) * math.cos(th)
                    py = ys[v] + (rb - 10) * math.sin(th)
                pts.append((px, py))
                break
    return pts, tot

# Extract & verify exact 4-route scalar breakpoints across 36,000 samples (0.01 deg)
prev_r = None
transitions = []
for s in range(36000):
    d = s * 0.01
    r = cap_geom_rot(d)[3]
    if r != prev_r:
        transitions.append((d, prev_r, r))
        prev_r = r
assert len(transitions) == 5, f'Unexpected route transitions: {transitions}'

def refine_boundary(lo, hi, rl):
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        if cap_geom_rot(mid)[3] == rl:
            lo = mid
        else:
            hi = mid
    return hi

r0_lo = refine_boundary(transitions[1][0] - 0.01, transitions[1][0], transitions[1][1])
r0_hi = refine_boundary(transitions[2][0] - 0.01, transitions[2][0], transitions[2][1])
r1_lo = refine_boundary(transitions[3][0] - 0.01, transitions[3][0], transitions[3][1])
r1_hi = refine_boundary(transitions[4][0] - 0.01, transitions[4][0], transitions[4][1])

for s in range(36000):
    d = s * 0.01
    r_exact = cap_geom_rot(d)[3]
    r_pred = 0 if r0_lo <= d < r0_hi else (1 if r1_lo <= d < r1_hi else (3 if r0_hi <= d < r1_lo else 2))
    assert r_exact == r_pred, f'Route mismatch at ddeg={d}: {r_exact} vs {r_pred}'

# Precompute DP-compressed perforation curves over ddeg in [0, 360]
# Include exact samples just inside/outside the 4 route boundaries for clean joins.
grid_set = {round(i * 360.0 / 1440, 6) for i in range(1441)}
for bnd in (r0_lo, r0_hi, r1_lo, r1_hi):
    grid_set.add(round(bnd - 0.002, 6))
    grid_set.add(round(bnd + 0.002, 6))
grid = sorted(d for d in grid_set if 0.0 <= d <= 360.0)
all_pts = []
min_gap = 1e9
for d in grid:
    pts, tot = belt_points_rot(d)
    all_pts.append(pts)
    min_gap = min(min_gap, tot / 60.0)
assert min_gap >= 14.0, f'Bead/dot spacing too tight: {min_gap}'

dot_exprs = []
tot_segs = 0
max_segs = 0
max_err = 0.0
for mark in range(60):
    seq = [all_pts[i][mark] for i in range(len(grid))]
    idx = dp_compress(seq, 0.85)
    tot_segs += len(idx) - 1
    max_segs = max(max_segs, len(idx) - 1)
    for a, b in zip(idx, idx[1:]):
        t0, t1 = grid[a], grid[b]
        x0, y0 = seq[a]
        x1, y1 = seq[b]
        for i in range(a, b + 1):
            f = (grid[i] - t0) / (t1 - t0)
            err = math.hypot(seq[i][0] - (x0 + f * (x1 - x0)), seq[i][1] - (y0 + f * (y1 - y0)))
            max_err = max(max_err, err)
    xs_vals = [p[0] for p in seq]
    ys_vals = [p[1] for p in seq]
    dot_exprs.append((
        path_expr(xs_vals, grid, idx, R('lddeg')),
        path_expr(ys_vals, grid, idx, R('lddeg')),
    ))
assert max_err <= 0.90, f'DP perforation error exceeded bound: {max_err}'

# Build WFF4 XML
root = ET.Element('WatchFace', width='480', height='480')
N(root, 'Metadata', key='CLOCK_TYPE', value='DIGITAL')
N(root, 'Metadata', key='PREVIEW_TIME', value='10:09:38')
configs = N(root, 'UserConfigurations')
palette = N(configs, 'ColorConfiguration', id='palette', displayName='palette', defaultValue='original')
colors = {
    'original': ('Original', '#F4F4EE #FF4919 #CCCAC8 #FF6B44 #88898B'),
    'cyan': ('Frost', '#F0F4FF #48BDDB #BAC5D6 #73BBD2 #8997A9'),
    'lime': ('Phosphor', '#F2F4E8 #C4D75B #C2C5B2 #B8C56C #90947E'),
    'mono': ('Mono', '#F4F4EE #B8B8B5 #C7C7C5 #9E9E9C #88898B'),
    'orchid': ('Orchid', '#F4EBF9 #D28CFF #D5C7DD #D19CF5 #918599'),
    'ember': ('Ember', '#FFF2E5 #FFB34D #DDD1C1 #FFC47E #A09687'),
    'ocean': ('Ocean', '#E6FBFB #45D9BC #BDDDDC #73D9CD #829E9D'),
}
for k, (label, cs) in colors.items():
    N(palette, 'ColorOption', id=k, displayName=k, colors=cs)

def col(n):
    return f'[CONFIGURATION.palette.{n}]'

scene = N(root, 'Scene', backgroundColor='#000000')

def selector(p, name, expr, ids, w, h, x, y, tint):
    g = group(p, name, x, y, w, h)
    cc = N(g, 'Condition')
    es = N(cc, 'Expressions')
    for key, num in ids:
        N(es, 'Expression', name=f'v{num}').text = f'({expr}) == {num}'
    for key, num in ids:
        image(N(cc, 'Compare', expression=f'v{num}'), key, 0, 0, w, h, tint)
    return g

def two_digits(p, name, kind, expr, w, h, ambient, c):
    g = group(p, name, 0, 0, 480, 480)
    cw, ch = (58, 68) if kind == 'hour' else (44, 52)
    d = 95 * w / 185
    for i, e in enumerate([f'floor(({expr})/10)', f'({expr})%10']):
        nmax = (3 if kind == 'hour' else 6) if i == 0 else 10
        selector(
            g,
            f'{name}_{i}',
            e,
            [(f'cap_{kind}_{"outline" if ambient else "fill"}_{n}', n) for n in range(nmax)],
            cw, ch, round(240 + (i - 0.5) * d - cw / 2), round(240 - ch / 2), c,
        )
    return g

def move(p, name, x, y):
    g = group(p, name)
    tr(g, 'x', f'{x}-240')
    tr(g, 'y', f'{y}-240')
    return g

def rectangle(p, x, y, L, H, angle, c):
    g = group(p, 'BeltStrip', 0, 0, 100, 100, pivotX=0, pivotY=0)
    for k, v in [('x', x), ('y', y), ('scaleX', f'({L})/100'), ('scaleY', f'({H})/100'), ('angle', angle)]:
        tr(g, k, v)
    q = N(g, 'PartDraw', x=0, y=0, width=100, height=100)
    N(N(q, 'Rectangle', x=0, y=0, width=100, height=100), 'Fill', color=c)
    return g

def triangle(p, x, y, L, H, angle, side, c):
    q = image(p, 'cap_tri_' + side, 0, 0, 100, 100, c, pivotX=0, pivotY=0)
    for k, v in [('x', x), ('y', y), ('scaleX', f'({L})/100'), ('scaleY', f'({H})/100'), ('angle', angle)]:
        tr(q, k, v)
    return q

for ambient in (False, True):
    prefix = 'a' if ambient else 'l'
    calc = group(scene, 'AmbientMath' if ambient else 'LiveMath', alpha=0 if ambient else 255)
    N(calc, 'Variant', mode='AMBIENT', target='alpha', value=255 if ambient else 0)

    def put(n, e):
        node = line(calc, 0, 0, 0, 0, '#00000000', 1, bw=1, bh=1)
        tr(node, 'startX', e)
        N(node, 'Reference', name=prefix + n, source='startX', defaultValue=0)
        return R(prefix + n)

    def q(n):
        return R(prefix + n)

    # Flat depth-1 scalars (1 Hz live, 1/min ambient).
    put('m', '[MINUTE]' + ('' if ambient else '+[SECOND]/60'))
    put('a', f'(([HOUR_0_23]%12)+{q("m")}/60)*{TAU}/12-{PI}/2')
    put('b', f'{q("m")}*{TAU}/60-{PI}/2')
    put('ddeg', f'((11*{q("m")}-60*([HOUR_0_23]%12))*0.5+7200)%360')
    delta_rad = f'rad({q("ddeg")})'
    put('del', delta_rad)
    put('sep', f'acos(clamp(cos({q("del")}),-1,1))')
    put('ramp', f'clamp(({q("sep")}-1)/0.7,0,1)')
    put('reach', f'8+112*{q("ramp")}*{q("ramp")}*(3-2*{q("ramp")})')
    put('dist', f'-149*clamp(cos({q("del")}/2)*9,-1,1)')

    # 1-hop scalar route switch on ddeg (no e{i}{j}valid refs!).
    put(
        'route',
        f'({q("ddeg")}>={fmt(r0_lo, 5)}&&{q("ddeg")}<{fmt(r0_hi, 5)})?0:'
        f'(({q("ddeg")}>={fmt(r1_lo, 5)}&&{q("ddeg")}<{fmt(r1_hi, 5)})?1:'
        f'(({q("ddeg")}>={fmt(r0_hi, 5)}&&{q("ddeg")}<{fmt(r1_lo, 5)})?3:2))',
    )

    # Rotated-frame wheel centers (ry0 is constant 240).
    put('rx0', f'240+{q("reach")}')
    put('rx1', f'240+146*cos({q("del")})')
    put('ry1', f'240+146*sin({q("del")})')
    put('rx2', f'240+{q("dist")}*cos({q("del")}/2)')
    put('ry2', f'240+{q("dist")}*sin({q("del")}/2)')

    def rxy(i):
        return (q('rx0'), '240') if i == 0 else (q(f'rx{i}'), q(f'ry{i}'))

    # Rotated-frame support tangents for the 6 edges used by the 4 routes.
    for i in range(3):
        for j in range(3):
            if i == j:
                continue
            key = f'e{i}{j}'
            ra, rb = radii[i], radii[j]
            xi, yi = rxy(i)
            xj, yj = rxy(j)
            dx = f'{xj}-{xi}'
            dy = f'{yj}-{yi}'
            length = put(key + 'd', sqrt2(dx, dy))
            safe = f'clamp({length},0.000001,1000)'
            put(key + 'p', f'{atan2(dy, dx, safe)}-acos(clamp(({ra - rb})/({safe}),-1,1))')
            put(key + 'len', f'sqrt(clamp(pow({length},2)-{(ra - rb) ** 2},0,1000000))')

    # World-frame upright reading-wheel centers (for HourWheel, MinuteWheel, CalendarWheel & slot clearance).
    for i, (theta, r) in enumerate([(q('a'), q('reach')), (q('b'), '146'), (f'({q("a")}+{q("b")})/2', q('dist'))]):
        put(f'x{i}', f'240+cos({theta})*{r}')
        put(f'y{i}', f'240+sin({theta})*{r}')

    def route_switch(parent, name):
        cc = N(parent, 'Condition')
        es = N(cc, 'Expressions')
        for r_idx in range(3):
            N(es, 'Expression', name=f'{name}_r{r_idx}').text = f'{q("route")} == {r_idx}'
        return [
            group(N(cc, 'Default') if r_idx == 3 else N(cc, 'Compare', expression=f'{name}_r{r_idx}'), f'{name}_R{r_idx}')
            for r_idx in range(4)
        ]

    g = group(scene, 'Ambient' if ambient else 'Active', alpha=0 if ambient else 255)
    N(g, 'Variant', mode='AMBIENT', target='alpha', value=255 if ambient else 0)

    # Stationary outer chapter batched into minimal PartDraws.
    ch_major = pd(g, name='ChapterMajor')
    ch_twelve = pd(g, name='ChapterTwelve')
    ch_minor = None if ambient else pd(g, name='ChapterMinor')
    for i in range(60):
        z = i * math.tau / 60
        if i % 5 == 0:
            target_pd = ch_twelve if i == 0 else ch_major
            a_el = N(
                target_pd, 'Line',
                startX=240 + 234 * math.sin(z), startY=240 - 234 * math.cos(z),
                endX=240 + 225 * math.sin(z), endY=240 - 225 * math.cos(z),
            )
            N(a_el, 'Stroke', color='#555557' if ambient else col(0), thickness=6 if i == 0 else 3, cap='BUTT')
        elif not ambient:
            a_el = N(ch_minor, 'Ellipse', x=240 + 230 * math.cos(z) - 1.55, y=240 + 230 * math.sin(z) - 1.55, width=3.1, height=3.1)
            N(a_el, 'Fill', color='#777779')

    # Rotationally symmetric belt frame rotated around (240, 240) by deg(a).
    bframe = group(g, 'BeltFrame', 0, 0, 480, 480, pivotX=0.5, pivotY=0.5)
    tr(bframe, 'angle', f'deg({q("a")})')

    if not ambient:
        fill = group(bframe, 'BeltFill')
        for i, r in enumerate(radii):
            xi, yi = rxy(i)
            circle(fill, xi, yi, r, '#202022')
        fill_branches = route_switch(fill, 'FillRoute')
        for r_idx, route in enumerate(routes):
            rg = fill_branches[r_idx]
            for u, v in route:
                ra, rb = radii[u], radii[v]
                s = 'left' if ra >= rb else 'right'
                mn = rb if s == 'left' else ra
                P0 = q(f'e{u}{v}p')
                L = q(f'e{u}{v}len')
                xu, yu = rxy(u)
                X = f'{xu}+{ra}*cos({P0})'
                Y = f'{yu}+{ra}*sin({P0})'
                ang = f'deg({P0})+90'
                rectangle(rg, X, Y, L, mn, ang, '#202022')
                if abs(ra - rb) > 0:
                    triangle(rg, f'{X}-{mn}*cos({P0})', f'{Y}-{mn}*sin({P0})', L, abs(ra - rb), ang, s, '#202022')

        center = group(fill, 'CenterTriangle')
        for i, j, k in [(0, 1, 2), (1, 0, 2), (0, 2, 1), (2, 0, 1), (1, 2, 0), (2, 1, 0)]:
            x, y = rxy(i)
            u, v = rxy(j)
            z, t = rxy(k)
            l = q(f'e{i}{j}d')
            dx = f'{u}-{x}'
            dy = f'{v}-{y}'
            tag = f'ct{i}{j}'
            theta = put(tag + 'ang', atan2(dy, dx, f'clamp({l},.000001,1000)'))
            h = put(tag + 'h', f'({z}-{x})*(-sin({theta}))+({t}-{y})*cos({theta})')
            proj = put(tag + 'pr', f'clamp(({z}-{x})*cos({theta})+({t}-{y})*sin({theta}),0,{l})')
            other1 = q(f'e{i}{k}d')
            other2 = q(f'e{j}{k}d')
            b_cmp = C(center, tag, f'{l} >= {other1} && {l} >= {other2} && {h} > 0.00001')
            cg = group(b_cmp, 'Positive_' + tag)
            triangle(cg, x, y, proj, h, f'deg({theta})', 'right', '#202022')
            triangle(cg, f'{x}+{proj}*cos({theta})', f'{y}+{proj}*sin({theta})', f'{l}-{proj}', h, f'deg({theta})', 'left', '#202022')

    # Exact exposed contour dispatched once on scalar route (0..3).
    belt = group(bframe, 'BeltContour')
    belt_branches = route_switch(belt, 'BeltRoute')
    c_edge = '#383838' if ambient else '#444447'
    sw = 1.4 if ambient else 2
    for r_idx, route in enumerate(routes):
        rg = belt_branches[r_idx]
        n = len(route)
        for k in range(n):
            u, v = route[k]
            nv, nw = route[(k + 1) % n]
            p = q(f'e{u}{v}p')
            np_ = q(f'e{nv}{nw}p')
            ra = radii[u]
            rb = radii[v]
            ax, ay = rxy(u)
            bx, by = rxy(v)
            line(rg, f'{ax}+{ra}*cos({p})', f'{ay}+{ra}*sin({p})', f'{bx}+{rb}*cos({p})', f'{by}+{rb}*sin({p})', c_edge, sw)
            arc_len = f'({mod_tau_expr(np_ + "-" + p)})*{rb}'
            ab = C(rg, f'arc_{r_idx}_{k}', f'{arc_len} > 0.000001')
            ar = N(pd(ab), 'Arc', centerX=240, centerY=240, width=2 * rb, height=2 * rb, startAngle=0, endAngle=1)
            for fld, val in [
                ('centerX', bx), ('centerY', by),
                ('startAngle', f'deg({p})+90'),
                ('endAngle', f'deg({p}+{mod_tau_expr(np_ + "-" + p)})+90'),
            ]:
                tr(ar, fld, val)
            N(ar, 'Stroke', color=c_edge, thickness=sw, cap='BUTT')

    if not ambient:
        # Flat DP perforation curves (only depend on [REFERENCE.lddeg], max_exp = 2!).
        perf = group(bframe, 'Perforations')
        for mark in range(60):
            dx_expr, dy_expr = dot_exprs[mark]
            mg = group(perf, f'Mark_{mark}', 0, 0, 22, 22)
            tr(mg, 'x', f'({dx_expr})-11')
            tr(mg, 'y', f'({dy_expr})-11')
            r_dot = 3.2 if mark % 5 == 0 else 2.5
            c_dot = '#DEDEDB' if mark % 5 == 0 else '#777779'
            dot_pd = N(mg, 'PartDraw', name=f'Dot_{mark}', x=7, y=7, width=8, height=8)
            N(N(dot_pd, 'Ellipse', x=f'{4 - r_dot:.2f}', y=f'{4 - r_dot:.2f}', width=f'{r_dot * 2:.2f}', height=f'{r_dot * 2:.2f}'), 'Fill', color=c_dot)
            sb = C(mg, 's', f'[SECOND] == {mark}')
            dp = N(sb, 'PartDraw', name=f'SecondsBead_{mark}', x=0, y=0, width=22, height=22)
            N(N(dp, 'Ellipse', x=1, y=1, width=20, height=20), 'Fill', color='#000000')
            N(N(dp, 'Ellipse', x=3.8, y=3.8, width=14.4, height=14.4), 'Fill', color=col(0))

    # Visible upright reading wheels in world frame retain exact source radii and order.
    for i, kind, r in [(0, 'hour', 72), (1, 'minute', 54), (2, 'calendar', 42)]:
        x, y = q(f'x{i}'), q(f'y{i}')
        wheel = move(g, kind.title() + 'Wheel', x, y)
        if i == 0:
            circle(wheel, 240, 240, r, '#747477' if ambient else col(0), 1.8 if ambient else 0)
        elif i == 1:
            circle(wheel, 240, 240, r, col(3) if ambient else col(1), 2 if ambient else 0)
        elif not ambient:
            circle(wheel, 240, 240, r, '#000000')
        if i < 2:
            two_digits(wheel, kind.title() + 'Digits', kind, '[HOUR_0_23]' if i == 0 else '[MINUTE]', 111 if i == 0 else 83, 62 if i == 0 else 46, ambient, col(2 + i) if ambient else '#000000')
        else:
            selector(wheel, 'Weekday', '[DAY_OF_WEEK]', [(f'cap_week_{n}', n) for n in range(1, 8)], 60, 20, 210, 213, col(4 if ambient else 0))
            selector(wheel, 'Date', '[DAY]', [(f'cap_date_{n}', n) for n in range(1, 32)], 72, 34, 204, 234, col(4 if ambient else 0))

# Optional fixed editor slot, default EMPTY; only displays when wheel clearance is guaranteed.
slot = N(scene, 'ComplicationSlot', slotId='1', displayName='provider', x=196, y=412, width=88, height=28, supportedTypes='SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE EMPTY', isCustomizable='TRUE')
N(slot, 'DefaultProviderPolicy', defaultSystemProvider='EMPTY', defaultSystemProviderType='EMPTY')
N(slot, 'BoundingRoundBox', x=0, y=0, width=88, height=28, cornerRadius=14)
N(slot, 'Variant', mode='AMBIENT', target='alpha', value=0)
clear = ' && '.join(sqrt2(R('lx' + str(i)) + '-240', R('ly' + str(i)) + '-426') + ' > ' + str(r + 50) for i, r in enumerate((72, 54, 42)))
for typ in ('SHORT_TEXT', 'RANGED_VALUE', 'MONOCHROMATIC_IMAGE', 'EMPTY'):
    cp = N(slot, 'Complication', type=typ)
    if typ == 'EMPTY':
        continue
    b_cmp = C(cp, 'clear', clear)
    body = group(b_cmp, 'Provider', 0, 0, 88, 28)
    if typ == 'MONOCHROMATIC_IMAGE':
        image(body, '[COMPLICATION.MONOCHROMATIC_IMAGE]', 32, 2, 24, 24, col(0))
    else:
        p = N(body, 'PartText', x=0, y=0, width=88, height=28)
        t = N(p, 'Text', align='CENTER', maxLines=1, isAutoSize='TRUE')
        f = N(t, 'Font', family='SYNC_TO_DEVICE', size=16, color=col(0))
        N(N(f, 'Template'), 'Parameter', expression='[COMPLICATION.TEXT]' if typ == 'SHORT_TEXT' else 'textLength([COMPLICATION.TEXT])>0 ? [COMPLICATION.TEXT] : numberFormat("0.##",[COMPLICATION.RANGED_VALUE_VALUE])')
        f.find('Template').text = '%s'

ET.indent(root)
out_xml = P / 'res/raw/watchface.xml'
out_xml.write_text(ET.tostring(root, encoding='unicode'))
print(f'Capstan: breakpoints=({r0_lo:.5f}, {r0_hi:.5f}, {r1_lo:.5f}, {r1_hi:.5f}), min_gap={min_gap:.2f}px, DP segs={tot_segs} (max={max_segs}/dot, max_err={max_err:.3f}px), XML={out_xml.stat().st_size} bytes')
