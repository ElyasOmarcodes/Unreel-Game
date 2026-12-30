"""
The country round STEEL CITY: the harbour with its cranes and a ship in the south, the power station with its cooling
towers in the east, workers' blocks in the west, other works and their chimneys, pylons over the hills in the north.
Nobody gets there: it is seen over the walls and from the roofs. Run: python3 works.py    writes Models/Maps/Works.bytes
"""
import json
import os
import struct
import numpy as np
from scipy import ndimage
import andalus as A
import country
import land as L
import village as V
from kit import MATERIALS, M, turn, smooth
from mapfile import MapFile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '../../Models/Maps')
CX, CZ, BASE, SEA = 48.0, -22.0, -0.25, -4.2
HOLE = 112.0                                           # the country's fine part: a square of this half side round the town
X0, X1, Z0, Z1 = -100.0, 160.0, -118.0, 88.0           # the town's own ground (a little more)
TOWN = os.path.join(HERE, '../../Models/CityLord')
LIFT = 12.922                                          # CityLordBuilder.Lift


def slab():
    """The town's floor: how high it lies on every square metre of the hole (nan: no floor there)."""
    s = json.load(open(os.path.join(TOWN, 'scene.json')))
    ex = json.load(open(os.path.join(TOWN, 'extension.json')))
    n = int(2 * HOLE)
    ox, oz = CX - HOLE, CZ - HOLE
    top = np.full((n, n), -99.0)
    seen = {}

    def load(file):
        d = open(file, 'rb').read()
        v, subs, flags = struct.unpack('<III', d[4:16])
        at = 16 + 12 * v + sum(4 * w * v for b, w in ((1, 3), (2, 2), (4, 2), (8, 4), (16, 4)) if flags & b)
        out = []
        for _ in range(subs):
            c = struct.unpack('<I', d[at:at + 4])[0]
            out.append(np.frombuffer(d, '<u4', c, at + 4).reshape(-1, 3))
            at += 4 + 4 * c
        return np.frombuffer(d, '<f4', 3 * v, 16).reshape(-1, 3), out

    for o in s['objects']:
        if not o['path'].startswith('Map_v1') or o['path'].endswith('/Plane'):
            continue
        for c in o['components']:
            if c['type'] != 'MeshRenderer' or not c.get('mesh') or c.get('enabled') is False:
                continue
            file = os.path.join(TOWN, s['meshes'][c['mesh']]['file'])
            if not os.path.exists(file):
                continue
            if file not in seen:
                seen[file] = load(file)
            p, subs = seen[file]
            k, many = c.get('static_batch_first_submesh', 0), c.get('static_batch_submesh_count', 0)
            W = np.eye(4) if many else np.array(o['world_matrix'])
            t = (p @ W[:3, :3].T + W[:3, 3])[np.concatenate(subs[k:k + many] if many else subs)] + (0, LIFT, 0)
            nn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            ln = np.linalg.norm(nn, axis=1)
            # floors only: level, low, and big (not the steps, sills and rims of things standing about)
            for q in t[(np.abs(nn[:, 1]) > 0.7 * np.maximum(ln, 1e-9)) & (ln > 8) & (t[:, :, 1].max(1) < 3)]:
                x = np.arange(max(0, int(q[:, 0].min() - ox)), min(n, int(q[:, 0].max() - ox) + 1))
                z = np.arange(max(0, int(q[:, 2].min() - oz)), min(n, int(q[:, 2].max() - oz) + 1))
                if not len(x) or not len(z):
                    continue
                X, Z = np.meshgrid(x, z, indexing='ij')
                (ax, ay, az), (bx, by, bz), (cx, cy, cz) = q
                d = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
                px, pz = X + 0.5 + ox - cx, Z + 0.5 + oz - cz
                u, v = ((bz - cz) * px + (cx - bx) * pz) / d, ((cz - az) * px + (ax - cx) * pz) / d
                m = (u > -1e-3) & (v > -1e-3) & (u + v < 1.001)
                np.maximum.at(top, (X[m], Z[m]), (u * ay + v * by + (1 - u - v) * cy)[m])
    for b in ex['boxes']:
        c, w = b['c'], b['size']
        if c[1] + w[1] / 2 < 3 and w[0] * w[2] > 20:
            i0, i1, j0, j1 = [int(np.clip(round(v), 0, n)) for v in (c[0] - w[0] / 2 - ox, c[0] + w[0] / 2 - ox, c[2] - w[2] / 2 - oz, c[2] + w[2] / 2 - oz)]
            top[i0:i1, j0:j1] = np.maximum(top[i0:i1, j0:j1], c[1] + w[1] / 2)
    return np.where(top > -50, top, np.nan)


FLOOR = slab()
HAS = ~np.isnan(FLOOR)
AWAY, (NI, NJ) = ndimage.distance_transform_edt(~HAS, return_indices=True)
_low = ndimage.minimum_filter(np.where(HAS, FLOOR, 99.0), 7)                                # the lowest floor near by
_rim = np.where(HAS, np.minimum(_low, np.where(HAS, FLOOR, 0)) - 0.7, FLOOR[NI, NJ] - 0.14)    # under the floor; along its edge a kerb of a hand's breadth
_far = ndimage.gaussian_filter(FLOOR[NI, NJ] - 0.3, 7)
BANK = np.where(HAS, _rim, np.minimum(_rim, _rim + (_far - _rim) * smooth(1, 9, AWAY)))


def bank(x, z):
    """The town's floor lies up to two metres higher than the country: the earth is banked up to its edge."""
    i, j = np.clip(np.asarray(x) - CX + HOLE - 0.5, 0, 2 * HOLE - 1), np.clip(np.asarray(z) - CZ + HOLE - 0.5, 0, 2 * HOLE - 1)
    q, shape = np.stack([np.ravel(i), np.ravel(j)]), np.shape(i)
    b = ndimage.map_coordinates(BANK, q, order=1).reshape(shape)
    a = ndimage.map_coordinates(AWAY, q, order=1).reshape(shape)
    return np.where(a < 60, b * (1 - smooth(6, 50, a)) + BASE * smooth(6, 50, a), BASE)


def natural(x, z):
    """The ground before the hills: the bank round the town, the plain, the harbour and the sea's bed."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    d = np.hypot(np.maximum(np.maximum(X0 - x, x - X1), 0), np.maximum(np.maximum(Z0 - z, z - Z1), 0))
    y = bank(x, z) + smooth(20, 120, d) * smooth(-196, -160, z) * 1.3 * L.n2(x, z, 23.0, seed=6)
    quay = -212 + 3 * np.sin(x / 90)
    sea = smooth(quay, quay - 7, z)
    return y * (1 - sea) + sea * -12


COUNTRY = None


def country_():
    """Round it green hills under grey crags, as they stood in the first sky of Steel City; in the south a bay of the sea."""
    global COUNTRY
    COUNTRY = COUNTRY or country.get('Works', lambda x, z: natural(x + CX, z + CZ), HOLE, keep=lambda x, z: smooth(-150, -188, z + CZ) * smooth(620, 540, np.abs(x + CX - 30)) * smooth(-900, -800, z + CZ))
    return COUNTRY


def lie(x, z):
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    out = np.maximum(np.abs(x - CX), np.abs(z - CZ)) > HOLE
    y = natural(x, z)
    return np.where(out, country_().y(x - CX, z - CZ), y) if out.any() else y


rng = np.random.default_rng(5)
SK = {}


def sk(x, z):
    """The faces of one quarter of the country together."""
    k = (int(np.floor((np.arctan2(z - CZ, x - CX) + np.pi) / (np.pi / 4))) % 8)
    return SK.setdefault(k, A.Skin())


def at(x, z):
    return float(lie(x, z)) - 0.2


def col(shade=1.0, worn=0.0, soot=0.1, dust=0.0):
    return (worn, soot, shade, dust)


def shed(x, z, w, d, h, yaw=0, mat='WarConcrete', roof='RoofTiles', saw=0, lights=True):
    """A hall: walls, a band of windows, a pitched or a saw-toothed roof."""
    s, y, R = sk(x, z), at(x, z), turn(yaw)
    p = lambda a, b, c: R @ np.array((a, b, c), float) + (x, y, z)
    s.box((x, y + h / 2, z), (w, h, d), mat, yaw, col(worn=rng.uniform(0.05, 0.4)))
    if lights:
        for sg in (1, -1):
            s.box(p(0, h * 0.72, sg * (d / 2 + 0.03)), (w * 0.94, h * 0.16, 0.1), 'Iron', yaw)
            n = max(2, int(w / 5))
            for i in range(n + 1):
                s.box(p(-w * 0.47 + w * 0.94 * i / n, h * 0.5, sg * (d / 2 + 0.08)), (0.45, h, 0.3), mat, yaw, col(0.85))
    n = saw or 1
    for i in range(n):
        a, b = -w / 2 + w * i / n, -w / 2 + w * (i + 1) / n
        top = h + (3.0 if saw else min(d * 0.22, 5.0))
        if saw:
            f = [p(a, h, -d / 2), p(a, h, d / 2), p(a, top, d / 2), p(a, top, -d / 2)]
            s.face(f, R @ np.array((-1., 0, 0)), [(0, 0), (d, 0), (d, 3), (0, 3)], 'Iron')
            nn = np.array((3.0, b - a, 0)) / np.hypot(3, b - a)
            s.face([p(a, top, -d / 2), p(a, top, d / 2), p(b, h, d / 2), p(b, h, -d / 2)], R @ nn, [(0, 0), (d, 0), (d, b - a), (0, b - a)], roof, col(0.9, 0.2))
            for sg in (1, -1):
                s.face([p(a, h, sg * d / 2), p(b, h, sg * d / 2), p(a, top, sg * d / 2)], R @ np.array((0., 0, sg)), [(0, 0), (b - a, 0), (0, 3)], mat)
        else:
            for sg in (1, -1):
                nn = np.array((0, d / 2, sg * (top - h))) / np.hypot(d / 2, top - h)
                s.face([p(a - .4, h, sg * (d / 2 + .4)), p(b + .4, h, sg * (d / 2 + .4)), p(b + .4, top, 0), p(a - .4, top, 0)], R @ nn, [(0, 0), (w, 0), (w, d / 2), (0, d / 2)], roof, col(0.95, 0.2))
            for e, sg in ((a, -1), (b, 1)):
                s.face([p(e, h, -d / 2), p(e, h, d / 2), p(e, top, 0)], R @ np.array((float(sg), 0, 0)), [(0, 0), (d, 0), (d / 2, top - h)], mat)


def block(x, z, w, d, floors, yaw=0, mat='Plaster'):
    """Workers' flats: floors of windows between piers, a flat roof with its hut."""
    s, y, R = sk(x, z), at(x, z), turn(yaw)
    p = lambda a, b, c: R @ np.array((a, b, c), float) + (x, y, z)
    H = floors * 3.0 + 1.2
    s.box((x, y + H / 2, z), (w, H, d), mat, yaw, col(worn=rng.uniform(0.0, 0.35), soot=0.2))
    for sg in (1, -1):
        for f in range(floors):
            n = int(w / 3.4)
            for i in range(n):
                s.box(p(-w / 2 + (i + 0.5) * w / n, 1.6 + f * 3.0 + 0.9, sg * (d / 2 + 0.01)), (1.5, 1.4, 0.08), 'Iron', yaw)
        s.box(p(0, H + 0.2, sg * d / 2), (w + 0.4, 0.5, 0.4), mat, yaw)
    s.box(p(w * 0.2, H + 1.2, 0), (4, 2.4, 4), mat, yaw)


def chimney(x, z, r, h, mat='CityBrick'):
    s, y = sk(x, z), at(x, z)
    s.lathe(x, z, [(r * 1.35, y), (r * 1.3, y + 3), (r * 1.05, y + 3.4), (r * 0.72, y + h), (r * 0.86, y + h), (r * 0.86, y + h + 1.2), (r * 0.5, y + h + 1.2)], 14, mat, col(0.95, 0.1, 0.3))
    s.lathe(x, z, [(r * 0.80, y + h * 0.86), (r * 0.78, y + h * 0.94)], 14, 'Almagra')


def cooling(x, z, r, h):
    y = at(x, z)
    q = np.linspace(0, 1, 9)
    sk(x, z).lathe(x, z, [(r * (0.62 + 0.38 * ((1 - t) / 0.72 - 0.39) ** 2 / 0.372 if t < 0.72 else 0.62 + 0.10 * ((t - 0.72) / 0.28)), y + 4 + (h - 4) * t) for t in q] + [(r * 0.66, y + h - 0.6), (r * 0.58, y + h - 8)], 24, 'WarConcrete', col(1.0, 0.05, 0.12))
    for i in range(24):
        a = i * np.pi / 12
        sk(x, z).box((x + np.sin(a) * r * 0.985, y + 2, z + np.cos(a) * r * 0.985), (0.6, 4.6, 0.6), 'WarConcrete', np.degrees(a))


def tank(x, z, r, h):
    y = at(x, z)
    sk(x, z).lathe(x, z, [(r, y), (r, y + h), (r * 0.6, y + h + r * 0.14), (0.02, y + h + r * 0.2)], 20, 'WarConcrete', col(1.0, 0.0, 0.15))
    for k in (0.33, 0.66, 1.0):
        sk(x, z).lathe(x, z, [(r + 0.05, y + h * k - 0.25), (r + 0.18, y + h * k - 0.2), (r + 0.18, y + h * k)], 20, 'Iron')


def beam(s, a, b, t, mat='Iron'):
    """A steel member from a to b."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    n = np.linalg.norm(d)
    d /= n
    u = np.cross(d, (0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0))
    u /= np.linalg.norm(u)
    w = np.cross(d, u)
    for v, q in ((u, w), (w, u), (-u, w), (-w, u)):
        c = v * t / 2
        s.face([a + c - q * t / 2, a + c + q * t / 2, b + c + q * t / 2, b + c - q * t / 2], v, [(0, 0), (t, 0), (t, n), (0, n)], mat)


def pylon(x, z, h=34.0, yaw=0.0):
    s, y, R = sk(x, z), at(x, z), turn(yaw)
    p = lambda a, b, c: R @ np.array((a, b, c), float) + (x, y, z)
    lev = [(0, 3.4), (0.28, 2.2), (0.55, 1.3), (0.78, 0.8), (1.0, 0.5)]
    for (t0, r0), (t1, r1) in zip(lev[:-1], lev[1:]):
        for i in range(4):
            q0, q1 = [(1, 1), (1, -1), (-1, -1), (-1, 1)][i], [(1, 1), (1, -1), (-1, -1), (-1, 1)][(i + 1) % 4]
            beam(s, p(q0[0] * r0, t0 * h, q0[1] * r0), p(q0[0] * r1, t1 * h, q0[1] * r1), 0.26)
            beam(s, p(q0[0] * r0, t0 * h, q0[1] * r0), p(q1[0] * r1, t1 * h, q1[1] * r1), 0.14)
    out = []
    for t, w in ((0.72, 7.5), (0.86, 6.0), (0.98, 4.4)):
        beam(s, p(-w, t * h, 0), p(w, t * h, 0), 0.34)
        for sg in (1, -1):
            beam(s, p(0, t * h + 1.8, 0), p(sg * w, t * h, 0), 0.14)
            out.append(p(sg * w, t * h - 1.2, 0))
    return out


def wires(a, b, sag=6.0):
    for p0, p1 in zip(a, b):
        s = sk(*((p0 + p1) / 2)[[0, 2]])
        q = [p0 * (1 - t) + p1 * t - (0, sag * 4 * t * (1 - t), 0) for t in np.linspace(0, 1, 8)]
        for u, v in zip(q[:-1], q[1:]):
            s.face([u + (0, .05, 0), v + (0, .05, 0), v - (0, .05, 0), u - (0, .05, 0)], (0, 1, 0), [(0, 0)] * 4, 'Iron')
            s.face([u + (0, .05, 0), u - (0, .05, 0), v - (0, .05, 0), v + (0, .05, 0)], (0, 1, 0), [(0, 0)] * 4, 'Iron')


def crane(x, z, h=36.0, reach=44.0):
    """A quay crane: four legs, a boom out over the water."""
    s, y = sk(x, z), BASE - 0.1
    for a in (-8, 8):
        for c in (-7, 7):
            beam(s, (x + a, y, z + c), (x + a * 0.9, y + h * 0.75, z + c * 0.6), 1.1, 'Almagra')
        beam(s, (x + a, y + h * 0.36, z - 6.2), (x + a, y + h * 0.36, z + 6.2), 0.9, 'Almagra')
        beam(s, (x + a, y, z - 7), (x + a, y + h * 0.36, z + 6), 0.5, 'Almagra')
        beam(s, (x + a * 0.9, y + h * 0.75, z - 4.2), (x + a * 0.2, y + h * 1.2, z + 1), 0.6, 'Almagra')
    for c in (-4.2, 4.2):
        beam(s, (x - 8, y + h * 0.75, z + c), (x + 8, y + h * 0.75, z + c), 0.9, 'Almagra')
    for a in (-1.6, 1.6):
        beam(s, (x + a, y + h * 0.76, z + 16), (x + a, y + h * 0.76, z - reach), 1.0, 'Almagra')
        beam(s, (x + a, y + h * 1.2, z + 1), (x + a, y + h * 0.78, z - reach * 0.75), 0.3)
        beam(s, (x + a, y + h * 1.2, z + 1), (x + a, y + h * 0.78, z + 15), 0.3)
        beam(s, (x + a, y + h * 0.76, z), (x + a, y + h * 1.2, z + 1), 0.8, 'Almagra')
    for k in np.arange(-reach + 2, 15, 6.0):
        beam(s, (x - 1.6, y + h * 0.76, z + k), (x + 1.6, y + h * 0.76, z + k), 0.3)
    s.box((x, y + h * 0.70, z - 6), (3.4, 2.6, 3.4), 'Plaster')
    s.box((x, y + h * 0.80, z + 11), (5, 3.4, 8), 'PlasterBlue')


BOXES = ('DoorBlue', 'Almagra', 'DoorGreen', 'PlasterOchre', 'WarConcrete', 'PlasterBlue')


def boxes(x, z, nx, nz, high, y=None, yaw=0):
    """Containers in stacks."""
    y, R = at(x, z) + 0.2 if y is None else y, turn(yaw)
    for i in range(nx):
        for k in range(nz):
            for t in range(int(rng.integers(1, high + 1))):
                q = R @ np.array(((i - (nx - 1) / 2) * 6.6, 0, (k - (nz - 1) / 2) * 2.7)) + (x, 0, z)
                m = BOXES[int(rng.integers(0, len(BOXES)))]
                sk(x, z).box((q[0], y + 1.3 + t * 2.62, q[2]), (6.06, 2.59, 2.44), m if 'Door' not in m else 'PlasterBlue' if m == 'DoorBlue' else 'Hedge', yaw, col(1, 0.1, 0.1))


def ship(x, z, n=110.0, w=17.0):
    s = sk(x, z)
    q = [(-n / 2, w * 0.42), (-n / 2 + 6, w / 2), (n / 2 - 22, w / 2), (n / 2 - 8, w * 0.3), (n / 2, 0.2)]
    for m, y0, y1, k in (('Almagra', SEA - 1, SEA + 1.4, 0.94), ('Iron', SEA + 1.4, SEA + 8.4, 1.0)):
        for (a, b), (c, d) in zip(q[:-1], q[1:]):
            for sg in (1, -1):
                nn = np.array((-(d - b), 0, c - a), float) * (1, 1, sg)
                s.face([(x + a, y0, z + sg * b * k), (x + c, y0, z + sg * d * k), (x + c + (1.5 if c == n / 2 else 0), y1, z + sg * d), (x + a, y1, z + sg * b)], nn / np.linalg.norm(nn), [(a, y0), (c, y0), (c, y1), (a, y1)], m)
        s.face([(x - n / 2, y0, z - q[0][1]), (x - n / 2, y0, z + q[0][1]), (x - n / 2, y1, z + q[0][1]), (x - n / 2, y1, z - q[0][1])], (-1, 0, 0), [(0, 0), (w, 0), (w, 7), (0, 7)], m)
    top = SEA + 8.0
    s.box((x - 10, top - 0.2, z), (n * 0.76, 0.6, w * 0.94), 'Almagra')
    s.box((x - n / 2 + 12, top + 7, z), (11, 15, w * 0.8), 'Plaster')
    for f in range(4):
        s.box((x - n / 2 + 17.6, top + 3.4 + f * 3, z), (0.1, 1.0, w * 0.7), 'Iron')
    s.box((x - n / 2 + 14, top + 15.2, z), (7, 2.2, w * 0.98), 'Plaster')
    s.lathe(x - n / 2 + 7.5, z, [(1.8, top + 6), (1.6, top + 19), (1.2, top + 19)], 10, 'Almagra')
    for i in range(9):
        boxes(x - n / 2 + 27 + i * 7.2, z, 1, 5, 4, y=top)


def everything():
    # the power station in the east
    for x, z in ((330, 40), (378, -14), (322, -34)):
        cooling(x, z, 24, 62)
    shed(268, 8, 62, 30, 24, 90, 'WarConcrete')
    shed(243, 8, 50, 16, 13, 90, 'CityBrick')
    chimney(262, 52, 3.4, 74), chimney(262, -34, 3.4, 74)
    # works all round, a street's width behind the walls
    for a in ((-20, 128, 58, 26, 11, 4, 'CityBrick', 'RoofTiles', 0), (52, 122, 44, 22, 9, -3, 'WarConcrete', 'WarConcrete', 6), (118, 130, 52, 28, 12, 0, 'CityBrick', 'WarConcrete', 7),
              (-60, 178, 40, 22, 10, 10, 'WarConcrete', 'RoofTiles', 0), (30, 176, 70, 30, 14, 2, 'CityBrick', 'RoofTiles', 0), (190, 96, 46, 24, 10, 80, 'WarConcrete', 'WarConcrete', 5), (196, -62, 40, 22, 9, 92, 'CityBrick', 'RoofTiles', 0),
              (-10, -152, 60, 22, 10, 0, 'CityBrick', 'RoofTiles', 0), (62, -156, 48, 24, 11, 0, 'WarConcrete', 'WarConcrete', 6), (132, -150, 56, 22, 10, 2, 'CityBrick', 'RoofTiles', 0), (-86, -150, 44, 22, 9, -4, 'WarConcrete', 'RoofTiles', 0),
              (-134, -70, 46, 22, 10, 90, 'CityBrick', 'WarConcrete', 6), (-132, 62, 40, 24, 10, 88, 'WarConcrete', 'RoofTiles', 0), (212, -124, 44, 24, 10, 0, 'WarConcrete', 'RoofTiles', 0)):
        shed(*a)
    for x, z, r, h in ((82, 164, 2.6, 52), (92, 166, 2.6, 52), (-40, 148, 2.2, 44), (-152, -28, 2.4, 48), (150, 160, 2.8, 58), (24, -178, 2.2, 42), (214, 40, 2.2, 40)):
        chimney(x, z, r, h)
    for x, z, r, h in ((-128, 8, 9, 11), (-150, 8, 9, 11), (-128, -16, 7, 9), (186, 20, 10, 12), (188, -8, 8, 10), (104, -186, 8, 10), (124, -186, 8, 10), (144, -186, 8, 10), (0, 158, 6, 9)):
        tank(x, z, r, h)
    # the workers' town in the west, going up the hill
    r = np.random.default_rng(9)
    for i in range(5):
        for k in range(5):
            x, z = -196 - i * 34 + r.uniform(-4, 4), -90 + k * 48 + r.uniform(-5, 5)
            block(x, z, r.uniform(22, 34), 11, int(r.integers(4, 9)), 90 * int(r.integers(0, 2)) + r.uniform(-4, 4), ('Plaster', 'PlasterOchre', 'CityBrick', 'PlasterRose', 'WarConcrete')[int(r.integers(0, 5))])
    # the harbour
    for x in (-60, 20, 100, 176):
        crane(x, -206)
    ship(34, -238), ship(-150, -250, 84, 14)
    for x, z, n in ((-104, -186, 4), (-40, -188, 5), (58, -190, 4), (190, -184, 5), (232, -188, 4)):
        boxes(x, z, n, 5, 4)
    s = sk(CX, -214)
    for x in np.arange(-300, 380, 20.0):
        s.box((x, -2.5, -212 + 3 * np.sin(x / 90) + 0.4), (20.4, 5.0, 1.6), 'WarConcrete', -np.degrees(np.arctan(np.cos(x / 90) / 30)), col(0.8, 0.1, 0.4))
    # the great line over the hills
    line = [(-330, 250), (-210, 215), (-90, 232), (40, 226), (165, 214), (262, 128), (300, 84)]
    tops = []
    for i, (x, z) in enumerate(line):
        a, b = line[max(0, i - 1)], line[min(len(line) - 1, i + 1)]
        tops.append(pylon(x, z, 36, np.degrees(np.arctan2(b[0] - a[0], b[1] - a[1]))))
    for a, b in zip(tops[:-1], tops[1:]):
        wires(a, b)
    # the road and the railway bank out of the town
    trees = []
    r = np.random.default_rng(3)
    while len(trees) < 260:
        a, d = r.uniform(0, 2 * np.pi), r.uniform(150, 470)
        x, z = CX + np.sin(a) * d * 1.1, CZ + np.cos(a) * d
        if z < -140 or (X0 - 6 < x < X1 + 6 and Z0 - 6 < z < Z1 + 6) or any(abs(x - q) < 26 and abs(z - w) < 26 for q, w in ((330, 40), (378, -14), (322, -34), (268, 8), (30, 176), (118, 130), (-20, 128), (52, 122))):
            continue
        if x < -170 and r.random() < 0.6:
            continue
        trees.append((('poplar', 'mulberry', 'almond')[int(r.choice(3, p=(0.3, 0.5, 0.2)))], float(x), float(z), float(r.uniform(0, 360)), float(r.uniform(0.8, 1.5))))
    return trees


def write():
    f = MapFile()
    trees = everything()
    n = 0
    for k, s in SK.items():
        m = s.out()
        n += len(m['f'])
        # darker at the foot, where the sky is hidden
        up = m['p'][:, 1] - lie(m['p'][:, 0], m['p'][:, 2])
        m['c'][:, 2] *= np.clip(0.6 + up * 0.08, 0.6, 1.0).astype(np.float32)
        for mt in np.unique(m['m']):
            f.mesh(f'Far_{k}_{MATERIALS[mt]}', dict(m, f=m['f'][m['m'] == mt]), MATERIALS[mt], lod=-1, collide=False, cast=False)
    # the ground up to the town's edge, closer
    k = np.arange(-HOLE - 0.01, HOLE + 0.02, 2.8)
    X, Z = np.meshgrid(k, k, indexing='ij')
    i, j = [v.ravel() for v in np.meshgrid(np.arange(len(k) - 1), np.arange(len(k) - 1), indexing='ij')]
    under = ndimage.minimum_filter(HAS, 7)[np.clip((k[i] + 1.4 + HOLE).astype(int), 0, len(HAS) - 1), np.clip((k[j] + 1.4 + HOLE).astype(int), 0, len(HAS) - 1)]
    i, j = i[~under], j[~under]
    a, b, c, d = i * len(k) + j, (i + 1) * len(k) + j, (i + 1) * len(k) + j + 1, i * len(k) + j + 1
    h = lambda x, z: lie(x + CX, z + CZ)
    nn = np.stack([h(X - 1.5, Z) - h(X + 1.5, Z), np.full_like(X, 3.0), h(X, Z - 1.5) - h(X, Z + 1.5)], -1).reshape(-1, 3)
    p = np.stack([X + CX, h(X, Z), Z + CZ], -1).reshape(-1, 3)
    o = np.ones(len(p))
    C = country_()
    yard = dict(p=p.astype(np.float32), n=nn.astype(np.float32), uv=C.uv(X.ravel(), Z.ravel()).astype(np.float32), c=np.stack([0 * o, 0 * o, o, 0 * o], 1).astype(np.float32),
                f=np.concatenate([np.stack([a, d, c], 1), np.stack([a, c, b], 1)]))
    f.mesh('Yard', yard, 'Country', lod=-1, collide=False, cast=False)
    land = 0
    for nm, m, solid in C.parts():
        m['p'] = m['p'] + np.array((CX, 0, CZ), np.float32)
        f.mesh(nm, m, 'Country', lod=-1, collide=False, cast=False)
        land += len(m['f'])
    C.save(os.path.join(OUT, 'textures', 'Works_country'))
    print('the ground up to the town', len(yard['f']))
    q = np.array([(-700, SEA, -1000), (760, SEA, -1000), (760, SEA, -205), (-700, SEA, -205)], np.float32)
    f.mesh('Sea', dict(p=q, n=np.tile(np.array([[0, 1, 0]], np.float32), (4, 1)), uv=q[:, [0, 2]] / 4, c=None, f=np.array([(0, 2, 1), (0, 3, 2)])), 'Water', lod=-1, collide=False, cast=False)
    V.plant(f, trees, lambda x, z: float(lie(x, z)), -1e6)
    f.info['size'] = [0.0, 0.0]
    f.save(os.path.join(OUT, 'Works.bytes'))
    print('far buildings %d triangles, land %d, trees %d, file %.2f MB' % (n, land, len(trees), os.path.getsize(os.path.join(OUT, 'Works.bytes')) / 1e6))


if __name__ == '__main__':
    write()
