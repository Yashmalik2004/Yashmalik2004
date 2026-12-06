"""Generate animated 3D edge-divider SVGs for the profile README.

Wireframe solids are rotated in 3D here, perspective-projected per frame and
written as SMIL <animate> keyframes, so GitHub's <img> renderer plays them
without CSS 3D or JavaScript.
"""
import math, random, sys, os

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
W, H = 1000, 40
BASE_H = 72  # height the shape layouts below were designed at
K = H / BASE_H
FRAMES = 48
PURPLE, BLUE, CYAN = "#a855f7", "#3b82f6", "#38bdf8"

def cube():
    v = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    e = [(i, j) for i in range(8) for j in range(i + 1, 8)
         if sum(a != b for a, b in zip(v[i], v[j])) == 1]
    return [tuple(c * .62 for c in p) for p in v], e

def octa():
    v = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    e = [(i, j) for i in range(6) for j in range(i + 1, 6) if i // 2 != j // 2]
    return v, e

def icosa():
    p = (1 + 5 ** .5) / 2
    v = []
    for a in (-1, 1):
        for b in (-p, p):
            v += [(0, a, b), (a, b, 0), (b, 0, a)]
    n = math.sqrt(1 + p * p)
    v = [tuple(c / n for c in q) for q in v]
    d2 = lambda a, b: sum((x - y) ** 2 for x, y in zip(a, b))
    m = min(d2(v[0], v[j]) for j in range(1, 12))
    e = [(i, j) for i in range(12) for j in range(i + 1, 12) if abs(d2(v[i], v[j]) - m) < 1e-6]
    return v, e

SOLIDS = {"cube": cube, "octa": octa, "icosa": icosa}

def rot(p, ax, ay, az):
    x, y, z = p
    y, z = y * math.cos(ax) - z * math.sin(ax), y * math.sin(ax) + z * math.cos(ax)
    x, z = x * math.cos(ay) + z * math.sin(ay), -x * math.sin(ay) + z * math.cos(ay)
    x, y = x * math.cos(az) - y * math.sin(az), x * math.sin(az) + y * math.cos(az)
    return x, y, z

def proj(p, cx, cy, s):
    f = 3.2 / (3.2 + p[2])
    return cx + p[0] * s * f, cy + p[1] * s * f, p[2]

def solid(kind, cx, cy, s, color, spin, dur, tilt, uid):
    v, e = SOLIDS[kind]()
    frames = []
    for k in range(FRAMES + 1):
        t = 2 * math.pi * k / FRAMES
        a = (tilt + .35 * math.sin(t), spin[0] * t, spin[1] * t)
        frames.append([proj(rot(p, *a), cx, cy, s) for p in v])
    ds = [" ".join(f"M{f[i][0]:.1f} {f[i][1]:.1f}L{f[j][0]:.1f} {f[j][1]:.1f}" for i, j in e) for f in frames]
    vals = ";".join(ds)
    out = [f'<g filter="url(#glow{uid})">']
    out.append(f'<path d="{ds[0]}" stroke="{color}" stroke-width="1.3" stroke-opacity=".85" fill="none" stroke-linecap="round">'
               f'<animate attributeName="d" dur="{dur}s" repeatCount="indefinite" values="{vals}"/></path>')
    # vertex dots: depth drives radius and opacity for a solid 3D read
    for i in range(len(v)):
        xs = ";".join(f"{f[i][0]:.1f}" for f in frames)
        ys = ";".join(f"{f[i][1]:.1f}" for f in frames)
        rs = ";".join(f"{1.1 + .9 * (1 - (f[i][2] + 1) / 2):.2f}" for f in frames)
        os_ = ";".join(f"{.35 + .6 * (1 - (f[i][2] + 1) / 2):.2f}" for f in frames)
        out.append(f'<circle cx="{frames[0][i][0]:.1f}" cy="{frames[0][i][1]:.1f}" r="1.5" fill="{color}">'
                   f'<animate attributeName="cx" dur="{dur}s" repeatCount="indefinite" values="{xs}"/>'
                   f'<animate attributeName="cy" dur="{dur}s" repeatCount="indefinite" values="{ys}"/>'
                   f'<animate attributeName="r" dur="{dur}s" repeatCount="indefinite" values="{rs}"/>'
                   f'<animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" values="{os_}"/></circle>')
    out.append("</g>")
    return "\n".join(out)

def particles(rng, n, colors):
    out = []
    for _ in range(n):
        # density falls off toward the centre: x drawn from edge outwards
        edge = rng.random() ** 1.8 * 430
        left = rng.random() < .5
        x = edge + 8 if left else W - 8 - edge
        y = rng.uniform(4, H - 4)
        dx = rng.uniform(10, 26) * (1 if left else -1)
        dy = rng.uniform(-4, 4)
        dur = rng.uniform(5, 10)
        beg = -rng.uniform(0, dur)
        peak = max(.15, .85 - edge / 520)
        r = rng.uniform(.7, 1.8)
        c = rng.choice(colors)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{c}" opacity="0">'
                   f'<animate attributeName="cx" values="{x:.1f};{x + dx:.1f}" dur="{dur:.1f}s" begin="{beg:.1f}s" repeatCount="indefinite"/>'
                   f'<animate attributeName="cy" values="{y:.1f};{y + dy:.1f}" dur="{dur:.1f}s" begin="{beg:.1f}s" repeatCount="indefinite"/>'
                   f'<animate attributeName="opacity" values="0;{peak:.2f};0" dur="{dur:.1f}s" begin="{beg:.1f}s" repeatCount="indefinite"/></circle>')
    return "\n".join(out)

VARIANTS = [
    # (left main, left small, right main, right small)
    [("icosa", 46, 36, 26, PURPLE, (1, 1), 14, .5), ("cube", 120, 24, 11, BLUE, (-1, 2), 9, .3),
     ("cube", 954, 36, 23, BLUE, (-1, 1), 12, .6), ("octa", 880, 50, 11, PURPLE, (2, -1), 8, .2)],
    [("octa", 46, 36, 26, BLUE, (1, -1), 12, .4), ("icosa", 122, 50, 11, PURPLE, (2, 1), 10, .2),
     ("icosa", 954, 36, 26, PURPLE, (-1, -1), 15, .5), ("cube", 878, 22, 10, CYAN, (1, 2), 9, .4)],
    [("cube", 46, 36, 23, CYAN, (1, 1), 13, .6), ("octa", 120, 22, 11, PURPLE, (-2, 1), 9, .3),
     ("octa", 954, 36, 26, BLUE, (1, -1), 11, .4), ("icosa", 878, 50, 11, CYAN, (-1, 2), 10, .2)],
]

for vi, shapes in enumerate(VARIANTS, 1):
    rng = random.Random(vi * 101)
    uid = vi
    body = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Section divider">',
        "<defs>",
        f'<filter id="glow{uid}" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="1.6" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>',
        f'<linearGradient id="line{uid}" x1="0" x2="1" y1="0" y2="0">'
        f'<stop offset="0" stop-color="{PURPLE}" stop-opacity="0"/>'
        f'<stop offset=".14" stop-color="{PURPLE}" stop-opacity=".7"/>'
        f'<stop offset=".5" stop-color="{BLUE}" stop-opacity=".16"/>'
        f'<stop offset=".86" stop-color="{PURPLE}" stop-opacity=".7"/>'
        f'<stop offset="1" stop-color="{PURPLE}" stop-opacity="0"/></linearGradient>',
        "</defs>",
        f'<rect x="0" y="{H / 2 - .5}" width="{W}" height="1" fill="url(#line{uid})"/>',
        # light pulses travelling from each edge toward the middle
        f'<circle cy="{H / 2}" r="2" fill="{CYAN}"><animate attributeName="cx" values="150;470" dur="6s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0;.9;0" dur="6s" repeatCount="indefinite"/></circle>',
        f'<circle cy="{H / 2}" r="2" fill="{CYAN}"><animate attributeName="cx" values="850;530" dur="6s" begin="-3s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0;.9;0" dur="6s" begin="-3s" repeatCount="indefinite"/></circle>',
        particles(rng, 46, [PURPLE, BLUE, CYAN]),
    ]
    for (kind, cx, cy, s, col, spin, dur, tilt) in shapes:
        body.append(solid(kind, cx, cy * K, max(s * K, 8), col, spin, dur, tilt, uid))
    body.append("</svg>")
    path = os.path.join(OUT, f"divider-{vi}.svg")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(body) + "\n")
    print(path, os.path.getsize(path))
