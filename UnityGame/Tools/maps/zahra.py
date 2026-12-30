"""
AL-ZAHRA, the palace city under the mountains, on three terraces held by walls of dressed stone. In the lowest the
medina with its lanes, the bazaar and a little square, the lower garden, the caravanserai and the market; in the
middle the hall of the caliph before its garden of four pools, the baths, the parade ground with the great portico;
above the caliph's own house with its tower, the hall of the army, the houses of the viziers. Round it the walls of
the city, on which one can go all the way. White lime, red dados, roofs of red tiles, water, cypresses and oranges.
Run: python3 zahra.py      writes Models/Maps/Zahra.bytes and Zahra_ground*.jpg
"""
import os, time
from multiprocessing import get_context
import numpy as np
from kit import Site, noise, smooth, turn, box_mesh, M, MATERIALS
import andalus as A
import town as T
import land as L
import plants
import village as V
import city as C
from mapfile import MapFile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '../../Models/Maps')
HALF, PLAY = 104.0, 87.0
TOP = T.TOP
WALL = 83.0
Y1, Y2 = 4.2, 8.4                              # the terraces' heights
Z1, Z2 = -27.3, 28.7                           # the faces of the walls that hold them


def terrace(z):
    return np.where(z > Z2 + 1.9, Y2, np.where(z > Z1 + 1.9, Y1, 0.0))


def lie(x, z):
    """The ground before anything stands on it, and the country round it: a plain in the south, foothills in the north."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    y = terrace(z)
    r = np.maximum(np.abs(x), np.abs(z))
    even = np.interp(z, (-90, -30, 30, 90, 140), (-0.6, 1.2, 6.2, 8.0, 12.0))
    y = np.where(r > WALL, y + (even - y) * smooth(WALL + 0.5, WALL + 13, r), y)
    rise = smooth(98, 330, np.hypot(x, z))
    north = np.clip((z + 70) / 190, 0, 1.6)
    return y + rise * (62 * north ** 1.4 * (0.80 + 0.28 * L.n2(x, z, 34.0, seed=3)) + 5.0 * L.n2(x, z, 21.0, seed=5) * (0.35 + north) - 9 * (1 - np.clip(north, 0, 1)))


# ---------------------------------------------------------------- what stands on it
# name, builder, (x, z), yaw, field (w, d), high, level (None: the terrace's), seed, arguments, how deep the field goes
def H_(name, x0, x1, z0, z1, yaw, seed, **kw):
    w, d = (x1 - x0, z1 - z0) if yaw % 180 == 0 else (z1 - z0, x1 - x0)
    return (name, A.casa, ((x0 + x1) / 2, (z0 + z1) / 2), yaw, (w + 3.4, d + 4.6), 8.7 if kw.get('upper') else 6.4, None, seed, dict(w=w, d=d, **kw))


W0, W1 = -77.5, -34.0
M = [W0 + (W1 - W0) * i / 4 for i in range(5)]
N = [-64.0, -54.0, -44.0, -34.0]
S = [
    # ---- the lowest terrace: the medina
    H_('M1a', M[0], M[1], -77.5, -64, 180, 12, front='shops', stair=1, gaps=[('w', 4.6)], weak='W'),
    H_('M1b', M[1], M[2], -77.5, -64, 180, 13, stair=-1, upper=True, gaps=[('e', 4.6), ('w', 4.6), ('s', 1.6)], weak='e', share='e'),
    H_('M1c', M[2], M[3], -77.5, -64, 180, 14, stair=1, ruin=0.6, gaps=[('e', 4.6), ('w', 4.6), ('s', 5.1)], weak='W', share='e'),
    H_('M1d', M[3], M[4], -77.5, -64, 180, 15, front='shops', stair=-1, upper=True, gaps=[('e', 4.6)], weak='e', share='e'),
    H_('M2a', M[0], M[1], -58.5, -45, 0, 16, stair=1, upper=True, gaps=[('e', -4.6)], weak='E'),
    H_('M2b', M[1], M[2], -58.5, -45, 0, 17, front='shops', stair=-1, gaps=[('w', -4.6), ('s', 5.2)], weak='w', share='w'),
    ('plazuela', A.plazuela, ((M[2] + M[3]) / 2, -51.75), 0, (11, 12.6), 3.2, None, 18, {}),
    H_('M2d', M[3], M[4], -58.5, -45, 0, 19, front='shops', stair=-1, upper=True, gaps=[('n', 1.2)]),
    ('cobertizo', A.cobertizo, (M[2] - 0.15, -61.25), 0, (5.6, 8.0), 5.0, None, 20, {}),
    ('bazaar', T.bazaar, (-55.75, -35.6), 0, (47, 10.5), 9.4, None, 5, dict(L=43.5, crossing=0.0, broken=14.5, holes_s=(-18.0, -9.0, 9.0, 18.0), holes_n=(-18.0, 9.0), steps=((1, -14.0), (-1, 17.35)))),
    # its gardens and the inn
    ('garden1', A.garden_low, (0.0, -58.5), 0, (52, 39.5), 8.2, None, 6, dict(w=50.0, d=37.0)),
    ('serai', T.serai, (56.0, -61.0), 0, (50, 38), 8.6, None, 7, dict(mat='Plaster', gate='Ashlar')),
    ('souk', A.souk, (49.0, -36.2), 0, (34, 12), 4.0, None, 8, dict(w=30.0, d=9.0)),
    ('stairs1', A.great_stair, (0.0, Z1 - 5.65), 0, (16.5, 16.4), 6.0, 0.0, 21, dict(w=9.0, run=11.2, h=Y1, falls=True)),
    ('stairs2', A.great_stair, (-29.8, Z1 - 5.65), 0, (8.4, 13), 6.0, 0.0, 22, dict(w=4.6, run=11.2, h=Y1)),
    ('stairs3', A.great_stair, (71.0, Z1 - 5.65), 0, (9.6, 13), 6.0, 0.0, 23, dict(w=5.6, run=11.2, h=Y1)),
    # ---- the middle one
    ('bath', T.bath, (-70.6, -14.2), 180, (17, 15), 6.6, None, 4, {}),
    H_('N1a', N[0], N[1], -21, -7.5, 180, 24, back='windows', stair=1, gaps=[('w', 4.6)], weak='W'),
    H_('N1b', N[1], N[2], -21, -7.5, 180, 25, front='shops', back='windows', stair=-1, upper=True, gaps=[('e', 4.6), ('w', 4.6)], weak='e', share='e'),
    H_('N1c', N[2], N[3], -21, -7.5, 180, 26, front='shops', back='windows', stair=1, ruin=0.3, gaps=[('e', 4.6), ('s', 2.0)], share='e'),
    H_('N2a', M[0], M[1], -2.5, 11, 0, 27, stair=1, gaps=[('e', -4.6)], weak='E'),
    H_('N2b', M[1], M[2], -2.5, 11, 0, 28, stair=-1, upper=True, gaps=[('w', -4.6), ('e', -4.6)], weak='w', share='w'),
    H_('N2c', M[2], M[3], -2.5, 11, 0, 29, stair=1, gaps=[('w', -4.6), ('e', -4.6), ('n', -2.0)], weak='E', share='w'),
    H_('N2d', M[3], M[4], -2.5, 11, 0, 30, front='shops', stair=-1, ruin=0.3, gaps=[('w', -4.6), ('s', -2.0)], weak='w', share='w'),
    H_('N3a', -77.5, -64.4, 15.0, 28.3, 0, 31, back=False, stair=1, gaps=[('n', 3.0)]),
    H_('N3b', -55.6, -45.0, 15.0, 28.3, 0, 32, back=False, stair=1, gaps=[('n', 0.0), ('e', -4.4)], weak='E'),
    H_('N3c', -45.0, -34.0, 15.0, 28.3, 0, 33, back=False, stair=-1, front='shops', ruin=0.55, gaps=[('w', -4.4)], weak='w', share='w'),
    ('garden2', A.garden_high, (0.0, -5.0), 0, (52, 33.5), 8.6, None, 9, dict(w=50.0, d=31.0)),
    ('salon', A.salon, (0.0, 21.0), 0, (32.5, 17.5), 10.4, None, 10, dict(w=30.0, d=15.0)),
    ('portico', A.portico, (40.0, 3.0), 270, (47, 19.0), 7.6, None, 11, {}),
    H_('G1', 64.0, 78.0, -19.0, -4.5, 90, 34, stair=1, front='rooms', upper=True, gaps=[('w', 4.6)], share=''),
    H_('G2', 64.0, 78.0, -4.5, 10.0, 90, 35, stair=-1, front='rooms', gaps=[('e', 4.6)], share='e'),
    ('ruins', T.collapsed, (70.5, 19.5), 0, (23, 17), 5.0, None, 36, {}),
    ('stairs4', A.great_stair, (-60.0, Z2 - 5.65), 0, (9.0, 13), 6.0, Y1, 37, dict(w=5.2, run=11.2, h=Y2 - Y1)),
    ('stairs5', A.great_stair, (28.6, Z2 - 5.65), 0, (9.0, 13), 6.0, Y1, 38, dict(w=5.2, run=11.2, h=Y2 - Y1)),
    ('stairs6', A.great_stair, (54.0, Z2 - 5.65), 0, (9.0, 13), 6.0, Y1, 39, dict(w=5.2, run=11.2, h=Y2 - Y1)),
    # ---- the highest
    ('palace', A.palace, (0.0, 57.5), 0, (49.5, 44.0), 14.8, None, 40, {}),
    ('jund', A.basilica, (-55.5, 50.5), 0, (42, 21.5), 9.6, None, 41, {}),
    H_('U1', -77.5, -65.3, 65.0, 78.2, 0, 42, stair=1, gaps=[('e', -4.4)], weak='E'),
    H_('U2', -65.3, -53.1, 65.0, 78.2, 0, 43, stair=-1, upper=True, ruin=0.3, gaps=[('w', -4.4), ('e', -4.4)], weak='w', share='w'),
    H_('U3', -53.1, -41.0, 65.0, 78.2, 0, 44, stair=1, gaps=[('w', -4.4)], share='w'),
    H_('V1', 37.0, 57.0, 37.5, 54.0, 0, 45, dep=4.6, front='rooms', stair=1, upper=True, balc=True, gaps=[('e', -5.8)], weak='E'),
    H_('V2', 57.0, 77.0, 37.5, 54.0, 0, 46, dep=4.6, front='rooms', stair=-1, gaps=[('w', -5.8)], weak='w', share='w'),
    H_('V3', 37.0, 57.0, 60.5, 77.5, 0, 47, dep=4.6, stair=1, upper=True, gaps=[('e', -5.8)], weak='E'),
    H_('V4', 57.0, 77.0, 60.5, 77.5, 0, 48, dep=4.6, front='rooms', stair=-1, ruin=0.65, gaps=[('w', -5.8)], weak='w', share='w'),
]


def terraces():
    out = []

    def go(tag, z, h, lev, cuts, gaps, doors):
        for i in range(len(cuts) - 1):
            a, b, face = cuts[i][0], cuts[i + 1][0], cuts[i][1]
            c = (a + b) / 2
            out.append((f'{tag}{i}', A.terrace, (c, z), 0, (b - a + 1.2, 9.6), h + 1.8, lev, 80 + i, dict(L=b - a, h=h, face=face, gaps=[(x - c, w) for x, w in gaps if a - 1 < x < b + 1], doors=[x - c for x in doors if a < x < b])))
    e = WALL - 1.0
    go('low', Z1, Y1, 0.0, [(-e, 'stone'), (-60, 'stone'), (-34, 'plain'), (-9, 'plain'), (9, 'stone'), (33.5, 'shops'), (67, 'plain'), (e, '')],
       [(0, 9.0), (-29.8, 4.6), (71, 5.6), (-69.75, 1.5)], [TUN['x']])
    go('high', Z2, Y2 - Y1, Y1, [(-e, 'stone'), (-55, 'stone'), (-26, 'stone'), (-8, 'plain'), (8, 'plain'), (33, 'stone'), (e, '')],
       [(-60, 5.2), (28.6, 5.2), (54, 5.2), (-11.3, 6.6), (11.3, 6.6), (-68, 1.5), (-50.3, 1.5)], [])
    return out


TUN = dict(x=-47.6, z=-5.0, x1=-37.4)            # the water tunnel: from the lane behind the bazaar, under the houses, up into the street
S += terraces()


def walls():
    """The walls of the city: lengths between towers, corners, gates."""
    out = []
    k = [200]

    def put(name, fn, x, z, yaw, size, high, lev, low=-1.9, **kw):
        k[0] += 1
        out.append((name + str(k[0]), fn, (x, z), yaw, size, high, lev, k[0], kw, low))

    def length(side, a, b, lev, stair=None, broken=None):
        """side: s n e w; from a to b along the world's axis."""
        c, l = (a + b) / 2, b - a
        yaw, x, z, sg = dict(n=(0, c, WALL, 1), s=(180, c, -WALL, -1), e=(90, WALL, c, -1), w=(270, -WALL, c, 1))[side]
        put('wall', A.rampart, x, z, yaw, (l + 0.6, 15.5 if broken is not None else 8.0), 7.9, lev, L=l, stair=None if stair is None else sg * (stair - c), broken=None if broken is None else sg * (broken - c))

    def tower(side, at, lev):
        yaw, x, z = dict(n=(0, at, WALL), s=(180, at, -WALL), e=(90, WALL, at), w=(270, -WALL, at))[side]
        put('tower', A.wall_tower, x, z, yaw, (8.2, 9.4), 10.0, lev)

    def climb(side, at, lev):
        yaw, x = dict(e=(90, WALL), w=(270, -WALL))[side]
        put('climb', A.wall_tower, x, at, yaw, (11.8, 9.4), 14.3, lev, rise=-4.2 if side == 'e' else 4.2)
    for x, z, yaw, lev in ((WALL, WALL, 0, Y2), (WALL, -WALL, 90, 0.0), (-WALL, -WALL, 180, 0.0), (-WALL, WALL, 270, Y2)):
        put('corner', A.wall_tower, x, z, yaw, (8.8, 9.4), 10.0, lev, doors='ws')
    put('gate_s', A.city_gate, -30.0, -WALL, 180, (16.6, 11.0), 11.0, 0.0)
    put('gate_n', A.city_gate, 30.0, WALL, 0, (16.6, 11.0), 11.0, Y2)
    a, b, w, g = 79.5, 3.5, 5.2, 7.5
    for at in (-58, 4, 31, 57):
        tower('s', at, 0.0)
    for at in (-57, -30, -3, 57):
        tower('n', at, Y2)
    for p, q, st, br in ((-a, -58 - b, -70, None), (-58 + b, -30 - g, None, None), (-30 + g, 4 - b, -11, None), (4 + b, 31 - b, None, None), (31 + b, 57 - b, None, 44.5), (57 + b, a, 69, None)):
        length('s', p, q, 0.0, st, br)
    for p, q, st, br in ((-a, -57 - b, None, None), (-57 + b, -30 - b, -44, None), (-30 + b, -3 - b, None, None), (-3 + b, 30 - g, 11, None), (30 + g, 57 - b, None, None), (57 + b, a, 71, None)):
        length('n', p, q, Y2, st, br)
    for side in 'ew':
        climb(side, Z1 + 2.0, 0.0)
        climb(side, Z2 + 2.0, Y1)
        tower(side, -55, 0.0)
        tower(side, 3, Y1)
        tower(side, 57, Y2)
        for p, q, lev, st, br in ((-a, -55 - b, 0.0, None, None), (-55 + b, Z1 + 2 - w, 0.0, -41, None), (Z1 + 2 + w, 3 - b, Y1, -10 if side == 'e' else None, None), (3 + b, Z2 + 2 - w, Y1, 16 if side == 'w' else None, None),
                                  (Z2 + 2 + w, 57 - b, Y2, None, 46.0 if side == 'w' else None), (57 + b, a, Y2, 70, None)):
            length(side, p, q, lev, st, br)
    return out


S += walls()
HOLES = [((TUN['x'] + TUN['x1']) / 2 + 1.2, TUN['z'], 8.4, 1.7)]         # no ground here: (x, z, w, d)
CRATERS = [(-30, -52, 2.0, 0.45), (31, -50, 2.4, 0.6), (45, -30, 1.8, 0.4), (52, 10, 3.0, 0.8), (56, -10, 2.4, 0.6), (47, 20, 2.0, 0.5), (-30.5, 2, 1.8, 0.4), (30.5, 60, 2.2, 0.5), (-30, 47, 2.0, 0.45), (60, 57, 1.8, 0.4), (30, -8, 1.8, 0.4)]
LAND = None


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


def ground(x, z):
    return LAND.y(x, z)


def tunnel():
    """The old water way: from behind the bazaar under the houses, and by a stair up into the street over it."""
    x, z, x1 = TUN['x'], TUN['z'], TUN['x1']
    s = Site('tunnel', (-44.0, 0, -16.6), 0, (22.0, 27.0), low=-1.1, high=4.85, res=0.17, seed=140, wear=0.4, solid=True)
    s.m[:] = M_('Ashlar')
    ox, oz = s.at[0], s.at[2]
    C.dig(s, (x, -29.5), (x, z + 0.9), 2.0, 2.4, 0.03, 0.03)
    C.dig(s, (x - 1.0, z), (x + 3.0, z), 1.8, 2.4, 0.03, 0.03)
    s.hole((x - ox - 1.9, 1.0, -15.0 - oz), (3.2, 2.0, 4.0), arch=0.6, k=0.03)             # a chamber beside it
    s.hole((HOLES[0][0] - ox, 3.6, z - oz), (8.4, 4.4, 1.6), k=0.02)
    s.hole((x1 + 0.9 - ox, Y1 + 1.0, z - oz), (2.4, 2.0, 1.7), k=0.02)
    s.stairs((x + 1.2 - ox, z - oz), (x1 + 0.4 - ox, z - oz), 0.03, Y1, w=1.8, mat='Paving', solid=False, rise=0.25)
    out = []
    hx, hz, hw, hd = HOLES[0]
    for e in (0.022, 0.06):
        m = s.mesh(e)
        mid = m['p'][m['f']].mean(1)
        top = mid[:, 1] > ground(mid[:, 0], mid[:, 2]) - 0.12
        near = (np.abs(mid[:, 0] - hx) < hw / 2 + 0.25) & (np.abs(mid[:, 2] - hz) < hd / 2 + 0.25)
        ends = (np.abs(mid[:, [0, 2]] - s.at[[0, 2]]) > np.array(s.n)[[0, 2]] * s.res / 2 - 3.2 * s.res).any(1) | (mid[:, 1] < s.o[1] + 2.5 * s.res)
        ok = (~top | near) & ~(mid[:, 2] < Z1 + 3.0) & ~ends
        m['f'], m['m'] = m['f'][ok], m['m'][ok]
        out.append(m)
    return s, out


M_ = lambda n: MATERIALS.index(n)


def raise_site(job):
    global LAND
    if LAND is None:
        LAND = make_land()
    kind, i = job
    if kind == 'tunnel':
        s, (near, far) = tunnel()
        name = 'tunnel'
    else:
        name, fn, (cx, cz), yaw, size, high, lev, seed, kw = S[i][:9]
        low = S[i][9] if len(S[i]) > 9 else -0.8
        lev = float(terrace(np.array(float(cz)))) if lev is None else lev
        res = 0.17 if size[0] * size[1] < 700 else 0.19
        if name.startswith(('wall', 'tower', 'climb', 'corner')):
            res = 0.19
        fine = name in ('salon', 'garden1', 'garden2', 'stairs1', 'portico', 'plazuela', 'palace', 'jund')
        s = Site(name, (cx, lev, cz), yaw, size, low=low, high=high, res=res, seed=seed, wear=0.15 if fine else 0.30)
        fn(s, **kw)
        near, far = s.mesh(0.026, ground if not name.startswith('stairs') else None), s.mesh(0.06, ground if not name.startswith('stairs') else None)
    a, b, pools = s.pieces_out()
    out = dict(name=name, near=near, far=far, fine=a, plain=b, pools=pools, trims=s.trims(), rubble=s.rubble() if kind != 'tunnel' else [],
               props=[(w, s.to_world(p)[0], (y + s.yaw) % 360, k) for w, p, y, k in s.props], marks={k: [s.to_world(p)[0] for p in v] for k, v in s.marks.items()}, breaks=s.broken_places(), fences=s.fence_places())
    j = int(np.clip(round(((0.07 if name.startswith('garden') else 0.45) - s.o[1]) / s.res), 0, s.n[1] - 1))
    out['plan'] = (s.d[:, j, :] < 0, s.o[[0, 2]], s.res, s.at, s.yaw)
    out['hedge'] = [(s.to_world(p)[0], s.to_world(q)[0]) for p, q in zip(s.marks.get('hedge', [])[::2], s.marks.get('hedge', [])[1::2])]
    return out


# ---------------------------------------------------------------- what hangs and lies between the houses
BOARDS = [((-69.75, 5.42, -31.9), (-69.75, 4.30, -26.6)), ((-38.2, 3.48, -45.6), (-38.4, 5.42, -39.2)), ((-68.0, 7.66, 27.4), (-68.0, 8.46, 29.4)), ((-50.3, 7.66, 27.4), (-50.3, 8.46, 29.4)), ((-41.0, 7.66, -8.6), (-41.0, 7.66, -1.4))]
LINES = [((-76.0, -72.0), (-68.4, -72.0)), ((-64.8, -50.0), (-57.4, -50.0)), ((-62.4, -15.5), (-55.6, -15.5)), ((-75.8, 4.6), (-68.4, 4.6)), ((-54.0, 4.4), (-46.6, 4.4)), ((-75.6, 71.8), (-67.0, 71.8)), ((60.0, 46.0), (73.0, 46.0))]
OVER = [(-60, -58.95, 2.5, 1, 0, 1.6, 1.9, 'Carpet'), (-72, -63.55, 2.5, 1, 0, 1.6, 1.9, 'Carpet'), (-39, -63.55, 2.5, 1, 0, 1.5, 1.7, 'Cloth'), (-50, -7.05, 2.5, 1, 0, 1.6, 1.9, 'Carpet'), (-37, -2.95, 2.5, 1, 0, 1.6, 1.8, 'Cloth'), (-72, -2.95, 2.5, 1, 0, 1.6, 1.9, 'Carpet'), (-37.5, 14.5, 2.5, 1, 0, 1.6, 1.9, 'Carpet')]
SAILS = [(-68, -64.3, -58.2, 4.4, 3.9, 3.4), (-46.5, -64.3, -58.2, 3.9, 4.5, 3.2), (-39.6, -64.3, -58.2, 4.6, 4.0, 3.0), (-59, -7.8, -2.2, 3.9, 4.5, 3.2), (-37.6, -7.8, -2.2, 4.4, 3.9, 3.4)]


def dressing():
    rng = np.random.default_rng(17)
    out = [m for a, b in BOARDS for m in C.board(a, b)]
    for (x0, z0), (x1, z1) in LINES:
        y = float(ground(x0, z0)) + 2.15
        a, b = np.array((x0, y, z0)), np.array((x1, y, z1))
        out.append(C.wire(a, b, 0.12))
        n, d, u = np.linalg.norm(b - a), (b - a) / np.linalg.norm(b - a), 0.6
        while u < n - 1.2:
            w = rng.uniform(0.7, 1.4)
            out.append(V.cloth_sheet(a + d * u - (0, 0.06, 0), d, w, rng.uniform(0.8, 1.35), rng))
            u += w + rng.uniform(0.1, 0.8)
    for x, z, y, dx, dz, w, h, mat in OVER:
        out.append(V.cloth_sheet((x, float(ground(x, z)) + y, z), np.array((dx, 0, dz), float), w, h, rng, mat=mat, belly=0.03))
    for x, z0, z1, y0, y1, w in SAILS:
        g = float(ground(x, (z0 + z1) / 2))
        out.append(C.sail(x, z0, z1, g + y0, g + y1, w))
    return out


# ---------------------------------------------------------------- the painted ground
WAYS = [      # paved: x0, x1, z0, z1
    (-81.5, -26, -64, -58.5), (-81.5, -26, -45, -40), (-81.5, 81, -81.7, -77.3), (-34, -25.6, -82, -27), (25.6, 34, -82, -27), (-81, 34, -31.6, -27), (-81.6, -77.4, -81, 81), (77.4, 81.6, -81, 81), (-25, 25, -40, -27), (-58, -53, -64, -40),
    (-81, 81, -27.4, -21), (-81, -26, -7.5, -2.5), (-81, -26, 11, 15), (-34, -25, -27, 29), (25, 34, -27, 29), (-25, 25, 9, 14),
    (-81, 81, 28.8, 37), (-34, -23.5, 30, 82), (23.5, 36.5, 30, 82), (-81, -34, 60, 65), (36, 81, 54, 60.4), (-81, 81, 77.6, 82),
]
SAND = [(25.6, 81, -44, -27), (40.3, 63.8, -20, 28), (34, 40, -20, 24), (36, 81, 28, 37.4), (34.0, 78, -80, -44)]                       # trodden ochre earth: the market, the parade ground
BEDS = [(-25, 25, -77, -40), (-25, 25, -20.5, 10.5)]                                                                     # the gardens


def paint(g, built):
    from scipy.ndimage import map_coordinates, distance_transform_edt
    P = L.Paint(g)
    x, z, r = P.x, P.z, P.r
    col = lambda c, a=0.05, b=0.04: np.array(c) * (1 + a * r['small'][..., None] + b * r['mid'][..., None])
    P.fill(np.array((0.640, 0.545, 0.410)))
    P.shade(1 + 0.055 * r['wide'] + 0.045 * r['mid'] + 0.03 * r['small'])
    area = lambda q, soft=0.45, rough=0.35: smooth(soft, -soft, np.maximum(np.maximum(q[0] - x, x - q[1]), np.maximum(q[2] - z, z - q[3])) + rough * r['mid'])
    pave = P.tex('Paving', 3.0)
    k = np.zeros_like(x)
    for w in WAYS:
        k = np.maximum(k, area(w))
    dusty = np.clip(0.22 + 0.26 * r['spots'] + 0.20 * r['wide2'], 0.03, 0.85)
    P.mix(pave * np.array((1.10, 1.04, 0.95)), k * (1 - 0.70 * dusty), None)
    P.grass = np.maximum(P.grass, k * (1 - 0.8 * dusty))
    sand = np.zeros_like(x)
    for w in SAND:
        sand = np.maximum(sand, area(w, 0.8, 0.6))
    P.mix(col((0.700, 0.570, 0.385), 0.06, 0.05), sand * 0.92, 0.0)
    # the gardens: dark watered earth, grass in the beds
    bed = np.zeros_like(x)
    for w in BEDS:
        bed = np.maximum(bed, area(w, 0.3, 0.15))
    P.mix(col((0.355, 0.300, 0.200), 0.10, 0.08), bed, 0.0)
    P.mix(col((0.235, 0.300, 0.105), 0.14, 0.12), bed * np.clip(0.72 + 0.35 * r['spots'], 0, 1) * 0.92, 0.0)
    # outside: dry spring meadows over ochre earth
    out = smooth(WALL + 1, WALL + 5, np.maximum(np.abs(x), np.abs(z)))
    P.mix(P.tex('Meadow', 60.0), out, 0.0)
    # floors of the houses, dust and shade along the walls
    plan = np.zeros(x.shape, bool)
    inside = np.zeros(x.shape, np.float32)
    houses = {s[0]: s[4] for s in S if s[1] is A.casa}
    for bd in built:
        m, o, res, at, yaw = bd['plan']
        if bd['name'] == 'tunnel':
            continue
        W = turn(yaw)
        R = np.hypot(*m.shape) * res / 2 + 1
        i0, i1 = [int(np.clip((at[2] + s * R + HALF) / P.px, 0, P.size)) for s in (-1, 1)]
        j0, j1 = [int(np.clip((at[0] + s * R + HALF) / P.px, 0, P.size)) for s in (-1, 1)]
        e = (slice(i0, i1), slice(j0, j1))
        lx = (x[e] - at[0]) * W[0, 0] + (z[e] - at[2]) * W[2, 0]
        lz = (x[e] - at[0]) * W[0, 2] + (z[e] - at[2]) * W[2, 2]
        c = np.stack([(lx - o[0]) / res, (lz - o[1]) / res])
        ok = (c[0] >= 0) & (c[1] >= 0) & (c[0] <= m.shape[0] - 1) & (c[1] <= m.shape[1] - 1)
        plan[e] |= ok & (map_coordinates(m.astype(np.float32), c, order=1, mode='constant') > 0.5)
        if bd['name'] in houses:
            w, dd = (houses[bd['name']][0] - 3.4) / 2, (houses[bd['name']][1] - 4.6) / 2
            inside[e] = np.maximum(inside[e], ok * smooth(0.2, -0.2, np.maximum(np.abs(lx) - w, np.abs(lz) - dd)))
    P.mix(P.tex('Paving', 1.6) * np.array((1.12, 0.92, 0.76)), inside * 0.9, 0.0)
    dist = distance_transform_edt(~plan) * P.px
    P.mix(col((0.700, 0.640, 0.545)), smooth(1.6, 0.1, dist + 0.5 * r['mid']) * np.clip(0.45 + 0.35 * r['spots'], 0, 1) * 0.6 * (1 - bed), 0.0)
    P.shade(1 - 0.30 * smooth(0.6, 0.0, dist))
    weeds = smooth(0.8, 0.15, dist) * smooth(0.5, 1.4, r['spots'] + r['mid'] * 0.4) * (1 - inside)
    P.mix(np.array((0.36, 0.40, 0.18)), weeds * 0.55, 0.2)
    bits = smooth(1.75, 2.1, r['small'] + 0.4 * r['spots']) * (1 - bed)
    P.mix(np.array((0.55, 0.42, 0.32)), bits * 0.35, None)
    for cx, cz, cr, _ in CRATERS:
        q = np.hypot(x - cx, z - cz) / cr
        rays = 0.5 + 0.5 * np.sin(np.arctan2(z - cz, x - cx) * 11 + 3 * r['mid'])
        P.mix(np.array((0.44, 0.37, 0.28)), smooth(1.5, 0.8, q + 0.15 * r['mid']) * 0.8, 0.0)
        P.shade(1 - 0.50 * smooth(0.95, 0.2, q + 0.12 * r['small']) - 0.20 * smooth(2.4, 1.0, q + 0.4 * rays) * smooth(0.9, 1.1, q))
    P.rgb = np.clip(P.rgb, 0.04, 0.92)
    return P, dist, inside


def grow(dist_at, built, rng):
    trees = []

    def tree(kind, x, z, s=1.0, near=0.9):
        trees.append((kind, float(x), float(z), float(rng.uniform(0, 360)), float(s * rng.uniform(0.93, 1.07))))
    # cypresses beside the great stair, along the garden's middle walk, before the hall and the palace
    for q in (-1, 1):
        for z in (-38.6, -34.8, -31.0):
            tree('cypress', q * 9.6, z, 0.95)
        for z in (-74.6, -70.0, -47.0, -42.4):
            tree('cypress', q * 3.6, z, 0.85)
        for x in (16.4, 23.4):
            tree('cypress', q * x, 12.4, 0.9)
        for x in (6.6, 13.0, 19.8):
            tree('cypress', q * x, 35.4, 1.0)
        tree('cypress', q * 24.6, 74.0, 1.0)
        # palms: along the promenade and in the gardens
        for x in (13.0, 21.5):
            tree('palm', q * x, -24.0, 1.0)
        tree('palm', q * 17.6, 6.6, 1.0)
        tree('palm', q * 21.9, -16.6, 0.95)
        tree('palm', q * 22.0, -74.0, 1.05)
        # oranges in the lower garden's beds
        for x in (8.6, 13.4, 18.2):
            for z in (-72.6, -66.8, -50.2, -44.6):
                tree('orange', q * x, z)
        for x, z in ((16.2, -14.0), (16.2, -8.0), (19.4, -11.0), (16.2, 1.8), (22.0, 3.4)):
            tree('orange', q * x, z)
        for z in (52.2, 57.4, 62.6):
            tree('orange', q * 7.1, z, 0.85)
    for x, z in ((M[2] + M[3], -47.75), (M[2] + M[3], -55.75)):
        for q in (-1, 1):
            tree('orange', x / 2 + q * 3.4, z, 0.85)
    for z in (40.0, 46.0, 52.0, 58.0, 70.0):
        tree('orange', -29.0, z, 1.0)
        tree('orange', 27.4, z, 1.0)
    for x in (-74, -66, 41, 49, 61, 69, 77):
        tree('palm', x, -24.2, 0.95)
    for x, z in ((-79.2, 33.0), (-46, 34.0), (45, 32.6), (66, 33.0), (74, 57.3), (46, 57.3), (-73, 62.4), (-49, 62.4)):
        tree('palm' if rng.random() < 0.4 else 'mulberry', x, z, 0.85)
    for x, z in ((42.5, 22.0), (58.5, 24.0), (60.8, -17.0), (30, -36.4), (79, -38.0), (-60.0, 13.0), (-31, 25), (31.5, 12), (79.4, 14)):
        tree('mulberry', x, z, 0.8)
    for x0, x1, z0, z1 in [(s[2][0] - 5, s[2][0] + 5, s[2][1] - 3, s[2][1] + 3) for s in S if s[1] is A.casa and s[7] % 3 == 0]:
        pass
    # the country: olives in rows on the slopes, cypresses at the roads, planes along the water
    for _ in range(250):
        a, q = rng.uniform(0, 2 * np.pi), rng.uniform(100, 250)
        x, z = q * np.cos(a), q * np.sin(a)
        if max(abs(x), abs(z)) < 97:
            continue
        x, z = round(x / 7.5) * 7.5 + rng.uniform(-0.8, 0.8), round(z / 7.5) * 7.5 + rng.uniform(-0.8, 0.8)
        tree(rng.choice(['almond', 'mulberry', 'cypress', 'poplar', 'palm'], p=[.58, .16, .14, .08, .04]), x, z, 1.0)
    grass, blooms = {}, {}

    def tuft(cell, w, h, x, z, s, sway=0.5, y=None, shade=0.62, planes=2):
        m = (blooms if cell in plants.BLOOMS else grass).setdefault((int(np.floor(x / 24)), int(np.floor(z / 24))), plants.Mesh())
        plants.tuft(cell, w, h, planes, rng, m, (x, float(ground(x, z)) if y is None else y, z), rng.uniform(0, np.pi), s, tilt=rng.uniform(-0.15, 0.15), sway=sway, shade=shade)
    # flowers behind the hedges, lawn in the beds
    n = 0
    while n < 2300:
        b = BEDS[0] if rng.random() < 0.58 else BEDS[1]
        x, z = rng.uniform(b[0] + 1, b[1] - 1), rng.uniform(b[2] + 1, b[3] - 1)
        n += 1
        if dist_at(x, z) < 0.40:
            continue
        kind = L.n2(np.array(x), np.array(z), 3.2, seed=9)
        if rng.random() < 0.34:
            tuft(('rose', 'lavender', 'iris', 'daisy')[int(np.clip((float(kind) + 1.2) / 2.4 * 4, 0, 3))], 0.85, 0.66, x, z, rng.uniform(0.75, 1.15), 0.35)
        else:
            tuft('green', 0.95, 0.36, x, z, rng.uniform(0.7, 1.25))
    # roses over the arbours
    for q in (-1, 1):
        for i in range(56):
            x, z = q * rng.uniform(8.6, 22.4), -58.5 + rng.uniform(-2.4, 2.4)
            tuft('rose' if rng.random() < 0.6 else 'green', 1.3, 0.8, x, z, rng.uniform(0.8, 1.2), 0.3, y=2.62 + rng.uniform(-0.25, 0.05), shade=0.7)
    n = 0
    while n < 1500:
        x, z = rng.uniform(-WALL + 2, WALL - 2, 2)
        n += 1
        wall = dist_at(x, z)
        if wall < 0.25 or any(b[0] < x < b[1] and b[2] < z < b[3] for b in BEDS):
            continue
        if wall < 0.9 and rng.random() < 0.5 or rng.random() < 0.05:
            tuft('dry' if rng.random() < 0.45 else 'green' if rng.random() < 0.6 else 'daisy', 0.7, 0.38, x, z, rng.uniform(0.5, 1.1))
    return trees, grass, blooms


VIEWS = [      # name, time of day, from, to (height None: a man's eyes there)
    ('great-stair', 0, (2, None, -42), (-1, 6.5, -10)), ('lower-garden', 0, (22, None, -42), (-4, 1.5, -62)), ('pavilion', 0, (9, None, -58.2), (-4, 2.2, -58.8)), ('medina-lane', 0, (-35, None, -61), (-70, 2.6, -61.4)), ('little-square', 0, (-47.2, None, -45.6), (-53, 1.0, -57)),
    ('bazaar', 0, (-74, None, -35.6), (-48, 1.8, -35.6)), ('market', 0, (34.5, None, -31), (62, 2.4, -35)), ('serai', 0, (41, None, -69), (68, 5.0, -52)), ('south-gate', 0, (-27.5, None, -66), (-30.4, 4.2, -84)), ('upper-garden', 0, (22, None, -19), (-4, 7.0, 14)),
    ('hall-front', 0, (5.5, None, 4.0), (-2, 8.0, 16)), ('hall', 0, (1.2, 6.1, 17.6), (-1.5, 6.9, 28)), ('portico', 0, (55, None, -14), (39, 7.2, 8)), ('portico-walk', 0, (37.0, 11.4, 21), (38, 9.5, -14)), ('street-of-baths', 0, (-36, None, -5), (-72, 6.6, -5.4)),
    ('palace-gate', 0, (-9, None, 31.0), (1, 13, 40)), ('palace-court', 0, (8.4, None, 47.6), (-3, 13.4, 68)), ('throne', 0, (0.5, 10.2, 65.0), (0, 11.0, 77)), ('army-hall', 0, (-37.6, None, 36.5), (-60, 11.5, 48)), ('army-naves', 0, (-46, 10.2, 47.5), (-60, 10.6, 58)),
    ('from-the-tower', 0, (18.4, 22.8, 68.4), (-6, 3, 0)), ('viziers', 0, (34.5, None, 57), (60, 12, 56)), ('north-gate', 0, (30.5, None, 60), (29.8, 13.0, 84)), ('wall-walk', 0, (8, 6.8, -83), (60, 5.6, -83)), ('water-tunnel', 0, (-47.6, 1.7, -24), (-47.4, 1.6, -6)), ('roofs', 0, (-73, 5.1, -66.5), (-40, 6, -40)),
    ('breach', 0, (34.6, None, -79.4), (45, 2.6, -83.5)), ('sunset-garden', 1, (-22, None, -18), (6, 7.0, 16)), ('sunset-stair', 1, (-6, None, -45), (2, 7.0, -14)), ('night-court', 2, (8.4, None, 47.6), (-3, 12.4, 68)), ('all', 0, (78, 72, -122), (-4, 0, 0)),
]
AMMO = [(-30, -55), (30, -60), (-66, -61.3), (62, -33), (-41, -4.6), (12.4, -24), (31, 2), (58, -14), (-31, 14), (-40, 38), (30, 45), (50, 57.4), (-60, 62.6), (0, 33), (74, -79)]
BAGS = [(-30, -71, 180), (10, -38, 175), (30, -45, 90), (52, -29.5, 5), (-22, -24, 10), (24, -23.5, 175), (46, 0, 85), (56, 16, 40), (-30, 8, 95), (-22, 33, 5), (20, 33, 180), (30, 70, 0), (-32, 63, 90), (64, 57, 90)]
LAMPS = [(-72, -63.4, 2.7), (-61, -63.4, 2.7), (-42, -63.4, 2.7), (-66, -59.1, 2.7), (-37, -59.1, 2.7), (-70, -35.6, 3.6), (-62, -35.6, 3.6), (-48, -35.6, 3.6), (-60, -7.0, 2.7), (-49, -7.0, 2.7), (-39, -7.0, 2.7), (-72, -3.0, 2.7), (-56, -3.0, 2.7), (-43, -3.0, 2.7), (-3.2, 16.2, 2.6), (3.2, 16.2, 2.6), (-1.6, 27.6, 2.4), (1.6, 27.6, 2.4),
         (-7, 41.0, 2.6), (7, 41.0, 2.6), (-9, 47.2, 2.6), (9, 47.2, 2.6), (-9, 65.0, 2.6), (9, 65.0, 2.6), (-6, 76.6, 2.6), (6, 76.6, 2.6), (-55.5, 57.5, 2.6), (-67, 57.5, 2.6), (-44, 57.5, 2.6), (41, 37.0, 2.6), (70, 37.0, 2.6), (47, 60.0, 2.6), (-30, -79.8, 2.8), (30, 79.8, 2.8), (45, -28.0, 2.6), (57, -28.0, 2.6)]
THINGS = [('cart', -32.4, -48, 170, 1), ('cart', 31.4, -58, 10, 1), ('cart', 60, -30.4, 100, 1), ('cart', 50, 22, 200, 1), ('cart', -40, 62.6, 80, 1), ('cart', 32, 36, 20, 1),
          ('barrier', 52, -4, 95, 1.1), ('barrier', 50, 7, 80, 1.1), ('barrier', 59.6, 4, 100, 1.1), ('barrier', 46, -12, 20, 1.1), ('barrier', -30, -36.8, 5, 1.1) if False else ('barrier', -27, -45, 5, 1.1), ('barrier', 32.6, -25, 95, 1.1), ('barrier', -31, 40, 0, 1.1), ('barrier', 31, 52, 175, 1.1),
          ('military', 54.5, -8, 20, 1), ('military', 55.6, -7.4, 80, 1), ('military', 43.6, 11, 0, 1), ('military', -31.6, 35, 40, 1), ('crate', 43.4, 12.6, 30, 1), ('crate_b', 57, 9.4, 60, 1), ('crate', -29.4, -10, 10, 1), ('crate_b', -28.6, -10.8, 50, 1), ('wood_barrel', -28.4, -9.4, 0, 1), ('wood_barrel', 33, -41, 0, 1), ('wood_barrel', 33.8, -40.4, 0, 1), ('barrel', 62.6, 12, 0, 1),
          ('pot_d', -4.6, 37.0, 0, 1.2), ('pot_d', 4.6, 37.0, 0, 1.2), ('pot_d', -15.9, 13.2, 0, 1.1), ('pot_d', 15.9, 13.2, 0, 1.1), ('charpoy', -32.6, 5, 90, 1), ('table', -50.4, -13.0 + 30.4, 20, 1) if False else ('sack', 36, -39, 0, 1), ('sack_b', 36.5, -39.6, 40, 1), ('trunk', 70, 15, 60, 1.2)]


def build(workers=4):
    global LAND
    t = time.time()
    LAND = make_land()
    jobs = [('site', i) for i in range(len(S))] + [('tunnel', 0)]
    size = lambda j: 9e9 if j[0] == 'tunnel' else S[j[1]][4][0] * S[j[1]][4][1] * S[j[1]][5]
    jobs.sort(key=size, reverse=True)
    os.environ['NUMBA_NUM_THREADS'] = '1'
    with get_context('spawn').Pool(workers) as pool:
        built = pool.map(raise_site, jobs, chunksize=1)
    del os.environ['NUMBA_NUM_THREADS']
    big = sorted(((len(b['near']['f']), sum(len(m['f']) for m in b['fine']), b['name']) for b in built), key=lambda b: -b[0] - b[1])
    print('buildings %.1f s' % (time.time() - t), sum(b[0] for b in big), sum(b[1] for b in big), big[:16], flush=True)
    ter = LAND.mesh(0.07)
    print('land', len(ter['f']), '%.1f s' % (time.time() - t), flush=True)
    P, dist, inside = paint(LAND, built)
    idx = lambda x, z: (int(np.clip((z + HALF) / P.px, 0, P.size - 1)), int(np.clip((x + HALF) / P.px, 0, P.size - 1)))
    trees, grass, blooms = grow(lambda x, z: 0.0 if inside[idx(x, z)] > 0.5 else dist[idx(x, z)], built, np.random.default_rng(77))
    print('painted and planted %.1f s, trees %d' % (time.time() - t, len(trees)), flush=True)
    near = V.join([b['near'] for b in built] + [m for b in built for m in b['fine'] if m['collide']] + [r for b in built for r in b['rubble']])
    skin = V.join([m for b in built for m in b['fine'] if not m['collide']])                # tiles: seen, not touched
    far = V.join([b['far'] for b in built] + [m for b in built for m in b['plain']])
    pools = V.join([m for b in built for m in b['pools']])
    parts = [m for b in built for m in b['trims']] + dressing()
    trim = V.join(parts)
    solid = np.concatenate([np.full(len(m['f']), m['collide']) for m in parts])
    L.shade_corners([near, skin, far, ter, trim], [near, skin, trim, ter])
    print('shaded %.1f s: near %d + %d, far %d, trim %d' % (time.time() - t, len(near['f']), len(skin['f']), len(far['f']), len(trim['f'])), flush=True)
    return dict(built=built, near=near, skin=skin, far=far, trim=trim, solid=solid, ter=ter, paint=P, trees=trees, grass=grass, blooms=blooms, pools=pools)


def write(R):
    f = MapFile()
    CELL = 24.0
    for tag, k in (('B', 'near'), ('R', 'skin')):
        for (a, b), mt, m in V.pieces(R[k], CELL):
            f.mesh(f'{tag}_{a}_{b}_{MATERIALS[mt]}', m, MATERIALS[mt], lod=0, group=f'{a}_{b}', collide=k == 'near')
    for (a, b), mt, m in V.pieces(R['far'], CELL):
        f.mesh(f'B1_{a}_{b}_{MATERIALS[mt]}', m, MATERIALS[mt], lod=1, group=f'{a}_{b}', collide=False)
    for (a, b), mt, m in V.pieces(R['trim'], CELL, R['solid'].astype(int)):
        f.mesh(f'T_{a}_{b}_{mt}', m, MATERIALS[mt % 50], lod=0, group=f't{a}_{b}', collide=mt >= 50)
    for (a, b), mt, m in V.pieces(dict(R['pools'], m=np.zeros(len(R['pools']['f']), int)), 48.0):
        f.mesh(f'Pool_{a}_{b}', m, 'Pool', lod=-1, collide=False, cast=False)
    for (a, b), mt, m in V.pieces(dict(R['ter'], m=np.zeros(len(R['ter']['f']), int)), 32.0):
        f.mesh(f'Land_{a}_{b}', m, 'Land', lod=-1, cast=False)
    f.mesh('Hills', L.far_land(lie, HALF, 560.0, grow=1.09, tile=74.0, bare=lambda x, z: 0.42 + 0.42 * L.n2(x, z, 30.0, seed=13) + 0.2 * L.n2(x, z, 9.0, seed=14)), 'Meadow', lod=-1, cast=False)
    f.mesh('Peaks', L.ranges(37, height=120.0, north=0.0, snow=(400, 500)), 'MeadowPeaks', lod=-1, collide=False, cast=False)
    for what, mat in (('grass', 'Leaves'), ('blooms', 'Blooms')):
        for (a, b), m in R[what].items():
            f.mesh(f'{what}_{a}_{b}', m.out(), mat, lod=2, group=f'{what[0]}{a}_{b}', collide=False, cast=False)
    at = lambda x, z: float(lie(x, z)) if max(abs(x), abs(z)) > HALF else float(ground(x, z))
    V.plant(f, R['trees'], at, PLAY)
    for b in R['built']:
        for what, p, yaw, k in b['props']:
            f.info['places'].append(dict(model=str(what), at=[float(v) for v in p], yaw=float(yaw), scale=float(k), tree=False, crown=[], trunk=[], far=False))
    for what, x, z, yaw, k in THINGS:
        f.info['places'].append(dict(model=what, at=[x, float(ground(x, z)), z], yaw=yaw, scale=k, tree=False, crown=[], trunk=[], far=False))
    eye = lambda q, h: [float(q[0]), float(ground(q[0], q[2])) + h if q[1] is None else float(q[1]), float(q[2])]
    for name, t, a, b in VIEWS:
        f.info['views'].append(dict(name='zahra-' + name, time=t, eye=eye(a, 1.7), to=eye(b, 1.2)))
    pt = lambda kind, x, z, yaw=0.0, y=None: f.info['points'].append(dict(kind=kind, at=[float(x), float(ground(x, z)) if y is None else float(y), float(z)], yaw=float(yaw)))
    for x, z in AMMO:
        pt('ammo', x, z, (x * 37) % 360)
    for x, z, yaw in BAGS:
        pt('bags', x, z, yaw)
    for x, z, h in LAMPS:
        pt('lamp', x, z, 0, float(ground(x, z)) + h)
    for z in (-22.0, -13.0, -6.0):
        pt('lamp', TUN['x'] + 0.78, z, 0, 1.85)
    V.breaks(f, R['built'])
    for b in R['built']:
        for kind, p, size, yaw in b['fences']:
            f.info['points'].append(dict(kind=kind, at=[float(v) for v in p], yaw=float(yaw), size=size))
    f.info['size'] = [HALF, PLAY]
    f.save(os.path.join(OUT, 'Zahra.bytes'))
    R['paint'].save(os.path.join(OUT, 'textures', 'Zahra_ground'))
    print('file %.2f MB, meshes %d, places %d' % (os.path.getsize(os.path.join(OUT, 'Zahra.bytes')) / 1e6, len(f.info['meshes']), len(f.info['places'])))


if __name__ == '__main__':
    write(build())
