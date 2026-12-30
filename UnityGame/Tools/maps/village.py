"""
KALAY, the Afghan village: a great fort of mud in the west, a fort shot to ruins in the east, a bazaar under an old
plane tree between them, houses that are all different, a stream with poplars, fields and orchards in the south, a
hill with a watch tower in the north east, and under it all the karez, the old water tunnel.
Run: python3 village.py [look [names of views...]]     writes Models/Maps/Village.bytes and Village_ground*.jpg
"""
import os, sys, time
from multiprocessing import get_context
import numpy as np
from kit import Site, noise, smooth, turn, M, MATERIALS
import houses as H
import country
import land as L
import plants
from mapfile import MapFile, load

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '../../Models/Maps')
HALF, PLAY = 112.0, 97.0


# ---------------------------------------------------------------- the lie of the land
def stream(x):
    return -56 + 4.5 * np.sin(x / 26) + 2.2 * np.sin(x / 11 + 1)


WATER = -3.25


def home(x, z):
    """The height of the land before anything was built."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    y = 0.55 * L.n2(x, z, 4.2) + 0.12 * L.n2(x, z, 1.0, seed=2)
    # the hill of the watch tower
    q = np.hypot((x - 64) / 27, (z - 63) / 25)
    y = y + 13.0 * np.exp(-(q ** 2) * 1.35) * (1 + 0.10 * L.n2(x, z, 1.9, seed=5) * np.clip(q * 1.6, 0, 1))
    # the bed of the stream
    d = np.abs(z - stream(x)) + 0.9 * L.n2(x, z, 1.6, seed=6)
    bed = WATER - 0.55 + 1.15 * smooth(1.4, 5.2, d) + 0.10 * L.n2(x, z, 0.5, seed=7)
    k = smooth(15.0, 4.4, d)
    y = y * (1 - k) + bed * k
    return y


COUNTRY = None


def country_():
    """Round it the Hindu Kush: bare slopes cut by gullies, dark ribs of rock, snow far up; the valley of the stream runs out between them."""
    global COUNTRY
    COUNTRY = COUNTRY or country.get('Village', home, HALF, keep=lambda x, z: smooth(74, 30, np.abs(z - stream(x) - 4)) * smooth(WATER_X + 130, WATER_X + 40, np.abs(x)),
                                     lush=lambda x, z: .75 * smooth(26, 9, np.abs(z - stream(x)) + 7 * L.n2(x, z, 9.0, seed=31)) * smooth(WATER_X + 60, WATER_X, np.abs(x)))
    return COUNTRY


def lie(x, z):
    """The ground everywhere, before anything was built."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    y = home(x, z)
    out = np.maximum(np.abs(x), np.abs(z)) > HALF
    return np.where(out, country_().y(x, z), y) if out.any() else y


# name, builder, (x, z), yaw, size of the field (w, d), high, level (None: as the land lies), level ground (w, d), seed, arguments
SITES = [
    ('great', H.great_fort, (-48, 18), 0, (55, 50), 9.6, 0.6, (49, 45), 3, {}),
    ('ruin', H.ruined_fort, (57, -13), 0, (48, 46), 9.4, 0.7, (40, 38), 5, {}),
    ('shops_n', H.shops, (5, 15), 0, (24, 8.5), 4.6, None, (22, 9), 11, dict(n=6, weak=(1, 4))),
    ('shops_s', H.shops, (6, -1), 180, (21, 8.5), 4.6, None, (19, 9), 12, dict(n=5, gone=(3,), weak=(1,))),
    ('A', H.house_flat, (-9, 29.5), 0, (21, 19), 8.2, None, (18, 16), 21, dict(w=18, d=16, upper=True, side=-1)),
    ('B', H.house_domed, (12, 30.5), 0, (18.5, 16.5), 6.6, None, (16, 14), 22, dict(w=16, d=14, domes=3)),
    ('C', H.house_tower, (32, 25), 8, (17, 17), 8.6, None, (14, 14), 23, dict(w=14, d=14, ruin=0.3)),
    ('D', H.house_ruin, (27, -17), 186, (20.5, 18.5), 6.4, None, (17, 15), 24, dict(w=17, d=15)),
    ('E', H.house_flat, (1.5, -20), 180, (20, 18), 6.4, None, (17, 15), 25, dict(w=17, d=15, porch=True, stone=0.6)),
    ('F', H.house_flat, (-19.5, -20), 176, (18.5, 18.5), 8.2, None, (15, 15), 26, dict(w=15, d=15, upper=True, side=-1, mat='Kahgel', ruin=0.25)),
    ('G', H.raisin_house, (-43, -19), 14, (15.5, 10.5), 6.8, None, (13, 9), 27, {}),
    ('I', H.house_domed, (2, 54), 184, (16.5, 16.5), 6.6, None, (13, 13), 28, dict(w=13, d=13, domes=2, ruin=0.35)),
    ('J', H.house_flat, (-23, 53), 0, (21, 18), 6.4, None, (18, 15), 29, dict(w=18, d=15, stone=0.8, side=1)),
    ('K', H.house_ruin, (24, 47), 12, (19, 17.5), 6.4, None, (15, 14), 30, dict(w=15, d=14)),
    ('N', H.house_flat, (25, -83), 184, (19, 17), 6.4, None, (16, 14), 31, dict(w=16, d=14, side=1, ruin=0.2, porch=True)),
    ('P', H.raisin_house, (-31, -84), 96, (15, 10), 6.6, None, (12, 9), 32, dict(ruin=1)),
    ('Q', H.house_domed, (-88, -16), 95, (15.5, 15.5), 6.6, None, (12, 12), 33, dict(w=12, d=12, domes=2)),
    ('R', H.fold, (-86, 46), 100, (17, 14), 4.6, None, (14, 11), 34, {}),
    ('S', H.house_ruin, (88, 27), 262, (17.5, 16.5), 6.4, None, (14, 13), 35, dict(w=14, d=13)),
    ('watch', H.watch_tower, (64, 63), 20, (12, 12), 9.6, None, (9.5, 9.5), 36, {}),
]
WATER_X = 210
KAREZ = dict(x=-41.85, top=0.4, floor=-3.35, wells=[(-41.85, -7.5), (-41.4, -30.0), (-28.5, -9.2)], out=(-15.2, -8.7))


def karez(s):
    """The water tunnel, dug out of a solid block: from a store of the great fort south to the bank of the stream, a branch east to a stair beside the bazaar, and the old shafts one can drop into."""
    fl = KAREZ['floor']
    ox, oz = s.at[0], s.at[2]

    def dig(a, b, w, h, ya, yb):
        a, b = np.array(a) - (ox, oz), np.array(b) - (ox, oz)
        d = b - a
        n = np.hypot(*d)
        ex, ez = d / n

        def f(X, Y, Z):
            t = (X - a[0]) * ex + (Z - a[1]) * ez
            u = -(X - a[0]) * ez + (Z - a[1]) * ex
            y0 = ya + (yb - ya) * np.clip(t / n, 0, 1)
            u = u + 0.35 * np.sin(t * 0.33 + 1) * np.clip(t / 5, 0, 1) * np.clip((n - t) / 5, 0, 1)
            half = w / 2 + 0.10 * noise('broad', X + ox, Y, Z + oz, 0.45)
            crown = np.maximum(Y - (y0 + h - half), 0)
            q = np.sqrt((u / half) ** 2 + (crown / half) ** 2) - 1
            return np.maximum(np.maximum(q * half, y0 + 0.05 * noise('lumps', X, Y * 0, Z, 1.5) - Y), np.maximum(-t - 0.2, t - n - 0.2))
        m = w
        s.cut(f, (min(a[0], b[0]) - m, min(ya, yb) - 0.4, min(a[1], b[1]) - m), (max(a[0], b[0]) + m, max(ya, yb) + h + 0.4, max(a[1], b[1]) + m), k=0.12)
    x = KAREZ['x']
    zs = float(stream(x))
    dig((x, 1.0), (x, zs + 3.0), 2.3, 2.35, fl, WATER + 0.35)
    ex, ez = KAREZ['out']
    dig((x, ez), (ex, ez), 2.1, 2.3, fl + 0.1, fl + 0.15)
    s.hole((x - ox, fl + 1.2, -19 - oz), (6.0, 2.6, 4.6), arch=0.4, r=0.4)             # a wider chamber to wait in
    for wx, wz in KAREZ['wells']:
        s.drum((wx - ox, wz - oz), 0.95, fl + 1.0, 3.0, k=0.15)
        # the ring of what was dug out
        def ring(X, Y, Z, cx=wx - ox, cz=wz - oz):
            r = np.sqrt((X - cx) ** 2 + (Z - cz) ** 2)
            return (np.sqrt((r - 1.75) ** 2 * 0.55 + (Y - 0.0) ** 2) - 0.62 - 0.07 * noise('broad', X, Y, Z, 0.4)) * 0.85
        s.ringed = getattr(s, 'ringed', []) + [(wx, wz)]
        s.add(ring, (wx - ox - 2.8, -0.7, wz - oz - 2.8), (wx - ox + 2.8, 0.8, wz - oz + 2.8), 'Pakhsa', k=0.15)
    # the stair in the store of the great fort (its floor stands at 0.6)
    z1, z0 = 4.6, 0.0
    s.hole((x - ox, -0.6, (z0 + z1) / 2 - 0.3 - oz), (1.5, 5.6, z1 - z0 + 0.6), k=0.03)
    s.stairs((x - ox, z0 - 0.1 - oz), (x - ox, z1 - oz), fl, 0.6, w=1.7, mat='Pakhsa', solid=False, rise=0.25)
    # and the one beside the bazaar, going up to the north
    s.hole((ex - ox, -0.6, ez + 2.3 - oz), (1.5, 5.6, 5.2), k=0.03)
    s.stairs((ex - ox, ez + 0.3 - oz), (ex - ox, ez + 4.9 - oz), fl + 0.15, 0.0, w=1.7, mat='Pakhsa', solid=False, rise=0.25)
    for t in np.arange(-24, 24, 5.5):         # props where the roof is weak
        pass
    for z in (-14.0, -24.5, -36.0, -43.0):
        for q in (-1, 1):
            s.beam((x - ox + q * 0.98 + 0.25 * np.sin(z), fl + 1.05, z - oz), (0.15, 2.1, 0.15), 0)
        s.beam((x - ox + 0.25 * np.sin(z), fl + 2.12, z - oz), (2.3, 0.15, 0.17), 0)


def stair_house(s):
    """The little domed house over the stair of the karez beside the bazaar."""
    s.wall((-1.5, -2.6), (-1.5, 2.2), 2.5, t=0.5, top=0.42)
    s.wall((1.5, -2.6), (1.5, 2.2), 2.5, t=0.5, top=0.42)
    s.wall((-1.5, -2.6), (1.5, -2.6), 2.5, t=0.5, top=0.42)
    s.dome((0, 2.3, -0.2), 1.85, 1.25, base=0.2, thick=0.3)
    s.wall((-1.5, 2.2), (1.5, 2.2), 2.6, t=0.5, top=0.42)
    s.hole((0, 0.95, 2.2), (1.35, 2.3, 1.4), arch=0.8)
    s.hole((0, 1.45, -2.6), (0.4, 0.4, 1.2))


def bridge(s):
    """An old bridge of stone and brick with two arches."""
    s.box((0, 0.05, 0), (4.2, 0.9, 25.0), mat='RiverStone', r=0.10)
    s.box((0, 0.46, 0), (3.7, 0.16, 25.0), mat='MudRoof', r=0.05)
    s.box((0, -2.1, 0), (4.2, 4.6, 17.5), mat='RiverStone', r=0.2)
    for z in (-4.0, 4.0):
        s.hole((0, -2.7, z), (6.2, 4.9, 6.0), 0, k=0.05) if False else s.hole((0, -2.55, z), (5.9, 4.6, 8.0), 90, arch=1.0, k=0.05)
    for z in (0,):
        s.box((-2.5, -2.6, z), (1.6, 3.6, 1.9), 45, mat='RiverStone', r=0.2)
        s.box((2.5, -2.6, z), (1.6, 3.6, 1.9), 45, mat='RiverStone', r=0.2)
    for x in (-1.95, 1.95):
        s.wall((x, -12.3), (x, 12.3), 1.25, t=0.42, top=0.34, y0=0.0, mat='MudBrick', ruin=0.35)


def garden_walls(s):
    """Broken garden walls of the orchard north of the great fort."""
    pts = [(-24, -12), (-6, -12.5), (4, -11.6), (12.4, -12), (12.8, 12), (3, 12.6), (-12, 12), (-24, 12.4)]
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        if i == 1:
            continue
        s.wall(a, b, 1.9, t=0.6, top=0.4, mat='Pakhsa', ruin=(0.3, 0, 0.55, 0.2, 0.5, 0.25, 0.6, 0.35)[i])


def field_walls(s):
    """Low mud walls between the fields south of the stream."""
    for a, b, h, r in (((-46, 9), (-20, 10), 1.15, 0.3), ((-14, 10), (6, 9), 1.1, 0.45), ((-46, 9), (-47, -8), 1.2, 0.4), ((-20, 10), (-20.2, 5.2), 1.0, 0.35), ((6, 9), (7, -8), 1.2, 0.35), ((26, 8), (44, 9), 1.3, 0.35), ((44, 9), (45, -9), 1.3, 0.4)):
        s.wall(a, b, h, t=0.6, top=0.42, mat='Pakhsa', ruin=r)


EXTRA = [
    ('bridge', bridge, (-6, float(stream(-6))), 0, (8, 27), 2.2, 0.05, None, 41, {}, -5.2),
    ('garden', garden_walls, (-48, 66), 0, (52, 28), 3.0, None, None, 42, {}, -0.9),
    ('fields', field_walls, (-10, -82), 0, (96, 24), 2.4, None, None, 43, {}, -0.9),
    ('stair', stair_house, (KAREZ['out'][0], KAREZ['out'][1] + 2.7), 0, (6, 8), 4.4, 0.0, (4.6, 7.5), 44, {}, -0.7),
]
CRATERS = [(16, -33.5, 3.0, 0.9), (38, 8.5, 2.6, 0.8), (-22, 5, 1.9, 0.45), (41, -37, 3.4, 1.0), (-66, -8, 2.6, 0.8), (8, 42.5, 2.4, 0.6), (76, 12, 3.0, 0.9), (50, 26, 2.6, 0.7), (-10, -40.5, 2.2, 0.5)]
ROAD = [(-125, -38), (-90, -36), (-62, -35), (-30, -34.5), (-6, -36), (24, -38), (52, -37), (84, -39), (125, -41)]
PATHS = [      # the lanes and footpaths: points, width
    ([(-22, 18), (-15, 12), (-9, 7), (4, 6.8), (22, 7), (34, 4), (42, -3), (47, -14), (48, -33)], 5.0),
    ([(-15, 12), (-17, 0), (-10, -9), (-10, -28), (-7, -36), (-6, -44)], 3.4), ([(-6, -68), (-6, -73), (2, -77), (18, -73), (24, -74)], 2.6),
    ([(-20, 20), (-19.5, 41), (-8, 43), (13, 41), (30, 36), (42, 40), (50, 50), (58, 55)], 3.0), ([(22, 7), (22, 20), (22, 40)], 3.0),
    ([(13, -9.5), (-12, -10), (-30, -7), (-52, -9), (-76, -8), (-80, 0), (-77, 30), (-74, 46), (-48, 50), (-22, 43)], 2.8), ([(14, -10), (15.5, -30), (16, -37)], 2.8),
    ([(-6, -73), (-28, -75), (-60, -77), (-90, -74)], 2.0), ([(42, 40), (70, 34), (88, 38)], 2.2), ([(48, -33), (52, -37)], 4.0),
]


def make_land():
    g = L.Land(HALF)
    g.set(lie)
    levels = {}
    for s in SITES + EXTRA:
        name, (cx, cz), yaw, lev, flat = s[0], s[2], s[3], s[6], s[7]
        if lev is None and flat is not None:
            w, d = flat
            a = np.radians(yaw)
            u, v = np.meshgrid(np.linspace(-w / 2, w / 2, 9), np.linspace(-d / 2, d / 2, 9))
            lev = float(np.median(lie(cx + u * np.cos(a) + v * np.sin(a), cz - u * np.sin(a) + v * np.cos(a)))) + 0.10
            if name == 'watch':
                lev = float(lie(cx, cz)) - 0.35
        levels[name] = 0.0 if lev is None else lev
        if flat is not None:
            g.pad(cx, cz, flat[0], flat[1], yaw, levels[name], 7.0 if name in ('great', 'ruin', 'watch') else 4.5)
    for c in CRATERS:
        g.crater(*c)
    # level ground round the shafts of the karez
    for wx, wz in KAREZ['wells']:
        if wz < 0:
            g.pad(wx, wz, 5, 5, 0, 0.0, 3.0)
            g.holes.append(lambda x, z, a=wx, b=wz: 1.55 - np.hypot(x - a, z - b))
            g.dense.append((wx, wz, 2.4))
    x, (ex, ez) = KAREZ['x'], KAREZ['out']
    box = lambda cx, cz, w, d: (lambda x, z: np.minimum(w / 2 - np.abs(x - cx), d / 2 - np.abs(z - cz)))
    g.holes += [box(x, 2.0, 1.75, 5.4), box(ex, ez + 2.3, 1.75, 5.5)]
    g.dense += [(x, 2.0, 3.2), (ex, ez + 2.3, 3.2)]
    # the mouth of the karez in the bank
    zs = float(stream(x))
    g.holes.append(box(x, zs + 6.2, 2.0, 6.0))
    g.dense.append((x, zs + 6.2, 3.8))
    return g, levels


LAND = None


def ground(x, z):
    return LAND.y(x, z)


def raise_site(job):
    """One building: its meshes near and far, its beams, its lumps, its things and marks."""
    kind, i = job
    global LAND
    if LAND is None:
        LAND, raise_site.levels = make_land()
    levels = raise_site.levels
    if kind == 'karez':
        x0, x1, z0, z1 = -47.0, -10.5, -56.0, 7.0
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        s = Site('karez', (cx, 0, cz), 0, (x1 - x0, z1 - z0), low=-4.4, high=1.3, res=0.19, seed=50, wear=0.8, solid=True)
        s.m[:] = M['Pakhsa']
        X, Y, Z = np.meshgrid(*s.ax, indexing='ij', sparse=True)
        top = LAND.y((X + cx)[:, 0, :] + 0 * Z[:, 0, :], (Z + cz)[:, 0, :] + 0 * X[:, 0, :])[:, None, :]
        s.d = np.maximum(s.d, (Y - top - 0.02).astype(np.float32))
        karez(s)
        # only what one can see: the inside, and the rims of the openings
        near = s.mesh(0.018)
        far = s.mesh(0.05)
        for m in (near, far):
            mid = m['p'][m['f']].mean(1)
            nn = m['n'][m['f']].mean(1)
            up = mid[:, 1] > LAND.y(mid[:, 0], mid[:, 2]) - 0.10
            rim = np.max([h(mid[:, 0], mid[:, 2]) for h in LAND.holes], axis=0) > -0.7
            ring = np.min([np.hypot(mid[:, 0] - a, mid[:, 2] - b) for a, b in KAREZ['wells']], axis=0) < 2.7
            mouth = mid[:, 2] < stream(mid[:, 0]) + 2.6
            ok = (~up | rim | ring) & ~mouth
            m['f'], m['m'] = m['f'][ok], m['m'][ok]
    else:
        S = (SITES if kind == 'site' else EXTRA)[i]
        name, fn, (cx, cz), yaw, size, high, _, flat, seed, kw = S[:10]
        low = S[10] if len(S) > 10 else -0.8
        lev = levels[name]
        res = 0.17 if size[0] < 30 else 0.185
        s = Site(name, (cx, lev, cz), yaw, size, low=low, high=high, res=res, seed=seed)
        if flat is None and name != 'bridge':
            # walls that follow the land: built level, then let down onto it (all of it by the ground under each point)
            fn(s, **kw)
        else:
            fn(s, **kw)
        if flat is None and name != 'bridge':
            near, far = s.mesh(0.02), s.mesh(0.055)
            for m in (near, far):
                m['p'][:, 1] += LAND.y(m['p'][:, 0], m['p'][:, 2]).astype(np.float32)
        else:
            near, far = s.mesh(0.022 if size[0] > 40 else 0.017, ground), s.mesh(0.055, ground)
    out = dict(name=s.name, near=near, far=far, trims=s.trims(), rubble=s.rubble() if kind != 'karez' else [],
               props=[(w, s.to_world(p)[0], (y + s.yaw) % 360, k) for w, p, y, k in s.props], marks={k: [s.to_world(p)[0] for p in v] for k, v in s.marks.items()}, breaks=s.broken_places())
    # where its walls stand, for the painted ground
    j = int(np.clip(round((0.45 - s.o[1]) / s.res), 0, s.n[1] - 1))
    out['plan'] = (s.d[:, j, :] < 0, s.o[[0, 2]], s.res, s.at, s.yaw)
    return out


# ---------------------------------------------------------------- the painted ground
def paint(g, built):
    P = L.Paint(g)
    x, z = P.x, P.z
    r = P.r
    y = g.y(x, z).astype(np.float32)
    gy, gx = np.gradient(y, P.px)
    slope = np.hypot(gx, gy)
    dust = np.array((0.635, 0.550, 0.440))
    P.fill(dust)
    P.shade(1 + 0.055 * r['wide'] + 0.045 * r['mid'] + 0.03 * r['small'])
    hill = P.tex('Hillside', 60.0)
    P.mix(hill, 0.30 + 0.5 * smooth(0.12, 0.5, slope) + smooth(PLAY - 4, HALF - 2, np.maximum(np.abs(x), np.abs(z))))
    # dry grass on ground nobody walks on
    dry = smooth(0.2, 1.3, r['spots'] + 0.5 * r['wide2'])
    P.mix(np.array((0.545, 0.490, 0.335)), dry * 0.55, None)
    P.grass = np.maximum(P.grass, dry * 0.55)
    # spring: a thin green over the ground nobody walks on, thicker towards the water, broken by bare earth
    P.fresh = smooth(0.05, 1.05, 0.95 * r['wide2'] + 0.55 * r['spots'] + 0.35 * r['mid'] + 0.75 * smooth(46, 16, np.abs(z - stream(x)))) * smooth(0.60, 0.30, slope)
    P.mix(np.array((0.395, 0.430, 0.205)) * (1 + 0.09 * r['small'][..., None] + 0.10 * r['mid'][..., None]), P.fresh * 0.66, None)
    P.grass = np.maximum(P.grass, P.fresh * 0.85)
    # the green along the water
    d = np.abs(z - stream(x)) + 1.2 * r['mid']
    green = smooth(17, 9, d) * smooth(3.0, 4.6, d) * (0.62 + 0.38 * np.clip(r['wide2'], -1, 1))
    P.mix(np.array((0.330, 0.365, 0.190)) * (1 + 0.10 * r['small'][..., None] + 0.12 * r['mid'][..., None]), green, 1.0)
    P.mix(np.array((0.400, 0.340, 0.265)), smooth(6.0, 4.4, d) * 0.9, 0.0)
    P.mix(np.array((0.270, 0.235, 0.180)), smooth(4.2, 3.0, d) * 0.9, 0.3)
    # fields south of the stream
    for (x0, x1, z0, z1, kind) in FIELDS:
        k = smooth(0.7, 0, np.maximum(np.maximum(x0 - x, x - x1), np.maximum(z0 - z, z - z1)) + 0.35 * r['mid'])
        rows = np.sin(z * 2 * np.pi / 0.75 + 0.5 * r['mid'])
        if kind == 'wheat':
            P.mix(np.array((0.50, 0.41, 0.24)) * (1 + 0.10 * rows[..., None]), k * 0.9, 0.7)
        elif kind == 'plough':
            P.mix(np.array((0.43, 0.345, 0.255)) * (1 + 0.16 * rows[..., None] + 0.06 * r['small'][..., None]), k * 0.95, 0.1)
        else:
            P.mix(np.array((0.285, 0.355, 0.150)) * (1 + 0.10 * rows[..., None] + 0.10 * r['small'][..., None]), k * 0.92, 1.0)
    # the orchards' ground
    for (x0, x1, z0, z1) in ORCHARDS:
        k = smooth(1.5, 0, np.maximum(np.maximum(x0 - x, x - x1), np.maximum(z0 - z, z - z1)) + 0.8 * r['mid'])
        P.mix(np.array((0.400, 0.400, 0.225)) * (1 + 0.12 * r['small'][..., None] + 0.10 * r['mid'][..., None]), k * (0.72 + 0.2 * np.clip(r['spots'], -1, 1)), 0.9)
    # trodden ways: lighter, smooth, with ruts and hoof marks along them
    way = np.array((0.690, 0.610, 0.500))
    for pts, w in PATHS:
        b, off = P.way(pts, w)
        k = smooth(0.9, -0.5, b + 0.45 * r['mid'])
        P.mix(way * (1 + 0.035 * r['small'][..., None] + 0.03 * r['mid'][..., None]), k * 0.8, 0.0)
        P.shade(1 - 0.10 * k * np.exp(-((np.abs(off + 0.25 * r['mid']) - 0.62) / 0.16) ** 2) * (w > 2.7))
    b, off = P.way(ROAD, 5.6)
    k = smooth(1.2, -0.6, b + 0.5 * r['mid'])
    P.mix(np.array((0.670, 0.595, 0.490)) * (1 + 0.05 * r['small'][..., None] + 0.04 * r['mid'][..., None]), k * 0.88, 0.0)
    for q in (-1.45, -0.35, 0.95, 2.0):
        P.shade(1 - 0.17 * k * np.exp(-((off - q + 0.22 * r['mid']) / 0.17) ** 2) * (0.7 + 0.3 * np.clip(r['spots'], -1, 1)))
    # walls: a foot of washed down earth, dark damp in the corner, straw and trodden mud in the yards
    plan = np.zeros(x.shape, bool)
    from scipy.ndimage import map_coordinates, distance_transform_edt, gaussian_filter, binary_fill_holes
    for bd in built:
        m, o, res, at, yaw = bd['plan']
        if bd['name'] == 'karez':
            continue
        W = turn(yaw)
        lx = (x - at[0]) * W[0, 0] + (z - at[2]) * W[2, 0]
        lz = (x - at[0]) * W[0, 2] + (z - at[2]) * W[2, 2]
        c = np.stack([(lx - o[0]) / res, (lz - o[1]) / res])
        inside = (c[0] >= 0) & (c[1] >= 0) & (c[0] <= m.shape[0] - 1) & (c[1] <= m.shape[1] - 1)
        plan |= inside & (map_coordinates(m.astype(np.float32), c, order=1, mode='constant') > 0.5)
        if bd['name'] not in ('garden', 'fields', 'bridge', 'watch', 'stair', 'shops_n', 'shops_s'):
            rx, rz = (m.shape[0] * res / 2 - 1.8), (m.shape[1] * res / 2 - 1.8)
            q = smooth(1.2, -0.8, np.maximum(np.abs(lx) - rx, np.abs(lz) - rz) + 0.4 * r['mid'])
            P.mix(np.array((0.645, 0.555, 0.440)) * (1 + 0.05 * r['small'][..., None] + 0.05 * r['mid'][..., None]), q * 0.82, 0.0)
            straw = smooth(0.9, 1.9, r['spots']) * q
            P.mix(np.array((0.70, 0.60, 0.38)), straw * 0.35, 0.35)
    dist = distance_transform_edt(~plan) * P.px
    P.mix(np.array((0.600, 0.510, 0.395)), smooth(1.5, 0.1, dist + 0.3 * r['mid']) * 0.6, 0.0)
    P.shade(1 - 0.30 * smooth(0.55, 0.0, dist))
    weeds = smooth(0.9, 0.2, dist) * smooth(0.5, 1.4, r['spots'] + r['mid'] * 0.4)
    P.mix(np.array((0.42, 0.42, 0.24)), weeds * 0.5, 0.8)
    # where shells fell
    for cx, cz, cr, _ in CRATERS:
        q = np.hypot(x - cx, z - cz) / cr
        a = np.arctan2(z - cz, x - cx)
        rays = 0.5 + 0.5 * np.sin(a * 11 + 3 * r['mid'])
        P.mix(np.array((0.47, 0.39, 0.30)), smooth(1.5, 0.8, q + 0.15 * r['mid']) * 0.75, 0.0)
        P.shade(1 - 0.52 * smooth(0.95, 0.2, q + 0.12 * r['small']) - 0.20 * smooth(2.4, 1.0, q + 0.4 * rays) * smooth(0.9, 1.1, q))
    # steep earth: bare and cut by rain
    P.shade(1 - 0.10 * smooth(0.35, 0.9, slope) * (1 + r['small'] * 0.4))
    P.rgb = np.clip(P.rgb, 0.04, 0.92)
    return P, dist


def plots(dist_at, rng, n=9):
    """Kitchen gardens beside the houses: where there is room for a few beds of greens (x, z, w, d)."""
    out = []
    for _ in range(9000):
        x, z = rng.uniform(-78, 78), rng.uniform(-52, 74)
        w, d = rng.uniform(4.5, 7.5), rng.uniform(3.6, 5.6)
        if len(out) >= n or abs(z - stream(x)) < 20 or any(np.hypot(x - q[0], z - q[1]) < 19 for q in out):
            continue
        pts = [(x + u * w / 2, z + v * d / 2) for u in (-1, 0, 1) for v in (-1, 0, 1)]
        if min(dist_at(*p) for p in pts) > 0.9 and min(on_way(*p) for p in pts) > 1.0 and min(dist_at(*p) for p in pts) < 5 and np.ptp([float(ground(*p)) for p in pts]) < 0.35:
            out.append((x, z, w, d))
    return out


def green_spots(P, dist, trees, beds):
    """Grass in the shade of the trees, the beds of the kitchen gardens."""
    r = P.r
    away = smooth(0.2, 0.7, dist)
    for kind, tx, tz, _, s in trees:
        if kind == 'dead' or max(abs(tx), abs(tz)) > HALF - 1:
            continue
        R = dict(chinar=5.5, poplar=1.9).get(kind, 2.9) * s
        i0, i1, j0, j1 = [int(np.clip((v + HALF) / P.px, 0, P.size)) for v in (tz - R - 2, tz + R + 2, tx - R - 2, tx + R + 2)]
        e = (slice(i0, i1), slice(j0, j1))
        k = smooth(R + 0.9, R - 1.0, np.hypot(P.x[e] - tx, P.z[e] - tz) + 0.9 * r['mid'][e]) * away[e] * 0.62
        P.rgb[e] = P.rgb[e] * (1 - k[..., None]) + np.array((0.350, 0.400, 0.180), np.float32) * (1 + 0.10 * r['small'][e][..., None]) * k[..., None]
        P.grass[e] = np.maximum(P.grass[e], k)
    for x, z, w, d in beds:
        q = np.maximum(np.abs(P.x - x) - w / 2, np.abs(P.z - z) - d / 2)
        k = smooth(0.25, 0.0, q + 0.15 * r['mid'])
        rows = np.sin((P.z - z) * 2 * np.pi / 0.7)
        P.mix(np.array((0.36, 0.28, 0.19)) * (1 + 0.14 * rows[..., None]), k * 0.95, 0.1)
        P.mix(np.array((0.25, 0.36, 0.13)), k * smooth(-0.2, 0.7, rows) * 0.85, 0.6)
        P.shade(1 - 0.18 * smooth(0.35, 0.1, np.abs(q - 0.2)))


FIELDS = [(-55, -31, -79, -73.5, 'plough'), (-29, -17, -90, -74.5, 'wheat'), (-15, -9, -90, -75, 'wheat'), (-4, 13, -90, -80, 'wheat'), (36, 53, -91, -75, 'clover'), (-92, -58, -90, -78, 'wheat'), (58, 92, -92, -74, 'plough'), (72, 94, -28, -8, 'clover') if False else (-96, -80, -30, -44, 'clover')]
ORCHARDS = [(-71, -25, 55, 77), (56, 92, -72, -92), (-94, -76, 0, 34)]


def grow(g, dist_at, rng, fresh_at=lambda x, z: 0.0, beds=()):
    """Where everything that grows stands: trees (kind, x, z, yaw, size) and the grass."""
    trees = []

    def tree(kind, x, z, s=1.0):
        trees.append((kind, float(x), float(z), float(rng.uniform(0, 360)), float(s * rng.uniform(0.88, 1.12))))
    tree('chinar', -13.5, 4.5, 1.0)
    for x, z in ((-52, 25), (-40.5, 27.5), (-58, 13)):
        tree('mulberry', x, z)
    for x in np.arange(-96, 97, 4.3):           # poplars along the stream
        side = 1 if int(abs(x) * 7) % 5 else -1
        zc = stream(x) + side * (8.3 + rng.uniform(-0.5, 0.7))
        if abs(x + 6) < 5 or abs(x - KAREZ['x']) < 4 or 12 < x < 20:
            continue
        tree('poplar', x + rng.uniform(-0.6, 0.6), zc, rng.uniform(0.8, 1.1))
    for (x0, x1, z0, z1), kind, step in zip(ORCHARDS, ('apricot', 'almond', 'apricot'), (6.2, 6.4, 6.0)):
        z0, z1 = min(z0, z1), max(z0, z1)
        for i, x in enumerate(np.arange(x0 + 3, x1 - 1.5, step)):
            for z in np.arange(z0 + 3 + (i % 2) * step / 2, z1 - 1.5, step):
                if rng.random() < 0.86 and np.hypot(x + 48, z - 66) > 3:
                    tree(kind if rng.random() < 0.8 else 'mulberry', x + rng.uniform(-.6, .6), z + rng.uniform(-.6, .6), 0.9)
    for x, z, k in ((14, 45, 'mulberry'), (-37, 47, 'mulberry'), (38, 33, 'dead'), (20, -27.5, 'mulberry'), (-32, -27, 'mulberry'), (35, -29, 'dead'), (-68, -20, 'mulberry'), (66, -40, 'mulberry'), (-62, -28, 'dead'), (13, -88, 'mulberry'), (83, 40, 'dead'),
                    (44, 46, 'almond'), (52, 77, 'dead'), (-20, 72, 'mulberry'), (-8, 68, 'almond'), (10, 72, 'mulberry'), (92, -20, 'mulberry'), (92, 6, 'almond'), (31, 62, 'almond'), (-93, 62, 'mulberry'), (-92, 80, 'almond'), (-5, 86, 'mulberry'), (28, 84, 'dead'), (86, 84, 'almond'), (41, 14.5, 'almond')):
        tree(k, x, z)
    # out in the country, beyond the edge
    for _ in range(120):
        a, q = rng.uniform(0, 2 * np.pi), rng.uniform(106, 230)
        x, z = q * np.cos(a), q * np.sin(a)
        if max(abs(x), abs(z)) < 103:
            continue
        near = abs(z - stream(x)) < 26
        if near or rng.random() < 0.12:
            tree('poplar' if rng.random() < 0.6 and near else 'mulberry', x, z, 1.0)
    grass = {}

    def tuft(cell, w, h, planes, x, z, s, sway=0.5, shade=0.62):
        k = (int(np.floor(x / 24)), int(np.floor(z / 24)))
        m = grass.setdefault(k, plants.Mesh())
        plants.tuft(cell, w, h, planes, rng, m, (x, float(g.y(x, z)), z), rng.uniform(0, np.pi), s, tilt=rng.uniform(-0.15, 0.15), sway=sway, shade=shade)
    for (x0, x1, z0, z1, kind) in FIELDS:
        if kind == 'wheat':
            for z in np.arange(min(z0, z1) + 0.5, max(z0, z1) - 0.3, 0.85):
                for x in np.arange(x0 + 1.1, x1 - 0.9, 2.15):
                    k = (int(np.floor(x / 24)), int(np.floor(z / 24)))
                    plants.tuft('wheat', 2.45, 0.98, 1, rng, grass.setdefault(k, plants.Mesh()), (x + rng.uniform(-.2, .2), float(g.y(x, z)) - 0.05, z), rng.uniform(-0.12, 0.12), rng.uniform(0.9, 1.08), sway=0.5, shade=0.5)
        elif kind == 'clover':
            for _ in range(int(abs((x1 - x0) * (z1 - z0)) * 0.9)):
                tuft('green', 0.8, 0.42, 2, rng.uniform(x0, x1), rng.uniform(min(z0, z1), max(z0, z1)), rng.uniform(0.7, 1.1))
    for (x0, z0, w, d) in beds:                    # greens in rows
        for z in np.arange(z0 - d / 2 + 0.35, z0 + d / 2 - 0.1, 0.7):
            for x in np.arange(x0 - w / 2 + 0.3, x0 + w / 2 - 0.1, 0.55):
                tuft('green' if rng.random() < 0.8 else 'shrub', 0.62, 0.42, 2, x + rng.uniform(-.1, .1), z, rng.uniform(0.7, 1.1))
    n = 0
    while n < 3400:                                # spring grass where the ground is green
        x, z = rng.uniform(-PLAY - 4, PLAY + 4, 2)
        n += 1
        if dist_at(x, z) < 0.3 or on_way(x, z) < 0.25 or rng.random() > fresh_at(x, z) * 1.15:
            continue
        f = rng.random()
        tuft('green' if f < 0.80 else 'dry' if f < 0.92 else 'shrub', 0.80, 0.34, 2, x, z, rng.uniform(0.65, 1.25))
    g1 = np.arange(-104, 104.1, 1.0)
    GX, GZ = np.meshgrid(g1, g1, indexing='ij')
    SPOT = L.n2(GX, GZ, 2.4, 'patches', 3) + 0.5 * L.n2(GX, GZ, 2.1, seed=4)
    n = 0
    while n < 5200:
        x, z = rng.uniform(-PLAY - 4, PLAY + 4, 2)
        if dist_at(x, z) < 0.35 or on_way(x, z) < 0.3:
            n += 0.2
            continue
        d = abs(z - stream(x))
        if 4.0 < d < 15 and rng.random() < 0.95:
            for _ in range(2):
                xx = x + rng.uniform(-.8, .8)
                zz = z + rng.uniform(-.8, .8)
                if on_way(xx, zz) > 0.2:
                    tuft('green' if rng.random() < 0.75 else 'shrub' if rng.random() < 0.25 else 'dry', 0.95, 0.5, 2, xx, zz, rng.uniform(0.7, 1.35))
            n += 0.6
        elif d >= 15:
            spots = SPOT[int(round(x + 104)), int(round(z + 104))]
            by_wall = dist_at(x, z) < 1.1
            if spots > 0.35 or (by_wall and rng.random() < 0.6) or rng.random() < 0.06:
                kind = 'sage' if rng.random() < 0.16 else 'dry' if rng.random() < 0.58 else 'green'
                w, h = dict(sage=(1.1, 0.62), dry=(0.85, 0.46), green=(0.8, 0.40))[kind]
                tuft(kind, w, h, 2, x, z, rng.uniform(0.6, 1.25))
            n += 1
    for _ in range(900):                          # reeds and bushes at the water's edge
        x = rng.uniform(-PLAY - 6, PLAY + 6)
        z = stream(x) + rng.choice([-1, 1]) * rng.uniform(3.2, 5.2)
        if abs(x + 6) > 3.2 and abs(x - KAREZ['x']) > 2:
            tuft('green' if rng.random() < 0.8 else 'shrub', 0.9, 0.75 if rng.random() < 0.5 else 0.5, 2, x, z, rng.uniform(0.7, 1.4), sway=0.8)
    return trees, grass


def on_way(x, z):
    """Metres beside the nearest way (from a picture of them made once)."""
    global WAYS
    if WAYS is None:
        g = np.arange(-HALF, HALF + 0.1, 0.5)
        X, Z = np.meshgrid(g, g, indexing='ij')
        WAYS = way_field(X, Z)
    i, j = int(round((min(HALF, max(-HALF, x)) + HALF) * 2)), int(round((min(HALF, max(-HALF, z)) + HALF) * 2))
    return WAYS[i, j]


WAYS = None


def way_field(x, z):
    best = np.full(x.shape, 99.0)
    for pts, w in PATHS + [(ROAD, 5.6)]:
        for a, b in zip(pts[:-1], pts[1:]):
            dx, dz = b[0] - a[0], b[1] - a[1]
            t = np.clip(((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz), 0, 1)
            best = np.minimum(best, np.hypot(x - a[0] - t * dx, z - a[1] - t * dz) - w / 2)
    return best


def poles():
    """The power line along the road: crooked poles, sagging wires; and a few of the village's own."""
    from kit import box_mesh, _rz
    out, wires = [], []
    pts = [(x, float(np.interp(x, [p[0] for p in ROAD], [p[1] for p in ROAD])) + 4.2) for x in np.arange(-104, 105, 26)]
    lines = [pts, [(-4, pts[4][1]), (-11.0, -9.6), (-18.6, 9.5), (-17.5, 41)]]
    rng = np.random.default_rng(8)
    for line in lines:
        tops = []
        for x, z in line:
            y = float(ground(x, z))
            lean = rng.normal(0, 1.6)
            R = turn(rng.uniform(-8, 8)) @ _rz(lean)
            for c, s in (((0, 3.4, 0), (0.19, 7.6, 0.19)), ((0, 6.7, 0), (1.5, 0.11, 0.11)), ((-0.6, 6.85, 0), (0.07, 0.2, 0.07)), ((0.6, 6.85, 0), (0.07, 0.2, 0.07))):
                b = box_mesh(s)
                p = (R @ (b['p'] + np.array(c)).T).T + (x, y, z)
                out.append(dict(p=p.astype(np.float32), n=(R @ b['n'].T).T.astype(np.float32), uv=b['uv'], c=np.tile(np.array([[0, 0, 1, 0.]], np.float32), (len(p), 1)), f=b['f'], m=np.full(len(b['f']), M['Wood']), collide=s[1] > 3))
            tops.append([R @ np.array((q, 6.95, 0)) + (x, y, z) for q in (-0.6, 0.6)])
        for a, b in zip(tops[:-1], tops[1:]):
            for p0, p1 in zip(a, b):
                t = np.linspace(0, 1, 9)[:, None]
                q = p0 * (1 - t) + p1 * t
                q[:, 1] -= 1.1 * 4 * t[:, 0] * (1 - t[:, 0])
                wires.append(q)
    p, f = [], []
    for q in wires:
        b = len(p)
        for v in q:
            p += [v + (0, 0.018, 0), v - (0, 0.018, 0)]
        for i in range(len(q) - 1):
            k = b + 2 * i
            f += [(k, k + 2, k + 1), (k + 1, k + 2, k + 3), (k, k + 1, k + 2), (k + 1, k + 3, k + 2)]
    p = np.array(p, np.float32)
    out.append(dict(p=p, n=np.tile(np.array([[0, 1, 0]], np.float32), (len(p), 1)), uv=np.zeros((len(p), 2), np.float32), c=np.tile(np.array([[0, 0, 1, 0]], np.float32), (len(p), 1)), f=np.array(f), m=np.full(len(f), M['Iron']), collide=False))
    return out


def washing():
    """Clothes on lines in the yards: where one is seen only by the feet."""
    out = []
    rng = np.random.default_rng(21)
    for (x0, z0), (x1, z1) in WASHING:
        a, b = np.array([x0, float(ground(x0, z0)) + 2.0, z0]), np.array([x1, float(ground(x1, z1)) + 2.0, z1])
        n = np.hypot(x1 - x0, z1 - z0)
        d = (b - a) / n
        u = 0.4
        while u < n - 1.0:
            w, h = rng.uniform(0.7, 1.5), rng.uniform(0.8, 1.45)
            out.append(cloth_sheet(a + d * u, d, w, h, rng))
            u += w + rng.uniform(0.08, 0.7)
        y = lambda t: -0.10 * np.sin(np.pi * t)
        t = np.linspace(0, 1, 7)
        q = np.stack([a + (b - a) * v + (0, y(v), 0) for v in t])
        p = np.concatenate([q + (0, .012, 0), q - (0, .012, 0)])
        k = np.arange(6)
        f = np.concatenate([np.stack([k, k + 1, k + 7], 1), np.stack([k + 1, k + 8, k + 7], 1), np.stack([k, k + 7, k + 1], 1), np.stack([k + 1, k + 7, k + 8], 1)])
        out.append(dict(p=p.astype(np.float32), n=np.tile(np.array([[0, 1, 0]], np.float32), (14, 1)), uv=np.zeros((14, 2), np.float32), c=np.tile(np.array([[0, 0, 1, 0]], np.float32), (14, 1)), f=f, m=np.full(len(f), M['Iron']), collide=False))
    return out


def cloth_sheet(at, along, w, h, rng, cell=None, mat='Cloth', belly=0.10):
    """A hanging cloth, both sides, a little wavy; its picture one of the sixteen on the sheet of cloths."""
    from houses import CLOTHS
    cell = int(rng.integers(0, CLOTHS)) if cell is None else cell
    nx, ny = 5, 3
    side = np.cross(along, (0, 1, 0))
    p, uv, nn = [], [], []
    ph = rng.uniform(0, 6)
    for j in range(ny + 1):
        for i in range(nx + 1):
            a, b = i / nx, j / ny
            o = belly * np.sin(a * 7 + ph) * b
            p.append(np.array(at) + np.array(along) * w * a - np.array((0, h * b, 0)) + side * o)
            s = belly * 7 / w * np.cos(a * 7 + ph) * b
            nn.append(side - np.array(along) * s)
            uv.append(((cell % 4 + 0.03 + 0.94 * a) / 4, 1 - (cell // 4 + 0.03 + 0.94 * b) / 4) if mat == 'Cloth' else (b, a))
    f = []
    for j in range(ny):
        for i in range(nx):
            k = j * (nx + 1) + i
            f += [(k, k + 1, k + nx + 1), (k + 1, k + nx + 2, k + nx + 1)]
    f, p, nn = np.array(f), np.array(p), np.array(nn)
    nn /= np.linalg.norm(nn, axis=1, keepdims=True)
    t = p[f]
    if (np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) @ side).mean() < 0:
        f = f[:, ::-1]
    n = len(p)
    return dict(p=np.concatenate([p, p]).astype(np.float32), n=np.concatenate([nn, -nn]).astype(np.float32), uv=np.array(uv * 2, np.float32), c=np.tile(np.array([[0, 0, 1, 0]], np.float32), (2 * n, 1)),
                f=np.concatenate([f, f[:, ::-1] + n]), m=np.full(2 * len(f), M[mat]), collide=False)


def hangings():
    """Carpets and bright cloth hung out before the shops and over walls."""
    out = []
    rng = np.random.default_rng(31)
    for x, z, dx, dz, w, h, y, mat in HANGINGS:
        d = np.array([dx, 0, dz], float)
        out.append(cloth_sheet((x, float(ground(x, z)) + y, z), d / np.linalg.norm(d), w, h, rng, mat=mat, belly=0.03))
    return out


WASHING = [((-14, 25.2), (-7.5, 24.8)), ((8, 26.2), (15.5, 26.4)), ((-1.5, -15.2), (6, -15.0)), ((-28, 48.4), (-20, 48.2)), ((-37.0, 11.0), (-30.5, 6.0)), ((20, -79.0), (27, -78.6)), ((28.4, 21.0), (34, 20.2))]
HANGINGS = [(-6.2, 10.9, 1, 0, 1.6, 2.1, 2.5, 'Carpet'), (0.6, 10.9, 1, 0, 1.5, 2.0, 2.5, 'Cloth'), (7.5, 10.9, 1, 0, 1.6, 2.1, 2.5, 'Carpet'), (11.0, 10.9, 1, 0, 1.4, 1.7, 2.5, 'Cloth'), (-2.6, 3.05, 1, 0, 1.6, 2.0, 2.5, 'Cloth'), (7.4, 3.05, 1, 0, 1.6, 2.1, 2.5, 'Carpet'), (11.2, 3.05, 1, 0, 1.3, 1.8, 2.5, 'Cloth'),
            (-17.6, 21.0, 1, 0, 1.7, 1.9, 2.55, 'Carpet'), (4.6, 23.0, 1, 0, 1.6, 1.7, 2.35, 'Cloth')]


def join(ms):
    at, P = 0, dict(p=[], n=[], uv=[], c=[], f=[], m=[])
    for m in ms:
        for k in ('p', 'n', 'uv', 'c', 'm'):
            P[k].append(m[k])
        P['f'].append(m['f'] + at)
        at += len(m['p'])
    return {k: np.concatenate(v) for k, v in P.items()}


VIEWS = [      # name, time of day, from, to (height None: a man's eyes there)
    ('great-fort', 0, (-20.5, None, -8.5), (-42, 4.0, 8)), ('fort-gate', 0, (-13, None, 14.5), (-27, 3.6, 18.5)), ('fort-court', 0, (-30, 2.4, 13), (-58, 3.5, 31)), ('fort-walls', 0, (-68.0, 8.0, 0.0), (-40, 1, 24)),
    ('bazaar', 0, (-11, None, 7.5), (14, 1.6, 6.0)), ('bazaar-roofs', 0, (15.5, 5.0, 15), (-20, 2, 8)), ('lane', 0, (-19.5, None, 19.6), (8, 1.6, 19.2)), ('houses', 0, (26, 9.5, 12), (2, 0, 33)),
    ('ruined-fort', 0, (36, None, -40), (56, 3.0, -14)), ('ruin-court', 0, (47, 2.3, -24), (58, 3, 2)), ('stream', 0, (-27, None, -52.5), (-4, -1.2, -58)), ('bridge', 0, (10, None, -52), (-7, -1.6, -58)), ('fields', 0, (-46, 3.2, -72), (4, -0.8, -82)),
    ('karez', 0, (-41.85, -1.8, -30), (-41.85, -2.0, -8)), ('watch-tower', 0, (47, None, 38), (64, 14, 63)), ('from-the-hill', 0, (58, 22.5, 56), (0, 0, 0)), ('road', 0, (-70, None, -36.5), (-20, 1.5, -34)), ('orchard', 0, (-19.5, 5.2, 84), (-48, 0.5, 66)),
    ('sunset-fort', 1, (-7.5, None, -9.5), (-34, 4.5, 6)), ('sunset-stream', 1, (18, None, -50), (-20, -0.6, -58)), ('night-bazaar', 2, (-11, None, 7.5), (14, 1.6, 6.0)), ('all', 0, (70, 62, -110), (-5, 0, 0)),
]
AMMO = [(-13, 9.5), (-47, 8.5), (56, -8), (15, -13), (-34, -13), (29, -72), (60, 57), (13, 44), (-84, 10), (84, 20), (-64, 58)]
BAGS = [(-17, -5.5, 160), (36, -1, 80), (-6.5, -42, 180), (-28, 44, 20), (52, 45, 215), (-72, -12, 60), (78, -36, 300), (10, -71, 0), (-50, -39, 170), (38, 41, 90)]


def build(workers=4):
    global LAND
    t = time.time()
    LAND, raise_site.levels = make_land()
    jobs = [('site', i) for i in range(len(SITES))] + [('extra', i) for i in range(len(EXTRA))] + [('karez', 0)]
    jobs.sort(key=lambda j: 0 if j[0] == 'karez' or j[1] < 2 else 1)
    # fresh processes, one thread each (numba's threads do not survive a fork)
    os.environ['NUMBA_NUM_THREADS'] = '1'
    with get_context('spawn').Pool(workers) as pool:
        built = pool.map(raise_site, jobs, chunksize=1)
    del os.environ['NUMBA_NUM_THREADS']
    print('buildings %.1f s' % (time.time() - t), {b['name']: len(b['near']['f']) for b in built}, flush=True)
    ter = LAND.mesh(0.07)
    print('land', len(ter['f']), '%.1f s' % (time.time() - t))
    P, dist = paint(LAND, built)
    idx = lambda x, z: (int(np.clip((z + HALF) / P.px, 0, P.size - 1)), int(np.clip((x + HALF) / P.px, 0, P.size - 1)))
    rng = np.random.default_rng(77)
    beds = plots(lambda x, z: dist[idx(x, z)], np.random.default_rng(12))
    trees, grass = grow(LAND, lambda x, z: dist[idx(x, z)], rng, lambda x, z: P.fresh[idx(x, z)], beds)
    green_spots(P, dist, trees, beds)
    print('kitchen gardens', [(round(b[0]), round(b[1])) for b in beds])
    print('painted and planted %.1f s, trees %d' % (time.time() - t, len(trees)))
    near = join([b['near'] for b in built] + [r for b in built for r in b['rubble']])
    far = join([b['far'] for b in built])
    trim = join([m for b in built for m in b['trims']] + poles() + washing() + hangings())
    solid = np.concatenate([np.full(len(m['f']), m['collide']) for b in built for m in b['trims']] + [np.full(len(m['f']), m['collide']) for m in poles() + washing() + hangings()])
    L.shade_corners([near, far, ter, trim], [near, trim, ter])
    # the ground's own shade goes into its picture's place in the mesh (UA/Terrain reads the light volume): kept in b
    print('shaded %.1f s: near %d, far %d, trim %d' % (time.time() - t, len(near['f']), len(far['f']), len(trim['f'])))
    return dict(built=built, near=near, far=far, trim=trim, solid=solid, ter=ter, paint=P, trees=trees, grass=grass)


def cut(m, cell, extra=None):
    """The mesh with every triangle that reaches over a border between two squares cut along it. The squares change between
    their near and their distant form one by one: a triangle that belonged to one square and stood in the next left a hole there."""
    V = {k: np.asarray(m[k]) for k in ('p', 'n', 'uv', 'c')}
    F, M, X = np.asarray(m['f']), np.asarray(m['m']), None if extra is None else np.asarray(extra)
    for ax in (0, 2):
        lines = np.arange(np.floor(V['p'][:, ax].min() / cell) + 1, np.ceil(V['p'][:, ax].max() / cell)) * cell
        for L in lines:
            d = V['p'][:, ax] - L
            d = np.where(np.abs(d) < 2e-3, 0.0, d)
            t = d[F]
            over = (t.min(1) < 0) & (t.max(1) > 0)
            if not over.any():
                continue
            T, t, mm = F[over], t[over], M[over]
            xx = None if X is None else X[over]
            # turned so that the first corner stands alone on its side (or on the line, the other two on its two sides)
            sg = np.sign(t)
            alone = np.where((sg == 0).any(1), np.argmax(sg == 0, 1), np.argmax(sg == -np.sign(sg.sum(1))[:, None], 1))
            r = (alone[:, None] + np.arange(3)) % 3
            T, t = np.take_along_axis(T, r, 1), np.take_along_axis(t, r, 1)
            on = t[:, 0] == 0
            pair = lambda i, j: np.sort(np.stack([T[:, i], T[:, j]], 1), 1)
            edges = np.concatenate([pair(1, 2)[on], pair(0, 1)[~on], pair(0, 2)[~on]])
            e, back = np.unique(edges, axis=0, return_inverse=True)
            back = back.reshape(-1)
            w = d[e[:, 0]] / (d[e[:, 0]] - d[e[:, 1]])
            n0 = len(V['p'])
            for k in V:
                q = V[k][e[:, 0]] * (1 - w)[:, None] + V[k][e[:, 1]] * w[:, None]
                V[k] = np.concatenate([V[k], q.astype(V[k].dtype)])
            V['p'][n0:, ax] = L
            a1, a2 = on.sum(), (~on).sum()
            i12, i01, i02 = n0 + back[:a1], n0 + back[a1:a1 + a2], n0 + back[a1 + a2:]
            P, Q = T[on], T[~on]
            new = [np.stack([P[:, 0], P[:, 1], i12], 1), np.stack([P[:, 0], i12, P[:, 2]], 1), np.stack([Q[:, 0], i01, i02], 1), np.stack([i01, Q[:, 1], Q[:, 2]], 1), np.stack([i01, Q[:, 2], i02], 1)]
            F = np.concatenate([F[~over]] + new)
            M = np.concatenate([M[~over], mm[on], mm[on], mm[~on], mm[~on], mm[~on]])
            if X is not None:
                X = np.concatenate([X[~over], xx[on], xx[on], xx[~on], xx[~on], xx[~on]])
    return dict(V, f=F, m=M), X


def stand(f, R, cell=24.0, layers=(('B', 'near', True),)):
    """The buildings into the map's file: near by and in the distance, and what hangs and stands on them (doors, beams,
    awnings): of those everything near by, and in the distance all that is big enough to be missed."""
    for tag, k, solid in layers:
        for (a, b), mt, m in pieces(R[k], cell):
            f.mesh(f'{tag}_{a}_{b}_{MATERIALS[mt]}', m, MATERIALS[mt], lod=0, group=f'{a}_{b}', collide=solid)
    for (a, b), mt, m in pieces(R['far'], cell):
        f.mesh(f'B1_{a}_{b}_{MATERIALS[mt]}', m, MATERIALS[mt], lod=1, group=f'{a}_{b}', collide=False)
    T = R['trim']
    # the size of each piece: its corners hang together
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    F, n = T['f'], len(T['p'])
    _, weld = np.unique(np.round(T['p'], 3), axis=0, return_inverse=True)
    weld = weld.reshape(-1)
    e = weld[np.concatenate([F[:, :2], F[:, 1:]])]
    _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)
    lab = lab[weld]
    k = lab.max() + 1
    lo, hi = np.full((k, 3), 1e9), np.full((k, 3), -1e9)
    np.minimum.at(lo, lab, T['p'])
    np.maximum.at(hi, lab, T['p'])
    size = np.sort(hi - lo, 1)
    big = (size[:, 2] > 0.9) & (size[:, 1] > 0.36)
    solid = R['solid'].astype(int)
    for (a, b), mt, m in pieces(T, cell, solid, whole=True):
        f.mesh(f'T_{a}_{b}_{mt}', m, MATERIALS[mt % 100], lod=0, group=f't{a}_{b}', collide=mt >= 100)
    q = big[lab[F[:, 0]]]
    for (a, b), mt, m in pieces(dict(T, f=F[q], m=T['m'][q]), cell, whole=True):
        f.mesh(f'T1_{a}_{b}_{mt}', m, MATERIALS[mt], lod=1, group=f't{a}_{b}', collide=False)


def pieces(m, cell, extra=None, whole=False):
    """A mesh cut into squares of the map and into its materials: (square, material) -> triangles. whole: nothing cut
    (for small things that are never seen without the rest of them)."""
    if not whole:
        m, extra = cut(m, cell, extra)
    mid = m['p'][m['f']].mean(1)
    k = np.floor(mid[:, [0, 2]] / cell).astype(int)
    key = (k[:, 0] + 50) * 100000 + (k[:, 1] + 50) * 1000 + m['m'] + (0 if extra is None else extra * 100)
    for u in np.unique(key):
        q = key == u
        yield (int(u // 100000 - 50), int(u // 1000 % 100 - 50)), int(u % 1000), {**{n: m[n] for n in ('p', 'n', 'uv', 'c')}, 'f': m['f'][q]}


def plant(f, trees, height, play):
    """Trees: a few of each kind, stood many times."""
    kinds = {}
    for kind, x, z, yaw, s in trees:
        v = int(abs(x * 13 + z * 7)) % (1 if kind in ('chinar', 'dead') else 3)
        name = f'{kind}_{v}'
        if name not in kinds:
            info = None
            for lod in (0, 1):
                ms, Ht, Rd = plants.tree(kind, v + 1, lod)
                for mat, m in ms:
                    f.mesh(f'{name}_{lod}_{mat}', m, mat, lod=lod, group=name, collide=False, model=name)
            kinds[name] = (Ht, Rd)
            f.info['models'].append(dict(name=name, size=[2 * Rd, Ht, 2 * Rd]))
        Ht, Rd = kinds[name]
        y = height(x, z)
        thick = dict(poplar=0.75, dead=0.0, palm=0.45, cypress=0.9).get(kind, 0.8)
        crown = [Ht * 0.6 * s, Rd * 1.3 * s, thick] if kind in ('poplar', 'cypress') else [Ht * 0.9 * s, Rd * 0.8 * s, thick] if kind == 'palm' else [Ht * 0.55 * s, min(Rd * 0.95, Ht * 0.42) * s, thick]
        f.info['places'].append(dict(model=name, at=[x, y - 0.05, z], yaw=yaw, scale=s, tree=True, crown=crown, trunk=[dict(chinar=0.75, poplar=0.22, mulberry=0.26, palm=0.24, cypress=0.45, orange=0.13).get(kind, 0.18) * s, (Ht * 0.8 if kind in ('poplar', 'palm', 'cypress') else Ht * 0.3) * s], far=max(abs(x), abs(z)) > play + 6))


def breaks(f, built):
    """The openings a blast breaks open."""
    for b in built:
        for kind, p, size, yaw in b['breaks']:
            f.info['points'].append(dict(kind=kind, at=[float(v) for v in p], yaw=float(yaw), size=size))


def write(R):
    f = MapFile()
    CELL = 24.0
    stand(f, R, CELL)
    ter = dict(R['ter'], m=np.zeros(len(R['ter']['f']), int))
    for (a, b), mt, m in pieces(ter, 32.0):
        f.mesh(f'Land_{a}_{b}', m, 'Land', lod=-1, cast=False)
    for nm, m, solid in country_().parts():
        f.mesh(nm, m, 'Country', lod=-1, collide=solid, cast=False)
    # the water
    xs = np.arange(-WATER_X, WATER_X + 1, 4.0)
    w = 5.0 + 0.5 * np.sin(xs / 9)
    p = np.concatenate([np.stack([xs, np.full_like(xs, WATER), stream(xs) - w], 1), np.stack([xs, np.full_like(xs, WATER), stream(xs) + w], 1)])
    n = len(xs)
    i = np.arange(n - 1)
    f.mesh('Water', dict(p=p.astype(np.float32), n=np.tile(np.array([[0, 1, 0]], np.float32), (2 * n, 1)), uv=(p[:, [0, 2]] / 4).astype(np.float32), c=None,
                         f=np.concatenate([np.stack([i, i + n, i + n + 1], 1), np.stack([i, i + n + 1, i + 1], 1)])), 'Water', lod=-1, collide=False, cast=False)
    for (a, b), m in R['grass'].items():
        f.mesh(f'Grass_{a}_{b}', m.out(), 'Leaves', lod=2, group=f'g{a}_{b}', collide=False, cast=False)
    plant(f, R['trees'], lambda x, z: float(lie(x, z)) if max(abs(x), abs(z)) > HALF else float(ground(x, z)), PLAY)
    # things
    rng = np.random.default_rng(5)
    for b in R['built']:
        for what, p, yaw, k in b['props']:
            what = dict(bucket='bucket', car='car').get(str(what), str(what))
            f.info['places'].append(dict(model=what, at=[float(v) for v in p], yaw=float(yaw), scale=float(k), tree=False, crown=[], trunk=[], far=False))
    for what, x, z, yaw, k in THINGS:
        f.info['places'].append(dict(model=what, at=[x, float(ground(x, z)) - (0.12 if 'boulder' in what else 0.0), z], yaw=yaw, scale=k, tree=False, crown=[], trunk=[], far=False))
    for _ in range(230):                         # stones and boulders of the banks and the hill
        if rng.random() < 0.6:
            x = rng.uniform(-PLAY, PLAY)
            z = stream(x) + rng.choice([-1, 1]) * rng.uniform(1.5, 6.5)
            k = rng.uniform(0.35, 0.8)
        else:
            a, q = rng.uniform(0, 6.283), rng.uniform(9, 30)
            x, z, k = 64 + q * np.cos(a), 63 + q * np.sin(a), rng.uniform(0.4, 1.1)
        if abs(x + 6) < 4 or max(abs(x), abs(z)) > PLAY + 3 or on_way(x, z) < 0.6 or abs(x - KAREZ['x']) < 2.5:
            continue
        f.info['places'].append(dict(model=str(rng.choice(['boulder_a', 'boulder_b', 'boulder_c'], p=[.4, .2, .4])), at=[float(x), float(ground(x, z)) - 0.18 * k, float(z)], yaw=float(rng.uniform(0, 360)), scale=float(k), tree=False, crown=[], trunk=[], far=False))
    eye = lambda q, h: [float(q[0]), float(ground(q[0], q[2])) + h if q[1] is None else float(q[1]), float(q[2])]
    for name, t, a, b in VIEWS:
        f.info['views'].append(dict(name='village-' + name, time=t, eye=eye(a, 1.7), to=eye(b, 1.2)))
    pt = lambda kind, x, z, yaw=0.0, y=None: f.info['points'].append(dict(kind=kind, at=[float(x), float(ground(x, z)) if y is None else float(y), float(z)], yaw=float(yaw)))
    for x, z in AMMO:
        pt('ammo', x, z, (x * 37) % 360)
    for x, z, yaw in BAGS:
        pt('bags', x, z, yaw)
    for x, z, h in LAMPS:
        pt('lamp', x, z, 0, float(ground(x, z)) + h)
    breaks(f, R['built'])
    f.info['size'] = [HALF, PLAY]
    f.save(os.path.join(OUT, 'Village.bytes'))
    country_().join(R['paint'], 10.0)
    R['paint'].save(os.path.join(OUT, 'textures', 'Village_ground'))
    country_().save(os.path.join(OUT, 'textures', 'Village_country'))
    print('file %.2f MB, meshes %d, places %d' % (os.path.getsize(os.path.join(OUT, 'Village.bytes')) / 1e6, len(f.info['meshes']), len(f.info['places'])))


LAMPS = [(-5, 11.6, 2.45), (2, 11.6, 2.45), (9, 11.6, 2.45), (15, 11.6, 2.45), (-1, 2.4, 2.45), (9.5, 2.4, 2.45), (-24.4, 13.5, 3.0), (-24.4, 22.5, 3.0), (-9.5, 21.0, 2.6), (13, 23.2, 2.4), (-46, 27.9, 2.3), (-36.5, 27.9, 2.3), (-55, 27.9, 2.3), (-15.2, -3.3, 2.3), (3, -12.2, 2.6), (24, -75.7, 2.3)]
THINGS = [('car', 21, 9.6, 78, 1.0), ('cart', -9, 12.0, 200, 1.0), ('car', -38, -37.5, 82, 1.0), ('cart', 36, 12, 40, 1.0), ('barrel', -19.8, 8.0, 0, 1), ('barrel', -19.2, 8.6, 40, 1), ('barrel', 23.5, -6.4, 0, 1), ('tyre', 23.8, 9.0, 0, 1), ('crate_b', 34.4, 8.8, 20, 1), ('crate_b', -27.5, -5.8, 70, 1),
          ('barrier', 29.5, -36.5, 12, 1.1), ('barrier', 32.0, -39.4, 170, 1.1), ('barrier', -56, -33.4, 5, 1.1), ('barrier', -53.5, -37.0, 185, 1.1), ('stove', 28.3, -33.6, 0, 1), ('jerrycan', 27.6, -34.0, 30, 1), ('sack', -11.6, 10.9, 0, 1), ('sack', -11.1, 10.6, 90, 1), ('sack_b', -11.4, 10.2, 40, 1),
          ('trunk', 6, -73.2, 20, 1.2), ('trunk', 44, 30, 100, 1.4), ('trunk', -80, -25, 60, 1.3), ('boulder_b', 70, 45, 0, 1.6), ('boulder_b', 49, 66, 130, 1.5), ('boulder_a', 47, 63, 40, 1.6), ('boulder_b', 81, 55, 220, 1.7), ('boulder_b', -88, 70, 20, 1.7), ('boulder_b', 90, -55, 90, 1.5),
          ('charpoy', -15.6, 9.0, 60, 1), ('charpoy', -11.0, 1.0, 130, 1), ('table', -13.2, 0.4, 20, 1), ('brass', -13.2, 0.4, 0, 1)]


if __name__ == '__main__':
    R = build()
    write(R)
    if 'look' in sys.argv:
        import pickle
        k = {n: R[n] for n in ('near', 'far', 'trim', 'ter', 'trees')}
        k['grass'] = {a: m.out() for a, m in R['grass'].items()}
        pickle.dump(k, open(sys.argv[sys.argv.index('look') + 1], 'wb'))
