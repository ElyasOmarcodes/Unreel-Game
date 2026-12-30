"""
Whether the name boards of a map stand well: free of walls, on level ground, with room to walk round them and a way to read them.
Run: python3 boards.py <Zahra|City|Village>         (the places are read from Assets/Editor/MapBuilder.cs)
"""
import os, re, sys
import numpy as np
from mapfile import load

HERE = os.path.dirname(os.path.abspath(__file__))
name = sys.argv[1]
src = open(os.path.join(HERE, '../../Assets/Editor/MapBuilder.cs'), encoding='utf-8').read()
part = src[src.index(f'MapImporter.Build("{name}"'):]
part = part[:part.index('}, p =>')]
n_ = r'(-?[\d.]+)f?'
B = [(float(a), float(b), float(c), float(d), e) for a, b, c, d, e in re.findall(rf'\({n_}, {n_}, new Vector3\({n_}, 0, {n_}\), "[^"]*", "([^"]*)"\)', part)]
T = []
for m in load(os.path.join(HERE, '../../Models/Maps', name + '.bytes'))['meshes']:
    if m['lod'] in (0, -1) and (m['collide'] or m['name'].startswith('Land')):
        T.append(m['data']['p'][m['data']['f'].astype(int)])
T = np.concatenate(T).astype(np.float64)


def cast(o, d, far):
    """The first thing a ray meets (metres), or far."""
    d = np.array(d, float) / np.linalg.norm(d)
    a, e1, e2 = t0, t1, t2
    h = np.cross(d, e2)
    det = (e1 * h).sum(1)
    ok = np.abs(det) > 1e-9
    s = o - a[ok]
    f = 1 / det[ok]
    u = f * (s * h[ok]).sum(1)
    q = np.cross(s, e1[ok])
    v = f * (q @ d)
    t = f * (e2[ok] * q).sum(1)
    t = t[(u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0.01)]
    return min(far, t.min()) if len(t) else far


def judge(x, z, rx, rz):
    """What is wrong with a board at (x, z) that is read from (rx, rz), and what was measured."""
    to = np.array((rx - x, 0, rz - z)) / max(0.1, np.hypot(rx - x, rz - z))
    side = np.array((to[2], 0, -to[0]))
    foot = [40 - cast(np.array((x, 40, z)) + side * u, (0, -1, 0), 60) for u in (-1.3, 0, 1.3)]
    c = np.array((x, foot[1], z))
    free = [float(round(min(cast(c + (0, h, 0), side * q, 9) for h in (0.8, 1.6, 2.3)), 1)) for q in (-1, 1)]
    ahead = float(round(min(cast(c + side * u + (0, 1.7, 0), to, 12) for u in (-1, 0, 1)), 1))
    behind = float(round(min(cast(c + side * u + (0, 1.2, 0), -to, 12) for u in (-1, 0, 1)), 1))
    bad = []
    if min(free) < 1.7 or behind < 0.35:
        bad.append('stands in a wall')
    if max(free) < 3.0:
        bad.append('no way past it')
    if max(foot) - min(foot) > 0.28:
        bad.append('not on level ground')
    if ahead < 3.5:
        bad.append('nobody can stand before it')
    if any(np.hypot(x - v[0], z - v[1]) < 3 for v in EYES):
        bad.append('in a picture')
    return bad, float(round(max(foot) - min(foot), 2)), free, ahead, behind


INFO = load(os.path.join(HERE, '../../Models/Maps', name + '.bytes'))
EYES = [(v['eye'][0], v['eye'][2]) for v in INFO['views']]
for x, z, rx, rz, text in B:
    k = (np.abs(T[:, :, 0].mean(1) - x) < 22) & (np.abs(T[:, :, 2].mean(1) - z) < 22)
    t0, t1, t2 = T[k][:, 0], T[k][:, 1] - T[k][:, 0], T[k][:, 2] - T[k][:, 0]
    bad, *seen = judge(x, z, rx, rz)
    print('%-42s %-14s step %s  beside %s  before %s  behind %s   %s' % (text[:42], (x, z), *seen, ', '.join(bad) or 'ok'), flush=True)
    if (bad or seen[3] > 2.6) and 'better' in sys.argv:             # the nearest places with a wall at the board's back
        found = []
        for a in range(-9, 10):
            for b in range(-9, 10):
                if np.hypot(a, b) < 9.1 and np.hypot(x + a - rx, z + b - rz) > 3:
                    found.append((np.hypot(a, b), x + a, z + b))
        n = 0
        for r, u, v in sorted(found):
            bad, *seen = judge(u, v, rx, rz)
            if not bad and seen[3] < 2.6 and seen[2] > 6:
                print('      %.1f m from it: (%.1f, %.1f)  step %s  beside %s  before %s  behind %s' % (r, u, v, *seen), flush=True)
                n += 1
                if n == 4:
                    break
