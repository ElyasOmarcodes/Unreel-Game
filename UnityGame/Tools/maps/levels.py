"""
Whether what stands for a map at a distance (level 1) covers what is there near by (level 0): for every square of the map
the area of its walls and roofs in both. A square with much less in the distance shows as a hole that fills when one walks up.
Run: python3 levels.py <Zahra|City|Village|Works>
"""
import os, sys
from collections import defaultdict
import numpy as np
from mapfile import load

HERE = os.path.dirname(os.path.abspath(__file__))
name = sys.argv[1]
info = load(os.path.join(HERE, '../../Models/Maps', name + '.bytes'))
area, mats, box = defaultdict(lambda: [0.0, 0.0]), defaultdict(lambda: [0.0, 0.0]), defaultdict(list)
for m in info['meshes']:
    if m['model'] or m['lod'] not in (0, 1):
        continue
    p = m['data']['p'].astype(float)
    t = p[m['data']['f'].astype(int)]
    a = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum() / 2
    area[m['group']][m['lod']] += a
    mats[(m['group'], m['material'])][m['lod']] += a
    box[m['group']] += [p.min(0), p.max(0)]
only, thin = 0, []
for g, (n, f) in area.items():
    b = np.array(box[g])
    size = (b.max(0) - b.min(0)).max()
    if f == 0:
        only += 1
        if not g.startswith('t'):
            print(f'{g}: {n:.0f} m2 near by, NOTHING in the distance, size {size:.0f}')
    elif f < 0.75 * n:
        thin.append((n - f, g, n, f))
for d, g, n, f in sorted(thin, reverse=True)[:12]:
    print(f'{g}: {n:.0f} m2 near by, {f:.0f} in the distance ', {k[1]: [int(v[0]), int(v[1])] for k, v in mats.items() if k[0] == g and v[0] - v[1] > 40})
tr = sorted(((v[0], g) for g, v in area.items() if g.startswith('t')), reverse=True)
print(f'{name}: {len(area)} groups, {only} of them only near by (trims {len(tr)}, the biggest {[(int(a), g) for a, g in tr[:6]]} m2), {len(thin)} thinner than 3/4 in the distance')
if tr:
    c = defaultdict(float)
    for (g, m), v in mats.items():
        if g.startswith('t'):
            c[m] += v[0]
    print('   trims by material:', {k: int(v) for k, v in sorted(c.items(), key=lambda q: -q[1])[:9]})

# the squares change one by one: what of a square's own walls has nothing of its own standing for it in the distance?
from scipy.spatial import cKDTree
rng = np.random.default_rng(1)


def scatter(meshes, per):
    """Points spread over triangles, 'per' of them on a square metre."""
    out = [np.zeros((0, 3))]
    for m in meshes:
        t = m['data']['p'].astype(float)[m['data']['f'].astype(int)]
        a = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2
        k = rng.choice(len(t), int(a.sum() * per) + 1, p=a / a.sum())
        u, v = rng.random((2, len(k)))
        s = np.sqrt(u)
        out.append(t[k, 0] * (1 - s)[:, None] + t[k, 1] * (s * (1 - v))[:, None] + t[k, 2] * (s * v)[:, None])
    return np.concatenate(out)


by = defaultdict(lambda: [[], []])
for m in info['meshes']:
    if not m['model'] and m['lod'] in (0, 1) and not m['group'].startswith('t'):
        by[m['group']][m['lod']].append(m)
total = holes = 0
worst = []
for g, (n, f) in by.items():
    if not f:
        continue
    a = scatter(n, 1.5)
    d, _ = cKDTree(scatter(f, 30)).query(a, distance_upper_bound=0.6)
    h = (d > 0.55).sum() / 1.5
    total += len(a) / 1.5
    holes += h
    worst.append((round(h), g))
print(f'{name}: {holes:.0f} m2 of {total:.0f} m2 of walls and roofs ({100 * holes / max(1, total):.1f} %) are holes while their square stands in the distance and its neighbour near by; the worst', sorted(worst, reverse=True)[:8])
