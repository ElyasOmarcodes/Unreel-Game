"""
The country round the HILL VILLAGE: limestone mountains with maquis and pine woods, olive groves on their feet, white
hamlets, and in the south a bay of the sea with a lighthouse on its cape. The village and the ground up to EDGE metres are built
by Assets/Editor/HillVillage*.cs; raw() here is RawHeight there (they must stay the same), so that the two meet.
Run: python3 aegean.py      writes Models/Maps/Hill.bytes and Hill_country*.jpg
"""
import os
import numpy as np
import country
import land as L
import village as V
from andalus import Skin
from kit import MATERIALS, smooth, turn
from mapfile import MapFile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '../../Models/Maps')
EDGE, SEA = 170.0, -21.0                              # HillVillageBuilder.Size / 2; the water


def raw(x, z):
    """HillVillageBuilder.RawHeight: the land before the village was cut into it."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    g = lambda cx, cz, s: np.exp(-((x - cx) ** 2 + (z - cz) ** 2) / (2 * s * s))
    h = .07 * z + 1.8 * np.sin(x / 29 + .5) * np.cos(z / 23) + .9 * np.sin((x - z) / 17)
    h = h + 20 * g(10, 170, 60) + 6 * g(-156, 40, 40) + 9 * g(142, 80, 34) - 3.5 * g(30, -136, 44)
    e = np.maximum(np.abs(x), np.abs(z))
    south = smooth(-70, -130, z) * smooth(135, 85, np.abs(x - 5))
    return h + smooth(120, 210, e) * (14 + 5 * np.sin(x / 21 + z / 27)) * (1 - south)


def shore(x):
    """Where the land ends in the south: a bay between two capes."""
    return -196 - 9 * np.sin(x / 47 + 1) - 5 * np.sin(x / 19) - 250 * smooth(230, 420, np.abs(x - 20))


def bay(x, z):
    far = z + 46 * np.sin(x / 71 + .6) + 26 * np.sin(x / 29) + 14 * np.sin(x / 13 + 2)       # the other shore, as ragged as this one
    return smooth(0, -34, z - shore(x)) * smooth(-880, -740, far) * smooth(640, 560, np.abs(x - 20))


def natural(x, z):
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    # (the plain slopes only as far as the map itself goes)
    y = raw(np.clip(x, -230, 230), np.clip(z, -200, 230))
    k = bay(x, z)
    return y * (1 - k) + (SEA - 11) * k


COUNTRY = None


def country_():
    global COUNTRY
    COUNTRY = COUNTRY or country.get('Hill', natural, EDGE, keep=lambda x, z: np.maximum(bay(x, z), smooth(60, 20, z - shore(x)) * smooth(-420, -300, z) * smooth(260, 200, np.abs(x - 20))))
    return COUNTRY


def lie(x, z):
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    out = np.maximum(np.abs(x), np.abs(z)) > EDGE
    return np.where(out, country_().y(x, z), raw(x, z))


def house(sk, x, z, w, d, h, yaw, rng, wall):
    """A white house with a hipped or a flat roof, its windows dark (seen from afar)."""
    y = float(lie(x, z))
    sk.box((x, y + h / 2 - 1.5, z), (w, h + 3, d), wall, yaw)
    Q = turn(yaw)
    at = lambda u, v, t: Q @ np.array((u, v, t)) + (x, y, z)
    if rng.random() < .6:
        o, k = .4, min(w, d) / 2 * .45
        c = [at(a * (w / 2 + o), h, b * (d / 2 + o)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        e = max(0, (w - d) / 2), max(0, (d - w) / 2)
        p, q = at(-e[0], h + k, -e[1]), at(e[0], h + k, e[1])
        for f in ([(c[0], c[1], q, p), (c[2], c[3], p, q), (c[1], c[2], q), (c[3], c[0], p)] if e[0] >= e[1] else [(c[1], c[2], q, p), (c[3], c[0], p, q), (c[0], c[1], p), (c[2], c[3], q)]):
            n = np.cross(f[1] - f[0], f[2] - f[0])
            sk.face(list(f), n / np.linalg.norm(n) * (1 if n[1] > 0 else -1), [(v[0] * .5, v[2] * .5) for v in f], 'RoofTiles', (0, float(rng.uniform(0, .25)), 1, 0))
    else:
        for a, b, s, t in ((0, -1, w, .3), (0, 1, w, .3), (-1, 0, .3, d), (1, 0, .3, d)):
            sk.box(at(a * (w / 2 - .15), h + .25, b * (d / 2 - .15)), (s, .5, t), wall, yaw)
    for u in (-w * .22, w * .22):
        for v in ((h - 2.0,) if h < 5 else (h - 2.0, h - 4.8)):
            for t in (-1, 1):
                sk.face([at(u + a * .45, v + b * 1.1, t * (d / 2 + .03)) for a, b in ((-1, 0), (1, 0), (1, 1), (-1, 1))], Q @ np.array((0, 0, t)), [(0, 0), (.1, 0), (.1, .1), (0, .1)], 'DoorBlue', (0, .6, .7, 0))


def lighthouse(sk, x, z):
    y = float(lie(x, z)) - 1
    sk.box((x, y + 2.6, z), (13, 5.2, 9), 'Lime', 20)
    sk.lathe(x + 7, z, [(3.4, y), (2.5, y + 17), (3.2, y + 17.2), (3.2, y + 18.0), (1.7, y + 18.0)], 14, 'Lime')
    sk.lathe(x + 7, z, [(1.6, y + 18.0), (1.6, y + 20.6)], 10, 'Iron')
    sk.lathe(x + 7, z, [(2.0, y + 20.6), (0.05, y + 22.2)], 10, 'Almagra')


def write():
    f = MapFile()
    C = country_()
    rng = np.random.default_rng(8)
    sk = Skin()
    slope = lambda x, z: float(np.hypot(lie(x + 3, z) - lie(x - 3, z), lie(x, z + 3) - lie(x, z - 3)) / 6)
    n = 0
    for cx, cz, many, r in ((-250, -150, 30, 34), (262, -165, 34, 36), (-300, 90, 22, 28), (310, 70, 20, 28), (-60, 330, 24, 30), (190, 300, 16, 24), (-420, -330, 26, 34), (455, -330, 22, 34)):
        for _ in range(many * 4):
            a, q = rng.uniform(0, 2 * np.pi), r * np.sqrt(rng.random())
            x, z = cx + q * np.cos(a) * 1.3, cz + q * np.sin(a)
            if many <= 0 or lie(x, z) < SEA + 3 or slope(x, z) > .42:
                continue
            house(sk, x, z, rng.uniform(6, 10), rng.uniform(6, 9), float(rng.choice([3.4, 6.0, 6.0, 8.8])), rng.uniform(-16, 16), rng, ('Lime', 'Lime', 'Plaster', 'PlasterOchre')[int(rng.integers(0, 4))])
            many -= 1
            n += 1
    capes = [(x, float(shore(x)) + 26) for x in np.arange(-420, -260, 8.0)]
    lx, lz = max(capes, key=lambda p: float(lie(*p)) - .02 * abs(p[0] + 330))
    lighthouse(sk, lx, lz)
    m = sk.out()
    for mt in np.unique(m['m']):
        f.mesh(f'Far_{MATERIALS[mt]}', dict(m, f=m['f'][m['m'] == mt]), MATERIALS[mt], lod=-1, collide=False, cast=False)
    land = 0
    for nm, c, solid in C.parts():
        f.mesh(nm, c, 'Country', lod=-1, collide=False, cast=False)
        land += len(c['f'])
    q = np.array([(-820, SEA, -1000), (860, SEA, -1000), (860, SEA, -172), (-820, SEA, -172)], np.float32)
    f.mesh('Sea', dict(p=q, n=np.tile(np.array([[0, 1, 0]], np.float32), (4, 1)), uv=q[:, [0, 2]] / 4, c=None, f=np.array([(0, 2, 1), (0, 3, 2)])), 'Water', lod=-1, collide=False, cast=False)
    # groves on the feet of the mountains and cypresses by the hamlets
    trees = []
    for _ in range(9000):
        if len(trees) >= 330:
            break
        a, d = rng.uniform(0, 2 * np.pi), rng.uniform(176, 400)
        x, z = np.sin(a) * d, np.cos(a) * d
        if max(abs(x), abs(z)) < EDGE + 4 or lie(x, z) < SEA + 2.5 or slope(x, z) > .5:
            continue
        trees.append((('mulberry', 'cypress', 'almond')[int(rng.choice(3, p=(.5, .3, .2)))], float(x), float(z), float(rng.uniform(0, 360)), float(rng.uniform(.75, 1.3))))
    V.plant(f, trees, lambda x, z: float(lie(x, z)), -1e6)
    f.info['size'] = [0.0, 0.0]
    f.save(os.path.join(OUT, 'Hill.bytes'))
    C.save(os.path.join(OUT, 'textures', 'Hill_country'))
    print('houses %d, light at (%.0f, %.0f), land %d, trees %d, file %.2f MB' % (n, lx, lz, land, len(trees), os.path.getsize(os.path.join(OUT, 'Hill.bytes')) / 1e6))


if __name__ == '__main__':
    write()
