"""
AL-ZAHRA at the height of its glory: the palace city that the caliph Abd al-Rahman built for Zahra, on three terraces between
gardens, water and green hills under the snows. In the lowest the white houses of the medina with their patios, the pool of the
ladies' tower, the merchants' court, the silk market and the market square; in the middle the garden of four pools before the
rich hall of red and cream arches, the garden palace with its long water, the bath, the houses above; in the highest the
caliph's palace with the court of myrtles and the tower of the throne, the court of the lions, the red fortress, the viziers'
houses. Round it the red walls, on which one can go all the way. Nothing is broken. Built of palaces.py and alhambra.py.
Run: python3 zahra.py      writes Models/Maps/Zahra.bytes and Zahra_ground*.jpg
"""
import os, time
from multiprocessing import get_context
import numpy as np
from kit import smooth, turn, MATERIALS
from crisp import Block, CLEAN
from andalus import Skin
import alhambra as H
import palaces as P_
import country
import land as L
import plants
import village as V
import city as C
from mapfile import MapFile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '../../Models/Maps')
HALF, PLAY = 104.0, 87.0
WALL = 83.0
Y1, Y2 = 4.2, 8.4                              # the terraces' heights
Z1, Z2 = -27.3, 28.7                           # the walls that hold them


def terrace(z):
    return np.where(z > Z2, Y2, np.where(z > Z1, Y1, 0.0))


def home(x, z):
    """The ground before anything stands on it."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    y = terrace(z)
    r = np.maximum(np.abs(x), np.abs(z))
    even = np.interp(z, (-90, -30, 30, 90, 140), (-0.6, 1.2, 6.2, 8.0, 12.0))
    return np.where(r > WALL, y + (even - y) * smooth(WALL + 0.5, WALL + 13, r), y)


COUNTRY = None


def country_():
    """Round it the hills of al-Andalus: olive groves, holm oaks and pines, pale limestone, and the snows of the Sierra Nevada far off."""
    global COUNTRY
    COUNTRY = COUNTRY or country.get('Zahra', home, HALF)
    return COUNTRY


def lie(x, z):
    """The ground everywhere, before anything stands on it."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    y = home(x, z)
    out = np.maximum(np.abs(x), np.abs(z)) > HALF
    return np.where(out, country_().y(x, z), y) if out.any() else y


# ---------------------------------------------------------------- what stands on it
# name, builder, (x, z), yaw, size (w, d), level (None: the terrace's), seed, arguments
def H_(name, x, z, yaw, w, d, seed, **kw):
    return (name, H.house, (x, z), yaw, (w, d), None, seed, dict(w=w, d=d, seed=seed, **kw))


TUN = dict(x=-49.0, z=-9.0, x1=-38.2)            # the water tunnel: from the alley under the terrace wall, below the houses, up into the street
RUN = 11.6
S = [
    # ---- the lowest terrace: the medina
    H_('A1', -73.4, -72.0, 180, 10.8, 13.0, 3, doors='sn', tower=True),
    H_('A2', -61.0, -72.0, 180, 10.4, 13.0, 4, doors='sw', back='garden'),
    H_('A3', -48.8, -72.0, 180, 10.8, 13.0, 5, doors='sne', vary=2),
    H_('B1', -74.0, -53.2, 0, 10.0, 13.0, 6, doors='sne', vary=1),
    H_('B2', -63.0, -53.2, 0, 10.0, 13.0, 7, doors='sne', vary=3, tower=True),
    ('plaza', P_.plaza, (-50.6, -53.2), 0, (13.2, 14.0), None, 8, {}),
    H_('B4', -39.0, -53.2, 0, 9.6, 13.0, 9, doors='snw', vary=2),
    H_('C1', -73.6, -37.0, 0, 11.0, 13.0, 10, doors='sn', vary=0),
    H_('C2', -61.4, -37.0, 0, 10.6, 13.0, 11, doors='se', back='garden'),
    H_('C3', -49.2, -37.0, 0, 10.6, 13.0, 12, doors='sne', vary=3, tower=True),
    H_('C4', -38.4, -37.0, 0, 8.6, 13.0, 13, doors='sn', vary=1),
    ('arch1', P_.arch, (-62.0, -62.6), 90, (6.4, 4.0), None, 14, dict(L=5.6)),
    ('partal', P_.partal, (0.0, -61.6), 180, (48.0, 40.0), None, 15, {}),
    ('corral', P_.corral, (58.5, -62.4), 90, (36.0, 32.0), None, 16, {}),
    ('square', P_.square, (34.4, -62.0), 0, (14.0, 26.0), None, 17, {}),
    ('silk', P_.silk, (47.0, -36.6), 0, (48.0, 14.0), None, 18, {}),
    ('stairs1', P_.stairway, (0.0, Z1 + .5 - RUN / 2), 0, (10.0, RUN + 6), 0.0, 21, dict(w=9.0, run=RUN, h=Y1, falls=True)),
    ('stairs2', P_.stairway, (-29.8, Z1 + .5 - RUN / 2), 0, (5.0, RUN + 1), 0.0, 22, dict(w=4.6, run=RUN, h=Y1)),
    ('stairs3', P_.stairway, (71.0, Z1 + .5 - RUN / 2), 0, (6.0, RUN + 1), 0.0, 23, dict(w=5.6, run=RUN, h=Y1)),
    # ---- the middle one
    ('bath', P_.bath, (-71.0, -17.6), 180, (17.0, 14.0), None, 24, {}),
    H_('D2', -55.8, -18.0, 180, 10.4, 13.0, 25, doors='sne', vary=2, tower=True),
    H_('D3', -43.6, -18.0, 180, 10.4, 13.0, 26, doors='snw', vary=1),
    ('carmen1', P_.carmen, (-33.4, -17.6), 0, (6.8, 11.6), None, 27, {}),
    H_('E1', -73.6, 0.0, 0, 11.0, 13.0, 28, doors='sn', vary=3),
    H_('E2', -61.4, 0.0, 0, 10.4, 13.0, 29, doors='se', back='garden', tower=True),
    H_('E3', -49.2, 0.0, 0, 10.4, 13.0, 30, doors='snw', vary=0),
    H_('E4', -37.0, 0.0, 0, 10.4, 13.0, 31, doors='sne', vary=2),
    H_('F1', -73.0, 18.0, 180, 11.0, 13.0, 32, doors='se', back='garden'),
    H_('F2', -48.6, 18.0, 180, 11.0, 13.0, 33, doors='snw', vary=3),
    H_('F3', -36.4, 18.0, 180, 10.4, 13.0, 34, doors='se', back='garden', tower=True),
    ('garden4', P_.garden4, (0.0, -7.6), 0, (50.0, 32.0), None, 35, {}),
    ('salon', P_.salon, (0.0, 21.0), 0, (32.0, 18.0), None, 36, {}),
    ('acequia', P_.acequia, (45.5, 1.0), 0, (25.0, 46.0), None, 37, {}),
    H_('G1', 70.4, -15.4, 90, 11.4, 13.0, 38, doors='sne', vary=2, tower=True),
    H_('G2', 70.4, -1.6, 90, 11.4, 13.0, 39, doors='snw', vary=3),
    ('carmen2', P_.carmen, (73.4, 15.4), 0, (12.4, 16.0), None, 40, {}),
    ('stairs4', P_.stairway, (-60.0, Z2 + .5 - RUN / 2), 0, (6.0, RUN + 1), Y1, 41, dict(w=5.2, run=RUN, h=Y2 - Y1)),
    ('stairs5', P_.stairway, (28.6, Z2 + .5 - RUN / 2), 0, (6.0, RUN + 1), Y1, 42, dict(w=5.2, run=RUN, h=Y2 - Y1)),
    ('stairs6', P_.stairway, (63.4, Z2 + .5 - RUN / 2), 0, (6.0, RUN + 1), Y1, 43, dict(w=5.2, run=RUN, h=Y2 - Y1)),
    # ---- the highest
    ('comares', P_.comares, (0.0, 52.8), 0, (32.0, 54.0), None, 44, {}),
    ('lions', P_.lions, (41.0, 53.0), 0, (42.0, 39.0), None, 45, {}),
    ('alcazaba', P_.alcazaba, (-57.5, 59.5), 0, (40.0, 32.0), None, 46, {}),
    ('mirador', P_.plaza, (-52.6, 37.4), 0, (13.2, 14.0), None, 47, {}),
    H_('U1', -73.4, 37.6, 0, 10.4, 12.0, 48, doors='se', back='garden', tower=True),
    ('carmen3', P_.carmen, (-27.4, 46.6), 0, (18.0, 24.0), None, 49, {}),
    H_('U2', -27.4, 69.4, 0, 12.0, 13.6, 50, doors='sne', vary=3, tower=True),
    H_('V1', 72.0, 42.6, 90, 12.0, 13.0, 51, doors='sne', vary=2, tower=True),
    H_('V2', 72.0, 57.0, 90, 12.0, 13.0, 52, doors='snw', vary=0),
    ('carmen4', P_.carmen, (72.0, 71.6), 0, (13.6, 13.0), None, 53, {}),
]


def terraces():
    out = []

    def go(tag, z, h, lev, cuts, gaps, doors=()):
        for i in range(len(cuts) - 1):
            a, b, face = cuts[i][0], cuts[i + 1][0], cuts[i][1]
            c = (a + b) / 2
            out.append((f'{tag}{i}', P_.terrace, (c, z), 0, (b - a + 1.2, 3.0), lev, 80 + i, dict(L=b - a, h=h, face=face, gaps=[(x - c, w) for x, w in gaps if a < x < b], doors=[x - c for x in doors if a < x < b])))
    e = WALL - 1.0
    go('low', Z1, Y1, 0.0, [(-e, 'green'), (-34.5, 'green'), (-25.0, 'niches'), (25.0, 'green'), (e, '')], [(0, 9.0), (-29.8, 4.6), (71, 5.6)], [TUN['x']])
    go('high', Z2, Y2 - Y1, Y1, [(-e, 'green'), (-24.0, 'niches'), (24.0, 'green'), (e, '')], [(-60, 5.2), (28.6, 5.2), (63.4, 5.2), (0, 30.4)])
    return out


S += terraces()


def walls():
    """The walls of the city: lengths between towers, corners, gates."""
    out = []
    k = [200]

    def put(name, fn, x, z, yaw, size, lev, **kw):
        k[0] += 1
        out.append((name + str(k[0]), fn, (x, z), yaw, size, lev, k[0], kw))

    def length(side, a, b, lev, stair=None):
        """side: s n e w; from a to b along the world's axis."""
        c, l = (a + b) / 2, b - a
        yaw, x, z, sg = dict(n=(0, c, WALL, 1), s=(180, c, -WALL, -1), e=(90, WALL, c, -1), w=(270, -WALL, c, 1))[side]
        put('wall', P_.rampart, x, z, yaw, (l + 0.6, 6.0), lev, L=l, stair=None if stair is None else sg * (stair - c))

    def tower(side, at, lev, **kw):
        yaw, x, z = dict(n=(0, at, WALL), s=(180, at, -WALL), e=(90, WALL, at), w=(270, -WALL, at))[side]
        put('tower', P_.wall_tower, x, z, yaw, (8.2, 8.2), lev, **kw)
    for x, z, yaw, lev in ((WALL, WALL, 0, Y2), (WALL, -WALL, 90, 0.0), (-WALL, -WALL, 180, 0.0), (-WALL, WALL, 270, Y2)):
        put('corner', P_.wall_tower, x, z, yaw, (9.4, 9.4), lev, a=8.4, h=10.2, doors='ws', tiled=True)
    put('gate_s', P_.gate, -30.0, -WALL, 180, (13.6, 9.0), 0.0)
    put('gate_n', P_.gate, 30.0, WALL, 0, (13.6, 9.0), Y2)
    a, b, w, g = 79.2, 3.3, 4.3, 6.1
    for at in (-58, 4, 31, 57):
        tower('s', at, 0.0)
    for at in (-57, -30, -3, 57):
        tower('n', at, Y2)
    for p, q, st in ((-a, -58 - b, -70), (-58 + b, -30 - g, None), (-30 + g, 4 - b, -14), (4 + b, 31 - b, None), (31 + b, 57 - b, 40), (57 + b, a, None)):
        length('s', p, q, 0.0, st)
    for p, q, st in ((-a, -57 - b, None), (-57 + b, -30 - b, -44), (-30 + b, -3 - b, None), (-3 + b, 30 - g, 12), (30 + g, 57 - b, None), (57 + b, a, 70)):
        length('n', p, q, Y2, st)
    for side in 'ew':
        x = WALL if side == 'e' else -WALL
        for z, lev in ((Z1, Y1), (Z2, Y2)):
            put('climb', P_.wall_tower, x, z, 90, (10.4, 10.4), lev, a=9.4, h=8.8, drop=Y1)
        tower(side, -55, 0.0)
        tower(side, 3, Y1)
        tower(side, 57, Y2)
        for p, q, lev, st in ((-a, -55 - b, 0.0, None), (-55 + b, Z1 - w, 0.0, -41), (Z1 + w, 3 - b, Y1, None), (3 + b, Z2 - w, Y1, 9.0 if side == 'w' else None), (Z2 + w, 57 - b, Y2, None), (57 + b, a, Y2, None)):
            length(side, p, q, lev, st)
    return out


S += walls()
HOLES = [((TUN['x'] + TUN['x1']) / 2 + 1.2, TUN['z'], 8.4, 1.5)]         # no ground here: (x, z, w, d)
LAND = None


def make_land():
    g = L.Land(HALF, 0.5)
    g.set(lie)
    g.sheer = 1.1
    box = lambda cx, cz, w, d: (lambda x, z: np.minimum(w / 2 - np.abs(x - cx), d / 2 - np.abs(z - cz)))
    g.holes += [box(*h) for h in HOLES]
    g.dense += [(h[0], h[1], max(h[2], h[3]) / 2 + 0.7) for h in HOLES]
    return g


def ground(x, z):
    return LAND.y(x, z)


def tunnel(s, **_):
    """The water way under the houses: a vault from the alley to a stair that comes up in the middle of the street above."""
    x, z, x1 = TUN['x'] - s.at[0], TUN['z'] - s.at[2], TUN['x1'] - s.at[0]
    z0 = Z1 + .4 - s.at[2]
    F, h, w = 0.03, 2.75, 2.1
    zt, half = z + .95, w / 2
    s.slab(x - half - .3, x + half + .3, z0, z - .95, F, .2, 'Paving', False)
    s.slab(x - half - .3, x1 + 1.5, z - .95, zt, F, .2, 'Paving', False)
    dd = [(F, 1.1, 'Zellige')]
    s.wall((x - half, z0), (x - half, zt), h, -.3, .3, 'Lime', inns=dd, outs=dd, foot=F)
    s.wall((x + half, z - .85), (x + half, z0), h, -.3, .3, 'Lime', inns=dd, outs=dd, foot=F)
    s.slab(x - half, x + half, z0, zt, h + .2, .22, 'Lime', 'Lime')
    hx0, hx1 = HOLES[0][0] - HOLES[0][2] / 2 - s.at[0], HOLES[0][0] + HOLES[0][2] / 2 - s.at[0]
    s.slab(x + half - .1, hx0, z - .95, zt, h + .2, .22, 'Lime', 'Lime')
    # the stair's shaft
    lip = Y1 + .02
    for q in (-1, 1):
        a, b = (x + half, z + q * .85), (hx1 + .1, z + q * .85)
        s.wall(*((a, b) if q > 0 else (b, a)), lip + (.75 if False else 0), -.3, .24, 'Lime', cap='Terracotta', outs=dd, inns=dd, foot=F)
    s.wall((hx1 + .1, z + .9), (hx1 + .1, z - .9), lip - .22, -.3, .2, 'Lime')
    s.stairs((x + half + .6, z), (hx1 + .1, z), F, lip, 1.46, 'Terracotta', 'Lime', riser='Zellige', rise=.25)
    for q in (-1, 1):
        s.wall((hx0 + .4, z + q * 1.0) if q > 0 else (hx1 - .8, z + q * 1.0), (hx1 - .8, z + q * 1.0) if q > 0 else (hx0 + .4, z + q * 1.0), Y1 + .85, Y1 - .3, .22, 'Lime', cap='Terracotta')
    s.wall((hx0 + .3, z + 1.1), (hx0 + .3, z - 1.1), Y1 + .85, h, .22, 'Lime', cap='Terracotta')
    H.water(s, x - .28, x + .28, z0 + 1.5, z - 1.2, F + .015)
    for v in (z0 + 3.0, z0 + 10.0, z - .3):
        s.mark('lamp', (x + half - .3, 1.95, v))


S.append(('tunnel', tunnel, (-44.0, -17.0), 0, (24.0, 26.0), 0.0, 140, {}))
M_ = lambda n: MATERIALS.index(n)


def raise_site(i):
    name, fn, (cx, cz), yaw, size, lev, seed, kw = S[i]
    lev = float(terrace(np.array(float(cz)))) if lev is None else lev
    s = Block(name, (cx, lev, cz), yaw, size, seed=seed)
    fn(s, **kw)
    near, seen, far, pools = s.out()
    return dict(name=name, near=near, seen=seen, far=far, pools=pools, trims=s.trims(), plan=s.plan(), at=(cx, cz), yaw=yaw, size=size,
                props=[(w, s.to_world(p)[0], (y + s.yaw) % 360, k) for w, p, y, k in s.props], marks={k: [s.to_world(p)[0] for p in v] for k, v in s.marks.items()})


# ---------------------------------------------------------------- what hangs between the houses
LINES = [((-55.5, -58.6), (-55.5, -47.8)), ((-68.4, -40.0), (-68.4, -33.0)), ((-55.4, -3.0), (-55.4, 4.0)), ((-42.6, 14.0), (-42.6, 22.0))]
SAILS = [(24.8, -47.4, -41.6, 4.4, 3.9, 3.4)]


def dressing():
    rng = np.random.default_rng(17)
    out = []
    for (x0, z0), (x1, z1) in LINES:
        y = float(ground(x0, z0)) + 4.6
        a, b = np.array((x0, y, z0)), np.array((x1, y, z1))
        out.append(C.wire(a, b, 0.12))
        n, d, u = np.linalg.norm(b - a), (b - a) / np.linalg.norm(b - a), 0.6
        while u < n - 1.2:
            w = rng.uniform(0.7, 1.4)
            out.append(V.cloth_sheet(a + d * u - (0, 0.06, 0), d, w, rng.uniform(0.8, 1.35), rng))
            u += w + rng.uniform(0.1, 0.8)
    return out


def hamlets():
    """White villages on the hills round about, with tiled roofs (seen from afar)."""
    rng = np.random.default_rng(5)
    sk = Skin()
    for cx, cz, n, r in ((-150, 120, 34, 26), (165, 95, 28, 24), (-190, -40, 26, 24), (190, -70, 22, 26), (60, 205, 30, 28), (-40, 190, 18, 20)):
        for _ in range(n):
            a, q = rng.uniform(0, 2 * np.pi), r * np.sqrt(rng.random())
            x, z = cx + q * np.cos(a), cz + q * np.sin(a) * 0.8
            w, d, h = rng.uniform(5, 9), rng.uniform(5, 8), rng.choice([3.2, 5.8, 5.8, 8.5])
            y, yaw = float(lie(x, z)), rng.uniform(-14, 14)
            sk.box((x, y + h / 2 - 1.2, z), (w, h + 2.4, d), 'Lime', yaw)
            R = turn(yaw)
            at = lambda u, v, t: R @ np.array((u, v, t)) + (x, y, z)
            o, k = 0.4, min(w, d) / 2 * 0.45
            c = [at(-w / 2 - o, h, -d / 2 - o), at(w / 2 + o, h, -d / 2 - o), at(w / 2 + o, h, d / 2 + o), at(-w / 2 - o, h, d / 2 + o)]
            e = max(0, (w - d) / 2), max(0, (d - w) / 2)
            p, s_ = at(-e[0], h + k, -e[1]), at(e[0], h + k, e[1])
            f = [(c[0], c[1], s_, p), (c[2], c[3], p, s_), (c[1], c[2], s_), (c[3], c[0], p)] if e[0] >= e[1] else [(c[1], c[2], s_, p), (c[3], c[0], p, s_), (c[0], c[1], p), (c[2], c[3], s_)]
            for q_ in f:
                nn = np.cross(q_[1] - q_[0], q_[2] - q_[0])
                nn = nn / np.linalg.norm(nn) * (1 if nn[1] > 0 else -1)
                sk.face(list(q_), nn, [(v[0] * .5, v[2] * .5) for v in q_], 'RoofTiles', (0, float(rng.uniform(0, .25)), 1, 0))
            for u in (-w * .22, w * .22):
                for v in ((h - 2.0,) if h < 5 else (h - 2.0, h - 4.8)):
                    for t in (-1, 1):
                        sk.face([at(u - .45, v, t * (d / 2 + .03)), at(u + .45, v, t * (d / 2 + .03)), at(u + .45, v + 1.1, t * (d / 2 + .03)), at(u - .45, v + 1.1, t * (d / 2 + .03))], R @ np.array((0, 0, t)), [(0, 0), (.1, 0), (.1, .1), (0, .1)], 'Wood', (0, .9, 1, 0))
    return sk.out()


# ---------------------------------------------------------------- the painted ground
LAWN = [      # grass where nobody paved: x0, x1, z0, z1
    (-24.5, 24.5, -81, -42.6), (-41.8, -37.2, -79, -61), (-25.0, 25.0, -23.4, 8.2), (26.0, 31.4, -47, -33.5), (75.2, 81.4, -80, -40), (-81.4, -79.6, -78, -30), (59.4, 63.6, -21, 14), (32.2, 34.0, -24, 16), (-81.4, -79.4, -24, 26),
    (-37.6, -19.0, 30.8, 78), (16.2, 20.2, 35.0, 77.5), (-24, -16, 60, 79), (61.6, 65.0, 34, 79), (-39.0, -36.0, 45, 78), (-66.4, -61.2, 31, 44), (22, 62, 72.4, 77.5), (-81.2, -76.2, 45, 80), (-75, -40, 74.2, 79.5), (32.0, 81, -25.8, -22.2), (-32.4, -28.6, 12.0, 25.4),
    (34, 58, 24.6, 27.6), (66.6, 80, 24.0, 27.6), (-29.6, -26.2, -24, -12),
]


def paint(g, built):
    from scipy.ndimage import map_coordinates, distance_transform_edt
    P = L.Paint(g)
    x, z, r = P.x, P.z, P.r
    col = lambda c, a=0.05, b=0.04: np.array(c) * (1 + a * r['small'][..., None] + b * r['mid'][..., None])
    area = lambda q, soft=0.35, rough=0.25: smooth(soft, -soft, np.maximum(np.maximum(q[0] - x, x - q[1]), np.maximum(q[2] - z, z - q[3])) + rough * r['mid'])
    # paved everywhere with pale stone, clean and washed
    P.fill(np.array((0.66, 0.60, 0.50)))
    P.mix(P.tex('Paving', 3.0) * np.array((1.20, 1.15, 1.05)), np.ones_like(x), None)
    P.shade(1 + 0.05 * r['wide'] + 0.03 * r['mid'])
    P.grass = np.ones_like(x)
    # what stands on it
    plan = np.zeros(x.shape, bool)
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
    dist = distance_transform_edt(~plan) * P.px
    # the gardens: lawns, dark earth under the hedges, beds full of leaves
    beds = [(min(a[0], b[0]), max(a[0], b[0]), min(a[2], b[2]), max(a[2], b[2])) for bd in built for a, b in zip(bd['marks'].get('bed', [])[::2], bd['marks'].get('bed', [])[1::2])]
    lawn, bed = np.zeros_like(x), np.zeros_like(x)
    for q in LAWN:
        lawn = np.maximum(lawn, area(q, 0.30, 0.45))
    for q in beds:
        bed = np.maximum(bed, area((q[0] - .5, q[1] + .5, q[2] - .5, q[3] + .5), 0.15, 0.1))
    walk = np.zeros_like(x)
    for q in WALKS:
        walk = np.maximum(walk, area(q, 0.18, 0.12))
    lawn = lawn * (1 - walk)
    green = lawn * np.clip(0.88 + 0.12 * r['spots'], 0, 1)
    P.mix(col((0.200, 0.330, 0.090), 0.16, 0.12), green, 0.0)
    P.mix(np.array((0.300, 0.400, 0.120)), green * np.clip(0.5 * r['wide2'], 0, 0.5), 0.0)
    P.mix(col((0.230, 0.170, 0.110), 0.10, 0.08), bed, 0.0)
    P.mix(col((0.175, 0.300, 0.080), 0.18, 0.14), bed * np.clip(0.70 + 0.35 * r['spots'], 0, 1), 0.0)
    # moss and little weeds where the paving meets walls and lawns
    P.shade(1 - 0.24 * smooth(0.55, 0.0, dist))
    P.mix(np.array((0.30, 0.37, 0.15)), smooth(0.7, 0.1, dist) * smooth(0.6, 1.5, r['spots'] + r['mid'] * 0.4) * 0.45 * (1 - np.maximum(lawn, bed)), 0.4)
    # outside: green meadows
    out = smooth(WALL + 1, WALL + 4, np.maximum(np.abs(x), np.abs(z)))
    P.mix(P.tex('Meadow', 60.0) * np.array((0.74, 1.04, 0.60)), out, 0.0)
    P.rgb = np.clip(P.rgb, 0.04, 0.92)
    return P, dist, np.maximum(lawn, bed), beds


WALKS = [(-1.4, 1.4, -81, -42), (-24.5, 24.5, -80.9, -79.4), (-24, 24, 5.6, 9), (-37.6, -19, 57.8, 61.4), (-19.6, -17.4, 30, 79), (-40, -36.4, 30, 45), (16.9, 19.3, 35, 78), (28.4, 31.6, 72, 78), (-31.6, -26.4, 24, 27)]


def grow(dist_at, green_at, beds, built, rng):
    trees = []
    marks = lambda k: [p for b in built for p in b['marks'].get(k, [])]

    def tree(kind, x, z, s=1.0, y=None):
        trees.append((kind, float(x), float(z), float(rng.uniform(0, 360)), float(s * rng.uniform(0.93, 1.07))))
    for p in marks('tree'):
        tree('orange', p[0], p[2], 0.66 if abs(p[0]) < 62 and p[2] > 32 else 0.95)
    for q in (-1, 1):
        # cypresses: beside the great stair, round the pool of the ladies, before the rich hall, along the palace
        for z in (-38.4, -34.6, -31.0):
            tree('cypress', q * 6.6, z, 0.80)
        for x in (12.0, 18.0, 23.4):
            tree('cypress', q * x, -40.8, 0.95)
        for z in (-77.8, -70.4, -59.6, -47.6):
            tree('cypress', q * 24.0, z, 1.0)
        for x in (17.6, 21.6, 25.0):
            tree('cypress', q * x, 10.2, 0.85)
        for x, z in ((25.2, -22.6), (25.2, -14.2), (25.2, 5.4)):
            tree('cypress', q * x, z, 0.8)
        for z in (36.0, 41.5, 47.0, 58.0, 63.5, 69.0, 74.5):
            tree('cypress', q * 18.1 - (0.2 if q < 0 else -0.6), z, 1.0)
        for x in (6.0, 12.0, 19.0):
            tree('palm' if x == 12.0 else 'cypress', q * x, 80.0, 0.9)
        for x in (14.5, 20.5):
            tree('palm', q * x, -24.4, 0.95)
    for x, z in ((-39.4, -76.0), (-39.4, -69.0), (28.4, -44.4), (28.0, -40.0), (78.4, -76), (78.6, -66), (78.4, -56), (78.6, -46), (61.4, -18), (61.4, -11), (61.4, -4), (61.4, 3), (61.4, 10), (-30.6, 14), (-30.6, 19)):
        tree('orange', x, z, 1.05)
    for x, z in ((33.2, -21.0), (33.0, -13.0), (32.8, -5.0), (32.8, 3.0), (32.8, 11.0), (63.2, 36.0), (63.2, 50.4), (63.2, 64.4), (63.2, 77.0), (-64.0, 33.4), (-64.0, 42.0), (-22.0, 33.0), (-33.0, 33.0), (-38.0, 48.0), (-38.0, 58.0), (-38.0, 68.0), (-38.0, 77.4)):
        tree('cypress', x, z, 1.0)
    for x, z in ((36, 26.2), (45, 26.2), (54, 26.2), (70, 25.8), (78.4, 25.8), (38, -24.2), (48, -24.2), (58, -24.2), (78.6, -24.2), (-78.8, 77), (-78.8, 62), (-78.8, 50)):
        tree('palm' if rng.random() < 0.45 else 'mulberry', x, z, 0.85)
    for x, z in ((26, 74.6), (37, 75.0), (45, 75.0), (54, 75.0), (-70, 77.2), (-60, 77.4), (-48, 77.2), (-22.4, 64.0), (-34, 79.0)):
        tree('almond', x, z, 0.85)
    # the country: olives in rows on the slopes, cypresses, poplars along the water
    for _ in range(420):
        a, q = rng.uniform(0, 2 * np.pi), rng.uniform(98, 260)
        x, z = q * np.cos(a), q * np.sin(a)
        if max(abs(x), abs(z)) < 96:
            continue
        x, z = round(x / 7.5) * 7.5 + rng.uniform(-0.8, 0.8), round(z / 7.5) * 7.5 + rng.uniform(-0.8, 0.8)
        tree(rng.choice(['almond', 'mulberry', 'cypress', 'poplar'], p=[.52, .20, .20, .08]), x, z, 1.05)
    grass, blooms = {}, {}

    def tuft(cell, w, h, x, z, s, sway=0.5, y=None, shade=0.62, planes=2):
        m = (blooms if cell in plants.BLOOMS else grass).setdefault((int(np.floor(x / 24)), int(np.floor(z / 24))), plants.Mesh())
        plants.tuft(cell, w, h, planes, rng, m, (x, float(ground(x, z)) if y is None else y, z), rng.uniform(0, np.pi), s, tilt=rng.uniform(-0.15, 0.15), sway=sway, shade=shade)
    # flowers behind the hedges
    for k, (x0, x1, z0, z1) in enumerate(beds):
        n = int(np.clip((x1 - x0) * (z1 - z0) * 1.15, 3, 90))
        two = [('rose', 'lavender'), ('iris', 'daisy'), ('rose', 'daisy'), ('lavender', 'iris')][k % 4]
        for _ in range(n):
            x, z = rng.uniform(x0, x1), rng.uniform(z0, z1)
            if dist_at(x, z) < 0.12:
                continue
            f = rng.random()
            if f < 0.62:
                tuft(two[int(f < 0.24)], 0.85, 0.66, x, z, rng.uniform(0.75, 1.15), 0.35)
            else:
                tuft('green', 0.95, 0.40, x, z, rng.uniform(0.8, 1.25))
    # lawns
    n = 0
    while n < 2600:
        q = LAWN[rng.choice(len(LAWN), p=LAWNP)]
        x, z = rng.uniform(q[0], q[1]), rng.uniform(q[2], q[3])
        n += 1
        if dist_at(x, z) < 0.25 or green_at(x, z) < 0.5:
            continue
        f = rng.random()
        tuft('daisy' if f < 0.12 else 'iris' if f < 0.17 else 'green', 0.9, 0.30 if f > 0.17 else 0.42, x, z, rng.uniform(0.7, 1.2))
    # pots of geraniums, walled beds, vines on the pergolas, roses on the walls
    for p in marks('pot'):
        tuft('rose' if rng.random() < 0.7 else 'daisy' if rng.random() < 0.5 else 'lavender', 0.52, 0.44, p[0], p[2], rng.uniform(0.85, 1.15), 0.25, y=p[1], shade=0.75)
    m = marks('planter')
    for a, b in zip(m[::2], m[1::2]):
        x0, x1, z0, z1 = min(a[0], b[0]), max(a[0], b[0]), min(a[2], b[2]), max(a[2], b[2])
        for _ in range(int(3 + 3.2 * max(x1 - x0, z1 - z0) + 1.5 * (x1 - x0) * (z1 - z0))):
            tuft(('rose', 'green', 'lavender', 'iris')[rng.integers(4)], 0.75, 0.55, rng.uniform(x0, x1), rng.uniform(z0, z1), rng.uniform(0.8, 1.1), 0.3, y=a[1], shade=0.7)
    m = marks('vine')
    for a, b in zip(m[::2], m[1::2]):
        x0, x1, z0, z1 = min(a[0], b[0]), max(a[0], b[0]), min(a[2], b[2]), max(a[2], b[2])
        for _ in range(int(2.0 * (x1 - x0) * (z1 - z0)) + 6):
            tuft('rose' if rng.random() < 0.35 else 'green', 1.3, 0.75, rng.uniform(x0, x1), rng.uniform(z0, z1), rng.uniform(0.8, 1.25), 0.3, y=a[1] + rng.uniform(-0.30, 0.02), shade=0.7)
    for p in marks('climb'):
        for _ in range(5):
            tuft('rose' if rng.random() < 0.6 else 'green', 1.1, 0.85, p[0] + rng.uniform(-.5, .5) * .4, p[2] + rng.uniform(-.5, .5) * .4, rng.uniform(0.7, 1.15), 0.2, y=p[1] + rng.uniform(-1.0, 0.7), shade=0.72)
    return trees, grass, blooms


A_ = np.array([(q[1] - q[0]) * (q[3] - q[2]) for q in LAWN])
LAWNP = A_ / A_.sum()


VIEWS = [      # name, time of day, from, to (height None: a man's eyes there)
    ('ladies-pool', 0, (-9.0, None, -79.6), (2, 5.5, -48)), ('great-stair', 0, (3.4, None, -41.8), (-1, 7.5, -10)), ('lower-garden', 0, (-20.0, None, -66), (6, 2.5, -49)), ('medina-lane', 0, (-45, None, -62.6), (-75, 3.0, -63.0)), ('little-square', 0, (-50.0, None, -46.4), (-53, 2.4, -58)),
    ('patio', 0, (-70.8, None, -34.9), (-76.6, 2.7, -39.4)), ('silk-market', 0, (32.4, None, -36.4), (52, 2.0, -36.7)), ('market-square', 0, (29.0, None, -75), (38, 2.4, -56)), ('merchants-court', 0, (51, None, -69), (66, 4.4, -56)), ('south-gate', 0, (-28.6, None, -68), (-30.2, 5.0, -84)),
    ('upper-garden', 0, (17, None, -22.4), (-3, 8.0, 14)), ('hall-front', 0, (-8.5, None, 7.6), (2, 8.0, 16)), ('hall', 0, (1.2, 6.3, 18.6), (-1.0, 7.3, 28)), ('garden-palace', 0, (47.2, None, -14.6), (45, 7.0, 14)), ('garden-porch', 0, (39.0, None, 16.2), (48, 6.2, 2)),
    ('street-of-baths', 0, (-33, None, -8.4), (-72, 7.2, -9.0)), ('palace-gate', 0, (-10.5, None, 30.6), (0, 13.5, 35)), ('court-of-myrtles', 0, (2.6, None, 41.0), (-0.5, 14.0, 66)), ('throne', 0, (2.2, 10.2, 70.0), (-0.6, 11.4, 77)), ('court-of-lions', 0, (31.2, None, 49.2), (43, 10.9, 54.4)),
    ('lions-gallery', 0, (50.6, None, 61), (36, 11.0, 50)), ('two-sisters', 0, (43.4, 10.1, 63.6), (40.4, 14.4, 67)), ('fortress', 0, (-41.6, None, 68), (-72, 13.0, 50)), ('from-the-tower', 0, (-68.4, 22.8, 46.6), (0, 3, -20)), ('viewpoint', 0, (-52.0, None, 44.2), (-53.6, 10.4, 31)), ('viziers', 0, (61.6, None, 67.6), (68.2, 11.0, 50)),
    ('north-gate', 0, (31.5, None, 66 + 7), (29.8, 13.0, 84)), ('wall-walk', 0, (8.4, 6.3, -82.8), (60, 5.4, -83)), ('water-tunnel', 0, (-49.0, 1.7, -24), (-48.8, 1.6, -9)), ('sunset-garden', 1, (-17, None, -21), (4, 8.0, 16)), ('sunset-myrtles', 1, (-2.6, None, 41.0), (0.5, 14, 66)), ('night-lions', 2, (31.2, None, 49.2), (43, 10.9, 54.4)), ('all', 0, (84, 78, -128), (-4, 0, 0)),
]
AMMO = [(-39.4, -62.4), (22.4, -44.6), (-66.0, -45.2), (29.4, -70), (62, -28.6), (-34.6, -9.6), (18.4, -20.8), (31, 6), (62, -23.0), (-31, 10.4), (-66.2, 36.4), (19.2, 44), (61.8, 58.4), (-36.8, 52.4), (0, 31.4), (74, -79)]
STREET = [(-35.2, -58.9, 2.7), (-57.6, -60.1, 2.7), (-79.1, -61.0, 2.7), (-57.6, -45.5, 2.7), (-32, -45.4, 2.7), (24.6, -52, 2.9), (31.2, -43.2, 2.9), (-62.2, -9.6, 2.7), (-31.8, -8.0, 2.7), (-43.0, 8.4, 2.7), (-66.8, 8.4, 2.7), (58.4, -7.0, 2.8), (58.4, 8.0, 2.8), (32.6, 18.6, 2.8), (-15.8, 31.6, 2.8), (15.8, 31.6, 2.8), (20.2, 53, 2.8), (62.4, 44, 2.8), (62.4, 61, 2.8), (-38.6, 60, 2.8), (-18.9, 53, 2.8)]
THINGS = [('cart', 27.2, -49.0, 170, 1), ('cart', 41.0, -46.8, 80, 1), ('cart', -34.6, -64.0, 20, 1), ('cart', 60.6, 20.0, 10, 1), ('cart', -41.0, 31.6, 80, 1), ('cart', 24.4, 32.2, 100, 1),
          ('military', 28.4, -57.6, 20, 1), ('military', 61.2, 16.4, 0, 1), ('military', -38.6, 41.6, 40, 1), ('crate', 40.6, -44.6, 30, 1), ('crate_b', 39.8, -45.2, 60, 1), ('crate', -29.6, -10.4, 10, 1), ('crate_b', -28.8, -11.0, 50, 1), ('wood_barrel', -28.4, -9.4, 0, 1), ('wood_barrel', 28.6, -31.0, 0, 1), ('wood_barrel', 29.4, -30.4, 0, 1),
          ('pot_d', -4.6, 32.2, 0, 1.2), ('pot_d', 4.6, 32.2, 0, 1.2), ('pot_d', -7.2, 11.9, 0, 1.1), ('pot_d', 7.2, 11.9, 0, 1.1), ('pot_d', -26.4, -27.0 + 2, 0, 1.1), ('sack', 27.6, -47.2, 0, 1), ('sack_b', 28.2, -46.8, 40, 1), ('crate', 65.6, 32.4, 20, 1), ('crate_b', 66.6, 31.8, 60, 1), ('crate', -66.4, 40.6, 0, 1)]


def build(workers=4):
    global LAND
    t = time.time()
    LAND = make_land()
    jobs = sorted(range(len(S)), key=lambda i: -S[i][4][0] * S[i][4][1])
    with get_context('fork').Pool(workers) as pool:
        built = pool.map(raise_site, jobs, chunksize=1)
    big = sorted(((sum(len(m['f']) for m in b['near'] + b['seen']), sum(len(m['f']) for m in b['far']), b['name']) for b in built), key=lambda b: -b[0])
    print('buildings %.1f s' % (time.time() - t), sum(b[0] for b in big), sum(b[1] for b in big), big[:12], flush=True)
    ter = LAND.mesh(0.07)
    print('land', len(ter['f']), '%.1f s' % (time.time() - t), flush=True)
    P, dist, green, beds = paint(LAND, built)
    idx = lambda x, z: (int(np.clip((z + HALF) / P.px, 0, P.size - 1)), int(np.clip((x + HALF) / P.px, 0, P.size - 1)))
    trees, grass, blooms = grow(lambda x, z: dist[idx(x, z)], lambda x, z: green[idx(x, z)], beds, built, np.random.default_rng(77))
    print('painted and planted %.1f s, trees %d, beds %d' % (time.time() - t, len(trees), len(beds)), flush=True)
    near = V.join([m for b in built for m in b['near']])
    skin = V.join([m for b in built for m in b['seen']])
    far = V.join([m for b in built for m in b['far']])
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
    V.stand(f, R, CELL, (('B', 'near', True), ('R', 'skin', False)))
    for (a, b), mt, m in V.pieces(dict(R['pools'], m=np.zeros(len(R['pools']['f']), int)), 48.0):
        f.mesh(f'Pool_{a}_{b}', m, 'Pool', lod=-1, collide=False, cast=False)
    for (a, b), mt, m in V.pieces(dict(R['ter'], m=np.zeros(len(R['ter']['f']), int)), 32.0):
        f.mesh(f'Land_{a}_{b}', m, 'Land', lod=-1, cast=False)
    for nm, m, solid in country_().parts():
        f.mesh(nm, m, 'Country', lod=-1, collide=solid, cast=False)
    ham = hamlets()
    for mt in np.unique(ham['m']):
        f.mesh(f'Hamlets_{MATERIALS[mt]}', dict(ham, f=ham['f'][ham['m'] == mt], m=ham['m'][ham['m'] == mt]), MATERIALS[mt], lod=-1, collide=False, cast=False)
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
    for x, z, h in STREET:
        pt('lamp', x, z, 0, float(ground(x, z)) + h)
    for b in R['built']:
        for p in b['marks'].get('lamp', []):
            pt('lamp', p[0], p[2], 0, p[1])
    f.info['size'] = [HALF, PLAY]
    f.save(os.path.join(OUT, 'Zahra.bytes'))
    country_().join(R['paint'])
    R['paint'].save(os.path.join(OUT, 'textures', 'Zahra_ground'))
    country_().save(os.path.join(OUT, 'textures', 'Zahra_country'))
    print('file %.2f MB, meshes %d, places %d' % (os.path.getsize(os.path.join(OUT, 'Zahra.bytes')) / 1e6, len(f.info['meshes']), len(f.info['places'])))


if __name__ == '__main__':
    write(build())
