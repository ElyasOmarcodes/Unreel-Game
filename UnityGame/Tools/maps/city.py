"""
SHAHR-E KOHNA, the old city: built on a slope in four terraces, so that from the roofs of each one looks down into the
streets of the one below. A dry canal in the south with a blown bridge; shops vaulted into the terrace wall; the
covered bazaar with its domed crossing; the caravanserai; a square with a stopped clock; a rich man's house; a
walled garden; and over it all the citadel, with a cistern and a tunnel under it. All roofs of a row lie at one height
and are joined; planks lead across the lanes.
Run: python3 city.py [look <file>]     writes Models/Maps/City.bytes and City_ground*.jpg
"""
import os, sys, time
from multiprocessing import get_context
import numpy as np
from kit import Site, noise, smooth, turn, box_mesh, M, MATERIALS
import town as T
import houses as H
import land as L
import plants
import village as V
from mapfile import MapFile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '../../Models/Maps')
HALF, PLAY = 104.0, 86.0
TOP = T.TOP

# ---------------------------------------------------------------- the terraces
BED = -3.5
LEVELS = ((-17.0, 0.0, 3.0), (15.75, 3.0, 6.0), (41.75, 6.0, 9.4))     # z of the step (hidden in its wall), below, above
CITADEL = (-40.0, 66.0, 12.0)
# the streets that climb: x, width, then for each flight: from z, to z, from y, to y, car ramp or steps
FLIGHTS = [
    (-58.0, 5.5, -19.3, -9.3, 0.0, 3.0, False), (-28.0, 4.5, -19.3, -9.3, 0.0, 3.0, False), (2.0, 8.5, -19.3, -8.3, 0.0, 3.0, False), (34.0, 6.5, -21.0, -6.0, 0.0, 3.0, True),
    (-58.0, 5.5, 5.0, 15.0, 3.0, 6.0, False), (-28.0, 4.5, 5.0, 15.0, 3.0, 6.0, False), (2.0, 8.5, 4.5, 15.5, 3.0, 6.0, False), (34.0, 6.5, 2.0, 17.0, 3.0, 6.0, True),
    (-70.0, 4.5, 39.0, 49.0, 6.0, 9.4, False), (2.0, 8.5, 39.0, 50.0, 6.0, 9.4, False), (34.0, 6.5, 37.0, 53.0, 6.0, 9.4, True),
]


def terrace(z):
    y = np.zeros_like(z)
    for at, lo, hi in LEVELS:
        y = np.where(z > at, hi, y)
    return y


def lie(x, z):
    """The height of the city's ground before anything stands on it, and of the hills round it."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    y = terrace(z)
    # the canal, dug square, its banks inside its walls
    y = np.where((z > -60.25) & (z < -48.75), BED + 0.10 * L.n2(x, z, 1.4, seed=7), y)
    # the hill of the citadel
    cx, cz, cy = CITADEL
    q = np.hypot(np.maximum(np.abs(x - cx) - 25.0, 0), np.maximum(np.abs(z - cz) - 21.0, 0))
    y = np.where(z > 41.75, np.maximum(y, y + (cy - 9.4) * smooth(5.4, 0.0, q)), y)
    for xs, w, a, b, ya, yb, ramp in FLIGHTS:
        t = np.clip((z - a) / (b - a), 0, 1)
        way = ya + (yb - ya) * t - (0.0 if ramp else 0.42 * np.sin(np.pi * np.clip(t, 0, 1)) ** 0.35)
        y = np.where((np.abs(x - xs) < w / 2) & (z > a) & (z < b), way, y)
    # out of the city: the terraces go on and melt into bare hills, high in the north, open in the south
    r = np.maximum(np.abs(x), np.abs(z))
    out = smooth(98, 150, r)
    north = np.clip((z + 40) / 160, 0, 1.6)
    rise = smooth(100, 330, r)
    hills = rise * (10 + 58 * north ** 1.2 * (0.8 + 0.30 * L.n2(x, z, 21.0, seed=3)) + 5 * L.n2(x, z, 12.0, seed=5))
    even = np.interp(z, (-90, -48, -17, 16, 42, 120), (-1.0, 0, 1.5, 4.5, 8.5, 13))
    return y * (1 - out) + even * out + hills


# ---------------------------------------------------------------- what stands on it
# name, builder, (x, z), yaw, field (w, d), high, level (None: the terrace's), seed, arguments, how deep the field goes, own wear
def H_(name, x0, x1, z0, z1, yaw, seed, high=8.6, **kw):
    w, d = x1 - x0, z1 - z0
    return (name, T.house, ((x0 + x1) / 2, (z0 + z1) / 2), yaw, (w + 3.4, d + 4.6), high, None, seed, dict(w=w, d=d, **kw))


BZ = -28.0                                            # the middle of the covered bazaar
S = [
    # terrace 0: between the canal and the lower street
    ('cinema', T.cinema, (-75.5, -33.0), 0, (32, 18), 9.4, None, 3, {}),
    ('block1', T.skeleton, (-42.75, -33.0), 0, (27, 18.5), 8.4, None, 3, dict(w=22, d=13, floors=2)),
    H_('A2', -25.05, -14.0, -40, -26.5, 0, 12, stair=1, gaps=[('e', -4.6)], weak='E'),
    H_('A3', -14.0, -2.95, -40, -26.5, 0, 13, stair=-1, ruin=0.3, gaps=[('w', -4.6)], weak='w', share='w'),
    ('bath', T.bath, (13.2, -33.0), 0, (17, 15), 6.6, None, 4, {}),
    H_('A4', 21.6, 30.1, -40, -26.5, 0, 14, stair=1, high=6.4),
    ('fallen', T.collapsed, (47.5, -33.0), 0, (23, 18), 5.0, None, 8, {}),
    ('block2', T.skeleton, (70.0, -33.0), 0, (27, 18.5), 8.4, None, 9, dict(w=22, d=13, floors=2, stair=-1)),
    # terrace 1, its south row: shops to the main street, windows over the lower street
    H_('B1', -85.4, -73.4, -18.75, -5.25, 180, 22, back='windows', stair=1, gaps=[('w', 4.0)], weak='W'),
    H_('B2', -73.4, -61.45, -18.75, -5.25, 180, 25, back='windows', stair=-1, ruin=0.25, gaps=[('e', 4.0), ('w', -4.4)], weak='e', share='e'),
    H_('B3', -54.55, -42.75, -18.75, -5.25, 180, 23, front='plain', back='windows', stair=1, gate=-1.0, gaps=[('w', 4.0), ('e', -4.4)], weak='W'),
    H_('B4', -42.75, -30.95, -18.75, -5.25, 180, 24, front='plain', back='windows', stair=-1, gate=1.0, gaps=[('e', 4.0), ('w', 4.0), ('n', 2.0)], up=-4.8, weak='e', share='e'),
    H_('B5', -25.05, -14.0, -18.75, -5.25, 180, 27, front='plain', back='windows', stair=1, gate=-0.6, ruin=0.3, gaps=[('w', 4.0), ('e', 4.0)], weak='W'),
    H_('B6', -14.0, -2.95, -18.75, -5.25, 180, 28, front='plain', back='windows', stair=-1, gate=0.6, upper=False, gaps=[('e', 4.0)], weak='e', share='e'),
    H_('B7', 6.95, 18.5, -18.75, -5.25, 180, 26, back='windows', stair=-1, upper=True, gaps=[('w', -4.4)]),
    H_('B8', 18.5, 30.05, -18.75, -5.25, 180, 29, back='windows', stair=1, ruin=0.6, gaps=[('e', -4.4)], share='e'),
    # terrace 1, its north row: small, their roofs level with the lane of terrace 2
    H_('C1', -54.55, -42.75, 3.25, 13.0, 0, 31, front='plain', gate=-1.5, high=6.4, gaps=[('n', 2.5), ('e', 1.5)], weak='E'),
    H_('C2', -42.75, -30.95, 3.25, 13.0, 0, 32, front='plain', gate=1.5, stair=-1, high=8.2, gaps=[('n', -2.5), ('w', 1.5), ('e', 1.5)], up=-1.4, weak='w', share='w'),
    H_('C3', -25.05, -14.0, 3.25, 13.0, 0, 33, front='plain', gate=-1.2, high=6.4, gaps=[('n', 0.0), ('w', 1.5), ('e', 1.5)], weak='E'),
    H_('C4', -14.0, -2.95, 3.25, 13.0, 0, 34, front='plain', gate=1.2, stair=-1, ruin=0.3, high=6.4, gaps=[('n', 1.0), ('w', 1.5)], weak='w', share='w'),
    H_('C5', 6.95, 18.5, 3.25, 13.0, 0, 35, high=6.4, gaps=[('n', -2.0), ('e', 1.5)], weak='E'),
    H_('C6', 18.5, 30.05, 3.25, 13.0, 0, 36, stair=-1, high=6.4, gaps=[('n', 2.0), ('w', 1.5)], weak='w', share='w'),
    ('bazaar', T.bazaar, (BZ, -1.0), 0, (47, 10.5), 9.4, None, 5, dict(L=44, crossing=0.0, broken=13.5, holes_s=(-19.65, -9.85, 9.07, 18.93), holes_n=(-22.15, -7.35, 7.27, 20.73), steps=((-1, -9.15), (1, -5.15)))),
    ('clock', T.clock, (4.0, -1.0), 0, (6.5, 6.5), 12.2, None, 6, {}),
    ('serai', T.serai, (62.0, -2.6), 0, (50, 38), 8.6, None, 7, {}),
    # terrace 2
    H_('D1', -85.4, -73.4, 19.5, 33.2, 0, 41, stair=1, gaps=[('e', -4.6)]),
    H_('D2', -73.4, -61.45, 19.5, 33.2, 0, 42, stair=-1, ruin=0.6, front='rooms', gaps=[('w', -4.6)], share='w'),
    H_('D3', -54.55, -30.95, 19.5, 33.2, 0, 43, upper=True, balc=True, front='rooms', mat='PlasterBlue', stair=1),
    H_('D4', -25.05, -14.0, 19.5, 33.2, 0, 44, stair=1, gaps=[('e', -4.6), ('e', 4.4)], weak='E'),
    H_('D5', -14.0, -2.95, 19.5, 33.2, 0, 45, stair=-1, ruin=0.25, gaps=[('w', -4.6), ('w', 4.4), ('n', 1.0)], weak='w', share='w'),
    H_('D6', 6.95, 18.5, 19.5, 33.2, 0, 46, front='rooms', ruin=0.55, stair=1, gaps=[('e', 4.4)]),
    H_('D7', 18.5, 30.05, 19.5, 33.2, 0, 47, stair=-1, gaps=[('w', 4.4), ('n', -1.0)], share='w'),
    H_('D8', 38.2, 50.0, 19.5, 33.2, 0, 48, stair=1, gaps=[('e', -4.6), ('e', 4.4)], weak='E'),
    H_('D9', 50.0, 61.8, 19.5, 33.2, 0, 49, front='rooms', stair=-1, ruin=0.3, gaps=[('w', -4.6), ('w', 4.4), ('e', 4.4), ('n', 2.0)], weak='w', share='w'),
    H_('D10', 61.8, 73.6, 19.5, 33.2, 0, 50, stair=1, upper=True, gaps=[('w', 4.4), ('e', -4.6)], share='w'),
    H_('D11', 73.6, 85.4, 19.5, 33.2, 0, 51, stair=-1, ruin=0.6, front='rooms', gaps=[('w', -4.6)], share='w'),
    # terrace 3: the citadel, the garden, the quarter that was shelled
    ('citadel', T.citadel, (CITADEL[0], CITADEL[1]), 0, (54, 46), 8.6, CITADEL[2], 5, {}),
    ('garden', T.garden, (18.0, 65.0), 0, (25, 41), 4.2, None, 6, {}),
    ('pavilion', T.pavilion, (18.0, 77.5), 180, (24, 16.5), 5.8, None, 7, dict(w=14.0, d=6.5)),
    H_('E1', 41.0, 53.0, 45.5, 59.0, 0, 61, front='rooms', ruin=0.7, stair=1),
    H_('E2', 58.0, 70.0, 46.0, 59.0, 0, 62, front='rooms', ruin=0.6, stair=-1, upper=True),
    ('ruins1', T.collapsed, (48.0, 72.0), 90, (23, 18), 5.0, None, 63, {}),
    H_('E3', 61.0, 73.0, 65.5, 79.0, 90, 64, front='rooms', ruin=0.65, stair=1),
    # beyond the canal: the new town, shot to its bones
    ('block3', T.skeleton, (-64.0, -78.5), 0, (27, 18.5), 8.4, None, 71, dict(w=22, d=13, floors=2, stair=1)),
    ('block4', T.skeleton, (-8.0, -78.5), 0, (27, 18.5), 8.4, None, 73, dict(w=22, d=13, floors=2, stair=-1)),
    ('ruins2', T.collapsed, (-36.0, -78.0), 0, (23, 18), 5.0, None, 74, {}),
    ('block5', T.skeleton, (54.0, -79.0), 0, (27, 18.5), 11.8, None, 75, dict(w=22, d=13, floors=3, stair=1)),
    ('ruins3', T.collapsed, (24.0, -78.0), 180, (23, 18), 5.0, None, 76, {}),
]


DRAIN_X, CIST_X = 13.2 + 4.85, -40.0                  # where the tunnels come out of the terraces' walls


def wall_of(name, x0, x1, z, h, lev, face, seed, yaw=0, t=3.4, doors=()):
    return (name, T.retain, ((x0 + x1) / 2, z), yaw, (x1 - x0 + 1.2, 11.0), h + 1.0, lev, seed, dict(L=x1 - x0, h=h, t=t, face=face, doors=[d - (x0 + x1) / 2 for d in doors if x0 < d < x1]))


def between(z, h, lev, face, gaps, x0=-PLAY - 14, x1=PLAY + 14, t=3.4, tag='R', yaw=0, only=None, doors=()):
    """A terrace wall from one end of the map to the other, open where the streets go up; in lengths of its own."""
    out, a = [], x0
    for g, w in sorted(gaps) + [(x1, 0)]:
        b = g - w / 2 + 0.2
        n = max(1, int(np.ceil((b - a) / 34)))
        for i in range(n):
            p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            f = face if only is None or only(p, q) else 'plain'
            out.append(wall_of(f'{tag}{len(out)}', p, q, z, h, lev, f, 80 + len(out) + int(abs(z)), yaw, t, doors))
        a = g + w / 2 - 0.2
    return out


STREETS1, STREETS2, STREETS3 = [(f[0], f[1]) for f in FLIGHTS[:4]], [(f[0], f[1]) for f in FLIGHTS[4:8]], [(f[0], f[1]) for f in FLIGHTS[8:]]
S += between(-19.3, 3.0, 0.0, 'shops', STREETS1, tag='low', only=lambda a, b: a > -PLAY - 4 and b < PLAY + 4)
S += between(13.0, 3.0, 3.0, 'stone', STREETS2, tag='mid')
S += between(39.0, 3.4, 6.0, 'stone', STREETS3, tag='high', doors=(CIST_X,))
S += between(-49.6, 3.5, BED, 'plain', [], t=1.7, tag='north', doors=(DRAIN_X,))
S += [(n, f, (-c[0], -60.1 - 0.0), 180, sz, hi, lv, sd, kw) for n, f, c, _, sz, hi, lv, sd, kw in between(0.0, 3.5, BED, 'plain', [], t=1.5, tag='south')]
for i, (xs, w, a, b, ya, yb, ramp) in enumerate(FLIGHTS):
    S.append((f'flight{i}', T.steps, (xs, a), 0, (w + 2.4, 2 * (b - a) + 2.4), yb - ya + 1.4, ya, 100 + i, dict(w=w, run=b - a, h=yb - ya, ramp=ramp)))
S += [
    ('serai_stair', T.side_stair, (63.4, -19.95), 0, (12, 3.4), 4.2, 0.0, 121, dict(h=3.0, run=6.4)),
    ('canal_stair1', T.side_stair, (-14.0, -50.25), 0, (13, 3.4), 4.6, BED, 122, dict(h=3.5, run=7.0)),
    ('canal_stair2', T.side_stair, (-46.0, -59.5), 0, (13, 3.4), 4.6, BED, 123, dict(h=3.5, run=7.0)),
    ('canal_stair3', T.side_stair, (56.0, -59.5), 0, (13, 3.4), 4.6, BED, 124, dict(h=3.5, run=7.0)),
    ('bridge', T.road_bridge, (34.0, -54.5), 0, (8, 16), 1.8, 0.0, 125, {}, -4.2),
    ('old_bridge', T.broken_bridge, (-28.0, -54.5), 0, (8.5, 15.5), 2.0, 0.0, 126, {}, -4.2),
]
for i, (x, z, yaw, w) in enumerate(((-85, -44, 90, 9), (85, -44, 90, 9), (-85, -22.8, 90, 6), (85, -22.8, 90, 6), (-85, -65, 90, 9), (85, -65, 90, 9), (-85, 16.4, 90, 6), (85.4, 16.4, 90, 6), (-85, 36.2, 90, 6), (85.4, 36.2, 90, 6), (-85.4, -1, 90, 8))):
    S.append((f'bar{i}', T.barricade, (x, z), yaw, (w + 3.4, 7.5), 3.6, None, 130 + i, dict(w=w)))
# houses nobody enters: the city goes on past the edge of the map
EDGE = [(-95, -33), (-95, -11.5), (-95, 8), (-95, 26.5), (-94.5, 52), (-94.5, 69), (95, -33), (95, -11.5), (95, 8), (95, 26.5), (95, 50), (95, 67), (-78, 95), (-60, 96), (-40, 97), (-19, 96), (0, 95.5), (18, 95.5), (37, 95), (56, 95.5), (75, 95), (92, 92), (-92, 92), (-90, -80), (-26, -96), (10, -96), (80, -96), (-50, -96), (84, -78), (38, -97)]
for i, (x, z) in enumerate(EDGE):
    w, d, h = 10.0 + (i * 7) % 5, 9.5 + (i * 3) % 4, (6.6, 7.0, 9.7, 6.4)[i % 4] if z < 80 else 6.6
    S.append((f'edge{i}', T.closed_house, (x, z), 90 if abs(x) > 90 and i % 2 else 0, (w + 1.5, d + 1.5), h + 3.2, None, 150 + i, dict(w=w, d=d, h=h)))

DRAIN = dict(x=DRAIN_X, z0=-52.0, z1=-29.6)
CIST = dict(x=CIST_X, floor=5.6, z0=38.0)
HOLES = [      # no ground here: (x, z, w, d)
    (DRAIN['x'], -30.45, 1.7, 5.6), (DRAIN['x'], -48.9, 1.7, 1.3), (CIST['x'], 40.6, 2.2, 3.6), (CIST['x'] + 11.6, 63.2, 1.8, 8.6),
]


def make_land():
    g = L.Land(HALF, 0.5)
    g.set(lie)
    g.sheer = 1.1
    for c in CRATERS:
        g.crater(*c)
    box = lambda cx, cz, w, d: (lambda x, z: np.minimum(w / 2 - np.abs(x - cx), d / 2 - np.abs(z - cz)))
    g.holes += [box(*h) for h in HOLES]
    g.dense += [(h[0], h[1], max(h[2], h[3]) / 2 + 0.7) for h in HOLES]
    return g


CRATERS = [(-20, -44.5, 2.6, 0.7), (52, -44, 3.0, 0.8), (6, -65.5, 3.4, 0.9), (-58, -64, 2.6, 0.7), (72, -66, 3.0, 0.9), (-8, -23, 1.7, 0.4), (-68, 8.0, 1.9, 0.4), (54, 62, 2.6, 0.7), (76, 60, 3.0, 0.8), (-24, 36, 1.7, 0.35), (12, 0.6, 1.9, 0.4), (58, 80, 2.4, 0.7), (-6, 60, 2.4, 0.6)]
LAND = None


def ground(x, z):
    return LAND.y(x, z)


def dig(s, a, b, w, h, ya, yb, wobble=0.0, crown=True):
    """A passage from a to b (world x, z), its floor from ya to yb."""
    o = np.array((s.at[0], s.at[2]))
    a, b = np.array(a, float) - o, np.array(b, float) - o
    d = b - a
    n = np.hypot(*d)
    ex, ez = d / n

    def f(X, Y, Z):
        t = (X - a[0]) * ex + (Z - a[1]) * ez
        u = -(X - a[0]) * ez + (Z - a[1]) * ex + wobble * np.sin(t * 0.4)
        y0 = ya + (yb - ya) * np.clip(t / n, 0, 1)
        half = w / 2
        up = np.maximum(Y - (y0 + h - half), 0)
        return np.maximum(np.maximum((np.sqrt((u / half) ** 2 + (up / half) ** 2) - 1) * half, y0 - Y), np.maximum(-t, t - n))
    m = w
    s.cut(f, (min(a[0], b[0]) - m, min(ya, yb) - 0.3, min(a[1], b[1]) - m), (max(a[0], b[0]) + m, max(ya, yb) + h + 0.3, max(a[1], b[1]) + m), k=0.05)


def under(which):
    """The two ways under the city, dug out of solid blocks: the drain of the bath, the cistern of the citadel."""
    if which == 'drain':
        x = DRAIN['x']
        s = Site('drain', (x, 0, -39.5), 0, (8.0, 25.0), low=-4.4, high=0.9, res=0.17, seed=140, wear=0.6, solid=True)
        s.m[:] = M['CityBrick']
        dig(s, (x, -52), (x, -34.6), 2.0, 2.35, BED + 0.05, BED + 0.30)
        s.hole((0, -0.9, -30.4 + 39.5), (1.5, 5.4, 5.6), k=0.02)
        s.hole((0, -1.80, -33.6 + 39.5), (1.7, 3.0, 3.0), arch=0.4, k=0.03)
        s.stairs((0, -34.6 + 39.5), (0, -27.9 + 39.5), BED + 0.25, 0.0, w=1.7, mat='Paving', solid=False, rise=0.24)
        s.box((0, -0.06, -42 + 39.5), (0.1, 0.02, 0.1), mat='Paving', r=0.0)
        rim = [(x, -30.45, 1.7, 5.6)]
        mouth = lambda m: m[:, 2] < -49.5
    else:
        x, y = CIST['x'], CIST['floor']
        zc = 57.5
        s = Site('cistern', (x + 3.0, 0, zc), 0, (30.0, 41.0), low=y - 1.0, high=12.9, res=0.2, seed=141, wear=0.6, solid=True)
        s.m[:] = M['CityBrick']
        dig(s, (x, 36.5), (x, 53.0), 2.1, 2.5, 6.0, y + 0.02)
        X0, Z0 = x - s.at[0], 57.5 - zc
        s.hole((X0, y + 1.9, Z0), (13.5, 3.8, 11.0), k=0.05)                    # the hall of the water, vaults on pillars
        for qx in (-1, 1):
            for qz in (-1, 1):
                s.box((X0 + qx * 2.6, y + 1.9, Z0 + qz * 2.1), (1.0, 4.2, 1.0), mat='CityBrick', r=0.06)
                for a, sz in ((0, (13.5, 0.8, 0.7)), (1, (0.7, 0.8, 11.0))):
                    s.box((X0 if a == 0 else X0 + qx * 2.6, y + 3.6, Z0 + qz * 2.1 if a == 0 else Z0), sz, mat='CityBrick', r=0.06)
        s.hole((X0, y + 0.0, Z0 + 0.2), (3.6, 0.9, 6.0), k=0.03)                  # what is left of the water's basin
        for px, pz in ((-3.6, 3.0), (3.4, -3.2)):
            s.drum((X0 + px, Z0 + pz), 0.5, y + 3.0, 13.5, k=0.05)                # shafts: light, and a way to drop in
        ex = x + 11.6
        dig(s, (x + 5.5, 57.5), (ex + 0.9, 57.5), 1.9, 2.4, y + 0.02, y + 0.02)
        a, b = 57.4, 67.4
        s.hole((ex - s.at[0], (y + 13) / 2 + 1.2, 63.2 - zc), (1.6, 13 - y - 1.4, 8.6), k=0.02)
        dig(s, (ex, 56.6), (ex, 61.5), 1.8, 2.5, y + 0.02, y + 2.2)
        s.stairs((ex - s.at[0], a - zc + 0.6), (ex - s.at[0], b - zc), y + 0.02, 12.0, w=1.8, mat='Paving', solid=False, rise=0.27)
        rim = [HOLES[2], HOLES[3]]
        mouth = lambda m: m[:, 2] < 39.4
    out = []
    for e in (0.022, 0.06):
        m = s.mesh(e)
        mid = m['p'][m['f']].mean(1)
        top = mid[:, 1] > ground(mid[:, 0], mid[:, 2]) - 0.12
        near = np.zeros(len(mid), bool)
        for hx, hz, hw, hd in rim:
            near |= (np.abs(mid[:, 0] - hx) < hw / 2 + 0.25) & (np.abs(mid[:, 2] - hz) < hd / 2 + 0.25)
        ends = (np.abs(mid[:, [0, 2]] - s.at[[0, 2]]) > np.array(s.n)[[0, 2]] * s.res / 2 - 3.2 * s.res).any(1) | (mid[:, 1] < s.o[1] + 2.5 * s.res)
        ok = (~top | near) & ~mouth(mid) & ~ends
        m['f'], m['m'] = m['f'][ok], m['m'][ok]
        out.append(m)
    return s, out


def raise_site(job):
    global LAND
    if LAND is None:
        LAND = make_land()
    kind, i = job
    if kind == 'under':
        s, (near, far) = under(i)
        name = i
    else:
        name, fn, (cx, cz), yaw, size, high, lev, seed, kw = S[i][:9]
        low = S[i][9] if len(S[i]) > 9 else -0.8
        lev = float(terrace(np.array(float(cz)))) if lev is None else lev
        res = 0.17 if size[0] < 30 else 0.19
        if name.startswith('edge'):
            res = 0.24
        s = Site(name, (cx, lev, cz), yaw, size, low=low, high=high, res=res, seed=seed, wear=0.45 if not name.startswith(('edge', 'low', 'mid', 'high', 'north', 'south')) else 0.35)
        fn(s, **kw)
        under_ = ground if not name.startswith(('flight', 'bridge', 'old_bridge')) else None
        near, far = s.mesh(0.026, under_), s.mesh(0.06, under_)
    out = dict(name=name, near=near, far=far, trims=s.trims(), rubble=s.rubble() if kind != 'under' else [],
               props=[(w, s.to_world(p)[0], (y + s.yaw) % 360, k) for w, p, y, k in s.props], marks={k: [s.to_world(p)[0] for p in v] for k, v in s.marks.items()}, breaks=s.broken_places())
    j = int(np.clip(round((0.45 - s.o[1]) / s.res), 0, s.n[1] - 1))
    out['plan'] = (s.d[:, j, :] < 0, s.o[[0, 2]], s.res, s.at, s.yaw)
    return out


# ---------------------------------------------------------------- boards from roof to roof, wires, washing, cloths over the lanes
def board(a, b, w=0.95, y_up=0.05):
    """Boards laid from a to b (x, y, z): three of them, not quite straight."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    l = np.linalg.norm(d)
    yaw, tilt = np.degrees(np.arctan2(d[0], d[2])), -np.degrees(np.arcsin(d[1] / l))
    from kit import _rx
    rng = np.random.default_rng(int(abs(a[0] * 31 + a[2] * 17)) + 1)
    out = []
    for i in range(3):
        off = (i - 1) * w / 3
        m = box_mesh((w / 3 - 0.025, 0.06, l + rng.uniform(-0.2, 0.5)))
        R = turn(yaw + rng.normal(0, 0.6)) @ _rx(tilt)
        p = (R @ (m['p'] + (off, 0, 0)).T).T + (a + b) / 2 + (0, y_up + rng.uniform(0, 0.02), 0)
        out.append(dict(p=p.astype(np.float32), n=(R @ m['n'].T).T.astype(np.float32), uv=m['uv'], c=np.tile(np.array([[0, 0, 1, 0.]], np.float32), (len(p), 1)), f=m['f'], m=np.full(len(m['f']), M['Wood']), collide=True))
    return out


R1, R2 = 3 + TOP, 6 + TOP
BOARDS = [((-31.9, R1, -16.0), (-24.1, R1, -16.0)), ((-62.4, R1, -7.6), (-53.6, R1, -7.6)), ((-31.9, R1, 9.6), (-24.1, R1, 9.6)), ((-40.7, 6.72, -27.3), (-39.0, R1, -17.9)),
          ((-7.5, R2, 32.3), (-7.5, 9.42, 39.9)), ((23.3, R2, 32.3), (23.3, 9.42, 39.9)), ((57.9, R2, 32.3), (57.9, 9.42, 39.9)), ((5.9, R1, -7.6), (7.9, R1, -7.6)) if False else ((-26.0, 9.42, 27.0), (-24.4, 9.42, 27.0)) if False else ((62.0, 6.05, 13.6), (62.0, 6.78, 11.7))]
WIRES = [((-55, 5.6, -24), (-31, 5.2, -23)), ((-24, 5.4, -23), (0, 5.4, -24)), ((8, 5.4, -23), (30, 5.6, -24)), ((-55, 9.6, 17), (-32, 9.4, 18)), ((-24, 9.6, 17), (-4, 9.4, 18)), ((8, 9.6, 18), (29, 9.4, 17)), ((40, 9.6, 17), (62, 9.4, 18)), ((62, 9.4, 18), (84, 9.6, 17)), ((-54, 12.4, 36), (-26, 12.2, 36)), ((9, 12.4, 36), (30, 12.2, 36)), ((39, 9.4, 36), (84, 12.2, 36)), ((8, 6.6, 3), (4, 9.4, -1)), ((4, 9.4, -1), (8, 6.6, -5))]
LINES = [((-23.5, -33), (-15.5, -33)), ((-12.6, -33.2), (-4.6, -33.2)), ((-71.8, -12), (-63.4, -12)), ((8.6, -12), (17.0, -12)), ((-83.8, 26.4), (-75, 26.4)), ((-23.5, 26.4), (-15.4, 26.4)), ((20.2, 26.4), (28.6, 26.4)), ((39.8, 26.4), (48.4, 26.4)), ((63.4, 26.4), (72.0, 26.4))]
OVER = [      # cloths and carpets hung out: x, z, y over the ground, along (x, z), width, height, what
    (-83, -5.0 + 0.45, 2.6, 1, 0, 1.7, 1.9, 'Carpet'), (-76, -4.5, 2.5, 1, 0, 1.5, 1.7, 'Cloth'), (-66, -4.5, 2.55, 1, 0, 1.6, 2.0, 'Carpet'), (10, -4.5, 2.5, 1, 0, 1.6, 1.9, 'Carpet'), (22, -4.5, 2.5, 1, 0, 1.5, 1.7, 'Cloth'), (9.5, 2.55, 2.5, 1, 0, 1.6, 1.9, 'Carpet'), (25, 2.55, 2.5, 1, 0, 1.4, 1.8, 'Cloth'),
    (-20, 18.9, 2.5, 1, 0, 1.6, 1.9, 'Carpet'), (44, 18.9, 2.5, 1, 0, 1.6, 1.9, 'Cloth'), (66, 18.9, 2.5, 1, 0, 1.7, 1.9, 'Carpet'), (-80, 18.9, 2.5, 1, 0, 1.6, 1.8, 'Cloth'), (24, 18.9, 2.5, 1, 0, 1.5, 1.8, 'Carpet'), (-20.5, -40.7, 2.5, 1, 0, 1.6, 1.9, 'Carpet'), (-8, -40.7, 2.5, 1, 0, 1.6, 1.9, 'Cloth')]


def wire(a, b, sag=0.9, n=9):
    a, b = np.array(a, float), np.array(b, float)
    t = np.linspace(0, 1, n)[:, None]
    q = a * (1 - t) + b * t
    q[:, 1] -= sag * 4 * t[:, 0] * (1 - t[:, 0])
    p, f = [], []
    for v in q:
        p += [v + (0, 0.016, 0), v - (0, 0.016, 0)]
    for i in range(n - 1):
        k = 2 * i
        f += [(k, k + 2, k + 1), (k + 1, k + 2, k + 3), (k, k + 1, k + 2), (k + 1, k + 3, k + 2)]
    p = np.array(p, np.float32)
    return dict(p=p, n=np.tile(np.array([[0, 1, 0]], np.float32), (len(p), 1)), uv=np.zeros((len(p), 2), np.float32), c=np.tile(np.array([[0, 0, 1, 0]], np.float32), (len(p), 1)), f=np.array(f), m=np.full(len(f), M['Iron']), collide=False)


def sail(x, z0, z1, y0, y1, w):
    """A cloth stretched over a lane, sagging."""
    nx, nz = 4, 6
    u, v = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, nz + 1), indexing='ij')
    p = np.stack([x + (u - 0.5) * w * (1 - 0.18 * np.sin(np.pi * v)), y0 + (y1 - y0) * v - 0.55 * np.sin(np.pi * v) * (0.6 + 0.4 * np.sin(np.pi * u)), z0 + (z1 - z0) * v], -1)
    nn = np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0))
    nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
    nn = np.where(nn[..., 1:2] < 0, -nn, nn).reshape(-1, 3)
    i, j = [q.ravel() for q in np.meshgrid(np.arange(nx), np.arange(nz), indexing='ij')]
    k = nz + 1
    f = np.concatenate([np.stack([i * k + j, i * k + j + 1, (i + 1) * k + j + 1], 1), np.stack([i * k + j, (i + 1) * k + j + 1, (i + 1) * k + j], 1)])
    q = p.reshape(-1, 3)
    N = len(q)
    return dict(p=np.concatenate([q, q]).astype(np.float32), n=np.concatenate([nn, -nn]).astype(np.float32), uv=np.tile(np.stack([v.ravel() * 2, u.ravel()], 1), (2, 1)).astype(np.float32), c=np.tile(np.array([[0, 0, 1, 0]], np.float32), (2 * N, 1)),
                    f=np.concatenate([f, f[:, ::-1] + N]), m=np.full(2 * len(f), M['Awning']), collide=False)


def dressing():
    rng = np.random.default_rng(17)
    out = [m for a, b in BOARDS for m in board(a, b)] + [wire(a, b) for a, b in WIRES]
    for (x0, z0), (x1, z1) in LINES:
        y = float(ground(x0, z0)) + 2.15
        a, b = np.array((x0, y, z0)), np.array((x1, y, z1))
        out.append(wire(a, b, 0.12))
        n, d, u = np.linalg.norm(b - a), (b - a) / np.linalg.norm(b - a), 0.6
        while u < n - 1.2:
            w = rng.uniform(0.7, 1.4)
            out.append(V.cloth_sheet(a + d * u - (0, 0.06, 0), d, w, rng.uniform(0.8, 1.35), rng))
            u += w + rng.uniform(0.1, 0.8)
    for x, z, y, dx, dz, w, h, mat in OVER:
        out.append(V.cloth_sheet((x, float(ground(x, z)) + y, z), np.array((dx, 0, dz), float), w, h, rng, mat=mat, belly=0.03))
    # sails of cloth stretched over the lower street and the lane of terrace 2
    for x, z0, z1, y0, y1, w in ((-50, -25.6, -19.0, 3.6, 4.4, 3.2), (-20, -25.8, -19.0, 3.9, 4.6, 3.6), (-8.5, -25.8, -19.0, 4.0, 4.5, 2.8), (12, -26.0, -19.0, 3.4, 4.6, 3.4), (26, -25.8, -19.0, 3.9, 4.5, 3.0)):
        out.append(sail(x, z0, z1, y0, y1, w))
    return out


# ---------------------------------------------------------------- the painted ground
def paint(g, built):
    from scipy.ndimage import map_coordinates, distance_transform_edt
    P = L.Paint(g)
    x, z, r = P.x, P.z, P.r
    y = g.y(x, z).astype(np.float32)
    col = lambda c, a=0.05, b=0.04: np.array(c) * (1 + a * r['small'][..., None] + b * r['mid'][..., None])
    P.fill(np.array((0.600, 0.530, 0.435)))
    P.shade(1 + 0.055 * r['wide'] + 0.045 * r['mid'] + 0.03 * r['small'])
    pave = P.tex('Paving', 3.0)
    con = P.tex('WarConcrete', 4.0)
    # the paved ways: stones worn and half under dust; P.grass is here how much of the ground is stone (the second grain)
    ways = [(-86, 86, -26.2, -19.2), (-86, 86, -5.2, 3.2), (-86, 86, 13.2, 19.3), (-86, 86, 33.3, 42.0), (40, 84, -18.5, 13.5)] + [(f[0] - f[1] / 2, f[0] + f[1] / 2, f[2] - 0.5, f[3] + 0.5) for f in FLIGHTS] + [(f[0] - f[1] / 2, f[0] + f[1] / 2, -48, 50) for f in FLIGHTS[:3]]
    k = np.zeros_like(x)
    for x0, x1, z0, z1 in ways:
        k = np.maximum(k, smooth(0.5, -0.6, np.maximum(np.maximum(x0 - x, x - x1), np.maximum(z0 - z, z - z1)) + 0.4 * r['mid']))
    dusty = np.clip(0.30 + 0.30 * r['spots'] + 0.22 * r['wide2'], 0.05, 0.95)
    P.mix(pave * 1.02, k * (1 - 0.72 * dusty), None)
    P.grass = np.maximum(P.grass, k * (1 - 0.8 * dusty))
    # the canal road and the boulevard: broken asphalt under dust
    for z0, z1 in ((-48.3, -40.6), (-71.2, -61.2)):
        q = smooth(0.8, -0.5, np.maximum(z0 - z, z - z1) + 0.5 * r['mid'])
        P.mix(con * np.array((0.62, 0.62, 0.64)), q * (0.88 - 0.55 * dusty), 0.0)
        P.shade(1 - 0.35 * q * smooth(0.05, 0.0, np.abs(r['mid'] - 0.35)) * smooth(0.2, 0.8, r['spots']))
        for off in (-1.6, 0.2, 1.7, 3.0):                      # tracks
            c = (z0 + z1) / 2 + off + 0.35 * np.sin(x / 9)
            P.mix(col((0.62, 0.555, 0.46)), q * np.exp(-((z - c) / 0.34) ** 2) * 0.35)
    # the canal: dried mud, cracks, a last dark thread of water, rubbish on its banks
    d = np.maximum(-60.2 - z, z + 48.8)
    q = smooth(0.2, -0.3, d)
    P.mix(col((0.455, 0.400, 0.315)), q, 0.0)
    mid = np.abs(z + 54.6 + 1.3 * np.sin(x / 11) + 0.8 * r['mid'])
    P.mix(np.array((0.235, 0.215, 0.165)), q * smooth(1.7, 0.7, mid) * 0.9, 0.0)
    P.mix(np.array((0.33, 0.36, 0.18)), q * smooth(2.7, 1.8, mid) * smooth(1.2, 1.9, mid) * np.clip(0.6 + 0.5 * r['spots'], 0, 1) * 0.7, 0.0)
    # the garden: earth, dry lawns
    gx, gz = 18.0, 65.0
    q = smooth(0.5, -0.5, np.maximum(np.abs(x - gx) - 10.6, np.abs(z - gz) - 18.6) + 0.4 * r['mid'])
    P.mix(col((0.470, 0.435, 0.270), 0.10, 0.10), q * 0.85, 0.0)
    # terrace 3 and the hill: bare trodden earth
    hill = P.tex('Hillside', 60.0)
    out = smooth(PLAY - 2, HALF - 4, np.maximum(np.abs(x), np.abs(z)))
    P.mix(hill, np.clip(out + 0.25 * (z > 43), 0, 1), 0.0)
    # walls: rubbish, plaster dust and damp along them, clean floors in the houses
    plan = np.zeros(x.shape, bool)
    inside = np.zeros(x.shape, np.float32)
    lvl = terrace(z)
    for bd in built:
        m, o, res, at, yaw = bd['plan']
        if bd['name'] in ('drain', 'cistern') or bd['name'].startswith(('north', 'south', 'canal', 'bridge', 'old_bridge')):
            continue
        W = turn(yaw)
        R = max(m.shape[0], m.shape[1]) * res / 2 + 1
        i0, i1 = [int(np.clip((at[2] + s * R + HALF) / P.px, 0, P.size)) for s in (-1, 1)]
        j0, j1 = [int(np.clip((at[0] + s * R + HALF) / P.px, 0, P.size)) for s in (-1, 1)]
        e = (slice(i0, i1), slice(j0, j1))
        lx = (x[e] - at[0]) * W[0, 0] + (z[e] - at[2]) * W[2, 0]
        lz = (x[e] - at[0]) * W[0, 2] + (z[e] - at[2]) * W[2, 2]
        c = np.stack([(lx - o[0]) / res, (lz - o[1]) / res])
        ok = (c[0] >= 0) & (c[1] >= 0) & (c[0] <= m.shape[0] - 1) & (c[1] <= m.shape[1] - 1)
        plan[e] |= ok & (map_coordinates(m.astype(np.float32), c, order=1, mode='constant') > 0.5)
        if bd['name'][0] in 'ABCDE' and bd['name'][1:].isdigit():
            w, dd = [(q - v) / 2 for q, v in zip(next(s[4] for s in S if s[0] == bd['name']), (3.4, 4.6))]
            inside[e] = np.maximum(inside[e], ok * smooth(0.2, -0.2, np.maximum(np.abs(lx) - w, np.abs(lz) - dd)))
    P.mix(col((0.590, 0.505, 0.395)), inside * 0.92, 0.0)
    P.mix(np.array((0.70, 0.60, 0.38)), inside * smooth(1.0, 1.9, r['spots']) * 0.3, 0.0)
    dist = distance_transform_edt(~plan) * P.px
    P.mix(col((0.640, 0.590, 0.515)), smooth(1.9, 0.1, dist + 0.5 * r['mid']) * np.clip(0.55 + 0.35 * r['spots'], 0, 1) * 0.8, 0.0)
    P.shade(1 - 0.32 * smooth(0.6, 0.0, dist))
    weeds = smooth(0.8, 0.15, dist) * smooth(0.6, 1.5, r['spots'] + r['mid'] * 0.4) * (1 - inside)
    P.mix(np.array((0.40, 0.41, 0.23)), weeds * 0.5, 0.2)
    # rubbish and bits of brick lying about, oil, soot
    bits = smooth(1.75, 2.1, r['small'] + 0.4 * r['spots'])
    P.mix(np.array((0.50, 0.41, 0.33)), bits * 0.40, None)
    P.shade(1 - 0.22 * smooth(1.1, 1.9, r['wide2']) * k)
    for cx, cz, cr, _ in CRATERS:
        q = np.hypot(x - cx, z - cz) / cr
        rays = 0.5 + 0.5 * np.sin(np.arctan2(z - cz, x - cx) * 11 + 3 * r['mid'])
        P.mix(np.array((0.44, 0.38, 0.31)), smooth(1.5, 0.8, q + 0.15 * r['mid']) * 0.8, 0.0)
        P.shade(1 - 0.52 * smooth(0.95, 0.2, q + 0.12 * r['small']) - 0.20 * smooth(2.4, 1.0, q + 0.4 * rays) * smooth(0.9, 1.1, q))
    P.rgb = np.clip(P.rgb, 0.04, 0.92)
    return P, dist, inside


def grow(dist_at, rng):
    trees = []

    def tree(kind, x, z, s=1.0):
        trees.append((kind, float(x), float(z), float(rng.uniform(0, 360)), float(s * rng.uniform(0.9, 1.1))))
    tree('chinar', -76.0, 8.2, 0.78)                                               # the plane tree of the tea garden
    for x, z in ((-65, 9.5), (-19.5, -33.0), (24, -12.0), (-36, 26.0), (-20, 27.0), (24, 26.4), (56.5, 26.4), (72, 4.0), (51, -10)):
        tree('mulberry', x, z, 0.75)
    for x in (9.8, 14.4, 21.6, 26.2):                                              # the garden: almonds and mulberries in rows
        for z in (49.5, 54.5, 65.0, 70.0):
            tree('almond' if (x + z) % 2 < 1 else 'mulberry', x, z, 0.85)
    for x in np.arange(-80, 82, 13.0):                                             # what is left of the boulevard's planes
        if abs(x - 34) > 5 and abs(x + 28) > 4:
            tree('dead' if rng.random() < 0.5 else 'mulberry', x, -62.3, 0.95)
    for x, z in ((-6, 53), (-8, 74), (38.5, 62), (56, 61.5), (80, 48), (80, 72), (56, 81), (-78, 60), (-76, 78), (-4, -45), (74, -46), (-66, -46)):
        tree('dead' if (int(x) + int(z)) % 3 == 0 else 'mulberry', x, z, 0.9)
    for _ in range(60):
        a, q = rng.uniform(0, 2 * np.pi), rng.uniform(112, 230)
        x, z = q * np.cos(a), q * np.sin(a)
        tree('poplar' if rng.random() < 0.6 else 'mulberry', x, z)
    grass = {}

    def tuft(cell, w, h, x, z, s, sway=0.5):
        m = grass.setdefault((int(np.floor(x / 24)), int(np.floor(z / 24))), plants.Mesh())
        plants.tuft(cell, w, h, 2, rng, m, (x, float(ground(x, z)), z), rng.uniform(0, np.pi), s, tilt=rng.uniform(-0.15, 0.15), sway=sway, shade=0.62)
    n = 0
    while n < 2600:
        x, z = rng.uniform(-PLAY - 2, PLAY + 2, 2)
        n += 1
        if -60 < z < -49.6:                                                          # the canal
            if abs(z + 54.6 + 1.3 * np.sin(x / 11)) > 1.4 and rng.random() < 0.8:
                tuft('green' if rng.random() < 0.6 else 'shrub' if rng.random() < 0.5 else 'dry', 0.95, 0.62, x, z, rng.uniform(0.7, 1.5))
            continue
        wall = dist_at(x, z)
        if wall < 0.25:
            continue
        if 6.8 < x < 29.2 and 46.5 < z < 74:
            tuft('green' if rng.random() < 0.45 else 'dry', 0.8, 0.40, x, z, rng.uniform(0.6, 1.2))
        elif wall < 0.9 and rng.random() < 0.55 or z > 43 and rng.random() < 0.35 or rng.random() < 0.04:
            tuft('dry' if rng.random() < 0.65 else 'green' if rng.random() < 0.6 else 'sage', 0.8, 0.42, x, z, rng.uniform(0.5, 1.15))
    return trees, grass


def hill_houses():
    """The poor quarters climbing the hills round the city: hundreds of small box houses with dark windows."""
    rng = np.random.default_rng(29)
    out = []
    n = 0
    while n < 560:
        a = rng.uniform(-0.25 * np.pi, 1.25 * np.pi)
        q = rng.uniform(118, 285)
        x, z = q * np.cos(a), q * np.sin(a)
        if max(abs(x), abs(z)) < 112 or L.n2(x, z, 11.0, seed=21) < -0.35:
            continue
        w, d, h = rng.uniform(6, 11), rng.uniform(5.5, 8.5), rng.uniform(3.2, 6.2)
        y = float(min(lie(x + u, z + v) for u in (-4, 4) for v in (-3, 3)))
        b = box_mesh((w, h + 3.0, d))
        keep = b['n'][b['f']].mean(1)[:, 1] > -0.5
        R = turn(np.degrees(np.arctan2(x, z)) + rng.normal(0, 14))
        p = (R @ b['p'].T).T + (x, y + h / 2 - 0.4, z)
        c = np.tile(np.array([[rng.uniform(0, 0.5), rng.uniform(0, 0.35), rng.uniform(0.8, 1.0), rng.uniform(0, 0.4)]], np.float32), (len(p), 1))
        mat = rng.choice(['Kahgel', 'WarPlaster', 'MudBrick', 'PlasterOchre'], p=[.45, .22, .25, .08])
        out.append(dict(p=p.astype(np.float32), n=(R @ b['n'].T).T.astype(np.float32), uv=b['uv'], c=c, f=b['f'][keep], m=np.full(int(keep.sum()), M[mat])))
        for i in range(int(rng.integers(2, 5))):                       # windows and doors towards the city
            u = (i + 0.5) / 4 * w - w / 2
            e = box_mesh((0.9, 1.1, 0.1))
            for s_ in (-1,):
                pp = (R @ (e['p'] + (u, 1.0 - h * 0.1 + 0.2, s_ * d / 2)).T).T + (x, y + h / 2 - 0.4, z)
                out.append(dict(p=pp.astype(np.float32), n=(R @ e['n'].T).T.astype(np.float32), uv=e['uv'], c=np.tile(np.array([[0, 0.9, 0.3, 0]], np.float32), (len(pp), 1)), f=e['f'], m=np.full(len(e['f']), M['Iron'])))
        n += 1
    return V.join(out)


VIEWS = [      # name, time of day, from, to (height None: a man's eyes there)
    ('lower-street', 0, (-34, None, -23), (0, 2.0, -21.5)), ('grand-stairs', 0, (2, None, -27), (3, 5.0, 0)), ('bazaar', 0, (-46, None, -1), (-10, 4.6, -1)), ('crossing', 0, (-33, None, -1.6), (-22, 5.5, 0.5)), ('square', 0, (22, None, -2.5), (2, 6.5, 0)),
    ('serai', 0, (47, None, -11), (74, 6.0, 5)), ('serai-gallery', 0, (56, 8.4, -16.5), (74, 3.5, 8)), ('mansion', 0, (-56.5, None, 36.6), (-38, 9.0, 34)), ('lane', 0, (-4, None, 16.6), (-26, 7.6, 17)), ('roofs-south', 0, (-20, 11.2, 22), (-6, -1.0, -40)), ('roofs-row-b', 0, (-50, 8.2, -9), (-14, 5.0, -17)),
    ('citadel-gate', 0, (-6, None, 62), (-20, 14.5, 66)), ('citadel-court', 0, (-24, None, 60), (-50, 15, 72)), ('from-the-citadel', 0, (-38, 18.0, 48.4), (6, -2, -20)), ('garden', 0, (18, None, 49.5), (18, 11.0, 78)), ('shelled-quarter', 0, (56, None, 43.6), (62, 11, 70)), ('canal', 0, (-8, -1.8, -54), (-34, -1.0, -55)),
    ('boulevard', 0, (-20, None, -66), (40, 2.0, -72)), ('cinema', 0, (-50, None, -44), (-70, 4.0, -33)), ('cistern', 0, (-45, 7.4, 53.6), (-34, 7.6, 60)), ('tea-garden', 0, (-84, None, 4.5), (-64, 4.5, 9)), ('lower-bridge', 0, (44, None, -46), (30, -0.5, -58)),
    ('sunset-stairs', 1, (2, None, 46), (2, 0, -20)), ('sunset-citadel', 1, (-8, 11.4, 22), (-42, 16, 60)), ('night-square', 2, (22, None, -2.5), (2, 6.0, 0)), ('all', 0, (74, 74, -118), (-6, 0, 0)),
]
AMMO = [(-46, -44), (47, -23), (-30, -65), (70, -63), (9, 1.6), (62, -10), (-60, 1.5), (-10, 17), (45, 36.5), (-30, 60), (24, 60), (78, 62), (-76, 36)]
BAGS = [(-36, -44.5, 180), (8, -44, 0), (62, -45, 20), (-50, -65, 170), (40, -64.5, 200), (14, -3.4, 90), (45.5, -9, 80), (-72, -1, 95), (-44, 36.4, 5), (12, 36.2, 185), (-12, 55, 250), (40, 56, 100), (70, 62.5, 10), (-66, 43.6, 200)]
LAMPS = [(-21, -40.9, 2.7), (-9, -40.9, 2.7), (-47, -20.2, 2.8), (-36, -20.2, 2.8), (-20, -20.2, 2.8), (-9, -20.2, 2.8), (12, -20.2, 2.8), (25, -20.2, 2.8), (-80, -4.4, 2.6), (-67, -4.4, 2.6), (10, -4.4, 2.6), (16, -4.4, 2.6), (24, -4.4, 2.6), (12, 2.4, 2.6), (24, 2.4, 2.6), (-42, -1, 3.6), (-34, -1, 3.6), (-20, -1, 3.6), (-12, -1, 3.6),
         (-80, 18.7, 2.6), (-20, 18.7, 2.6), (-8, 18.7, 2.6), (24, 18.7, 2.6), (44, 18.7, 2.6), (67, 18.7, 2.6), (45.5, 8.2, 2.6), (62, -12.9, 2.6), (62, 7.7, 2.6), (-40, 45.6, 1.9), (18, 73.6, 2.9), (-49, 65.3, 2.7)]
THINGS = [('car', -52, -45.5, 84, 1), ('car', 16, -46.2, 260, 1), ('car', -24, -68.4, 75, 1), ('car', 48, -66, 110, 1), ('car', 38.5, -23.2, 20, 1), ('car', 19, -0.8, 40, 1), ('car', 26, 36.3, 95, 1), ('car', -72, -65.5, 280, 1), ('cart', -66, -2.6, 100, 1), ('cart', -14, 16.4, 80, 1), ('cart', 52, 16.6, 255, 1), ('cart', -9, -22.4, 95, 1),
          ('barrier', 20, -44, 90, 1.1), ('barrier', 23, -45.6, 82, 1.1), ('barrier', 31.6, -47, 5, 1.1), ('barrier', 36.6, -61.5, 175, 1.1), ('barrier', -30, -47.4, 10, 1.1), ('barrier', -14, -66, 95, 1.1), ('barrier', -10, -64, 80, 1.1), ('barrier', 74, -43, 70, 1.1), ('barrier', 33, 35, 8, 1.1), ('barrier', 7.5, 36.8, 95, 1.1),
          ('barrel', 28.8, -23.6, 0, 1), ('barrel', 29.4, -23.0, 40, 1), ('barrel', -56, -43.6, 0, 1), ('barrel', 60, -61.6, 0, 1), ('barrel', 38, 17.4, 0, 1), ('tyre', 30.0, -44, 0, 1), ('tyre', 39.8, -44.4, 0, 1), ('tyre', -5, -67, 0, 1), ('crate_b', -40, -24.6, 10, 1), ('crate_b', -40.6, -23.8, 60, 1), ('crate', 27.4, -0.4, 10, 1), ('crate_b', 12, 16.6, 30, 1), ('crate', -62.4, 35, 0, 1),
          ('charpoy', -80, 6, 80, 1), ('charpoy', -73, 6.2, 100, 1), ('charpoy', -80, 10.8, 100, 1), ('charpoy', -69, 7.4, 0, 1), ('table', -76.4, 5.2, 20, 1), ('brass', -76.4, 5.2, 0, 1), ('stove', -63.4, 12.0, 0, 1), ('table', -70, 10.4, 60, 1), ('basket', 28.9, 1.8, 0, 1), ('sack', -13, 17.9, 0, 1), ('sack_b', -13.5, 17.6, 60, 1), ('trunk', 40, 76, 20, 1.2), ('trunk', -30, -57, 80, 1.1)]


def build(workers=4):
    global LAND
    t = time.time()
    LAND = make_land()
    jobs = [('site', i) for i in range(len(S))] + [('under', 'drain'), ('under', 'cistern')]
    size = lambda j: 9e9 if j[0] == 'under' else -1 if False else S[j[1]][4][0] * S[j[1]][4][1] * S[j[1]][5]
    jobs.sort(key=size, reverse=True)
    os.environ['NUMBA_NUM_THREADS'] = '1'
    with get_context('spawn').Pool(workers) as pool:
        built = pool.map(raise_site, jobs, chunksize=1)
    del os.environ['NUMBA_NUM_THREADS']
    big = sorted(((len(b['near']['f']), b['name']) for b in built), reverse=True)
    print('buildings %.1f s' % (time.time() - t), sum(b[0] for b in big), big[:14], flush=True)
    ter = LAND.mesh(0.07)
    print('land', len(ter['f']), '%.1f s' % (time.time() - t), flush=True)
    P, dist, inside = paint(LAND, built)
    idx = lambda x, z: (int(np.clip((z + HALF) / P.px, 0, P.size - 1)), int(np.clip((x + HALF) / P.px, 0, P.size - 1)))
    trees, grass = grow(lambda x, z: 0.0 if inside[idx(x, z)] > 0.5 else dist[idx(x, z)], np.random.default_rng(77))
    print('painted and planted %.1f s, trees %d' % (time.time() - t, len(trees)), flush=True)
    near = V.join([b['near'] for b in built] + [r for b in built for r in b['rubble']])
    far = V.join([b['far'] for b in built])
    dress = dressing()
    parts = [m for b in built for m in b['trims']] + dress
    trim = V.join(parts)
    solid = np.concatenate([np.full(len(m['f']), m['collide']) for m in parts])
    L.shade_corners([near, far, ter, trim], [near, trim, ter])
    print('shaded %.1f s: near %d, far %d, trim %d' % (time.time() - t, len(near['f']), len(far['f']), len(trim['f'])), flush=True)
    return dict(built=built, near=near, far=far, trim=trim, solid=solid, ter=ter, paint=P, trees=trees, grass=grass)


def write(R):
    f = MapFile()
    CELL = 24.0
    for (a, b), mt, m in V.pieces(R['near'], CELL):
        f.mesh(f'B_{a}_{b}_{MATERIALS[mt]}', m, MATERIALS[mt], lod=0, group=f'{a}_{b}')
    for (a, b), mt, m in V.pieces(R['far'], CELL):
        f.mesh(f'B1_{a}_{b}_{MATERIALS[mt]}', m, MATERIALS[mt], lod=1, group=f'{a}_{b}', collide=False)
    for (a, b), mt, m in V.pieces(R['trim'], CELL, R['solid'].astype(int)):
        f.mesh(f'T_{a}_{b}_{mt}', m, MATERIALS[mt % 50], lod=0, group=f't{a}_{b}', collide=mt >= 50)
    for (a, b), mt, m in V.pieces(dict(R['ter'], m=np.zeros(len(R['ter']['f']), int)), 32.0):
        f.mesh(f'Land_{a}_{b}', m, 'Land', lod=-1, cast=False)
    f.mesh('Hills', L.far_land(lie, HALF, 560.0, grow=1.11), 'Hills', lod=-1, cast=False)
    f.mesh('Peaks', L.ranges(23, height=250.0, north=0.2), 'Peaks', lod=-1, collide=False, cast=False)
    hh = hill_houses()
    for mt in np.unique(hh['m']):
        f.mesh(f'Quarter_{MATERIALS[mt]}', {**{k: hh[k] for k in ('p', 'n', 'uv', 'c')}, 'f': hh['f'][hh['m'] == mt]}, MATERIALS[mt], lod=-1, collide=False, cast=False)
    for (a, b), m in R['grass'].items():
        f.mesh(f'Grass_{a}_{b}', m.out(), 'Leaves', lod=2, group=f'g{a}_{b}', collide=False, cast=False)
    V.plant(f, R['trees'], lambda x, z: float(lie(x, z)) if max(abs(x), abs(z)) > HALF else float(ground(x, z)), PLAY)
    for b in R['built']:
        for what, p, yaw, k in b['props']:
            f.info['places'].append(dict(model=str(what), at=[float(v) for v in p], yaw=float(yaw), scale=float(k), tree=False, crown=[], trunk=[], far=False))
    for what, x, z, yaw, k in THINGS:
        f.info['places'].append(dict(model=what, at=[x, float(ground(x, z)), z], yaw=yaw, scale=k, tree=False, crown=[], trunk=[], far=False))
    rng = np.random.default_rng(5)
    for _ in range(46):
        x, z, k = rng.uniform(-PLAY, PLAY), rng.uniform(-59, -50.5), rng.uniform(0.35, 0.8)
        f.info['places'].append(dict(model=str(rng.choice(['boulder_a', 'boulder_b', 'boulder_c'])), at=[float(x), float(ground(x, z)) - 0.15 * k, float(z)], yaw=float(rng.uniform(0, 360)), scale=float(k), tree=False, crown=[], trunk=[], far=False))
    eye = lambda q, h: [float(q[0]), float(ground(q[0], q[2])) + h if q[1] is None else float(q[1]), float(q[2])]
    for name, t, a, b in VIEWS:
        f.info['views'].append(dict(name='oldtown-' + name, time=t, eye=eye(a, 1.7), to=eye(b, 1.2)))
    pt = lambda kind, x, z, yaw=0.0, y=None: f.info['points'].append(dict(kind=kind, at=[float(x), float(ground(x, z)) if y is None else float(y), float(z)], yaw=float(yaw)))
    for x, z in AMMO:
        pt('ammo', x, z, (x * 37) % 360)
    for x, z, yaw in BAGS:
        pt('bags', x, z, yaw)
    for x, z, h in LAMPS:
        pt('lamp', x, z, 0, float(ground(x, z)) + h)
    # lanterns under the ground: along the tunnel, on the pillars of the water's hall, over its stair; in the drain
    for dx, z, h in ((0.8, 44.0, 1.75), (-0.8, 50.0, 1.75), (-2.02, 55.4, 2.1), (2.02, 59.6, 2.1), (-5.9, 60.6, 2.0), (5.9, 53.6, 2.0), (8.8, 58.2, 1.75), (12.3, 60.5, 2.6)):
        pt('lamp', CIST['x'] + dx, z, 0, CIST['floor'] + h)
    for z in (-45.0, -38.0):
        pt('lamp', DRAIN['x'] + 0.78, z, 0, BED + 1.85)
    V.breaks(f, R['built'])
    f.info['size'] = [HALF, PLAY]
    f.save(os.path.join(OUT, 'City.bytes'))
    R['paint'].save(os.path.join(OUT, 'textures', 'City_ground'))
    print('file %.2f MB, meshes %d, places %d' % (os.path.getsize(os.path.join(OUT, 'City.bytes')) / 1e6, len(f.info['meshes']), len(f.info['places'])))


if __name__ == '__main__':
    write(build())
