"""Whether two buildings of a map stand in one another: walls of one inside the other's walls or rooms. 'python3 overlap.py Village' """
import sys, importlib
import numpy as np


def corners(cx, cz, yaw, w, d):
    a = np.radians(yaw)
    p = np.array([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)])
    return np.stack([cx + p[:, 0] * np.cos(a) + p[:, 1] * np.sin(a), cz - p[:, 0] * np.sin(a) + p[:, 1] * np.cos(a)], 1)


def depth(a, b):
    """How far two turned rectangles reach into one another (separating axes)."""
    best = 1e9
    for q in (a, b):
        for i in range(2):
            n = q[(i + 1) % 4] - q[i]
            n = np.array([-n[1], n[0]]) / np.hypot(*n)
            u, v = a @ n, b @ n
            best = min(best, min(u.max(), v.max()) - max(u.min(), v.min()))
    return best


m = importlib.import_module(dict(Village='village', City='city', Zahra='zahra')[sys.argv[1]])
S = []
for q in list(getattr(m, 'SITES', None) or m.S) + list(getattr(m, 'EXTRA', [])):
    kw = next(a for a in q if isinstance(a, dict))
    size = (kw['w'], kw['d']) if 'd' in kw and 'w' in kw else (kw['L'], kw.get('t', 3.4)) if 'face' in kw else (kw['w'] + 1.0, kw['run']) if 'run' in kw and 'w' in kw else (q[4][0] - 2.0, q[4][1] - 2.0)
    c = q[2]
    if 'face' in kw or ('run' in kw and 'w' in kw):            # these begin at their z and go north
        a = np.radians(q[3])
        c = (c[0] + size[1] / 2 * np.sin(a), c[1] + size[1] / 2 * np.cos(a))
    S.append((q[0], corners(*c, q[3], *size)))
for i in range(len(S)):
    for j in range(i):
        d = depth(S[i][1], S[j][1])
        if d > 0.4:
            print('%-10s %-10s reach %.1f m into one another' % (S[j][0], S[i][0], d))
