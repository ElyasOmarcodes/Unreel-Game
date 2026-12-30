"""
THE OLD TOWN: a town of brick, block and render from the days of steam, built with Steel City's pictures and pieces. In the
middle the square with its clock tower, on whose platform one sees every street; round it houses one goes through from cellar
to roof, a hotel, a market hall, workshops; across it a walled canal with bridges, stairs and a way under the houses; in the
north, a storey higher, the upper town: the brick mill, the station with its wagons, the water tower, held by a wall in which
garages stand whose roofs are the upper street; in the south a park, halls and oil tanks. A little worn, nothing in ruins but
one house that was never finished. Built of quarter.py.
Run: python3 city.py      writes Models/Maps/City.bytes and City_ground*.jpg
"""
import os, time
from multiprocessing import get_context
import cv2
import numpy as np
from kit import smooth, turn, MATERIALS, M
from crisp import Block, CLEAN
from andalus import Skin
import quarter as Q
import country
import land as L
import plants
import village as V
from mapfile import MapFile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '../../Models/Maps')
HALF, PLAY = 104.0, 86.5
EDGE = 85.0                                     # the wall round it
Y1, ZT = 3.5, 30.0                              # the upper town, and the wall that holds it
BED, C0, C1 = -3.2, -40.0, -31.0                # the canal
KERB = 0.12                                     # the streets lie lower than the pavements
STREETS = [(-86, 86, .5, 6), (-44.5, -40.5, -86, 20), (41.5, 45.5, -86, 14.5), (-86, 86, -29.5, -26), (-86, 86, -49, -44), (-86, 86, 32, 36.5)]


def street(x, z):
    m = np.zeros(np.broadcast(x, z).shape, bool)
    for x0, x1, z0, z1 in STREETS:
        m |= (x > x0 - .01) & (x < x1 + .01) & (z > z0 - .01) & (z < z1 + .01)
    return m & ~((z > C0 - 1.3) & (z < C1 + 1.3))


def natural(x, z):
    """The ground before anything stands on it."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    y = np.where(z > ZT + .01, Y1, 0.0)
    y = np.where(street(x, z), y - KERB, y)
    canal = (z > C0 - .01) & (z < C1 + .01) & (np.abs(x) < EDGE + 4)
    y = np.where(canal, BED - .32 * smooth(3.0, 1.9, np.abs(z - (C0 + C1) / 2)), y)
    r = np.maximum(np.abs(x), np.abs(z))
    even = np.interp(z, (-104, 10, 50, 104), (0.0, 0.0, 3.5, 3.5))
    return np.where(r > 99, y + (even - y) * smooth(99, 112, r), y)


COUNTRY = None


def country_():
    """Round it fields, then wooded mountains with green alps and grey crags above."""
    global COUNTRY
    COUNTRY = COUNTRY or country.get('City', natural, HALF)
    return COUNTRY


def lie(x, z):
    """The ground everywhere, before anything stands on it."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    y = natural(x, z)
    out = np.maximum(np.abs(x), np.abs(z)) > HALF
    return np.where(out, country_().y(x, z), y) if out.any() else y


# ---------------------------------------------------------------- what stands on it
# name, builder, (x, z), yaw, size (w, d), level (None: the ground's), seed, arguments
S = []


def put(name, fn, x, z, yaw, size, lev=None, **kw):
    S.append((name, fn, (x, z), yaw, size, lev, 100 + len(S), kw))


def home(name, x, z, yaw, w, d, floors, wall, seed, **kw):
    """(yaw 180: its front looks north, and its own east is the world's west)"""
    put(name, Q.house, x, z, yaw, (w + 3, d + 3), None, w=w, d=d, floors=floors, wall=wall, seed=seed, **kw)


# ---- the court of the tenements, west
home('A1', -78.0, -5.5, 180, 12, 9, 3, 'brick', 3, doors='sn', stair=-1, blind='w')
home('A2', -65.5, -5.5, 180, 13, 9, 4, 'render', 4, doors='', way=3.0, stair=1, blind='ew', inside='blue')
home('A3', -52.5, -5.5, 180, 13, 9, 3, 'white', 5, doors='sn', shop='s', stair=1, blind='e', balcony='w', inside='ochre')
home('A4', -78.0, -20.75, 0, 12, 8.5, 2, 'render', 6, doors='sn', stair=-1, blind='e', bridge=(('e', .6),), hut=True)
put('G1', Q.garages, -65.5, -21.25, 0, (15, 10), n=3, cw=4.33, d=7.5, wall='block', open_=(1,), seed=7, holes=(('w', .2, 2.0), ('e', .2, 2.0)))
home('A5', -52.5, -20.75, 0, 13, 8.5, 3, 'brick', 8, doors='sn', shop='s', stair=1, blind='w', bridge=(('w', .6),), balcony='e')
put('court1', Q.yardwall, -46.25, -13.25, 90, (8, 2), L=6.5, gates=((0, 2.6, 2.5),))
# ---- between the west street and the square
home('B1', -32.0, -5.5, 180, 14, 9, 2, 'block', 9, doors='sn', stair=-1, blind='w', balcony='s')
home('B2', -17.5, -5.5, 180, 15, 9, 4, 'brick', 10, doors='sn', shop='sw', stair=1, blind='e', balcony='w', inside='rose')
home('B3', -33.0, -20.75, 0, 12, 8.5, 3, 'white', 11, doors='sn', stair=1, blind='e', balcony='w')
home('B4', -21.25, -20.75, 0, 11.5, 8.5, 2, 'ochre', 12, low='concrete', doors='sn', stair=-1, blind='w', roof='tiles')
# ---- the south side of the square
home('Q1', -6.5, -18.75, 180, 11.5, 12.5, 3, 'rose', 13, low='concrete', doors='sn', shop='s', stair=-1, blind='w', balcony='s')
home('Q2', 5.0, -18.75, 180, 11.5, 12.5, 4, 'brick', 14, doors='', way=3.2, stair=1, blind='ew', balcony='s')
home('Q3', 16.5, -18.75, 180, 11.5, 12.5, 3, 'white', 15, doors='sn', shop='s', stair=1, blind='e', balcony='n', inside='blue')
home('E1', 32.25, -6.0, 180, 15.5, 10, 3, 'render', 16, doors='sn', shop='s', stair=1, balcony='e')
home('E2', 32.25, -20.0, 0, 15.5, 10, 2, 'brick', 17, doors='sn', shop='e', stair=-1)
# ---- north of the main street
home('C1', -78.0, 12.0, 0, 12, 9, 2, 'render', 18, doors='sn', stair=-1, blind='e', roof='tin')
home('C2', -65.5, 12.0, 0, 13, 9, 3, 'brick', 19, doors='sn', stair=1, blind='ew', balcony='s')
home('C3', -52.5, 12.0, 0, 13, 9, 4, 'white', 20, doors='sn', shop='s', stair=-1, blind='w', balcony='e', inside='blue')
home('D1', -32.0, 12.0, 0, 14, 9, 3, 'ochre', 21, low='concrete', doors='sn', shop='s', stair=1, blind='e', balcony='w')
home('D2', -17.5, 12.0, 0, 15, 9, 3, 'brick', 22, doors='sn', shop='se', stair=-1, blind='w', balcony='e')
home('HOTEL', 31.5, 13.5, 0, 16, 12, 4, 'cream', 23, low='concrete', doors='snw', stair=1, balcony='sw', shut=.2, inside='rose')
home('F1', 66.5, 12.0, 0, 12, 9, 3, 'brick', 24, doors='sn', stair=1, blind='e', balcony='s')
home('F2', 78.25, 12.0, 0, 11.5, 9, 2, 'block', 25, doors='sn', stair=-1, blind='w', roof='tin')
put('works', Q.hall, 53.5, 15.0, 0, (12, 15), piece='Hangar_v3_basic', w=10.9, d=13.5)
# ---- against the wall of the upper town: their roofs are part of its street
put('G3', Q.garages, -65.0, 25.9, 0, (40, 10), n=8, cw=4.75, d=7.4, wall='brick', open_=(1, 4, 5), seed=1, gaps='n')
put('G4', Q.garages, -32.0, 25.9, 0, (16, 10), n=3, cw=4.66, d=7.4, wall='white', open_=(0, 1, 2), seed=2, gaps='n', through=(1,))
home('D3', -17.75, 25.3, 0, 14.5, 8.6, 2, 'white', 26, doors='s', stair=1, blind='n', bridge=(('n', -4.2), ('n', 1.2)), balcony='e')
put('arc1', Q.garages, -5.0, 25.9, 0, (12, 10), n=2, cw=5.0, d=7.4, wall='brick', open_=(0, 1), seed=3, gaps='n')
put('arc2', Q.garages, 15.6, 25.9, 0, (13, 10), n=2, cw=5.6, d=7.4, wall='brick', open_=(0, 1), seed=4, gaps='n')
put('G2', Q.garages, 31.5, 25.9, 0, (18, 10), n=4, cw=4.0, d=7.4, wall='white', open_=(1, 2), seed=5, gaps='n')
put('G5', Q.garages, 73.0, 25.9, 0, (24, 10), n=5, cw=4.4, d=7.4, wall='block', open_=(0, 3), seed=6, gaps='n')
put('stair_great', Q.flight, 5.0, 25.8, 0, (11, 9), 0.0, w=9.0, run=7.7, h=Y1 + .01, mid=True)
put('stair_west', Q.flight, -42.5, 25.8, 0, (8, 9), 0.0, w=5.6, run=7.7, h=Y1 + .01)
put('ramp', Q.ramp, 43.5, 22.4, 0, (8, 17), -KERB, w=6.2, run=15.4, h=Y1 + KERB)
put('hold', Q.hold, 0.0, ZT + .1, 0, (171, 2), 0.0, L=170.6, h=Y1, t=1.0, gaps=((-65, 38.6), (-42.5, 6.4), (-32, 14.6), (-21.95, 1.7), (-16.55, 1.7), (5.55, 31.7), (31.5, 16.6), (43.5, 6.9), (73, 22.6)), doors=((-32, 2.0, 1.45),))
# ---- the square and the market
put('clock', Q.clock, 5.0, 12.0, 0, (8, 8))
put('market', Q.market, 66.0, -12.5, 0, (32, 19))
# ---- the canal
LAND_N, LAND_S = (-65.45, 56.55), (-21.55, 21.45)
put('quay_n', Q.hold, 0.0, C1 + .35, 0, (171, 2), BED, L=170.6, h=-BED, gaps=((-42.5, 7.2), (43.5, 7.2), (5, 2.5)) + tuple((x, 1.35) for x in LAND_N), doors=((-13.9, 2.0, 1.45),), top=False)
put('quay_s', Q.hold, 0.0, C0 - .35, 180, (171, 2), BED, L=170.6, h=-BED, gaps=((42.5, 7.2), (-43.5, 7.2), (-5, 2.5)) + tuple((-x, 1.35) for x in LAND_S), top=False)
put('bridge_w', Q.road_bridge, -42.5, -35.5, 0, (8, 12.5), 0.0, w=7.4, span=10.7)
put('bridge_e', Q.road_bridge, 43.5, -35.5, 0, (8, 12.5), 0.0, w=7.4, span=10.7)
put('footbridge', Q.footbridge, 5.0, -35.5, 0, (3, 11), .03, w=2.2, span=10.7)
for i, x in enumerate(LAND_N):
    put(f'down_n{i}', Q.downstair, x + 3.45, C1 - .76, 0, (9, 2), 0.0, run=5.6, h=-BED)
for i, x in enumerate(LAND_S):
    put(f'down_s{i}', Q.downstair, x - 3.45, C0 + .76, 180, (9, 2), 0.0, run=5.6, h=-BED)
put('mouth_e', Q.mouth, EDGE + .3, -35.5, 90, (11, 11), BED, w=9.0, h=3.0)
put('mouth_w', Q.mouth, -EDGE - .3, -35.5, 270, (11, 11), BED, w=9.0, h=3.0)
CULVERT = dict(at=(-13.9, BED, C1 - .02), L=7.4, run=6.3)
CELLAR = dict(at=(-32.0, .02, ZT - .36), L=8.9, run=6.9)
put('culvert', Q.tunnel, CULVERT['at'][0], CULVERT['at'][2], 0, (4, 30), BED + .02, L=CULVERT['L'], run=CULVERT['run'], rise=-BED)
put('cellar', Q.tunnel, CELLAR['at'][0], CELLAR['at'][2], 0, (4, 32), .02, L=CELLAR['L'], run=CELLAR['run'], rise=Y1)
# ---- the upper town: the mill and its yard
put('mill', Q.mill, -63.0, 49.0, 0, (40, 21), w=34.0, d=17.0)
put('stack', Q.stack, -37.5, 55.0, 0, (6, 6), high=25.0)
put('yard', Q.fence, -30.5, 38.3, 0, (31, 1), L=30.0, h=2.4, gates=((-12.4, 5.0), (8.5, 6.0)))
put('shed', Q.hall, -21.5, 55.2, 0, (11, 8), piece='Hangar_v1_full', w=9.7, d=7.2)
# ---- the station
put('station', Q.station, 2.0, 50.0, 0, (36, 20), Y1 + .38)
put('steps', Q.flight, 2.0, 44.95, 0, (14, 2), Y1, w=12.0, run=1.0, h=.5, cheeks=False)
put('platform', Q.platform, 2.0, 57.45, 0, (43, 7), Y1, L=40.0, d=5.86)
put('island', Q.platform, -4.0, 70.2, 0, (47, 6), Y1, L=44.0, d=4.4)
for i, z in enumerate((62.0, 66.4, 74.0)):
    put(f'track{i}', Q.track, 0.0, z, 0, (172, 5), Y1, L=171.0)
for i, (kind, x, z) in enumerate((('box', -31.0, 62.0), ('open', -41.5, 62.0), ('flat', -52.0, 62.0), ('box', 37.0, 66.4), ('flat', 47.5, 66.4), ('box', 58.0, 66.4), ('open', 68.5, 66.4), ('box', -42.0, 74.0), ('box', -52.5, 74.0), ('open', 40.0, 74.0), ('flat', 74.0, 74.0), ('flat', -70, 66.4))):
    put(f'wagon{i}', Q.wagon, x, z, 0, (11, 6), Y1, kind=kind)
put('crossing', Q.crossing, 25.0, 68.0, 0, (4, 34), Y1, span=17.0, high=4.6)
put('water_tower', Q.water_tower, 38.5, 48.0, 0, (13, 10), Y1)
put('depot', Q.hall, 70.0, 51.0, 90, (13, 24), Y1, piece='Hangar_v4', w=11.7, d=22.6)
put('G6', Q.garages, -62.0, 81.0, 0, (30, 9), Y1, n=6, cw=4.5, d=7.0, wall='brick', open_=(1, 4), seed=9, stair='e')
home('SIGNAL', -6.0, 80.6, 0, 9.6, 8.4, 2, 'brick', 27, doors='sew', stair=1, roof='tin')
put('shed2', Q.hall, 52.0, 80.6, 0, (11, 8), Y1, piece='Hangar_v1_full', w=9.7, d=7.2)
# ---- over the canal: halls, the house that was never finished, the park, the boiler house and its tanks
put('hall_a', Q.hall, -69.5, -57.6, 90, (13, 24), piece='Hangar_v4', w=11.7, d=22.6)
put('hall_b', Q.hall, -69.5, -77.4, 90, (13, 24), piece='Hangar_v4', w=11.7, d=22.6)
put('frame', Q.frame_house, -27.0, -58.0, 0, (22, 14), w=20.0, d=12.0, seed=4)
home('S1', -28.0, -77.6, 180, 17, 10, 3, 'render', 28, doors='sne', stair=1, balcony='s')
home('S2', 32.0, -57.0, 180, 14, 11, 3, 'brick', 29, doors='sn', shop='s', stair=-1, balcony='we')
home('S3', 32.0, -77.0, 180, 14, 10, 2, 'rose', 30, low='concrete', doors='sne', stair=1, roof='tiles', balcony='s')
put('boilers', Q.hall, 65.0, -59.6, 0, (24, 15), piece='Hangar_v2_basic', w=22.9, d=13.9)
put('stack2', Q.stack, 81.0, -57.0, 0, (6, 6), high=22.0, r=1.5)
put('tank1', Q.hall, 56.5, -77.6, 0, (12, 12), piece='Oil_tank_v1', w=9.6, d=9.6)
put('tank2', Q.hall, 70.0, -77.6, 40, (12, 12), piece='Oil_tank_v1', w=9.6, d=9.6)
put('fountain', Q.fountain, 5.0, -67.0, 0, (8, 8))
put('kiosk', Q.kiosk, -7.4, -54.2, 180, (5, 5))
put('kiosk2', Q.kiosk, 18.8, 39.2, 0, (5, 5))
for x, z, yaw in ((-.6, -61.4, 45), (10.6, -61.4, 315), (-.6, -72.6, 135), (10.6, -72.6, 225), (-9.6, -67, 90), (19.6, -67, 270), (2.6, -78, 0), (7.4, -78, 0), (-7.6, 8.6, 180), (17.6, 8.6, 180), (-7.6, 18.6, 0), (17.6, 18.6, 0), (-6.6, 42.6, 0), (10.6, 42.6, 0), (-8, 55.4, 0), (12, 55.4, 0), (-14, 70.2, 0), (6, 70.2, 180)):
    lev = Y1 + .5 if z in (55.4, 70.2) else None
    put(f'bench{len(S)}', Q.bench, x, z, yaw, (2.4, 2.4), lev)
# ---- street lamps: x, z, yaw (its arm goes to its own south)
POSTS = [(x, 7.0, 0) for x in (-76, -60, -34, -14, 26, 52, 70)] + [(x, -.5, 180) for x in (-68, -50, -26, 14, 34, 60, 78)] + [(x, -43.4, 0) for x in (-72, -56, -30, -6, 16, 34, 58, 78)] + [(x, -25.4, 0) for x in (-74, -58, -28, 32, 60, 78)] \
    + [(x, 37.2, 0) for x in (-70, -50, -10, 14, 32, 54, 74)] + [(-39.8, z, 270) for z in (-12, 14, -62, -78)] + [(46.2, z, 270) for z in (-14, -58, -76)] + [(x, z, y) for x, z, y in ((-8.6, 14.6, 90), (18.6, 14.6, 270), (-9, -73, 90), (19, -73, 270), (-9, -60, 90), (19, -60, 270), (-44.9, 57, 90), (48, 60, 180))]
for x, z, yaw in POSTS:
    put(f'post{len(S)}', Q.lamppost, x, z, yaw, (1, 4))


def edges():
    """The wall round the town with its gates, and the town that goes on behind it."""
    e = EDGE
    for q in (-1, 1):
        yaw = 90 if q > 0 else 270
        for z0, z1, lev, cuts in ((C1, ZT, 0.0, ((3.25, 6.0), (-27.75, 4.0))), (-e, C0, 0.0, ((-46.5, 6.0),)), (ZT, e, Y1, ((34.25, 5.6), (62, 4.2), (66.4, 4.2), (74, 4.2)))):
            c, l = (z0 + z1) / 2, z1 - z0
            put(f'edge{q}{z0}', Q.fence, q * e, c, yaw, (l + 1, 2), lev, L=l, gates=tuple((-q * (z - c), w + 1.2) for z, w in cuts))
            for z, w in cuts:
                put(f'gate{q}{z}', Q.gate, q * e, z, yaw, (w + 3, 2), lev, w=w)
        cuts = ((-42.5, 5.0), (43.5, 5.0)) if q < 0 else ()
        put(f'edge{q}', Q.fence, 0.0, q * e, 0 if q > 0 else 180, (2 * e + 1, 2), Y1 if q > 0 else 0.0, L=2 * e, gates=tuple((-x if q < 0 else x, w + 1.2) for x, w in cuts))
        for x, w in cuts:
            put(f'gate{q}{x}', Q.gate, x, q * e, 0, (w + 3, 2), Y1 if q > 0 else 0.0, w=w)
    rng = np.random.default_rng(11)
    walls = ('brick', 'render', 'white', 'block', 'ochre', 'brick', 'cream', 'rose', 'brick')
    k = 0
    for side in range(4):
        u = -96.0
        while u < 92:
            w = float(rng.uniform(9, 15))
            at = u + w / 2
            u += w + (0.0 if rng.random() < .55 else float(rng.uniform(1.5, 5)))
            d = float(rng.uniform(8.5, 11))
            o = EDGE + 4.0 + d / 2 + float(rng.uniform(0, 1.2))
            x, z, yaw = ((at, o, 0), (o, at, 90), (at, -o, 180), (-o, at, 270))[side]
            if side in (1, 3) and any(abs(at - c) < w / 2 + 3.2 for c in (3.25, 34.25, -46.5, 62, 66.4, 74)) or side in (1, 3) and abs(at + 35.5) < w / 2 + 2:
                continue
            if side == 2 and any(abs(at - c) < w / 2 + 2.5 for c in (-42.5, 43.5)):
                continue
            if max(abs(x), abs(z)) > HALF - 1 or (side in (1, 3) and abs(z) + w / 2 > 88):
                continue
            k += 1
            put(f'over{k}', Q.closed, x, z, yaw, (w, d), None, w=w, d=d, floors=int(rng.choice([2, 3, 3, 4])), wall=walls[int(rng.integers(len(walls)))], roof=('tiles', 'tiles', 'flat', 'tin')[int(rng.integers(4))], seed=k)


edges()


def kerbs(s):
    """Stones along the edges of the streets."""
    n = int(2 * EDGE / .5) + 1
    ax = np.linspace(-EDGE, EDGE, n)
    X, Z = np.meshgrid(ax, ax, indexing='ij')
    M_ = street(X, Z)
    lev = np.where(ax > ZT + .01, Y1, 0.0)
    ramp = lambda x, z: 40 < x < 47 and z > 13.5 and z < 20
    for axis in (0, 1):
        A = M_ if axis == 0 else M_.T
        for i in range(n - 1):
            for up in (True, False):                          # the street begins, ends
                e = (A[i] < A[i + 1]) if up else (A[i] > A[i + 1])
                j = 0
                while j < n:
                    if not e[j]:
                        j += 1
                        continue
                    k = j
                    while k + 1 < n and e[k + 1] and k - j < 23:
                        k += 1
                    at = ax[i] + .15 if up else ax[i + 1] - .15
                    a, b = ax[j] - (.35 if j == 0 or not e[j - 1] else .25), ax[k] + (.35 if k + 1 >= n or not e[k + 1] else .25)
                    c, l = (a + b) / 2, b - a
                    x, z = (at, c) if axis == 0 else (c, at)
                    y = Y1 if z > ZT else 0.0
                    if l > .8 and not ramp(x, z):
                        s.box((x, y - .13, z), (.3, .29, l) if axis == 0 else (l, .29, .3), mat='WarConcrete', solid=False)
                    j = k + 1


def stream(s):
    import alhambra as A
    m = (C0 + C1) / 2
    for i in range(8):
        a, b = -EDGE - 4 + (2 * EDGE + 8) * i / 8, -EDGE - 4 + (2 * EDGE + 8) * (i + 1) / 8
        A.water(s, a, b, m - 2.6, m + 2.6, BED - .13)


put('kerbs', kerbs, 0.0, 0.0, 0, (1, 1), 0.0)
put('stream', stream, 0.0, 0.0, 0, (1, 1), 0.0)
FLAT = ('kerbs', 'stream', 'culvert', 'cellar', 'track', 'platform', 'island', 'bridge', 'footbridge', 'down', 'mouth', 'quay', 'crossing')      # nothing of these darkens the ground beside it
PITS = [Q.pit(CULVERT['at'], 0, CULVERT['L'], CULVERT['run']), Q.pit(CELLAR['at'], 0, CELLAR['L'], CELLAR['run'])]
HOLES = PITS + [(CULVERT['at'][0], C1 + .25, 2.2, .7), (CELLAR['at'][0], ZT + .25, 2.2, .7)]         # no ground here: (x, z, w, d); the last two where the ways go through the walls
LAND = None


def make_land():
    g = L.Land(HALF, 0.5)
    g.set(lie)
    g.sheer = .08
    box = lambda cx, cz, w, d: (lambda x, z: np.minimum(w / 2 - np.abs(x - cx), d / 2 - np.abs(z - cz)))
    g.holes += [box(*h) for h in HOLES]
    g.dense += [(h[0], h[1], max(h[2], h[3]) / 2 + 0.7) for h in HOLES]
    return g


def ground(x, z):
    return LAND.y(x, z)


def raise_site(i):
    name, fn, (cx, cz), yaw, size, lev, seed, kw = S[i]
    if lev is None:
        lev = Y1 if cz > ZT else 0.0
    s = Block(name, (cx, lev, cz), yaw, size, seed=seed)
    fn(s, **kw)
    near, seen, far, pools = s.out()
    return dict(name=name, near=near, seen=seen, far=far, pools=pools, trims=s.trims(), plan=s.plan(), at=(cx, cz), yaw=yaw, size=size, fences=s.fence_places(),
                props=[(w, s.to_world(p)[0], (y + s.yaw) % 360, k) for w, p, y, k in s.props], marks={k: [s.to_world(p)[0] for p in v] for k, v in s.marks.items()})


# ---------------------------------------------------------------- what hangs over the streets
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


WIRES = [((-60, 9.4, -1), (-66, 9.0, 7.5)), ((-46, 8.6, -4), (-39, 6.2, -6)), ((-46, 9.4, 12), (-39, 9.0, 11)), ((-24, 6.4, -1), (-20, 9.0, 7.5)), ((24.5, 9.0, -3), (22.2, 9.4, -14)), ((26, 9.4, -1), (28, 12.0, 7.5)), ((40, 9.2, -6), (51, 5.0, -8)), ((60, 9.0, 7.5), (58, 5.2, -4)), ((-52, 9.0, -25), (-52, 4.6, -43.4)), ((36, 6.4, -25), (34, 9.4, -51.5))]
LINES = [((-72.2, -10.2), (-72.2, -16.4)), ((-79.0, -10.2), (-79.0, -16.4)), ((-60.0, -10.2), (-60.0, -16.4)), ((-30, -10.2), (-30, -16.4)), ((-22.4, -10.2), (-22.4, -16.4)), ((-56, 16.7), (-56, 22.0)), ((-76, 16.7), (-76, 22.0)), ((-20, 16.7), (-20, 20.9))]


def dressing():
    rng = np.random.default_rng(17)
    out = [wire(a, b, .5) for a, b in WIRES]
    for (x0, z0), (x1, z1) in LINES:
        y = float(ground(x0, z0)) + 4.7
        a, b = np.array((x0, y, z0)), np.array((x1, y, z1))
        out.append(wire(a, b, 0.12))
        n, d, u = np.linalg.norm(b - a), (b - a) / np.linalg.norm(b - a), 0.6
        while u < n - 1.2:
            w = rng.uniform(0.6, 1.2)
            out.append(V.cloth_sheet(a + d * u - (0, 0.06, 0), d, w, rng.uniform(0.8, 1.35), rng))
            u += w + rng.uniform(0.1, 0.8)
    return out


def far_town():
    """The rest of the town round about, seen from afar: brick and render under roofs of tiles, works with their chimneys."""
    rng = np.random.default_rng(5)
    sk = Skin()
    walls = [Q.brick(3.4), Q.render(3.4), Q.white(3.4), Q.brick(3.4), Q.blocks(3.4), Q.concrete(3.4)]
    for _ in range(620):
        a = rng.uniform(0, 2 * np.pi)
        q = 112 + 190 * rng.random() ** 1.5
        x, z = q * np.cos(a), q * np.sin(a)
        x, z = round(x / 17) * 17 + rng.uniform(-1.5, 1.5), round(z / 13) * 13 + rng.uniform(-1.2, 1.2)
        if max(abs(x), abs(z)) < 110:
            continue
        w, d, n = rng.uniform(9, 15), rng.uniform(8, 10.5), int(rng.choice([2, 2, 3, 3, 4]))
        if rng.random() < .3:
            w, d = d, w
        h, y, yaw = n * 3.2, float(lie(x, z)), float(rng.uniform(-3, 3))
        R = turn(yaw)
        at = lambda u, v, t: R @ np.array((u, v, t)) + (x, y, z)
        pic = walls[int(rng.integers(len(walls)))]
        u0, v0, u1, v1 = pic.r
        for (ax, az), (nx, nz), l, o in (((1, 0), (0, -1), w, d), ((-1, 0), (0, 1), w, d), ((0, 1), (1, 0), d, w), ((0, -1), (-1, 0), d, w)):
            P = lambda s_, v: at(ax * s_ * l / 2 + nx * o / 2, v, az * s_ * l / 2 + nz * o / 2)
            for k in range(n):
                sk.face([P(-1, k * 3.2 - (3 if k == 0 else 0)), P(1, k * 3.2 - (3 if k == 0 else 0)), P(1, k * 3.2 + 3.2), P(-1, k * 3.2 + 3.2)], R @ np.array((nx, 0, nz)), [(u0, v0), (u0 + (u1 - u0) * min(1, l / pic.w), v0), (u0 + (u1 - u0) * min(1, l / pic.w), v1), (u0, v1)], pic.mat, CLEAN)
            W = Q.WINDOW.r
            m = max(1, int(l / 2.8))
            for k in range(n):
                for i in range(m):
                    c = (-1 + 2 * (i + .5) / m) * l / 2
                    E = lambda e_, v: at(ax * (c + e_ * .55) + nx * (o / 2 + .04), v, az * (c + e_ * .55) + nz * (o / 2 + .04))
                    sk.face([E(-1, k * 3.2 + .9), E(1, k * 3.2 + .9), E(1, k * 3.2 + 2.4), E(-1, k * 3.2 + 2.4)], R @ np.array((nx, 0, nz)), [(W[0], W[1]), (W[2], W[1]), (W[2], W[3]), (W[0], W[3])], Q.WINDOW.mat, CLEAN)
        o, g = .4, min(w, d) / 2 * .6
        c = [at(-w / 2 - o, h, -d / 2 - o), at(w / 2 + o, h, -d / 2 - o), at(w / 2 + o, h, d / 2 + o), at(-w / 2 - o, h, d / 2 + o)]
        if w >= d:
            p, s_ = at(-w / 2 - o, h + g, 0), at(w / 2 + o, h + g, 0)
            f = [(c[0], c[1], s_, p), (c[2], c[3], p, s_)]
            e = [(c[1], c[2], s_), (c[3], c[0], p)]
        else:
            p, s_ = at(0, h + g, -d / 2 - o), at(0, h + g, d / 2 + o)
            f = [(c[1], c[2], s_, p), (c[3], c[0], p, s_)]
            e = [(c[0], c[1], p), (c[2], c[3], s_)]
        for q_ in f + e:
            nn = np.cross(q_[1] - q_[0], q_[2] - q_[0])
            nn = nn / np.linalg.norm(nn)
            if nn[1] < 0 or (abs(nn[1]) < .01 and nn @ (np.mean(q_, 0) - (x, y + h, z)) < 0):
                nn = -nn
            sk.face(list(q_), nn, [(v[0] * .5 + v[1] * .2, v[2] * .5 + v[1] * .3) for v in q_], 'RoofTiles' if len(q_) == 4 else 'Plaster', (0, float(rng.uniform(0, .25)), 1, 0))
    for x, z, h, r in ((-150, 60, 38, 2.4), (-164, 66, 38, 2.4), (170, 20, 44, 2.6), (120, 150, 34, 2.0), (-60, -170, 40, 2.4), (150, -110, 36, 2.2), (30, 210, 46, 2.8)):
        y = float(lie(x, z))
        sk.lathe(x, z, [(r, y - 3), (r * .62, y + h - 2), (r * .85, y + h - 1.6), (r * .85, y + h)], 10, 'CityBrick', CLEAN)
        sk.box((x + 16, y + 5, z), (24, 14, 13), 'CityBrick', 0)
    return sk.out()


# ---------------------------------------------------------------- the painted ground
LAWN = [(-12.4, 22.6, -84, -51.4), (-15.0, -9.4, 38.5, 53.0), (13.6, 21.4, 43.4, 53.0), (30.4, 57.0, 56.8, 59.8), (-84.2, -81.0, 38, 58.6), (-45.8, -39.6, 57.8, 59.4), (30.0, 84.2, 77.0, 84.2), (-46, 20, 77.2, 84.2)]
WALKS = [(3.4, 6.6, -84, -50), (-13, 23, -68.4, -65.6), (.2, 9.8, -72, -62), (-9.6, -5.2, -56.4, -50), (-9.8, -8.4, -80, -56), (18.4, 19.8, -80, -56), (-9.8, 19.8, -81, -79.4), (-11.4, -.6, 75.6, 84), (45.6, 58.6, 76, 84.2)]
YARDS = [(-84, -46, -16.6, -10), (-39, -15.4, -16.6, -10), (-84, -46, 16.4, 22.2), (-39, -10, 16.4, 21.0), (47.2, 60.4, 7.6, 30), (60.4, 84.4, 16.4, 22.2), (-46.0, -15.6, 38.4, 60), (44, 84.4, 37.4, 60), (-84, -46.4, -84, -50.4), (47, 84.4, -84, -50.4), (-39, -14, -84, -50.4), (-84.4, -47, 76, 84.4), (24.6, 40, -14.8, -11), (24.4, 40, 19.6, 22.2)]
SQUARE = (-10, 23.4, -12.4, 22)


def tiled(P, name, metres, sub=None):
    img = cv2.imread(name)[..., ::-1].astype(np.float32) / 255
    n = max(4, int(round(metres / P.px)))
    img = cv2.resize(img, (n, n), interpolation=cv2.INTER_AREA)
    u, v = ((P.x / metres) % 1.0) * n, (1 - (P.z / metres) % 1.0) * n
    return cv2.remap(np.pad(img, ((1, 1), (1, 1), (0, 0)), mode='wrap'), u + .5, v + .5, cv2.INTER_LINEAR)


def paint(g, built):
    from scipy.ndimage import map_coordinates, distance_transform_edt
    P = L.Paint(g)
    x, z, r = P.x, P.z, P.r
    col = lambda c, a=0.05, b=0.04: np.array(c) * (1 + a * r['small'][..., None] + b * r['mid'][..., None])
    area = lambda q, soft=0.1, rough=0.0: smooth(soft, -soft, np.maximum(np.maximum(q[0] - x, x - q[1]), np.maximum(q[2] - z, z - q[3])) + rough * r['mid'])
    # pavements of concrete flags everywhere, the square of setts laid in rings round the clock tower
    P.fill(np.array((0.400, 0.390, 0.370)))
    flag = np.maximum(np.abs((x / 1.2) % 1.0 - .5), np.abs((z / 1.2 + .5 * (np.floor(x / 1.2) % 2)) % 1.0 - .5)) * 2
    P.shade(1 - .15 * smooth(.88, .97, flag))
    P.shade(1 + .10 * (np.sin(np.floor(x / 1.2) * 12.9898 + np.floor(z / 1.2 + .5 * (np.floor(x / 1.2) % 2)) * 78.233) * 43758.5453 % 1.0 - .5))
    P.shade(1 + 0.07 * r['wide'] + 0.05 * r['mid'])
    P.grass = np.ones_like(x)
    sq = area(SQUARE, .1)
    cx, cz = x - 5.0, z - 12.0
    ring = np.hypot(cx, cz)
    P.shade(1 - .16 * sq * (np.abs((ring / 2.6) % 1.0 - .5) > .42) * (ring < 19))
    P.mix(np.array((0.40, 0.30, 0.25)), sq * .35 * ((np.floor(ring / 5.2) % 2) == 1) * (ring < 19))
    # yards of old asphalt and beaten earth
    asphalt = os.path.join(L.TEX, 'Asphalt.jpg')
    tar = tiled(P, asphalt, 5.0)
    tar = tar / tar.mean() * np.array((0.215, 0.212, 0.208))
    yard = np.zeros_like(x)
    for q in YARDS:
        yard = np.maximum(yard, area(q, .3, .25))
    P.mix(tar * 1.22 * (1 + 0.10 * r['wide'][..., None]), yard, 0.0)
    P.mix(col((0.36, 0.31, 0.25)), yard * np.clip(.25 + .5 * r['spots'] - .3 * r['wide2'], 0, .75), 0.0)
    # the streets
    st = np.zeros_like(x)
    for x0, x1, z0, z1 in STREETS:
        st = np.maximum(st, area((x0 - .28, x1 + .28, z0 - .28, z1 + .28), .06))
    st *= 1 - area((-200, 200, C0 - 1.2, C1 + 1.2), .05)
    P.mix(tar * (1 + 0.07 * r['wide'][..., None]), st, 0.0)
    for x0, x1, z0, z1 in STREETS:                            # where wheels run, and what drips between them
        along = (x1 - x0) > (z1 - z0)
        v, c = (z, (z0 + z1) / 2) if along else (x, (x0 + x1) / 2)
        inn = area((x0, x1, z0, z1), .05) * st
        P.shade(1 + .10 * inn * (np.exp(-((np.abs(v - c) - 1.45) / .33) ** 2)))
        P.shade(1 - .14 * inn * np.exp(-((v - c) / .5) ** 2) * (.6 + .4 * r['spots']))
    rng = np.random.default_rng(8)
    for _ in range(90):                                       # patches of newer tar
        q = STREETS[int(rng.integers(len(STREETS)))] if rng.random() < .7 else YARDS[int(rng.integers(len(YARDS)))]
        a, b = rng.uniform(q[0], q[1]), rng.uniform(q[2], q[3])
        w, d = rng.uniform(.6, 3.0), rng.uniform(.5, 1.8)
        P.shade(1 + float(rng.choice([-.22, -.16, .10])) * area((a - w / 2, a + w / 2, b - d / 2, b + d / 2), .06) * np.maximum(st, yard))
    # lines on the main street and at its crossings
    white_ = np.array((0.62, 0.61, 0.57))
    worn = np.clip(.62 + .35 * r['spots'] + .2 * r['small'], 0, .85)
    main = area((-84, 84, 0, 6.5), .02)
    P.mix(white_, main * (np.abs(z - 3.25) < .075) * ((x % 6.0) < 3.0) * (np.abs(x + 42.5) > 6) * (np.abs(x - 43.5) > 6) * worn)
    for c in (-37.4, -47.6, 38.4, 48.6, -8.0, 20.0):
        P.mix(white_, area((c - 1.3, c + 1.3, .6, 5.9), .03) * (((z - .6) % 1.06) < .53) * worn)
    for c in (-42.5, 43.5):
        for zc in (-2.0, 8.6, -23.4, -50.6):
            P.mix(white_, area((c - 2.1, c + 2.1, zc - 1.1, zc + 1.1), .03) * (((x - c + 2.1) % .94) < .47) * worn)
    # covers of the drains
    for x_, z_ in [(a, 2.0) for a in np.arange(-78, 80, 17.0)] + [(a, -46.5) for a in np.arange(-74, 80, 21.0)] + [(a, 34.4) for a in np.arange(-70, 80, 23.0)]:
        q = np.hypot(x - x_, z - z_)
        P.mix(np.array((0.12, 0.115, 0.11)), smooth(.42, .34, q))
        P.shade(1 + .5 * smooth(.09, .03, np.abs(q - .30)))
    # what stands on it
    plan = np.zeros(x.shape, bool)
    for bd in built:
        if bd['name'].startswith(FLAT):
            continue
        m, o, res, at, yaw = bd['plan']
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
    # the park and the green corners
    lawn, walk = np.zeros_like(x), np.zeros_like(x)
    for q in LAWN:
        lawn = np.maximum(lawn, area(q, .25, .4))
    for q in WALKS:
        walk = np.maximum(walk, area(q, .15, .12))
    lawn = lawn * (1 - walk) * smooth(.1, .5, dist)
    P.mix(col((0.40, 0.355, 0.28)), walk * area((-13, 23, -85, -51)), 0.0)
    P.mix(col((0.270, 0.225, 0.155)), lawn, 0.0)
    P.mix(col((0.185, 0.275, 0.090), 0.16, 0.12), lawn * np.clip(0.80 + 0.30 * r['spots'], 0, 1), 0.0)
    P.mix(np.array((0.290, 0.350, 0.130)), lawn * np.clip(0.5 * r['wide2'], 0, 0.45), 0.0)
    for x_, z_ in PLANES:                                     # earth round the trees of the streets
        if street(np.array(x_), np.array(z_)):
            continue
        P.mix(col((0.235, 0.190, 0.140)), smooth(.12, 0, np.maximum(np.abs(x - x_), np.abs(z - z_)) - .75), 0.0)
    # the canal's bed: wet concrete, silt, green where the water stands
    bed = area((-90, 90, C0, C1), .1)
    P.mix(col((0.250, 0.240, 0.205), .10, .10), bed, 0.0)
    P.mix(np.array((0.120, 0.150, 0.080)), bed * smooth(3.2, 1.8, np.abs(z - (C0 + C1) / 2) + .3 * r['mid']) * .7, 0.0)
    # dirt gathers along the walls, weeds in the joints
    P.shade(1 - 0.34 * smooth(0.8, 0.0, dist + .15 * r['mid']))
    P.mix(np.array((0.23, 0.27, 0.11)), smooth(0.6, 0.05, dist) * smooth(0.7, 1.5, r['spots'] + r['mid'] * 0.4) * 0.5 * (1 - st), None)
    P.shade(1 - .25 * np.clip(r['spots'] - .9, 0, 1) * (1 - lawn))
    # outside: streets between the houses, then meadows
    o = np.maximum(np.abs(x), np.abs(z))
    P.mix(P.tex('Meadow', 60.0) * np.array((0.80, 0.98, 0.62)), smooth(EDGE + 6, EDGE + 13, o + r['mid']), 0.0)
    P.rgb = np.clip(P.rgb, 0.03, 0.92)
    return P, dist, lawn


# ---------------------------------------------------------------- trees and grass
PLANES = [(-55, 7.0), (-70, 7.0), (-26, 7.0), (-80, 7.0), (-56, -.5), (-74, -.5), (-34, -.5), (52, -.5), (72, -.5), (60, 7.0), (76, 7.0), (-64, -43.2), (-48, -43.2), (-36, -43.2), (-12, -43.2), (0, -43.2), (10, -43.2), (26, -43.2), (50, -43.2), (68, -43.2),
          (-8.4, 11.0), (20.6, 11.0), (-8.4, 17.6), (20.6, 17.6), (-8.4, -9.4), (20.0, -9.4), (-60, 37.6), (-76, 37.6), (-9.0, 38.4), (13.0, 38.4), (24, 38.6), (46, 38.0), (64, 38.0), (80, 38.0)]
TREES = [('chinar', -8.6, -63.0, .62), ('chinar', 18.8, -63.6, .60), ('chinar', -6.0, -76.4, .58), ('chinar', 15.4, -76.0, .64), ('mulberry', -11.2, -71.0, 1.1), ('mulberry', 21.4, -70.4, 1.1), ('mulberry', -2.6, -82.6, 1.0), ('mulberry', 12.6, -82.8, 1.0), ('almond', 0.6, -57.6, 1.0), ('almond', 9.6, -57.2, 1.0), ('almond', 14.6, -55.0, .95), ('almond', -11.0, -58.6, .95),
         ('avenue', -13.0, 41.0, 1.0), ('mulberry', -13.6, 52.0, .9), ('mulberry', 18.8, 52.0, .9), ('poplar', -82.6, 41, .8), ('poplar', -82.6, 47, .85), ('poplar', -82.6, 53, .8), ('poplar', 34, 58.4, .8), ('poplar', 40, 58.4, .85), ('poplar', 52, 58.4, .8),
         ('mulberry', 32.0, 81.0, 1.0), ('mulberry', 64.0, 81.4, 1.1), ('mulberry', 76.0, 80.6, 1.0), ('mulberry', -22, 80.8, 1.1), ('mulberry', -34, 81.4, 1.0), ('mulberry', 12, 81.6, 1.0), ('almond', -67.0, -13.2, .9), ('mulberry', -34.6, -13.4, .85), ('almond', -77, 19.4, .8), ('mulberry', -40.6, -70, .9), ('mulberry', 40.6, -67.4, .9)]


def grow(dist_at, green_at, rng):
    trees = []

    def tree(kind, x, z, s=1.0):
        trees.append((kind, float(x), float(z), float(rng.uniform(0, 360)), float(s * rng.uniform(0.94, 1.06))))
    for x, z in PLANES:
        if not street(np.array(float(x)), np.array(float(z))):
            tree('avenue', x, z, 1.0)
    for k, x, z, s in TREES:
        tree(k, x, z, s)
    for _ in range(360):
        a, q = rng.uniform(0, 2 * np.pi), rng.uniform(100, 270)
        x, z = q * np.cos(a), q * np.sin(a)
        if max(abs(x), abs(z)) < 101:
            continue
        tree(rng.choice(['mulberry', 'poplar', 'almond', 'chinar'], p=[.45, .30, .15, .10]), round(x / 17) * 17 + 8 + rng.uniform(-1.5, 1.5), z, 1.0)
    grass = {}

    def tuft(cell, w, h, x, z, s, sway=0.5, y=None, shade=0.62, planes=2):
        m = grass.setdefault((int(np.floor(x / 24)), int(np.floor(z / 24))), plants.Mesh())
        plants.tuft(cell, w, h, planes, rng, m, (x, float(ground(x, z)) if y is None else y, z), rng.uniform(0, np.pi), s, tilt=rng.uniform(-0.15, 0.15), sway=sway, shade=shade)
    A_ = np.array([(q[1] - q[0]) * (q[3] - q[2]) for q in LAWN])
    for _ in range(2300):
        q = LAWN[rng.choice(len(LAWN), p=A_ / A_.sum())]
        x, z = rng.uniform(q[0], q[1]), rng.uniform(q[2], q[3])
        if dist_at(x, z) < .25 or green_at(x, z) < .5:
            continue
        tuft('green', .9, .30, x, z, rng.uniform(.7, 1.25))
    for _ in range(1500):                                     # weeds at the feet of the walls, by the rails, on the canal's banks
        f = rng.random()
        if f < .25:
            x, z = rng.uniform(-84, 84), float(rng.choice([59.7, 64.2, 71.9, 76.2])) + rng.uniform(-.35, .35)
        elif f < .45:
            x, z = rng.uniform(-84, 84), float(rng.choice([C0 + .5, C1 - .5, -37.6, -33.4])) + rng.uniform(-.4, .4)
        else:
            x, z = rng.uniform(-84, 84), rng.uniform(-84, 84)
            if not .08 < dist_at(x, z) < .45 or street(np.array(x), np.array(z)):
                continue
        if any(abs(x - h[0]) < h[2] / 2 + .4 and abs(z - h[1]) < h[3] / 2 + .4 for h in HOLES):
            continue
        tuft('green', .6, .26, x, z, rng.uniform(.6, 1.2))
    return trees, grass


# ---------------------------------------------------------------- the places shown, ammunition, things in the streets
VIEWS = [      # name, time of day, from, to (height None: a man's eyes there)
    ('square', 0, (-7.0, None, -7.0), (6, 7.0, 13)), ('main-street', 0, (-36.0, None, 4.4), (10, 5.0, 4.0)), ('great-stair', 0, (13.0, None, 13.4), (3, 4.4, 28)), ('from-the-clock', 0, (3.6, 17.7, 9.4), (-14, 2, -34)), ('from-the-clock-north', 0, (6.0, 17.7, 14.6), (-14, 4, 60)),
    ('canal', 0, (18.0, None, -42.0), (-24, 0.6, -31)), ('canal-bed', 0, (-10.0, -1.6, -32.6), (30, 0.4, -36)), ('footbridge', 0, (5.4, None, -46.0), (5.0, 4.6, -24)), ('culvert', 0, (-13.9, -1.5, -30.2), (-13.8, -1.0, -20)), ('tenements', 0, (-47.6, None, -13.4), (-74, 4.0, -13)),
    ('court', 0, (-81.6, None, -11.4), (-58, 3.4, -15)), ('west-street', 0, (-41.2, None, -22.0), (-43.4, 5.0, 22)), ('garages', 0, (-58.6, None, 21.4), (-78, 3.4, 25)), ('hotel', 0, (17.4, None, 1.4), (31, 7.6, 13)), ('market', 0, (47.0, None, 1.6), (66, 4.2, -13)), ('market-inside', 0, (52.6, None, -12.2), (76, 2.6, -11)),
    ('workshops', 0, (59.8, None, 24.2), (52, 4.0, 12)), ('ramp', 0, (42.4, None, 9.6), (45, 6.0, 34)), ('upper-street', 0, (-12.0, None, 33.0), (-70, 7.0, 42)), ('mill', 0, (-38.6, None, 40.2), (-60, 8.0, 46)), ('mill-inside', 0, (-49.4, 5.4, 45.0), (-74, 5.4, 52)), ('mill-roof', 0, (-78.6, 14.1, 42.2), (-30, 6, 38)),
    ('station', 0, (-7.4, None, 36.4), (4, 7.0, 48)), ('platform', 0, (17.4, 5.7, 58.2), (-14, 5.4, 55.6)), ('rails', 0, (30.0, None, 61.0), (-20, 6.0, 66)), ('from-the-bridge', 0, (24.8, 9.8, 66.0), (-30, 4.0, 62)), ('water-tower', 0, (52.0, None, 39.6), (38, 11.0, 49)), ('from-the-water-tower', 0, (34.6, 14.9, 44.0), (0, 4, 10)), ('depot', 0, (50.6, None, 49.6), (70, 6.4, 52)),
    ('park', 0, (-6.4, None, -80.6), (8, 3.0, -62)), ('unfinished', 0, (-37.8, None, -49.0), (-26, 5.0, -58)), ('halls', 0, (-49.6, None, -67.6), (-70, 5.0, -62)), ('boilers', 0, (47.6, None, -51.6), (68, 6.0, -60)), ('tanks', 0, (48.0, None, -69.4), (66, 3.6, -78)), ('roofs', 0, (-17.0, 15.6, -4.0), (30, 6, 8)), ('house-inside', 0, (-26.0, 1.8, 14.6), (-36, 1.5, 9.0)),
    ('sunset-square', 1, (18.4, None, -10.4), (2, 8.0, 14)), ('sunset-canal', 1, (-35.0, None, -42.0), (10, 1.0, -32)), ('night-square', 2, (-7.0, None, -7.0), (6, 7.0, 13)), ('all', 0, (92, 86, -128), (-4, 0, 0)), ('all-north', 0, (-40, 80, 130), (0, 0, 10)),
]
AMMO = [(-59.6, -13.0), (-25.6, -13.6), (13.4, -10.8), (32.0, -13.0), (56.4, -16.6), (78.0, 19.4), (-50.0, 19.2), (-12.4, 19.0), (50.6, 24.6), (-72.0, 45.4), (-27.6, 47.4), (13.8, 47.4), (53.6, 47.0), (-14.4, 70.2), (36.4, 79.6), (-60.6, -67.4), (-24.6, -68.6), (5.0, -81.6), (40.0, -68.0), (62.6, -69.4), (28.0, -32.0), (-40.0, 80.4)]
THINGS = [('car', -30, 5.4, 88, 1), ('car', 16.4, 1.2, 272, 1), ('car', -64, 1.3, 268, 1), ('car', 74, 5.3, 92, 1), ('car', 57, 1.2, 275, 1), ('car', -20, -44.7, 90, 1), ('car', 30, -48.4, 268, 1), ('car', -76, -48.2, 90, 1), ('car', 13.6, 39.4, 200, 1), ('car', -9.0, 36.0, 92, 1), ('car', 72, 32.6, 270, 1), ('car', 42.2, -62, 2, 1), ('car', -41.2, -58, 182, 1), ('car', -56.6, 19.4, 80, 1),
          ('cart', -7.6, -10.0, 60, 1), ('cart', 48.6, -9.6, 10, 1), ('cart', 49.0, -18.4, 160, 1), ('cart', 10.8, 20.2, 100, 1), ('military', -50.6, -14.8, 90, 1), ('military', 52.4, 42.0, 20, 1), ('military', -26.4, -70.0, 60, 1),
          ('CL:Road_block_v1', -36.0, 3.6, 90, 1), ('CL:Road_block_v1', 36.4, 2.4, 80, 1), ('CL:Road_block_v1', 36.8, -46.8, 96, 1), ('CL:Road_block_v1', -34.6, -46.0, 88, 1), ('CL:Road_block_v1', -2.6, -3.2, 20, 1), ('CL:Road_block_v1', 12.6, -3.4, 160, 1), ('CL:Road_block_v1', 5.0, 34.6, 0, 1), ('CL:Road_block_v1', -56.6, 34.8, 90, 1), ('CL:Road_block_v1', 53.6, 34.0, 84, 1),
          ('CL:Dumpsters_v1_garbadge', -51.0, -11.2, 0, 1), ('CL:Dumpsters_v1_garbadge', -70.0, 18.0, 0, 1), ('CL:Dumpsters_v1_garbadge', 36.0, -12.2, 0, 1), ('CL:Dumpsters_v1_garbadge', 23.6, 16.0, 90, 1), ('CL:Dumpsters_v1_garbadge', -28.0, 17.8, 0, 1), ('CL:Dumpsters_v1_garbadge', 26.0, -67.6, 90, 1), ('CL:Dumpsters_v1_garbadge', 70.0, 18.0, 0, 1),
          ('CL:Oil_tank_v2', 49.4, 27.4, 0, 1), ('CL:Oil_tank_v2', 52.0, 27.4, 40, 1), ('CL:Oil_tank_v2', 54.6, 27.4, 90, 1), ('CL:Pipes_set_v1_V_set_v2', 57.0, 28.0, 90, 1), ('CL:Generator_v1', 58.4, 24.8, 90, 1), ('CL:Electric_box_v2', -46.8, 19.0, 90, 1), ('CL:Electric_box_v1', 40.6, 20.0, 270, 1), ('CL:Electric_box_v2', -15.6, 46.6, 90, 1),
          ('CL:Pipes_set_v1_H_set_v1', 76.0, -35.6, 0, 1), ('CL:Pipes_set_v1_H_set_v1', 76.0, -49.3, 0, 1),
          ('CL:Cargo_container_v1_LD2close', -52.0, -55.0, 90, 1), ('CL:Cargo_container_v1_LD2through', -52.4, -70.0, 90, 1), ('CL:Cargo_container_v1_LD2close', -55.6, -78.0, 90, 1), ('CL:Cargo_container_v1_LD2close', -74.0, -67.4, 0, 1), ('CL:Cargo_container_v1_LD2through', -64.0, -67.4, 0, 1),
          ('CL:Cargo_container_v1_LD2close', 53.0, 43.6, 90, 1), ('CL:Cargo_container_v1_LD2through', 50.0, 55.0, 0, 1), ('CL:Cargo_container_v1_LD2close', 78.0, 41.4, 0, 1), ('CL:Cargo_container_v1_LD2close', 66.6, 41.6, 8, 1), ('CL:Cargo_container_v1_LD2close', 70.0, 80.6, 0, 1), ('CL:Cargo_container_v1_LD2through', 20.0, 80.4, 0, 1), ('CL:Cargo_container_v1_LD2close', -28.0, 80.6, 4, 1),
          ('CL:Palet_v1_set', -20.0, 45.0, 10, 1), ('CL:Palet_v1_set', -23.6, 46.2, 50, 1), ('CL:Wooden_box_v1_LD2', -40.4, 46.0, 30, 1), ('CL:Wooden_box_v1_LD2square', -41.4, 48.2, 10, 1), ('CL:Wooden_box_v1_LD2', -44.0, 53.0, 90, 1), ('CL:Barrel_v3_quadro', -26.4, 50.6, 0, 1), ('CL:Barrel_v1_LD2', -44.4, 41.0, 0, 1), ('CL:Generator_v1', -28.4, 56.6, 90, 1),
          ('CL:Barrel_v3_quadro', 49.6, 24.0, 20, 1), ('CL:Palet_v1_set', 59.4, 20.0, 0, 1), ('CL:Wooden_box_v1_LD2', -58.6, -50.9, 0, 1), ('CL:Wooden_box_v1_LD2square', -48.4, -62.6, 20, 1), ('CL:Palet_v1_set', -56.2, -62.4, 80, 1), ('CL:Palet_v1_set', -16.0, -66.6, 15, 1), ('CL:Palet_v1_set', -20.0, -69.4, 70, 1), ('CL:Wooden_box_v1_LD2', -36.0, -67.8, 5, 1), ('CL:Barrel_v3_quadro', 49.6, -66.0, 0, 1), ('CL:Wooden_box_v1_LD2', 52.0, -68.4, 90, 1), ('CL:Palet_v1_set', 63.4, -70.0, 30, 1), ('CL:Generator_v1', 78.0, -66.6, 0, 1), ('CL:Barrel_v3_quadro', 63.6, -82.4, 0, 1),
          ('CL:Wooden_box_v1_LD2square', -80.0, -13.4, 30, 1), ('CL:Barrel_v1_LD2', -72.4, -15.6, 0, 1), ('CL:Wooden_box_v1_LD2', -37.4, -12.0, 80, 1), ('crate', -62.4, -15.8, 20, 1), ('tyre', -63.4, 20.8, 0, 1), ('tyre', -62.8, 20.4, 60, 1), ('barrel', -47.4, 20.8, 0, 1), ('barrel', 60.0, 20.9, 0, 1), ('tyre', 61.8, 21.2, 0, 1),
          ('basket', 49.0, -6.6, 0, 1), ('sack', 49.8, -6.0, 0, 1), ('sack_b', 50.2, -6.8, 40, 1), ('melons', 49.4, -14.8, 0, 1), ('crate_b', 49.2, -16.0, 50, 1), ('CL:Wooden_box_v1_LD2', -12.6, 70.6, 0, 1), ('CL:Wooden_box_v1_LD2', 60.4, 77.4, 0, 1)]
RAISED = {(-12.6, 70.6): Y1 + .5}


def build(workers=4):
    global LAND
    t = time.time()
    LAND = make_land()
    jobs = sorted(range(len(S)), key=lambda i: -S[i][4][0] * S[i][4][1])
    with get_context('fork').Pool(workers) as pool:
        built = pool.map(raise_site, jobs, chunksize=1)
    big = sorted(((sum(len(m['f']) for m in b['near'] + b['seen']), sum(len(m['f']) for m in b['far']), b['name']) for b in built), key=lambda b: -b[0])
    print('buildings %.1f s' % (time.time() - t), sum(b[0] for b in big), sum(b[1] for b in big), big[:12], flush=True)
    ter = LAND.mesh(0.05)
    print('land', len(ter['f']), '%.1f s' % (time.time() - t), flush=True)
    P, dist, green = paint(LAND, built)
    idx = lambda x, z: (int(np.clip((z + HALF) / P.px, 0, P.size - 1)), int(np.clip((x + HALF) / P.px, 0, P.size - 1)))
    trees, grass = grow(lambda x, z: dist[idx(x, z)], lambda x, z: green[idx(x, z)], np.random.default_rng(77))
    print('painted and planted %.1f s, trees %d' % (time.time() - t, len(trees)), flush=True)
    near = V.join([m for b in built for m in b['near']])
    skin = V.join([m for b in built for m in b['seen']])
    far = V.join([m for b in built for m in b['far']])
    pools = V.join([m for b in built for m in b['pools']])
    parts = [m for b in built for m in b['trims']] + dressing()
    trim = V.join(parts)
    solid = np.concatenate([np.full(len(m['f']), m['collide']) for m in parts])
    L.shade_corners([near, skin, far, ter, trim], [near, skin, trim, ter])
    print('shaded %.1f s: near %d + %d, far %d, trim %d' % (time.time() - t, len(near['f']), len(skin['f']), len(far['f']), len(trim['f'])), flush=True)
    return dict(built=built, near=near, skin=skin, far=far, trim=trim, solid=solid, ter=ter, paint=P, trees=trees, grass=grass, pools=pools)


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
    ham = far_town()
    for mt in np.unique(ham['m']):
        f.mesh(f'Quarter_{MATERIALS[mt]}', dict(ham, f=ham['f'][ham['m'] == mt], m=ham['m'][ham['m'] == mt]), MATERIALS[mt], lod=-1, collide=False, cast=False)
    for (a, b), m in R['grass'].items():
        f.mesh(f'Grass_{a}_{b}', m.out(), 'Leaves', lod=2, group=f'g{a}_{b}', collide=False, cast=False)
    at = lambda x, z: float(lie(x, z)) if max(abs(x), abs(z)) > HALF else float(ground(x, z))
    V.plant(f, R['trees'], at, PLAY)
    for b in R['built']:
        for what, p, yaw, k in b['props']:
            f.info['places'].append(dict(model=str(what), at=[float(v) for v in p], yaw=float(yaw), scale=float(k), tree=False, crown=[], trunk=[], far=False))
    for what, x, z, yaw, k in THINGS:
        f.info['places'].append(dict(model=what, at=[x, RAISED.get((x, z), float(ground(x, z))), z], yaw=yaw, scale=k, tree=False, crown=[], trunk=[], far=False))
    eye = lambda q, h: [float(q[0]), float(ground(q[0], q[2])) + h if q[1] is None else float(q[1]), float(q[2])]
    for name, t, a, b in VIEWS:
        f.info['views'].append(dict(name='oldtown-' + name, time=t, eye=eye(a, 1.7), to=eye(b, 1.2)))
    pt = lambda kind, x, z, yaw=0.0, y=None, **k: f.info['points'].append(dict(kind=kind, at=[float(x), float(ground(x, z)) if y is None else float(y), float(z)], yaw=float(yaw), **k))
    for x, z in AMMO:
        pt('ammo', x, z, (x * 37) % 360, RAISED.get((-12.6, z)) if z == 70.2 else None)
    for b in R['built']:
        for p in b['marks'].get('lamp', []):
            pt('lamp', p[0], p[2], 0, p[1])
        for kind, p, size, yaw in b['fences']:
            pt(kind, p[0], p[2], yaw, p[1], size=size)
    f.info['size'] = [HALF, PLAY]
    f.save(os.path.join(OUT, 'City.bytes'))
    country_().join(R['paint'], 10.0)
    R['paint'].save(os.path.join(OUT, 'textures', 'City_ground'))
    country_().save(os.path.join(OUT, 'textures', 'City_country'))
    print('file %.2f MB, meshes %d, places %d' % (os.path.getsize(os.path.join(OUT, 'City.bytes')) / 1e6, len(f.info['meshes']), len(f.info['places'])))


if __name__ == '__main__':
    write(build())
