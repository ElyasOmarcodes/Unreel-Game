"""
What the Old Town is built of (city.py puts it together), in Steel City's manner and with its pictures: houses of red and
white brick, block and render, shops with shutters, the clock tower, the brick mill, the station with its wagons, garages,
the market hall, bridges, stairs, walls. Everything stands and is whole; a little rust, a little rain.
Built with crisp.Block (straight edges). Steel City's own things stand in it as props 'CL:<name>' (cityparts.py).
"""
import numpy as np
from crisp import Hole, door, Atlas, Tile, CLEAN, _plain
from kit import M, MATERIALS

I1, I2, I3, I4 = 'CL_Hangar_v1', 'CL_Hangar_v2', 'CL_Hangar_v3', 'CL_Hangar_v4'
PIPE, UNI, FEN, SET, PAL = 'CL_Industrial_pipe_v1', 'CL_UNIConcrete_wall_v1', 'CL_Concrete_fence_v1', 'CL_Pipes_set_v1', 'CL_Palet_v1'
H = 3.4                                        # a storey
F = 0.12                                       # the ground floor over the street


# ---------------------------------------------------------------- walls: a storey of each
def brick(h=H, low=False):
    return Atlas(PIPE, 0, .02, 1, .02 + .165 * h, 3.3, h, flip=False) if low else Atlas(PIPE, 0, .30, 1, .30 + min(.66, .165 * h), 3.3, h, flip=False)


def white(h=H, low=False):
    return Atlas(I4, .004, .006 if low else .10, .84, .50, 8.0, h)


def blocks(h=H, low=False):
    return Atlas(I2, .018, .605, .438, .947, 4.6, h)


def render(h=H, low=False):
    return Atlas(FEN, .012, .468, .60, .905, 4.6, h) if not low else Atlas(FEN, .012, .012, .60, .435, 4.8, h)


def concrete(h=H, low=False):
    return Atlas(UNI, 0, .02 if low else .08, 1, .74, 8.0, h, flip=False)


def tin(kind, h):
    r = dict(white=(I2, .003, .014, .478, .465, 5.6), peel=(I3, .002, .02, .475, .495, 5.6), rust=(I3, .578, .02, .998, .385, 4.8), red=(I3, .578, .505, .955, .765, 4.8), brown=(I1, .115, .075, .995, .333, 9.5), light=(I4, .004, .553, .648, .633, 9.0), dark=(I2, .50, .005, .655, .168, 2.4), teal=(I3, .003, .885, .232, .998, 3.4),
             strip=(I4, .004, .553, .648, .772, 9.6))[kind]
    return Atlas(*r[:5], r[5], h)


WASH = dict(ochre='PlasterOchre', rose='PlasterRose', blue='PlasterBlue', cream='Plaster')
WALLS = dict(brick=brick, white=white, block=blocks, render=render, concrete=concrete)


def face(kind, h=H, low=False):
    return WALLS[kind](h, low) if kind in WALLS else WASH[kind] if kind in WASH else tin(kind, h)


# single things out of the pictures
WINDOW = Atlas(I2, .598, .176, .657, .327, 1.0, 1.5)                    # six panes, upright
WIDE = Atlas(I3, .243, .908, .478, .992, 2.3, 1.0)
LOUVRE = Atlas(I4, .012, .905, .265, .985, 1.6, .8)
STEEL = Atlas(I4, .853, .004, .997, .266, 1.1, 2.15)
CROSS = Atlas(I3, .003, .512, .233, .858, 2.5, 3.0)
TEAL = Atlas(I3, .243, .518, .443, .762, 2.3, 2.5)
ROLL = Atlas(I2, .703, .645, .997, .995, 3.0, 2.9)
GARAGE = Atlas(I2, .669, .004, .998, .325, 3.2, 3.0)
REDDOOR = Atlas(I1, .236, .345, .492, .65, 2.8, 3.0)
SLIDE = Atlas(I4, .656, .548, .998, .79, 4.6, 3.1)
RUST = Atlas(SET, .312, .01, .395, .99, .6, 6.0)
PIPEW = Atlas(SET, .41, .33, .80, .68, 3.0, 2.4)
PLANKS = Atlas(PAL, .0, .02, 1, .60, 2.4, 1.7)
BOARDS = Atlas('CL_Wooden_box_v1', .02, .06, .76, .68, 2.2, 2.0)
TARMAC = Tile('CL_Seamless_asphalt_v1', 5.0)
CEIL = Atlas(I4, .435, .79, .588, .995, 2.4, 3.2)
POURED = 'WarConcrete'                                                 # a poured floor
EDGE = 'WarConcrete'
SIDE = dict(s=((1, 0), (0, -1)), n=((-1, 0), (0, 1)), e=((0, 1), (1, 0)), w=((0, -1), (-1, 0)))      # to the right as one looks at it, outwards


def _sk(s, solid, far):
    return ((s.near if solid else s.seen),) + ((s.far,) if far else ())


def pane(s, x, y, z, side, w, h, pic, proud=.03, far=True, solid=False):
    """A picture on a wall: a shut door, a window. (x, z) on the wall's face, y its foot."""
    (ex, ez), (nx, nz) = SIDE[side]
    u0, v0, u1, v1 = pic.r
    q = [(x + ex * a * w / 2 + nx * proud, y + b * h, z + ez * a * w / 2 + nz * proud) for a, b in ((-1, 0), (1, 0), (1, 1), (-1, 1))]
    for sk in _sk(s, solid, far):
        sk.face(q, (nx, 0, nz), [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], pic.mat, CLEAN)


def leaf(s, x, y, z, yaw, w, h, pic, far=False):
    """A door's leaf standing open: hung at (x, z), going out along yaw."""
    a = np.radians(yaw)
    e, n = np.array((np.sin(a), np.cos(a))), np.array((np.cos(a), -np.sin(a)))
    u0, v0, u1, v1 = pic.r
    for sk in _sk(s, False, far):
        for q in (-1, 1):
            o = n * .025 * q
            pts = [(x + e[0] * k * w + o[0], y + b * h, z + e[1] * k * w + o[1]) for k, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
            sk.face(pts, (n[0] * q, 0, n[1] * q), [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], pic.mat, CLEAN)


def abox(s, c, size, pic, yaw=0.0, solid=True, far=True, lie=False):
    """A box with a picture on each side (as much of it as the side is long), upright; lie: turned on its side."""
    from kit import box_mesh, turn
    b = box_mesh(size)
    if not lie:
        b['uv'] = np.where(np.abs(b['n'][:, 1:2]) > .5, b['p'][:, [0, 2]], np.stack([np.where(np.abs(b['n'][:, 0]) > .5, b['p'][:, 2], b['p'][:, 0]), b['p'][:, 1]], 1))
    R = turn(yaw)
    p = (R @ b['p'].T).T + np.asarray(c, float)
    n = (R @ b['n'].T).T
    u0, v0, u1, v1 = pic.r
    for sk in _sk(s, solid, far):
        k = len(sk.p)
        uv = b['uv'] - np.repeat(b['uv'].reshape(-1, 4, 2).min(1), 4, axis=0)
        big = np.repeat(uv.reshape(-1, 4, 2).max(1), 4, axis=0)
        su, sv = np.maximum(big[:, 0], pic.w), np.maximum(big[:, 1], pic.h)
        sk.p += list(p)
        sk.n += list(n)
        sk.uv += [(u0 + (u1 - u0) * a / x, v0 + (v1 - v0) * q / y) for (a, q), x, y in zip(uv, su, sv)]
        sk.c += [CLEAN] * len(p)
        sk.f += [tuple(t + k) for t in b['f']]
        sk.m += [M[pic.mat]] * len(b['f'])


def bar(s, a, b, t=.06, mat='Iron', collide=False, uv=None):
    """A thin beam from a to b."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    l = np.linalg.norm(d)
    s.beam((a + b) / 2, (t if np.isscalar(t) else t[0], t if np.isscalar(t) else t[1], l), float(np.degrees(np.arctan2(d[0], d[2]))), mat, tilt=float(-np.degrees(np.arcsin(d[1] / l))), collide=collide, uv=uv)


def rail(s, a, b, y, h=1.0, y1=None, every=1.6, solid=True, mat='Iron'):
    """An iron railing from a to b (x, z), its foot at y (y1 at the other end). Solid: nobody walks through it."""
    a, b = np.array(a, float), np.array(b, float)
    y1 = y if y1 is None else y1
    L = np.hypot(*(b - a))
    n = max(1, int(round(L / every)))
    P = lambda t, up: (a[0] + (b[0] - a[0]) * t, y + (y1 - y) * t + up, a[1] + (b[1] - a[1]) * t)
    for i in range(n + 1):
        bar(s, P(i / n, -.05), P(i / n, h + 1e-3), .045, mat)
    bar(s, P(0, h), P(1, h), .06, mat)
    bar(s, P(0, h * .52), P(1, h * .52), .035, mat)
    if solid:                                                       # what stops a man (never seen)
        s.fences.append((np.array(P(.5, 0)), (.12, h + abs(y1 - y) / 2, L), float(np.degrees(np.arctan2(*(b - a))))))


def tinroof(s, x0, x1, z0, z1, y, rise, axis='x', over=.45, pic=None, low=None, under=True, ends=None, t=.4, thick=.07):
    """A pitched roof of corrugated sheets, the ridge along axis; seen from below too. ends: the walls under its gables (a face)."""
    pic = pic or tin('rust', 3.6)
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    hu, hv = ((x1 - x0) / 2, (z1 - z0) / 2) if axis == 'x' else ((z1 - z0) / 2, (x1 - x0) / 2)
    at = (lambda u, h, v: np.array((cx + u, h, cz + v))) if axis == 'x' else (lambda u, h, v: np.array((cx + v, h, cz + u)))
    g = rise / hv
    U = hu + over
    n = max(1, int(round(2 * U / pic.w)))
    sl = np.hypot(hv + over, (hv + over) * g)
    m = max(1, int(round(sl / pic.h)))
    u0, v0, u1, v1 = pic.r
    ip = low or tin('light', 3.0)
    for lod in (0, 1):
        sk = s.near if lod == 0 else s.far
        nn_, mm = (n, m) if lod == 0 else (max(1, n // 2), m)
        for q in (-1, 1):
            N = at(0, 1, q * g) - at(0, 0, 0)
            N = N / np.linalg.norm(N)
            for i in range(nn_):
                a, b = -U + 2 * U * i / nn_, -U + 2 * U * (i + 1) / nn_
                for j in range(mm):
                    c, d = j / mm, (j + 1) / mm
                    pts = [(u, y + rise - (hv + over) * g * k, q * (hv + over) * k) for u, k in ((a, d), (b, d), (b, c), (a, c))]
                    fl = (i % 2 == 1)
                    uv = [((u1 if (k in (1, 2)) != fl else u0), (v0 if k < 2 else v1)) for k in range(4)]
                    sk.face([at(*p) for p in pts], N, uv, pic.mat, CLEAN)
                    if under and lod == 0:
                        w0, w1, w2, w3 = ip.r
                        uv2 = [((w2 if (k in (1, 2)) else w0), (w1 if k < 2 else w3)) for k in range(4)]
                        sk.face([at(p[0], p[1] - thick, p[2]) for p in pts], -N, uv2, ip.mat, CLEAN)
            # its edges
            e = [(-U, 1), (U, 1)]
            pts = [at(u, y + rise - (hv + over) * g - o, q * (hv + over)) for (u, _), o in ((e[0], thick), (e[1], thick), (e[1], 0), (e[0], 0))]
            sk.face(pts, at(0, 0, q) - at(0, 0, 0), [(0, 0), (1, 0), (1, .1), (0, .1)], 'Iron', CLEAN)
            for w in (-1, 1):
                pts = [at(w * U, y + rise - o, 0) if k == 0 else at(w * U, y + rise - (hv + over) * g - o, q * (hv + over)) for k, o in ((0, thick), (1, thick), (1, 0), (0, 0))]
                sk.face(pts, at(w, 0, 0) - at(0, 0, 0), [(0, 0), (1, 0), (1, .1), (0, .1)], 'Iron', CLEAN)
    bar(s, at(-U, y + rise + .02, 0), at(U, y + rise + .02, 0), (.42, .07), 'Iron')
    if ends:
        for w in (-1, 1):
            for sk in (s.near, s.far):
                for o, sg in ((0, 1), (t, -1)):
                    uu = w * (hu - o)
                    pic2 = ends if isinstance(ends, Atlas) else None
                    pts = [(uu, y, -hv), (uu, y, hv), (uu, y + rise - .02, 0)]
                    if pic2:
                        a0, b0, a1, b1 = pic2.r
                        k = max(1, 2 * hv / pic2.w)
                        # the gable in strips as wide as the picture
                        cuts = np.linspace(-hv, hv, int(np.ceil(k)) + 1)
                        if not np.isclose(cuts, 0).any():
                            cuts = np.sort(np.append(cuts, 0))
                        for c, d in zip(cuts[:-1], cuts[1:]):
                            hh = lambda v: rise * (1 - abs(v) / hv)
                            sp = d - c
                            f_ = min(1, sp / pic2.w)
                            tt = lambda v: b0 + (b1 - b0) * min(1, v / max(pic2.h, rise))
                            sk.face([at(uu, y, c), at(uu, y, d), at(uu, y + hh(d) - .02, d), at(uu, y + hh(c) - .02, c)], (at(w * sg, 0, 0) - at(0, 0, 0)), [(a0, b0), (a0 + (a1 - a0) * f_, b0), (a0 + (a1 - a0) * f_, tt(hh(d))), (a0, tt(hh(c)))], pic2.mat, CLEAN)
                    else:
                        sk.face([at(*p) for p in pts], (at(w * sg, 0, 0) - at(0, 0, 0)), [(-hv, 0), (hv, 0), (0, rise)], ends, CLEAN)


def truss(s, x0, x1, z, y, rise, axis='x'):
    """An iron truss under a roof, from x0 to x1 at z (axis z: from z0 to z1 at x)."""
    P = (lambda u, h: (u, h, z)) if axis == 'x' else (lambda u, h: (z, h, u))
    m = (x0 + x1) / 2
    bar(s, P(x0, y), P(x1, y), .12)
    for e in (x0, x1):
        bar(s, P(e, y), P(m, y + rise - .15), .12)
        bar(s, P((e + m) / 2, y), P((e + m) / 2, y + rise / 2 - .1), .07)
        bar(s, P((e + m) / 2, y + rise / 2 - .1), P(m, y), .07)
    bar(s, P(m, y), P(m, y + rise - .15), .07)


def window(s, x, y, z, side, w, h, t=.35, shut=False, sill=True, frame='Iron', bars=True):
    """What belongs to an opening in a wall (x, z on its outer face): sill, lintel, iron frame; shut: a picture of panes in it."""
    (ex, ez), (nx, nz) = SIDE[side]
    yaw = 0 if side in 'sn' else 90
    if sill:
        s.beam((x + nx * .04, y - .06, z + nz * .04), (w + .3, .12, .22), yaw, EDGE)
        s.beam((x + nx * .015, y + h + .12, z + nz * .015), (w + .4, .24, .07), yaw, EDGE)
    if shut:
        pane(s, x, y, z, side, w, h, WINDOW if w < 1.5 else WIDE, .012)
        return
    o = -t * .45
    c = (x + nx * o, z + nz * o)
    for q in (-1, 1):
        s.beam((c[0] + ex * q * (w / 2 - .03), y + h / 2, c[1] + ez * q * (w / 2 - .03)), (.06, h, .06), yaw, frame)
        s.beam((c[0], y + h / 2 + q * (h / 2 - .03), c[1]), (w, .06, .06), yaw, frame)
    if bars:
        s.beam((c[0], y + h * .68, c[1]), (w, .045, .045), yaw, frame)
        s.beam((c[0], y + h * .84, c[1]), (.04, h * .32, .04), yaw, frame)


def conditioner(s, x, y, z, side):
    (ex, ez), (nx, nz) = SIDE[side]
    s.prop('CL:Conditioner_v1', (x + nx * .36, y, z + nz * .36), dict(s=180, n=0, e=90, w=270)[side], .8)


def canopy(s, x, y, z, side, w, deep=1.5, pic=None, fall=.35):
    """A roof of sheet iron over a door or a shop, on two struts."""
    (ex, ez), (nx, nz) = SIDE[side]
    pic = pic or tin('light', 1.6)
    u0, v0, u1, v1 = pic.r
    f = min(1, w / pic.w)
    P = lambda a, d, h: (x + ex * a * w / 2 + nx * d, h, z + ez * a * w / 2 + nz * d)
    n = np.array((nx * fall, deep, nz * fall))
    n = n / np.linalg.norm(n)
    for sk in (s.seen, s.far):
        q = [P(-1, deep, y - fall), P(1, deep, y - fall), P(1, 0, y), P(-1, 0, y)]
        uv = [(u0, v0), (u0 + (u1 - u0) * f, v0), (u0 + (u1 - u0) * f, v1), (u0, v1)]
        sk.face(q, n, uv, pic.mat, CLEAN)
        sk.face([(p[0], p[1] - .04, p[2]) for p in q], -n, uv, pic.mat, CLEAN)
    for a in (-1, 1):
        bar(s, P(a * .96, .02, y - 1.0), P(a * .96, deep * .9, y - fall * .9 - .04), .045)
        bar(s, P(a * .96, .02, y - .02), P(a * .96, deep, y - fall - .02), .05)
    bar(s, P(-1, deep, y - fall - .02), P(1, deep, y - fall - .02), .06)


# ---------------------------------------------------------------- a house
def parapet(s, x0, x1, z0, z1, y, mat, gaps='', h=.95, t=.3, holes=()):
    """The low wall round a roof. gaps: sides left open; holes: (side, from, to) a way through it."""
    way = dict(s=((x0, z0 + t / 2), (x1, z0 + t / 2)), n=((x1, z1 - t / 2), (x0, z1 - t / 2)), e=((x1 - t / 2, z0 + t), (x1 - t / 2, z1 - t)), w=((x0 + t / 2, z1 - t), (x0 + t / 2, z0 + t)))
    for k, (a, b) in way.items():
        if k in gaps:
            continue
        a, b = np.array(a, float), np.array(b, float)
        L = np.hypot(*(b - a))
        e = (b - a) / L
        cuts = []
        for q, p0, p1 in holes:
            if q == k:
                u = sorted(((p0 - a[0]) * e[0], (p1 - a[0]) * e[0]) if k in 'sn' else ((p0 - a[1]) * e[1], (p1 - a[1]) * e[1]))
                cuts.append(u)
        u = 0.0
        for c, d in sorted(cuts) + [[L, L]]:
            if c - u > .1:
                s.wall(a + e * u, a + e * c, y + h, y - .02, t, mat, cap=EDGE, grid=0, foot=y)
            u = d


def house(s, w, d, floors=2, wall='brick', low=None, doors='s', shop='', stair=1, roof='flat', gaps='', holes=(), way=0.0, balcony='', shut=.35, band=True, top=None, seed=1, inside='cream', hut=True, blind='', bridge=()):
    """A town house one can go through: a stair along its side (stair: which) up to every floor and out onto the roof.
    blind: sides that stand against a neighbour; bridge: (side, place) of doors on the first floor, onto a terrace or a roof.
    shop: sides whose ground floor is an open shop; way: a carriage way through the middle, as wide."""
    rng = np.random.default_rng(seed)
    X, Z, t = w / 2, d / 2, .35
    top_y = F + floors * H
    lowf = low or wall
    ins = dict(cream='Plaster', ochre='PlasterOchre', blue='PlasterBlue', rose='PlasterRose', white='Lime').get(inside, inside)
    sw = 1.15                                                # the stair
    sx = stair * (X - t - sw / 2 - .02)
    sz0 = -Z + t + 1.25
    run = 4.75
    sz1 = sz0 + run
    assert sz1 + 1.0 < Z - t, ('too short for its stair', d)
    free = lambda side, u, ww: True
    spots = {}
    for side in 'snew':
        L = w if side in 'sn' else d
        n = max(1, int((L - 1.4) // 2.55))
        spots[side] = [] if side in blind else [(-L / 2 + L * (i + .5) / n) for i in range(n)]
    # ---- the walls, floor by floor
    for k in range(floors):
        y = F + k * H
        hol = {q: [] for q in 'snew'}
        dressing = []
        for side in 'snew':
            U = X if side in 'sn' else Z
            fx = lambda u: (u, dict(s=-Z, n=Z)[side]) if side in 'sn' else (dict(e=X, w=-X)[side], u)
            if k == 0 and way and side in 'sn':
                hol[side].append(door(0.0, way, 2.9))
                s.beam((0, 2.9 + .2, dict(s=-Z, n=Z)[side] + dict(s=-.02, n=.02)[side]), (way + .8, .4, .1), 0, EDGE)
            if k == 0 and side in shop:
                ww = min(3.0, 2 * U - 3.6)
                u0 = -.0 if len(shop) > 1 or w < 9 else -w * .16
                hol[side].append(door(u0, ww, 2.65))
                px, pz = fx(u0)
                canopy(s, px, 3.25, pz, side, ww + 1.0, 1.5, tin(('red', 'teal', 'light', 'rust')[seed % 4], 1.6))
                (ex, ez), (nx, nz) = SIDE[side]
                yaw = 0 if side in 'sn' else 90
                s.beam((px - nx * .12, 2.65 + .17, pz - nz * .12), (ww + .1, .34, .34), yaw, 'Iron')          # the shutter, rolled up
                if side not in doors and 2 * U > 8.5:
                    du = u0 + ww / 2 + 1.35
                    if du + .7 < U:
                        hol[side].append(door(du, 1.2, 2.3))
                        qx, qz = fx(du)
                        s.beam((qx + nx * .015, 2.3 + .12, qz + nz * .015), (1.6, .24, .07), yaw, EDGE)
                continue
            taken = []
            for q, u in bridge:
                if k == 1 and q == side:
                    hol[side].append(door(u, 1.3, 2.3, y))
                    taken.append((u, 1.3))
                    px, pz = fx(u)
                    (ex, ez), (nx, nz) = SIDE[side]
                    s.beam((px + nx * .02, y + 2.3 + .14, pz + nz * .02), (1.8, .28, .09), 0 if side in 'sn' else 90, EDGE)
            if k == 0 and side in doors and not (way and side in 'sn'):
                du = spots[side][len(spots[side]) // 2] if side in 'sn' else (sz1 + 1.6 if sz1 + 2.4 < Z - .5 and (side == 'e') == (stair > 0) else spots[side][-1])
                if side in 'ew' and (side == 'e') == (stair > 0):
                    du = min(Z - 1.25, max(du, sz1 + .75))
                hol[side].append(door(du, 1.3, 2.3))
                taken.append((du, 1.3))
                px, pz = fx(du)
                (ex, ez), (nx, nz) = SIDE[side]
                yaw = 0 if side in 'sn' else 90
                s.beam((px + nx * .02, 2.3 + .14, pz + nz * .02), (1.8, .28, .09), yaw, EDGE)
                s.box((px + nx * .4, .03, pz + nz * .4), (1.7, .10, .8) if side in 'sn' else (.8, .10, 1.7), mat=EDGE, far=False)
                a = dict(s=(-.62, 200), n=(-.62, 20), e=(-.62, 110), w=(-.62, 290))[side]
                leaf(s, px + ex * a[0] - nx * .30, F, pz + ez * a[0] - nz * .30, a[1] + 180, 1.2, 2.22, STEEL if seed % 3 else Atlas(I3, .003, .512, .118, .858, 1.2, 2.2))
                if rng.random() < .6:
                    canopy(s, px, 2.95, pz, side, 1.9, 1.0)
            for u in spots[side]:
                if any(abs(u - a) < (b + 1.0) / 2 + .45 for a, b in taken) or (k == 0 and way and side in 'sn' and abs(u) < way / 2 + .8):
                    continue
                on_stair = side in 'ew' and (side == 'e') == (stair > 0) and sz0 - .4 < u < sz1 + .4
                ww, hh, up = (1.0, 1.45, .95)
                px, pz = fx(u)
                if on_stair or rng.random() < shut:
                    window(s, px, y + up, pz, side, ww, hh, t, shut=True)
                else:
                    if side in balcony and k and abs(u - spots[side][len(spots[side]) // 2]) < .1:
                        hol[side].append(Hole(u, 1.1, y, 2.25))
                        window(s, px, y, pz, side, 1.1, 2.25, t, sill=False)
                        (ex, ez), (nx, nz) = SIDE[side]
                        c = np.array((px, pz)) + np.array((nx, nz)) * .6
                        s.box((c[0], y - .09, c[1]), (2.8, .16, 1.2) if side in 'sn' else (1.2, .16, 2.8), mat=EDGE)
                        e, n_ = np.array((ex, ez)), np.array((nx, nz))
                        p = np.array((px, pz))
                        rail(s, p - e * 1.36 + n_ * .04, p - e * 1.36 + n_ * 1.16, y, .95)
                        rail(s, p - e * 1.36 + n_ * 1.16, p + e * 1.36 + n_ * 1.16, y, .95)
                        rail(s, p + e * 1.36 + n_ * 1.16, p + e * 1.36 + n_ * .04, y, .95)
                    else:
                        hol[side].append(Hole(u, ww, y + up, hh))
                        window(s, px, y + up, pz, side, ww, hh, t)
                if k and not on_stair and rng.random() < .16:
                    conditioner(s, px + (0 if side in 'ew' else 1.25 if u < 0 else -1.25), y + .35, pz + (0 if side in 'sn' else 1.25 if u < 0 else -1.25), side)
        out = face(lowf, H + F, True) if k == 0 else face(wall)
        s.room(-X, X, -Z, Z, y + H, -.5 if k == 0 else y, t, holes=hol, out=out, inn=ins, foot=0.0 if k == 0 else y, cap=EDGE)
        if band and (k < floors - 1 or roof != 'flat'):
            b = .07
            for q in (-1, 1):
                s.beam((0, y + H - .02, q * (Z + b / 2 - .005)), (w + 2 * b, .26, b), 0, EDGE)
                s.beam((q * (X + b / 2 - .005), y + H - .02, 0), (d, .26, b), 90, EDGE)
    # ---- floors with the hole of the stair
    hole = tuple(sorted((sx - sw / 2 - .04, sx + sw / 2 + .06)))
    hz = (sz0 + 1.45, sz1 + .02)
    xi, zi = X - t + .02, Z - t + .02
    if way:
        s.slab(-xi, -way / 2, -zi, zi, F, .3, 'Terracotta' if seed % 2 else POURED, False)
        s.slab(way / 2, xi, -zi, zi, F, .3, 'Terracotta' if seed % 2 else POURED, False)
        for q in (-1, 1):
            hs = [door(u, 1.3, 2.3, F) for u in (Z - 1.9,)]
            a, b = ((q * (way / 2 + .12), -zi), (q * (way / 2 + .12), zi))
            s.wall(a, b, F + H - .24, -.5, .24, face(lowf, H, True), holes=[Hole(h.a[0] + zi, *h.a[1:]) for h in hs], ends=(False, False), foot=0)
    else:
        s.slab(-xi, xi, -zi, zi, F, .3, 'Terracotta' if seed % 2 else POURED, False)
    for k in range(1, floors + (1 if roof == 'flat' else 0)):
        last = k == floors
        s.slab(-xi, xi, -zi, zi, F + k * H, .24, TARMAC if last else 'Wood' if (seed + k) % 2 else POURED, 'Plaster', holes=[] if last and not hut else [(*hole, *hz)])
        if not last:                                          # the open side of the hole
            s.wall((sx - stair * (sw / 2 + .10), hz[0] - .1), (sx - stair * (sw / 2 + .10), hz[1]), F + k * H + .92, F + k * H - .02, .1, ins, cap='Wood', grid=0)
            s.wall((sx - .62, hz[0] - .05), (sx + .62, hz[0] - .05), F + k * H + .92, F + k * H - .02, .1, ins, cap='Wood', grid=0)
    flights = floors if (roof == 'flat' and hut) else floors - 1
    for k in range(flights):
        s.stairs((sx, sz0), (sx, sz1), F + k * H, F + (k + 1) * H, sw, 'Wood' if seed % 3 else EDGE, ins, solid=k == 0, low=F - .1 if k == 0 else None, rise=.2)
    # ---- a wall through the middle of it
    if not way:
        for k in range(floors):
            y = F + k * H
            zz = min(Z - 3.0, sz1 + .85) if d > 11.5 else None
            if zz is not None and Z - zz > 2.6:
                a, b = (-xi, zz), (xi, zz)
                dw = sx - stair * (w * .42)
                s.wall(a, b, y + H - .24, y - .02, .16, ins, holes=[Hole(dw + xi, 1.4, y, 2.3), Hole(sx + xi, 1.3, y, 2.3)] if w > 9.5 else [Hole(-stair * .3 + xi, 1.5, y, 2.3)], ends=(False, False))
    # ---- the roof
    if roof == 'flat':
        pm = face(top or wall, .95)
        side_ = 'e' if stair > 0 else 'w'
        ha, hb = hz[0] - .35, hz[1] + 1.6
        parapet(s, -X, X, -Z, Z, top_y, pm, gaps, holes=tuple(holes) + (((side_, ha, hb),) if hut else ()), t=t)
        for q in (-1, 1):
            s.beam((0, top_y + .02, q * (Z + .05)), (w + .24, .3, .14), 0, EDGE)
            s.beam((q * (X + .05), top_y + .02, 0), (d, .3, .14), 90, EDGE)
        if hut:
            hx0, hx1 = sorted((sx - stair * (sw / 2 + .32), sx + stair * (sw / 2 + .02 + t)))
            yy = top_y
            hs = {('w' if stair > 0 else 'e'): [door(hb - .85, 1.35, 2.05, yy)]}
            s.room(hx0, hx1, ha, hb, yy + 2.35, yy - .02, .2, holes=hs, out=face('dark' if seed % 2 else 'light', 2.4), inn=ins, foot=yy)
            s.slab(hx0 - .15, hx1 + .15, ha - .15, hb + .15, yy + 2.5, .16, tin('rust', 3), 'Plaster', side='Iron')
        # what stands on it
        ox = -stair * (X - 1.6)
        if rng.random() < .55:
            s.prop('CL:Conditioner_v1', (ox * .5, top_y, Z - 1.1), 180, 1.0)
        if rng.random() < .5:
            s.prop('CL:Pipes_set_v1_vent_1', (ox, top_y, -Z + 1.4), rng.uniform(0, 360), 1.0)
    else:
        kind = dict(tiles='RoofTiles', tin=None)[roof]
        from alhambra import roof as tiled
        ax = 'x' if w >= d else 'z'
        if kind:
            s.slab(-xi, xi, -zi, zi, top_y, .24, 'Wood', 'Plaster')
            tiled(s, -X, X, -Z, Z, top_y, 'gable', .5, .45, ax, wall='Plaster')
        else:
            s.slab(-xi, xi, -zi, zi, top_y, .24, 'Wood', 'Plaster')
            tinroof(s, -X, X, -Z, Z, top_y, min(X, Z) * .5, ax, .4, tin(('rust', 'red', 'brown')[seed % 3], 3.4), ends=face(wall))
    # a pipe down a corner
    cx = -stair * (X + .06)
    bar(s, (cx, .1, -Z + .5), (cx, top_y, -Z + .5), .11, 'Iron')
    furnish(s, w, d, floors, seed, stair, way)
    for k in range(floors):
        s.mark('lamp', (-stair * w * .12 if not way else -stair * (X - 1.6), F + k * H + 2.72, -Z + 2.2))
    s.prints.append((0, 0, w, d, 0))
    s.floor = [(-X, X, -Z, Z)]


THINGS = ('CL:Wooden_box_v1_LD2square', 'CL:Wooden_box_v1_LD2', 'CL:Palet_v1_set', 'CL:Barrel_v1_LD2', 'CL:Barrel_v3_quadro', 'crate', 'sack', 'table', 'CL:Palet_v1_single')


def furnish(s, w, d, floors, seed, stair, way):
    rng = np.random.default_rng(seed + 400)
    X, Z = w / 2 - .35, d / 2 - .35
    for k in range(floors):
        y = F + k * H
        n = 2 if way else 3
        for i in range(n):
            q = -stair                                       # (the side of the stair stays free)
            what = THINGS[int(rng.integers(len(THINGS)))]
            if k and 'Palet_v1_set' in what:
                what = 'table'
            r = .75
            x = q * (X - r - rng.uniform(0, .25))
            z = (-Z + r + .1, Z - r - .1, rng.uniform(-.7, .7))[i]
            if way and abs(x) < way / 2 + 1.1:
                continue
            s.prop(what, (x, y, z), float(rng.choice([0, 90, 180, 270]) + rng.uniform(-9, 9)))


# ---------------------------------------------------------------- the clock tower
def clock(s, a=6.4, high=16.0):
    """The tower of the square: a stair winds up inside to a platform open on four sides, under a roof of tiles; four clocks."""
    A, t = a / 2, .5
    F0 = .12
    n = 4                                                      # turns of the stair, each a side of the tower
    lev = [F0 + i * (high - F0) / 5 for i in range(6)]
    hs = dict(s=[door(0, 1.5, 2.5)], n=[door(0, 1.5, 2.5)], e=[], w=[])
    for q, c in (('s', -A), ('n', A)):
        s.beam((0, 2.5 + .16, c + (-.03 if q == 's' else .03)), (2.1, .32, .1), 0, EDGE)
        s.box((0, .03, c + (-.45 if q == 's' else .45)), (2.2, .10, .9), mat=EDGE, far=False)
    for k in range(1, 5):
        y = lev[k] + .9
        for q in 'snew':
            if (k + 'snew'.index(q)) % 2 == 0:
                hs[q].append(Hole(0, .8, y, 1.7, 'round', fine=6))
    s.room(-A, A, -A, A, high, -.5, t, holes=hs, out=Atlas(PIPE, 0, .30, 1, .92, 3.3, 3.6, flip=False), inn='Plaster', own={k: dict(outs=[(-.5, 1.5, brick(3.4, True))]) for k in 'snew'}, foot=0.0, cap=EDGE)
    # corners of concrete, bands
    for qx in (-1, 1):
        for qz in (-1, 1):
            s.box((qx * (A - .22), high / 2, qz * (A - .22)), (.62, high + .02, .62), mat=EDGE)
    for y in (5.2, 11.4, high - .1):
        for q in (-1, 1):
            s.beam((0, y, q * (A + .08)), (a + .5, .3, .2), 0, EDGE)
            s.beam((q * (A + .08), y, 0), (a + .1, .3, .2), 90, EDGE)
    s.slab(-A + .4, A - .4, -A + .4, A - .4, F0, .3, 'Terracotta', False)
    # the stair along the walls: five flights, landings in the corners
    i_ = A - t
    w = 1.25
    c = i_ - w / 2
    y = F0
    step = (high - F0) / 5
    corner = [(-1, 1), (1, 1), (1, -1), (-1, -1)]
    for k in range(5):
        a_, b_ = corner[k % 4], corner[(k + 1) % 4]
        e = (np.array(b_) - np.array(a_)) / 2.0
        p0 = np.array(a_) * c + e * (w / 2)
        p1 = np.array(b_) * c - e * (w / 2)
        s.stairs(p0, p1, y, y + step, w, EDGE, 'Plaster', solid=False, rise=.29)
        y += step
        if k < 4:
            s.slab(b_[0] * c - w / 2, b_[0] * c + w / 2, b_[1] * c - w / 2, b_[1] * c + w / 2, y, .2, EDGE, 'Plaster')
            if k == 0:                                                     # (higher up its light would come through the walls)
                s.mark('lamp', (b_[0] * (i_ - .25), y + 2.1, b_[1] * (i_ - .25)))
    # the platform, open where the last flight comes up
    s.slab(-A + .06, A - .06, -A + .06, A - .06, high, .25, EDGE, 'Plaster', holes=[(-c + w / 2 + .75, c - w / 2 + .05, c - w / 2 - .05, i_ + .02)])
    rail(s, (-c + w / 2 + .75, c - w / 2 - .1), (c - w / 2 - .25, c - w / 2 - .1), high, .95)
    rail(s, (-c + w / 2 + .72, c - w / 2 - .1), (-c + w / 2 + .72, i_ + .02), high, .95)
    parapet(s, -A, A, -A, A, high, EDGE, h=1.0, t=.35)
    for qx in (-1, 1):
        for qz in (-1, 1):
            s.box((qx * (A - .25), high + 2.0, qz * (A - .25)), (.56, 4.0, .56), mat=EDGE)
    top = high + 4.0
    for q in (-1, 1):
        s.box((0, top - .3, q * (A - .25)), (a - 1.0, .6, .4), mat=EDGE)
        s.box((q * (A - .25), top - .3, 0), (.4, .6, a - 1.0), mat=EDGE)
    s.slab(-A - .3, A + .3, -A - .3, A + .3, top + .2, .2, EDGE, 'Wood')
    from alhambra import roof as tiled
    tiled(s, -A - .1, A + .1, -A - .1, A + .1, top + .2, 'hip', 1.05, .35, 'x', wall=EDGE)
    # the clocks: a white face, a ring, hands at ten past ten
    for q in 'snew':
        (ex, ez), (nx, nz) = SIDE[q]
        o = np.array((nx * (A + .04), 13.55, nz * (A + .04)))
        E, U, N = np.array((ex, 0, ez), float), np.array((0, 1.0, 0)), np.array((nx, 0, nz), float)
        ring = lambda r, k, d: [o + (E * np.sin(t_) + U * np.cos(t_)) * r + N * d for t_ in np.linspace(0, 2 * np.pi, k + 1)]
        for sk in (s.seen, s.far):
            R0, R1 = ring(1.22, 24, .05), ring(1.40, 24, .05)
            for i in range(24):
                sk.face([o + N * .05, R0[i], R0[i + 1]], N, [(0, 0), (.1, 0), (.1, .1)], 'Lime', CLEAN)
                sk.face([R0[i], R1[i], R1[i + 1], R0[i + 1]], N, [(0, 0), (.1, 0), (.1, .1), (0, .1)], 'Iron', CLEAN)
        for i in range(12):
            t_ = i * np.pi / 6
            d = E * np.sin(t_) + U * np.cos(t_)
            g = E * np.cos(t_) - U * np.sin(t_)
            for l0, l1, b in ((1.0 if i % 3 else .9, 1.15, .035 if i % 3 else .055),):
                s.seen.face([o + d * l0 - g * b + N * .07, o + d * l0 + g * b + N * .07, o + d * l1 + g * b + N * .07, o + d * l1 - g * b + N * .07], N, [(0, 0)] * 4, 'Iron', CLEAN)
        for ang, l, b in ((304, .70, .05), (60, 1.0, .035)):
            t_ = np.radians(ang)
            d, g = E * np.sin(t_) + U * np.cos(t_), E * np.cos(t_) - U * np.sin(t_)
            for sk in (s.seen, s.far):
                sk.face([o - d * .15 - g * b + N * .09, o - d * .15 + g * b + N * .09, o + d * l + g * b * .5 + N * .09, o + d * l - g * b * .5 + N * .09], N, [(0, 0)] * 4, 'Iron', CLEAN)


# ---------------------------------------------------------------- stairs, walls, fences
def flight(s, w, run, h, cheeks=True, rails=True, mat=EDGE, mid=False):
    """Steps in the open going up along +z from z = -run/2; walls beside them."""
    a, b = (0, -run / 2), (0, run / 2)
    s.stairs(a, b, 0, h, w, mat, mat, low=-.4, rise=.17)
    pic = concrete(h + .8)
    if cheeks:
        for q in (-1, 1):
            s.wall(*(((q * (w / 2 + .16), -run / 2 - .3), (q * (w / 2 + .16), run / 2 + .3)) if q > 0 else ((q * (w / 2 + .16), run / 2 + .3), (q * (w / 2 + .16), -run / 2 - .3))), h + .55, -.5, .32, pic, top=[(0, .55), (.3, .55), (run + .3, h + .55), (run + .6, h + .55)] if q > 0 else [(0, h + .55), (.3, h + .55), (run + .3, .55), (run + .6, .55)], cap=EDGE, foot=0)
    if mid and w > 5:
        bar(s, (0, .9, -run / 2), (0, h + .9, run / 2), .07)
        for k in range(5):
            t_ = k / 4
            bar(s, (0, h * t_, -run / 2 + run * t_), (0, h * t_ + .9, -run / 2 + run * t_), .06)


def ramp(s, w, run, h, mat=TARMAC):
    """A road going up along +z."""
    pic = concrete(h + .8)
    n = 6
    for sk in (s.near, s.far):
        for i in range(n):
            z0, z1 = -run / 2 + run * i / n, -run / 2 + run * (i + 1) / n
            y0, y1 = h * i / n, h * (i + 1) / n
            N = np.array((0, run, -h)) / np.hypot(run, h)
            for x0, x1 in ((-w / 2, 0), (0, w / 2)):
                sk.face([(x0, y0 + .02, z0), (x1, y0 + .02, z0), (x1, y1 + .02, z1), (x0, y1 + .02, z1)], N, [(x0 / mat.w, z0 / mat.w), (x1 / mat.w, z0 / mat.w), (x1 / mat.w, z1 / mat.w), (x0 / mat.w, z1 / mat.w)], mat.mat, CLEAN)
    for q in (-1, 1):
        s.wall(*(((q * (w / 2 + .16), -run / 2 - .3), (q * (w / 2 + .16), run / 2 + .3)) if q > 0 else ((q * (w / 2 + .16), run / 2 + .3), (q * (w / 2 + .16), -run / 2 - .3))), h + .8, -.5, .32, pic, top=[(0, .8), (.3, .8), (run + .3, h + .8), (run + .6, h + .8)] if q > 0 else [(0, h + .8), (.3, h + .8), (run + .3, .8), (run + .6, .8)], cap=EDGE, foot=0)


def hold(s, L, h, gaps=(), doors=(), rail_=True, pic=None, t=.7, garages=(), top=True):
    """A wall that holds a terrace: its face to -z, its head at h, a breastwork on it. gaps: (x, w) where a stair comes up;
    doors: (x, w, h) of tunnels. (x from the middle)"""
    pic = pic or Atlas(UNI, 0, .01, 1, .78, 8.4, h, flip=False)
    hs = [Hole(x + L / 2, w, 0, q, 'round') for x, w, q in doors] + [Hole(x + L / 2, w, 0, 2.9) for x, w in garages]
    s.wall((-L / 2, 0), (L / 2, 0), h - .02, -.6, t, pic, 'WarConcrete', holes=hs, cap=EDGE, foot=0, grid=4)
    for x, w, q in doors:
        for a in (-1, 1):
            s.beam((x + a * (w / 2 + .17), q / 2, -t / 2 - .03), (.34, q, .12), 0, EDGE)
    u = -L / 2
    for g, w in sorted(gaps) + [(L / 2 + 50, 100)]:
        a, b = u, min(L / 2, g - w / 2)
        if b - a > .3:
            if rail_:
                s.wall((a, -t / 2 + .15), (b, -t / 2 + .15), h + .28, h - .04, .3, EDGE, grid=0, foot=h)
                rail(s, (a + .05, -t / 2 + .15), (b - .05, -t / 2 + .15), h + .28, .75, every=2.2)
            else:
                s.wall((a, -t / 2 + .15), (b, -t / 2 + .15), h + .9, h - .04, .3, concrete(1.0), cap=EDGE, grid=0, foot=h)
        u = g + w / 2


def fence(s, L, h=2.9, gates=(), t=.24, pic=None):
    """The concrete wall of a yard, in fields between posts. gates: (x, w) left open."""
    u = -L / 2
    for g, w in sorted(gates) + [(L / 2 + 50, 100)]:
        a, b = u, min(L / 2, g - w / 2)
        if b - a > .4:
            n = max(1, int(round((b - a) / 4.6)))
            s.wall((a, 0), (b, 0), h, -.5, t, pic or Atlas(FEN, .012, .012, .60, .935, 4.6, h), cap=EDGE, foot=0, grid=0)
            for i in range(n + 1):
                x = a + (b - a) * i / n
                abox(s, (x, h / 2 - .1, 0), (.46, h + .5, .46), Atlas(FEN, .62, .02, .99, .54, 1.6, 3.4))
                s.box((x, h + .22, 0), (.58, .12, .58), mat=EDGE)
        u = g + w / 2


# ---------------------------------------------------------------- bridges
def road_bridge(s, w, span, y=0.0, bed=-3.3):
    """A road over the canal along z: a slab on two piers, breastworks of concrete one can hide behind."""
    a = span / 2
    s.slab(-w / 2, w / 2, -a, a, y + .03, .55, TARMAC, 'WarConcrete', grid=4)
    for z in (-a / 3, a / 3):
        abox(s, (0, (y - .5 + bed) / 2, z), (w - .8, y - .5 - bed + .4, .7), concrete(3.4))
        s.box((0, y - .62, z), (w, .3, 1.0), mat=EDGE)
    for q in (-1, 1):
        s.wall(*(((q * (w / 2 - .15), -a - .8), (q * (w / 2 - .15), a + .8)) if q > 0 else ((q * (w / 2 - .15), a + .8), (q * (w / 2 - .15), -a - .8))), y + .95, y - .55, .3, concrete(1.5), cap=EDGE, foot=y - .55, grid=4)
        for z in (-a - .6, 0, a + .6):
            s.box((q * (w / 2 - .15), y + .5, z), (.5, 1.2, .5), mat=EDGE)


def footbridge(s, w, span, y=0.0, high=2.3):
    """An iron foot bridge along z: planks between two girders of lattice."""
    a = span / 2
    s.slab(-w / 2, w / 2, -a, a, y, .10, PLANKS, 'Wood', side='Iron', grid=2.4)
    n = max(3, int(round(span / 2.1)))
    for q in (-1, 1):
        x = q * (w / 2 + .06)
        bar(s, (x, y - .16, -a), (x, y - .16, a), (.14, .3), collide=False)
        bar(s, (x, y + 1.15, -a), (x, y + 1.15, a), .12)
        for i in range(n + 1):
            z = -a + span * i / n
            bar(s, (x, y - .1, z), (x, y + 1.15, z), .08)
            if i < n:
                z1 = z + span / n
                bar(s, *(((x, y, z), (x, y + 1.15, z1)) if i % 2 else ((x, y + 1.15, z), (x, y, z1))), .05)
        s.fences.append((np.array((x, y, 0)), (.14, 1.2, span), 0.0))


def crossing(s, span, high, w=1.7, leg=3.0):
    """A bridge over the rails: iron stairs at both ends (going up from the south and from the north), a way of planks between."""
    a = span / 2
    footbridge(s, w, span, high)
    run = high / .62
    for q in (-1, 1):
        x = 0
        s.stairs((0, q * (a + run)), (0, q * a), 0.0, high, w, 'Wood', 'Iron', solid=False, rise=.24)
        for p in (-1, 1):
            rail(s, (p * (w / 2 + .04), q * (a + run)), (p * (w / 2 + .04), q * a), 0.0, 1.05, y1=high)
            bar(s, (p * w / 2, 0, q * (a - .2)), (p * w / 2, high, q * (a - .2)), .18, collide=True)
        bar(s, (-w / 2, high * .1, q * (a - .2)), (w / 2, high * .9, q * (a - .2)), .06)
        bar(s, (w / 2, high * .1, q * (a - .2)), (-w / 2, high * .9, q * (a - .2)), .06)


# ---------------------------------------------------------------- garages
def garages(s, n=5, cw=4.4, d=7.6, h=3.5, wall='white', open_=(), seed=1, gaps='', holes=(), through=(), stair=''):
    """A row of garages with a flat roof one can walk on. open_: those that stand open; through: with a door at the back."""
    W = n * cw
    X, Z = W / 2, d / 2
    hs = []
    for i in range(n):
        x = -X + cw * (i + .5)
        hs.append(door(x, 3.2, 2.8))
        if i not in open_:
            for sk in (s.near, s.far):
                pic = (GARAGE, ROLL, TEAL, SLIDE)[(i * 7 + seed) % 4]
                u0, v0, u1, v1 = pic.r
                sk.face([(x - 1.6, 0, -Z + .16), (x + 1.6, 0, -Z + .16), (x + 1.6, 2.8, -Z + .16), (x - 1.6, 2.8, -Z + .16)], (0, 0, -1), [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], pic.mat, CLEAN)
                sk.face([(x - 1.6, 0, -Z + .24), (x + 1.6, 0, -Z + .24), (x + 1.6, 2.8, -Z + .24), (x - 1.6, 2.8, -Z + .24)], (0, 0, 1), [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], pic.mat, CLEAN)
        else:
            s.beam((x, 2.62, -Z + .3), (3.2, .36, .34), 0, 'Iron')
        s.beam((x, 2.95, -Z - .02), (3.6, .30, .08), 0, EDGE)
        if i < n - 1:
            s.wall((x + cw / 2, -Z + .3), (x + cw / 2, Z - .3), h - .2, -.4, .2, 'Plaster', holes=[Hole(d - .6 - 1.6, 1.3, 0, 2.2)] if i in open_ and i + 1 in open_ else [], ends=(False, False), foot=0)
        s.mark('lamp', (x, h - .55, 0))
    back = [door(-X + cw * (i + .5), 1.2, 2.2) for i in through]
    s.room(-X, X, -Z, Z, h, -.5, .3, holes=dict(s=hs, n=back), out=face(wall, h, True), inn='Plaster', foot=0, cap=EDGE)
    for i in through:
        s.beam((-X + cw * (i + .5), 2.32, Z + .015), (1.6, .24, .07), 0, EDGE)
    s.slab(-X + .28, X - .28, -Z + .28, Z - .28, .04, .2, POURED, False)
    s.slab(-X + .06, X - .06, -Z + .06, Z - .06, h + .02, .24, TARMAC, 'Plaster')
    parapet(s, -X, X, -Z, Z, h + .02, face(wall, .8), gaps, h=.8, t=.26, holes=holes)
    if stair:                                                 # a stair of iron up its side
        q = 1 if stair == 'e' else -1
        x = q * (X + .72)
        s.stairs((x, -Z + .6), (x, Z - 1.4), 0, h + .02, 1.1, 'Iron', solid=False, rise=.23)
        s.slab(*sorted((x - .55, x + .55)), Z - 1.4, Z - .1, h + .02, .1, 'Iron')
        rail(s, (x + q * .55, -Z + .6), (x + q * .55, Z - 1.4), 0, 1.0, y1=h + .02)
        rail(s, (x + q * .55, Z - 1.4), (x + q * .55, Z - .1), h + .02, 1.0)
        rail(s, (x - .55, Z - .1), (x + .55, Z - .1), h + .02, 1.0)
        for z in (Z - .2, Z - 1.4):
            bar(s, (x + q * .5, 0, z), (x + q * .5, h, z), .1, collide=True)
    rng = np.random.default_rng(seed)
    for i in open_:
        s.prop(('CL:Wooden_box_v1_LD2square', 'CL:Barrel_v3_quadro', 'CL:Palet_v1_set', 'tyre')[int(rng.integers(4))], (-X + cw * (i + .5) + rng.uniform(-1, 1), .04, Z - 1.5), rng.uniform(0, 360))


# ---------------------------------------------------------------- the market hall
def market(s, w=30.0, d=17.0, h=5.0):
    """A hall open on its sides: brick piers, a high roof of sheet iron with a lantern; stalls under it, a gallery round the south end."""
    X, Z = w / 2, d / 2
    n = 6
    for i in range(n + 1):
        x = -X + .45 + (w - .9) * i / n
        for q in (-1, 1):
            abox(s, (x, h / 2, q * (Z - .45)), (.9, h, .9), brick(3.4))
            s.box((x, .35, q * (Z - .45)), (1.06, .7, 1.06), mat=EDGE)
            s.box((x, h - .15, q * (Z - .45)), (1.06, .3, 1.06), mat=EDGE)
        truss(s, -Z + .3, Z - .3, x, h + .5, 3.1, 'z')
    for q in (-1, 1):
        s.box((0, h + .25, q * (Z - .45)), (w, .5, .7), mat=EDGE)
        for i in range(n):
            if (i + (q > 0)) % 3 == 1:                          # some of the bays closed breast-high
                x = -X + .45 + (w - .9) * (i + .5) / n
                s.wall(*(((x - 2.0, q * (Z - .45)), (x + 2.0, q * (Z - .45))) if q < 0 else ((x + 2.0, q * (Z - .45)), (x - 2.0, q * (Z - .45)))), 1.15, -.4, .3, brick(1.4, True), cap=EDGE, foot=0, ends=(False, False))
    # the gable walls, a great door in each and windows over it
    for q in (-1, 1):
        a, b = ((X - .3) * q, -Z + .4), ((X - .3) * q, Z - .4)
        L = d - .8
        hs = [door(L / 2, 5.0, 3.9), door(2.4, 1.4, 2.3), door(L - 2.4, 1.4, 2.3)]
        s.wall(*((a, b) if q > 0 else (b, a)), h + .5, -.5, .5, brick(3.9, True), 'Plaster', holes=hs, cap=EDGE, foot=0, outs=[(3.9, h + .5, brick(3.4))])
        s.beam((q * (X - .02), 4.1, 0), (5.6, .4, .12), 90, EDGE)
        pane(s, q * (X - .05), h - .05 + .75, 0, 'e' if q > 0 else 'w', 4.6, 1.9, WIDE, .06)
    tinroof(s, -X, X, -Z, Z, h + .5, 3.4, 'x', .7, tin('red', 3.0), ends=brick(3.4), t=.5)
    # the lantern along the ridge
    y = h + 3.35
    for q in (-1, 1):
        for sk in (s.seen, s.far):
            u0, v0, u1, v1 = .004, .635, .648, .695
            k = 3
            for i in range(k):
                a, b = -X + 3 + (w - 6) * i / k, -X + 3 + (w - 6) * (i + 1) / k
                sk.face([(a, y, q * 1.3), (b, y, q * 1.3), (b, y + 1.15, q * 1.3), (a, y + 1.15, q * 1.3)], (0, 0, q), [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], I4, CLEAN)
                sk.face([(a, y, q * 1.26), (b, y, q * 1.26), (b, y + 1.15, q * 1.26), (a, y + 1.15, q * 1.26)], (0, 0, -q), [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], I4, CLEAN)
    for q in (-1, 1):
        s.box((q * (X - 3), y + .55, 0), (.12, 1.2, 2.6), mat='Iron', solid=False)
    tinroof(s, -X + 3, X - 3, -1.3, 1.3, y + 1.15, .55, 'x', .35, tin('light', 1.6))
    s.slab(-X + .2, X - .2, -Z + .2, Z - .2, .10, .3, POURED, False, side=EDGE)
    # a gallery along the north side with stairs, over the stalls
    gy = 2.95
    s.slab(-X + .6, X - .6, Z - 4.0, Z - 1.0, gy, .16, PLANKS, 'Wood', side='Iron', holes=[(-X + .6, -X + 5.6, Z - 2.3, Z - 1.0)])
    s.stairs((-X + .75, Z - 1.65), (-X + 5.6, Z - 1.65), .1, gy, 1.2, 'Wood', 'Iron', solid=False, rise=.21)
    rail(s, (-X + .6, Z - 4.0), (X - .6, Z - 4.0), gy)
    rail(s, (-X + 1.6, Z - 2.36), (-X + 5.6, Z - 2.36), gy)
    rail(s, (X - .6, Z - 4.0), (X - .6, Z - 1.0), gy)
    rail(s, (-X + .6, Z - 4.0), (-X + .6, Z - 2.36), gy)
    for i in range(7):
        x = -X + 1.2 + (w - 2.4) * i / 6
        bar(s, (x, .1, Z - 3.9), (x, gy, Z - 3.9), .14, collide=True)
    # stalls
    for i, (x, z) in enumerate(((-9.6, -3.4), (-4.8, -3.4), (0.0, -3.4), (4.8, -3.4), (9.6, -3.4), (-7.2, .8), (-2.4, .8), (2.4, .8), (7.2, .8))):
        for q in (-1, 1):
            bar(s, (x + q * 1.35, .1, z - .7), (x + q * 1.35, 2.3, z - .7), .07, 'Wood')
            bar(s, (x + q * 1.35, .1, z + .7), (x + q * 1.35, 2.5, z + .7), .07, 'Wood')
        abox(s, (x, .55, z), (2.6, .9, 1.1), BOARDS)
        for sk in (s.seen, s.far):
            p = [(x - 1.6, 2.28, z - 1.1), (x + 1.6, 2.28, z - 1.1), (x + 1.6, 2.62, z + .95), (x - 1.6, 2.62, z + .95)]
            N = np.array((0, 2.05, -.34))
            uv = [(0, 0), (1.5, 0), (1.5, 1), (0, 1)]
            sk.face(p, N / np.linalg.norm(N), uv, 'Awning', CLEAN)
            sk.face([(a, b - .02, c) for a, b, c in p], -N / np.linalg.norm(N), uv, 'Awning', CLEAN)
        if i % 3 != 2:
            s.prop(('crate', 'crate_b', 'basket')[i % 3], (x - .7, 1.0, z), 10 * i, 1)
            s.prop(('basket', 'sack', 'crate')[i % 3], (x + .6, 1.0, z), 25 * i, .8)
    for x in (-10, 0, 10):
        s.mark('lamp', (x, h - .1, 0))


# ---------------------------------------------------------------- the old mill
def mill(s, w=34.0, d=19.0, floors=2, h=4.4):
    """A works of brick: two floors of iron columns, great windows, a saw-toothed roof with a walk between its teeth, a stair
    outside to the roof, a dock for carts."""
    X, Z, t = w / 2, d / 2, .5
    Y = [F + i * h for i in range(floors + 1)]
    nx = 8
    bay = w / nx
    for k in range(floors):
        y = Y[k]
        hs = {q: [] for q in 'snew'}
        for i in range(nx):
            x = -X + bay * (i + .5)
            for q in 'sn':
                z = -Z if q == 's' else Z
                gate_ = k == 0 and ((q == 's' and i in (2, 5)) or (q == 'n' and i == 3))
                if gate_:
                    hs[q].append(door(x, 3.4, 3.2))
                    s.beam((x, 3.2 + .2, z + (-.03 if q == 's' else .03)), (4.0, .4, .12), 0, EDGE)
                    leaf(s, x - 1.7, 0.02, z + (-.06 if q == 's' else .06), 262 if q == 's' else 278, 1.7, 3.15, Atlas(I3, .003, .512, .118, .858, 1.7, 3.1), far=True)
                    leaf(s, x + 1.7, 0.02, z + (-.06 if q == 's' else .06), 98 if q == 's' else 82, 1.7, 3.15, Atlas(I3, .118, .512, .233, .858, 1.7, 3.1), far=True)
                    if q == 's':
                        canopy(s, x, 4.15, z, q, 4.6, 1.8, tin('rust', 1.8))
                elif k == 0 and q == 'n' and i == 6:
                    hs[q].append(door(x, 1.4, 2.4))
                    s.beam((x, 2.4 + .14, z + .03), (1.9, .28, .10), 0, EDGE)
                else:
                    hs[q].append(Hole(x, 2.2, y + 1.1, 1.9, 'flat', fine=6))
                    great(s, x, y + 1.1, z, q, 2.2, 1.9, t, shut=(i * 3 + k + (q == 'n')) % 4 == 0)
        for q in 'ew':
            for j in range(3):
                zz = -Z + d * (j + .5) / 3
                xx = X if q == 'e' else -X
                if k == 0 and j == 1:
                    hs[q].append(door(zz, 2.6, 2.9))
                    s.beam((xx + (.03 if q == 'e' else -.03), 2.9 + .18, zz), (3.2, .36, .12), 90, EDGE)
                elif k == 1 and q == 'w' and j == 1:
                    hs[q].append(door(zz, 1.4, 2.4, y))
                else:
                    hs[q].append(Hole(zz, 2.2, y + 1.1, 1.9, 'flat', fine=6))
                    great(s, xx, y + 1.1, zz, q, 2.2, 1.9, t, shut=(j + k) % 3 == 0)
        s.room(-X, X, -Z, Z, y + h, -.5 if k == 0 else y, t, holes=hs, out=(Atlas(PIPE, 0, .02, 1, .74, 3.6, h + F, flip=False) if k == 0 else Atlas(PIPE, 0, .30, 1, .96, 3.6, h, flip=False)), inn=Atlas(PIPE, 0, .32, 1, .95, 3.6, h, flip=False), foot=0 if k == 0 else y, cap=EDGE, reveal=EDGE)
        for q in (-1, 1):
            s.beam((0, y + h - .05, q * (Z + .06)), (w + .3, .34, .16), 0, EDGE)
            s.beam((q * (X + .06), y + h - .05, 0), (d, .34, .16), 90, EDGE)
    # piers between the bays
    for i in range(nx + 1):
        x = np.clip(-X + bay * i, -X + .3, X - .3)
        for q in (-1, 1):
            abox(s, (x, (Y[-1] + .5) / 2, q * (Z + .06)), (.62, Y[-1] + .5, .34), Atlas(PIPE, 0, .30, .2, .96, .7, 4.6))
    xi, zi = X - t + .02, Z - t + .02
    s.slab(-xi, xi, -zi, zi, F, .3, POURED, False)
    # inner stair at the east end, a well in the middle of the upper floor
    run = 6.2
    s.stairs((X - t - .85, -run / 2 - 1.2), (X - t - .85, run / 2 - 1.2), F, Y[1], 1.6, 'Iron', solid=False, rise=.22)
    rail(s, (X - t - 1.70, -run / 2 - 1.2), (X - t - 1.70, run / 2 - 1.2), F, 1.0, y1=Y[1])
    well = (-6.4, 4.2, -2.6, 2.6)
    s.slab(-xi, xi, -zi, zi, Y[1], .28, PLANKS, 'Wood', side='Iron', holes=[(X - t - 1.7, X - t - .02, -run / 2 - .2, run / 2 - 1.2), well], grid=2.4)
    for a, b in (((well[0], well[2]), (well[1], well[2])), ((well[1], well[2]), (well[1], well[3])), ((well[1], well[3]), (well[0], well[3])), ((well[0], well[3]), (well[0], well[2]))):
        rail(s, a, b, Y[1], 1.0)
    rail(s, (X - t - 1.70, -run / 2 - .2), (X - t - 1.70, run / 2 - 1.2), Y[1])
    rail(s, (X - t - 1.70, -run / 2 - .2), (X - t - .02, -run / 2 - .2), Y[1])
    for i in range(1, nx):
        for q in (-1, 1):
            x = -X + bay * i
            for k in range(floors):
                for sk in (s.near, s.far):
                    sk.lathe(x, q * 3.0, [(.17, Y[k]), (.15, Y[k + 1] - .5), (.26, Y[k + 1] - .28)], 8 if sk is s.near else 5, 'Iron', CLEAN)
                s.beam((x, Y[k + 1] - .38, 0), (d - 1.0, .24, .16), 90, 'Iron')
    # the roof: four teeth, their glass to the north; between and round them one can go
    yr = Y[-1]
    s.slab(-X + .06, X - .06, -Z + .06, Z - .06, yr + .02, .24, TARMAC, 'Plaster')
    parapet(s, -X, X, -Z, Z, yr + .02, Atlas(PIPE, 0, .30, 1, .46, 3.6, .95, flip=False), h=.95, t=.35, holes=(('w', -8.15, -6.85),))
    for i in range(4):
        x0 = -X + 2.6 + i * (w - 3.6) / 4
        x1 = x0 + (w - 3.6) / 4 - 1.5
        tooth(s, x0, x1, -Z + 2.0, Z - 2.0, yr + .02, 2.3)
    # the iron stair outside, up the west side to the first floor and on to the roof
    x = -X - .85
    zc = 0.12
    s.slab(x - .6, x + .62, zc - 1.0, zc + 1.0, Y[1], .1, 'Iron')
    s.stairs((x, zc + 1.0 + 6.2), (x, zc + 1.0), 0, Y[1], 1.2, 'Iron', solid=False, rise=.23)
    # (the second flight goes on along the wall, away from the first)
    top_ = yr + .02
    a_, b_ = zc - 1.0, zc - 1.0 - 6.0
    s.stairs((x, a_), (x, b_), Y[1], top_, 1.2, 'Iron', solid=False, rise=.23)
    s.slab(x - .6, x + .62, b_ - 1.4, b_, top_, .1, 'Iron')
    for za, zb, y0, y1 in ((zc + 7.2, zc + 1.0, 0, Y[1]), (zc + 1.0, zc - 1.0, Y[1], Y[1]), (a_, b_, Y[1], top_), (b_, b_ - 1.4, top_, top_)):
        rail(s, (x - .62, za), (x - .62, zb), y0, 1.0, y1=y1)
    rail(s, (x - .6, b_ - 1.4), (x + .6, b_ - 1.4), top_, 1.0)
    for z, y in ((zc + .9, Y[1]), (zc - .9, Y[1]), (b_ + .1, top_), (b_ - 1.3, top_)):
        bar(s, (x - .55, 0, z), (x - .55, y, z), .12, collide=True)
    s.stair_top = (b_ - .7,)
    # machines and goods
    for i, (px, pz, what, yaw) in enumerate(((-13.6, -4.6, 'CL:Generator_v1', 90), (-10.2, 5.6, 'CL:Wooden_box_v1_LD2', 10), (-3.0, -6.2, 'CL:Palet_v1_set', 5), (6.6, 6.0, 'CL:Barrel_v3_quadro', 30), (9.6, -5.4, 'CL:Palet_v1_set', 80), (-1.0, 0.2, 'CL:Generator_v1', 0), (2.4, 5.8, 'CL:Wooden_box_v1_LD2square', 12), (13.0, 6.6, 'CL:Wooden_box_v1_LD2', 90))):
        s.prop(what, (px, F, pz), yaw)
    for px, pz, what, yaw in ((-13.8, 5.6, 'CL:Wooden_box_v1_LD2', 90), (-12.4, 6.4, 'CL:Wooden_box_v1_LD2square', 20), (7.4, 5.4, 'CL:Palet_v1_set', 0), (8.6, -5.8, 'CL:Wooden_box_v1_LD2', 0), (-3.4, 6.4, 'table', 0)):
        s.prop(what, (px, Y[1], pz), yaw)
    for k in range(floors):
        for x_ in (-11, -1, 9):
            s.mark('lamp', (x_, Y[k + 1] - .75, 4.6))
    s.prints.append((0, 0, w, d, 0))


def great(s, x, y, z, side, w, h, t, shut=False):
    """A great window of iron and glass under a flat arch: sill, bars; shut: a picture of panes."""
    (ex, ez), (nx, nz) = SIDE[side]
    yaw = 0 if side in 'sn' else 90
    s.beam((x + nx * .05, y - .07, z + nz * .05), (w + .3, .14, .24), yaw, EDGE)
    o = -t * .5
    cx, cz = x + nx * o, z + nz * o
    if shut:
        for sk in (s.near, s.far):
            for q in (-1, 1):
                p = [(cx + ex * a * w / 2 + nx * .03 * q, y + b * (h + .25), cz + ez * a * w / 2 + nz * .03 * q) for a, b in ((-1, 0), (1, 0), (1, 1), (-1, 1))]
                u0, v0, u1, v1 = WIDE.r
                sk.face(p, (nx * q, 0, nz * q), [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], WIDE.mat, CLEAN)
        return
    for k in (-1, 0, 1):
        s.beam((cx + ex * k * w / 3 * .98 * 1.5 * (1 if k else 0), y + h / 2 + (.12 if k == 0 else 0), cz + ez * k * w / 3 * .98 * 1.5 * (1 if k else 0)), (.07, h + (.45 if k == 0 else 0), .07), yaw, 'Iron')
    s.beam((cx, y + h * .66, cz), (w, .06, .06), yaw, 'Iron')
    s.beam((cx, y + .03, cz), (w, .06, .06), yaw, 'Iron')


def tooth(s, x0, x1, z0, z1, y, h):
    """One tooth of a saw roof: sheet iron up from the west, glass standing to the east."""
    red = tin('red', 3.4)
    n = max(1, int(round((z1 - z0) / red.w)))
    u0, v0, u1, v1 = red.r
    N = np.array((-h, x1 - x0, 0)) / np.hypot(h, x1 - x0)
    for sk in (s.near, s.far):
        for i in range(n):
            a, b = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
            sk.face([(x0, y + .5, a), (x0, y + .5, b), (x1, y + h, b), (x1, y + h, a)], N, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], red.mat, CLEAN)
            g = Atlas(I4, .004, .634, .648, .693, 5.0, h).r
            sk.face([(x1, y, a), (x1, y, b), (x1, y + h, b), (x1, y + h, a)], (1, 0, 0), [(g[0], g[1]), (g[2], g[1]), (g[2], g[3]), (g[0], g[3])], I4, CLEAN)
            sk.face([(x0, y, a), (x0, y, b), (x0, y + .5, b), (x0, y + .5, a)], (-1, 0, 0), [(0, 0), (b - a, 0), (b - a, .5), (0, .5)], EDGE, CLEAN)
        for z, q in ((z0, -1), (z1, 1)):
            k = brick(h)
            r = k.r
            f = min(1, (x1 - x0) / k.w)
            sk.face([(x0, y, z), (x1, y, z), (x1, y + h, z), (x0, y + .5, z)], (0, 0, q), [(r[0], r[1]), (r[2] * f, r[1]), (r[2] * f, r[3]), (r[0], r[1] + (r[3] - r[1]) * .5 / h)], k.mat, CLEAN)
    bar(s, (x1 + .02, y + h + .03, z0 - .1), (x1 + .02, y + h + .03, z1 + .1), .14)
    for i in range(1, n):
        z = z0 + (z1 - z0) * i / n
        bar(s, (x1 + .03, y, z), (x1 + .03, y + h, z), .10)


def stack(s, high=24.0, r=1.7):
    """A tall chimney of brick with iron bands."""
    prof = [(r * 1.35, 0), (r * 1.35, 2.4), (r * 1.12, 2.8), (r * .78, high - 1.0), (r * .98, high - .7), (r * .98, high)]
    pic = brick(4.6)
    u0, v0, u1, v1 = pic.r
    s.box((0, 1.2, 0), (r * 3.0, 3.2, r * 3.0), mat=EDGE)
    for sk, sides, each in ((s.near, 14, 4.4), (s.far, 8, 9.0)):
        rr = lambda y: np.interp(y, (0, high), (r * 1.15, r * .76))
        ys = np.arange(2.7, high - .8, each)
        ys = np.append(ys, high - .8)
        a = np.arange(sides + 1) * 2 * np.pi / sides
        for y0, y1 in zip(ys[:-1], ys[1:]):
            for k in range(sides):
                q = [(rr(y) * np.sin(t), y, rr(y) * np.cos(t)) for y, t in ((y0, a[k]), (y0, a[k + 1]), (y1, a[k + 1]), (y1, a[k]))]
                n = [(np.sin(t), .04, np.cos(t)) for t in (a[k], a[k + 1], a[k + 1], a[k])]
                f = [(k % 4) / 4, (k % 4 + 1) / 4]
                top = v0 + (v1 - v0) * min(1, (y1 - y0) / 4.6)
                sk.face(q, np.array(n), [(f[0], v0), (f[1], v0), (f[1], top), (f[0], top)], pic.mat, CLEAN)
        sk.lathe(0, 0, [(r * .8, high - .9), (r * 1.0, high - .6), (r * 1.0, high), (r * .7, high), (r * .66, high - 1.2)], sides, EDGE, CLEAN)
        for y in (7.0, 12.5, 18.0):
            if y < high - 2:
                sk.lathe(0, 0, [(rr(y) + .04, y - .09), (rr(y) + .05, y + .09)], sides, 'Iron', CLEAN)


# ---------------------------------------------------------------- the station and the railway
def station(s, w=26.0, d=9.0):
    """The station: a hall with three doors to the square and three to the platform, its wings, a flat roof with a stair, a canopy
    of iron over the platform (to +z), a clock."""
    X, Z, t = w / 2, d / 2, .4
    h = 4.6
    hs = {q: [] for q in 'snew'}
    for i in range(7):
        x = -X + w * (i + .5) / 7
        for q in 'sn':
            z = -Z if q == 's' else Z
            if i in (2, 3, 4):
                hs[q].append(Hole(x, 1.7, 0, 2.7, 'round', fine=8))
                arch_trim(s, x, z, q, 1.7, 2.7)
            else:
                hs[q].append(Hole(x, 1.3, F + 1.0, 1.7, 'round', fine=6))
                s.beam((x, F + .93, z + (-.05 if q == 's' else .05)), (1.7, .14, .24), 0, EDGE)
                arch_trim(s, x, z, q, 1.3, 1.7, F + 1.0, jamb=False)
    for q in 'ew':
        hs[q].append(door(-1.6, 1.4, 2.5))
        hs[q].append(Hole(2.0, 1.2, F + 1.0, 1.5))
        window(s, X if q == 'e' else -X, F + 1.0, 2.0, q, 1.2, 1.5, t)
        s.beam(((X + .02) * (1 if q == 'e' else -1), 2.5 + .14, -1.6), (1.9, .28, .09), 90, EDGE)
    s.room(-X, X, -Z, Z, F + h, -.5, t, holes=hs, out='PlasterOchre', inn='Plaster', own={k: dict(outs=[(-.5, 1.0, concrete(1.5, True))], inns=[(0, 1.2, 'PlasterBlue')]) for k in 'snew'}, foot=0, cap=EDGE, reveal=EDGE)
    for q in (-1, 1):
        s.beam((0, F + h - .1, q * (Z + .08)), (w + .5, .4, .22), 0, EDGE)
        s.beam((q * (X + .08), F + h - .1, 0), (d + .1, .4, .22), 90, EDGE)
        for x in (-X + .3, -w / 14 * 3 + .0, w / 14 * 3, X - .3):
            s.box((x, (F + h) / 2, q * (Z + .02)), (.6, F + h, .16), mat=EDGE)
    s.slab(-X + .38, X - .38, -Z + .38, Z - .38, F, .3, 'Terracotta', False)
    s.slab(-X + .06, X - .06, -Z + .06, Z - .06, F + h + .02, .26, TARMAC, 'Plaster', holes=[(X - 1.75, X - .42, -Z + 2.4 - 0.4, Z - .9)])
    # two walls across: ticket hall between two rooms; the stair in the eastern one
    for q in (-1, 1):
        s.wall((q * w / 14 * 3 + q * .45, -Z + .4), (q * w / 14 * 3 + q * .45, Z - .4), F + h - .24, -.3, .22, 'Plaster', holes=[Hole(d / 2 - .4, 1.7, F, 2.5)], inns=[(0, 1.2, 'PlasterBlue')], outs=[(0, 1.2, 'PlasterBlue')], ends=(False, False), foot=0)
    s.stairs((X - 1.08, -Z + .9), (X - 1.08, Z - .9), F, F + h + .02, 1.2, EDGE, 'Plaster', low=-.1, rise=.21)
    # over the stair a small head house; round the roof a breastwork
    y = F + h + .02
    parapet(s, -X, X, -Z, Z, y, 'PlasterOchre', h=.95, t=.3, holes=(('e', -Z + 1.6, Z), ('n', X - 2.05, X)))
    s.room(X - 2.05, X, -Z + 1.6, Z, y + 2.4, y - .02, .22, out='PlasterOchre', inn='Plaster', foot=y, sides='sen')
    s.wall((X - 1.94, Z - .22), (X - 1.94, -Z + 1.8), y + 2.4, y - .02, .22, 'PlasterOchre', holes=[Hole(.62, 1.0, y, 2.05)], ends=(False, False), foot=y)
    s.slab(X - 2.2, X + .15, -Z + 1.45, Z + .15, y + 2.55, .16, tin('light', 3), 'Plaster', side='Iron')
    s.slab(X - 1.85, X - .2, Z - .9, Z - .2, y, .2, EDGE, False)
    # the gable with its clock over the doors
    for sk in (s.near, s.far):
        for z, q in ((-Z - .02, -1), (-Z + .4, 1)):
            sk.face([(-3.4, y, z), (3.4, y, z), (3.4, y + 1.2, z), (0, y + 2.9, z), (-3.4, y + 1.2, z)], (0, 0, q), [(-3.4, 0), (3.4, 0), (3.4, 1.2), (0, 2.9), (-3.4, 1.2)], 'PlasterOchre', CLEAN)
        for q in (-1, 1):
            sk.face([(q * 3.4, y, -Z - .02), (q * 3.4, y, -Z + .4), (q * 3.4, y + 1.2, -Z + .4), (q * 3.4, y + 1.2, -Z - .02)], (q, 0, 0), [(0, 0), (.4, 0), (.4, 1.2), (0, 1.2)], 'PlasterOchre', CLEAN)
    for q in (-1, 1):
        bar(s, (q * 3.5, y + 1.22, -Z + .19), (0, y + 2.98, -Z + .19), (.62, .14), EDGE)
    face_clock(s, (0, y + 1.45, -Z - .04), 's', .78)
    # the canopy over the platform
    cz = Z + 3.6
    for x in np.linspace(-X - 4, X + 4, 9):
        for sk in (s.near, s.far):
            sk.lathe(x, cz, [(.20, .1), (.20, .9), (.10, 1.0), (.09, 3.0), (.17, 3.2)], 8 if sk is s.near else 5, 'Iron', CLEAN)
        for a in (-1, 1):
            bar(s, (x, 2.5, cz), (x + 1.0 * a, 3.42, cz), .06)
        bar(s, (x, 2.6, cz), (x, 3.40, cz - 1.0), .06)
        bar(s, (x, 3.3, cz), (x, 3.95 if abs(x) < X else 3.95, Z + .05), .10)
        bar(s, (x, 3.3, cz), (x, 3.12, cz + 1.4), .08)
    bar(s, (-X - 4.4, 3.42, cz), (X + 4.4, 3.42, cz), (.14, .2))
    pic = tin('light', 5.4)
    n = 5
    u0, v0, u1, v1 = pic.r
    for sk in (s.near, s.far):
        for i in range(n):
            a, b = -X - 4.6 + (w + 9.2) * i / n, -X - 4.6 + (w + 9.2) * (i + 1) / n
            p = [(a, 3.24, cz + 1.5), (b, 3.24, cz + 1.5), (b, 4.06, Z + .0), (a, 4.06, Z + .0)]
            N = np.array((0, 5.1, .82)) / np.hypot(5.1, .82)
            uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            sk.face(p, N, uv, pic.mat, CLEAN)
            sk.face([(x, q - .05, z) for x, q, z in p], -N, uv, pic.mat, CLEAN)
    bar(s, (-X - 4.6, 3.2, cz + 1.5), (X + 4.6, 3.2, cz + 1.5), (.05, .24), 'Wood')
    for x in (-8, -2, 2, 8):
        s.prop('crate' if x == -8 else 'CL:Wooden_box_v1_LD2', (x * 1.45, .12, Z + 1.1), 90 + x)
        s.mark('lamp', (x, F + h - .7, 0))
        s.mark('lamp', (x * 1.4, 2.9, cz))
    s.prints.append((0, 0, w, d, 0))


def arch_trim(s, x, z, side, w, spring, y=0.0, jamb=True):
    """Stones round the head of an arch, standing out a little."""
    q = -1 if side == 's' else 1
    n = 9
    R = w / 2
    for i in range(n):
        t = -np.pi / 2 + np.pi * (i + .5) / n
        s.beam((x + (R + .13) * np.sin(t), y + spring + (R + .13) * np.cos(t), z + q * .03), (np.pi * (R + .2) / n + .02, .26 if i != n // 2 else .36, .12), 0, EDGE, roll=float(-np.degrees(t)))
    if jamb:
        for a in (-1, 1):
            s.beam((x + a * (R + .13), y + spring / 2, z + q * .03), (.26, spring, .12), 0, EDGE)


def face_clock(s, o, side, r):
    (ex, ez), (nx, nz) = SIDE[side]
    o = np.array(o, float)
    E, U, N = np.array((ex, 0, ez), float), np.array((0, 1.0, 0)), np.array((nx, 0, nz), float)
    P = lambda t, q, d: o + (E * np.sin(t) + U * np.cos(t)) * q + N * d
    ts = np.linspace(0, 2 * np.pi, 21)
    for sk in (s.seen, s.far):
        for a, b in zip(ts[:-1], ts[1:]):
            sk.face([o + N * .04, P(a, r, .04), P(b, r, .04)], N, [(0, 0), (.1, 0), (.1, .1)], 'Lime', CLEAN)
            sk.face([P(a, r, .04), P(a, r * 1.15, .04), P(b, r * 1.15, .04), P(b, r, .04)], N, [(0, 0)] * 4, 'Iron', CLEAN)
        for ang, l, b in ((304, .58, .05), (60, .82, .035)):
            t = np.radians(ang)
            g = E * np.cos(t) - U * np.sin(t)
            sk.face([o - g * b * r + N * .07, o + g * b * r + N * .07, P(t, l * r, .07) + g * b * r * .5, P(t, l * r, .07) - g * b * r * .5], N, [(0, 0)] * 4, 'Iron', CLEAN)
    for i in range(12):
        t = i * np.pi / 6
        g = E * np.cos(t) - U * np.sin(t)
        s.seen.face([P(t, .80 * r, .06) - g * .03, P(t, .80 * r, .06) + g * .03, P(t, .94 * r, .06) + g * .03, P(t, .94 * r, .06) - g * .03], N, [(0, 0)] * 4, 'Iron', CLEAN)


def track(s, L):
    """Rails along x on their sleepers, in a bed of broken stone."""
    n = int(L / .75)
    k = 4.0                                                    # the stones of a river's bank, small: broken stone
    for sk in (s.seen, s.far):
        a = L / 2
        sk.face([(-a, .10, -1.6), (a, .10, -1.6), (a, .10, 1.6), (-a, .10, 1.6)], (0, 1, 0), [(-a * k, 0), (a * k, 0), (a * k, 3.2 * k), (-a * k, 3.2 * k)], 'RiverStone', CLEAN)
        for q in (-1, 1):
            sk.face([(-a, .10, q * 1.6), (a, .10, q * 1.6), (a, -.1, q * 2.1), (-a, -.1, q * 2.1)], (0, .9, q * .4), [(-a * k, 0), (a * k, 0), (a * k, .55 * k), (-a * k, .55 * k)], 'RiverStone', CLEAN)
    for i in range(n):
        s.beam((-L / 2 + (i + .5) * L / n, .12, 0), (2.5, .12, .26), 90, 'Wood')
    for q in (-1, 1):
        s.beam((0, .24, q * .76), (L, .15, .08), 0, 'Iron')


def wagon(s, kind='box', L=9.0):
    """A goods wagon on the rails (along x): box (one goes through it by its open doors), flat, or open with high boards."""
    w, y = 2.7, 1.15
    a = L / 2
    s.slab(-a, a, -w / 2, w / 2, y, .14, PLANKS, 'Iron', side='Iron', grid=2.4)
    for q in (-1, 1):
        s.beam((0, y - .26, q * .85), (L, .26, .14), 0, 'Iron')
        s.beam((q * (a + .12), y - .25, 0), (w - .3, .24, .24), 90, 'Iron')
        for z in (-.8, .8):
            bar(s, (q * (a + .2), y - .25, z), (q * (a + .55), y - .25, z), .16)
        for dx in (-.85, .85):
            x = q * (a - 2.0) + dx
            for z in (-.76, .76):
                for sk in (s.seen, s.far):
                    disc_(sk, x, .31 + .45, z, .45, np.sign(z))
            bar(s, (x, .76, -.8), (x, .76, .8), .10)
        s.beam((q * (a - 2.0), .78, 1.02), (2.5, .30, .10), 0, 'Iron')
        s.beam((q * (a - 2.0), .78, -1.02), (2.5, .30, .10), 0, 'Iron')
    s.fences.append((np.array((0, .1, 0)), (L, .9, w - .4), 0.0))
    if kind == 'box':
        h = 2.5
        pic = tin('red' if L > 8.5 else 'brown', h)
        for q in (-1, 1):
            z = q * (w / 2 - .05)
            for x0, x1 in ((-a, -1.1), (1.1, a)):
                s.wall(*(((x0, z), (x1, z)) if q < 0 else ((x1, z), (x0, z))), y + h, y - .1, .1, pic, PLANKS, cap='Iron', foot=y, grid=0, reveal='Iron')
            s.wall(*(((q * (a - .05), -w / 2 + .1), (q * (a - .05), w / 2 - .1)) if q > 0 else ((q * (a - .05), w / 2 - .1), (q * (a - .05), -w / 2 + .1))), y + h, y - .1, .1, pic, PLANKS, cap='Iron', foot=y, grid=0, ends=(False, False), reveal='Iron')
            # the doors, slid aside
            pane(s, q * 2.2, y, z + q * .05, 's' if q < 0 else 'n', 2.1, h - .1, Atlas(I3, .003, .512, .233, .858, 2.1, 2.4), .05)
            s.beam((0, y + h - .03, z + q * .06), (L - .4, .10, .08), 0, 'Iron')
            for x in (-a + .05, -1.1, 1.1, a - .05):
                s.beam((x, y + h / 2, z + q * .06), (.10, h, .07), 0, 'Iron')
        s.slab(-a - .1, a + .1, -w / 2 - .1, w / 2 + .1, y + h + .12, .12, tin('light', 3), PLANKS, side='Iron')
    elif kind == 'open':
        for q in (-1, 1):
            z = q * (w / 2 - .05)
            s.wall(*(((-a, z), (a, z)) if q < 0 else ((a, z), (-a, z))), y + 1.1, y - .1, .1, PLANKS, cap='Iron', foot=y, grid=0, reveal='Iron')
            s.wall(*(((q * (a - .05), -w / 2 + .1), (q * (a - .05), w / 2 - .1)) if q > 0 else ((q * (a - .05), w / 2 - .1), (q * (a - .05), -w / 2 + .1))), y + 1.1, y - .1, .1, PLANKS, cap='Iron', foot=y, grid=0, ends=(False, False), reveal='Iron')
            for x in np.linspace(-a + .05, a - .05, 5):
                s.beam((x, y + .5, z + q * .07), (.10, 1.3, .07), 0, 'Iron')
        s.prop('CL:Wooden_box_v1_LD2', (-2.2, y, 0), 80)
        s.prop('CL:Wooden_box_v1_LD2square', (.4, y, .3), 15)
    elif kind == 'flat':
        s.prop('CL:Cargo_container_v1_LD2close', (0, y, 0), 0)
    # steps up to it on both sides
    for q in (-1, 1):
        if kind == 'box':
            s.stairs((0, q * (w / 2 + 1.25)), (0, q * (w / 2 - .02)), 0, y, 1.4, 'Wood', 'Wood', rise=.24)


def disc_(sk, x, y, z, r, q):
    t = np.linspace(0, 2 * np.pi, 13)
    for a, b in zip(t[:-1], t[1:]):
        sk.face([(x, y, z + q * .06), (x + r * np.sin(a), y + r * np.cos(a), z + q * .06), (x + r * np.sin(b), y + r * np.cos(b), z + q * .06)], (0, 0, q), [(0, 0)] * 3, 'Iron', CLEAN)
        sk.face([(x + r * np.sin(a), y + r * np.cos(a), z - q * .06), (x + r * np.sin(b), y + r * np.cos(b), z - q * .06), (x + r * np.sin(b), y + r * np.cos(b), z + q * .06), (x + r * np.sin(a), y + r * np.cos(a), z + q * .06)], (np.sin((a + b) / 2), np.cos((a + b) / 2), 0), [(0, 0)] * 4, 'Iron', CLEAN)


def platform(s, L, d=5.0, h=.5, ramps=True):
    """A platform along x: concrete, an edge of pale stone."""
    a = L / 2
    s.slab(-a, a, -d / 2, d / 2, h, h + .4, Tile('CL_Seamless_asphalt_v1', 6.0), False, side=EDGE, grid=5)
    for q in (-1, 1):
        s.box((0, h + .015, q * (d / 2 - .22)), (L, .07, .46), mat='WarConcrete', far=False)
    s.prints.append((0, 0, L, d, 0))
    if ramps:
        for q in (-1, 1):
            s.stairs((q * (a + .9), 0), (q * a, 0), 0, h, d - .2, EDGE, rise=.17)


# ---------------------------------------------------------------- towers, frames
def water_tower(s, high=9.6, r=2.9):
    """A tank on iron legs: a stair winds up in two flights to the walk round it."""
    a = 2.5
    for qx in (-1, 1):
        for qz in (-1, 1):
            s.box((qx * a, .25, qz * a), (1.0, .7, 1.0), mat=EDGE)
            abox(s, (qx * a, high / 2, qz * a), (.32, high, .32), RUST)
    for y0, y1 in ((.5, high / 2 - .1), (high / 2 + .1, high - .3)):
        for q in (-1, 1):
            for u, v in ((-1, 1), (1, -1)):
                bar(s, (u * a, y0, q * a), (v * a, y1, q * a), .07)
                if q > 0 or y0 > 3:
                    bar(s, (q * a, y0, u * a), (q * a, y1, v * a), .07)
    for y in (high / 2, high - .25):
        for q in (-1, 1):
            bar(s, (-a, y, q * a), (a, y, q * a), .2)
            bar(s, (q * a, y, -a), (q * a, y, a), .2)
    W = r + 1.35
    # up from the west: first flight outside along the south, a landing, the second along the east, to a hatch in the walk
    m = high / 2
    x = -a - 2.4
    s.stairs((-a - 3.6 + .0, -a - 1.2), (a + .4, -a - 1.2), 0, m, 1.2, 'Iron', solid=False, rise=.23)
    s.slab(a + .4, a + 1.8, -a - 1.8, -a - .5, m, .1, 'Iron')
    s.stairs((a + 1.2, -a - .5), (a + 1.2, a + .9), m, high, 1.2, 'Iron', solid=False, rise=.25)
    rail(s, (-a - 3.6, -a - 1.82), (a + .4, -a - 1.82), 0, 1.0, y1=m)
    rail(s, (a + .4, -a - 1.82), (a + 1.8, -a - 1.82), m)
    rail(s, (a + 1.82, -a - 1.8), (a + 1.82, -a - .5), m)
    rail(s, (a + 1.82, -a - .5), (a + 1.82, a + .9), m, 1.0, y1=high)
    rail(s, (a + .58, -a - .5), (a + .58, a - 2.6), m, 1.0, y1=m + (high - m) * .5)
    for px, pz, y in ((a + 1.7, -a - 1.7, m), (a + .5, -a - 1.7, m), (a + 1.7, -a - .6, m), (0, -a - 1.7, m * .69)):
        bar(s, (px, 0, pz), (px, y, pz), .12, collide=True)
    hx = (a + .55, W)
    s.slab(-W, W, -W, W, high, .14, PLANKS, 'Iron', side='Iron', holes=[(a + .55, a + 1.84, -W + .0 - .01, a + .9)], grid=2.6)
    for p, q in (((-W, -W), (a + .55, -W)), ((-W, W), (W, W)), ((-W, -W), (-W, W)), ((W, a + .9), (W, W)), ((a + .53, -W), (a + .53, a + .4))):
        rail(s, p, q, high, 1.05)
        bar(s, (p[0], high + .3, p[1]), (q[0], high + .3, q[1]), (.03, .5), 'Iron')
    # the tank
    pic = Atlas('CL_Oil_tank_v1', .005, .20, .995, .64, 12.0, 3.6)
    u0, v0, u1, v1 = pic.r
    for sk, n in ((s.near, 16), (s.far, 10)):
        t = np.linspace(0, 2 * np.pi, n + 1)
        for i in range(n):
            pts = [(r * np.sin(b), y, r * np.cos(b)) for b, y in ((t[i], high + .3), (t[i + 1], high + .3), (t[i + 1], high + 4.0), (t[i], high + 4.0))]
            nn = [(np.sin(b), 0, np.cos(b)) for b in (t[i], t[i + 1], t[i + 1], t[i])]
            f0, f1 = (2 * i / n) % 1, ((2 * i + 2) / n - 1e-6) % 1
            sk.face(pts, np.array(nn), [(u0 + (u1 - u0) * f0, v0), (u0 + (u1 - u0) * f1, v0), (u0 + (u1 - u0) * f1, v1), (u0 + (u1 - u0) * f0, v1)], pic.mat, CLEAN)
        sk.lathe(0, 0, [(.05, high + .30), (r, high + .30)][::-1], n, 'Iron', CLEAN)
        sk.lathe(0, 0, [(r + .18, high + 3.95), (r * .5, high + 4.7), (.02, high + 5.1)], n, 'Iron', CLEAN)
    s.box((0, high + .12, 0), (r * 1.4, .34, r * 1.4), mat='Iron')
    for i in range(3):
        for sk in (s.seen,):
            sk.lathe(0, 0, [(r + .03, high + .9 + i * 1.2), (r + .04, high + 1.0 + i * 1.2)], 16, 'Iron', CLEAN)


def frame_house(s, w=20.0, d=12.0, floors=3, h=3.3, seed=1):
    """A house of concrete that is being built: floors on columns, a stair, some walls of block already up."""
    X, Z = w / 2, d / 2
    nx, nz = 4, 2
    rng = np.random.default_rng(seed)
    s.slab(-X, X, -Z, Z, F, .5, EDGE, False)
    sx, run = -X + 1.6, 5.4
    for k in range(floors):
        y = F + k * h
        for i in range(nx + 1):
            for j in range(nz + 1):
                abox(s, (-X + .35 + (w - .7) * i / nx, y + h / 2, -Z + .35 + (d - .7) * j / nz), (.42, h, .42), concrete(3.3))
        top = k == floors - 1
        s.slab(-X, X, -Z, Z, y + h, .26, EDGE if not top else 'WarConcrete', 'WarConcrete', holes=[(sx - .75, sx + .75, -run / 2 + 1.5, run / 2 + .02)], grid=3.4)
        s.stairs((sx, -run / 2), (sx, run / 2), y, y + h, 1.35, EDGE, solid=False, rise=.2)
        rail(s, (sx + .8, -run / 2 + 1.5), (sx + .8, run / 2), y + h, 1.0)
        # walls of block, whole, half up, with windows in them
        for i in range(nx):
            for q in (-1, 1):
                r = rng.random()
                a, b = -X + .56 + (w - .7) * i / nx, -X + .14 + (w - .7) * (i + 1) / nx
                m = (b - a) / 2
                if r < .42:
                    hh = h - .26
                    hs = [Hole(m, 1.5, y + 1.0, 1.3)] if not (k == 0 and i == 1) else [Hole(m, 1.5, y, 2.3)]
                elif r < .75 or k > 0:
                    hh, hs = 1.0, []
                else:
                    continue
                s.wall(*(((a, q * (Z - .35)), (b, q * (Z - .35))) if q < 0 else ((b, q * (Z - .35)), (a, q * (Z - .35)))), y + hh, y - .02, .2, blocks(3.3), holes=hs, foot=y, grid=0, cap=EDGE)
        for q in (-1, 1):
            for j in range(nz):
                a, b = -Z + .56 + (d - .7) * j / nz, -Z + .14 + (d - .7) * (j + 1) / nz
                hh = h - .26 if rng.random() < .5 else 1.0
                s.wall(*(((q * (X - .35), a), (q * (X - .35), b)) if q > 0 else ((q * (X - .35), b), (q * (X - .35), a))), y + hh, y - .02, .2, blocks(3.3), holes=[Hole((b - a) / 2, 1.4, y, 2.3)] if k == 0 and j == 0 else [Hole((b - a) / 2, 1.5, y + 1.0, 1.3)] if hh > 2 else [], foot=y, grid=0, cap=EDGE)
        s.mark('lamp', (0, y + h - .55, 0))
    y = F + floors * h
    for i in range(nx + 1):                                        # iron rods out of the columns' heads
        for j in range(nz + 1):
            for a in (-.12, .12):
                bar(s, (-X + .35 + (w - .7) * i / nx + a, y, -Z + .35 + (d - .7) * j / nz + a), (-X + .35 + (w - .7) * i / nx + a * 1.4, y + .9, -Z + .35 + (d - .7) * j / nz + a * .6), .03, 'Iron')
    for a, b in (((-X + .2, -Z + .2), (X - .2, -Z + .2)), ((X - .2, -Z + .2), (X - .2, Z - .2)), ((X - .2, Z - .2), (-X + .2, Z - .2)), ((-X + .2, Z - .2), (-X + .2, -Z + .2))):
        s.wall(b, a, y + .75, y - .02, .2, blocks(1.4), foot=y, grid=0, cap=EDGE, ends=(True, True))
    for p, what in (((3, F, 2), 'CL:Palet_v1_set'), ((6, F, -2), 'CL:Wooden_box_v1_LD2'), ((2, F + h, -1), 'CL:Palet_v1_set'), ((5, F + 2 * h, 2), 'CL:Palet_v1_single'), ((1, y, 1), 'CL:Palet_v1_set'), ((6, y, -2), 'CL:Barrel_v1_LD2')):
        s.prop(what, p, rng.uniform(0, 360))
    s.prints.append((0, 0, w, d, 0))


def closed(s, w=11.0, d=10.0, floors=3, wall='brick', roof='tiles', seed=1):
    """A house nobody enters: the town goes on past the edge of the map."""
    X, Z = w / 2, d / 2
    top = floors * H
    for k in range(floors):
        s.room(-X, X, -Z, Z, (k + 1) * H, -1.2 if k == 0 else k * H, .3, out=face(wall, H, k == 0), inn='Plaster', foot=k * H, grid=0, cap=EDGE, only='out')
        for side in 'snew':
            L = w if side in 'sn' else d
            n = max(1, int((L - 1.4) // 2.6))
            for i in range(n):
                u = -L / 2 + L * (i + .5) / n
                x, z = (u, dict(s=-Z, n=Z)[side]) if side in 'sn' else (dict(e=X, w=-X)[side], u)
                if k == 0 and i == n // 2 and side in 's':
                    pane(s, x, 0, z, side, 1.15, 2.2, STEEL, .02)
                else:
                    pane(s, x, k * H + 1.0, z, side, 1.0, 1.45, WINDOW, .02)
                    (ex, ez), (nx, nz) = SIDE[side]
                    s.beam((x + nx * .05, k * H + .94, z + nz * .05), (1.3, .12, .2), 0 if side in 'sn' else 90, EDGE)
        for q in (-1, 1):
            s.beam((0, (k + 1) * H - .05, q * (Z + .035)), (w + .14, .24, .08), 0, EDGE)
            s.beam((q * (X + .035), (k + 1) * H - .05, 0), (d, .24, .08), 90, EDGE)
    if roof == 'flat':
        s.slab(-X + .05, X - .05, -Z + .05, Z - .05, top, .2, TARMAC, False, grid=6)
        parapet(s, -X, X, -Z, Z, top, face(wall, .9), h=.8)
    elif roof == 'tiles':
        ax = 'x' if w >= d else 'z'
        g = min(X, Z) * .55
        o = .4
        for sk in (s.near, s.far):
            at = (lambda u, y, v: (u, y, v)) if ax == 'x' else (lambda u, y, v: (v, y, u))
            hu, hv = (X, Z) if ax == 'x' else (Z, X)
            for q in (-1, 1):
                N = np.array(at(0, hv, q * g)) / np.hypot(hv, g)
                sk.face([at(-hu - o, top - g * o / hv, q * (hv + o)), at(hu + o, top - g * o / hv, q * (hv + o)), at(hu + o, top + g, 0), at(-hu - o, top + g, 0)], N, [(-hu, 0), (hu, 0), (hu, hv * 1.14), (-hu, hv * 1.14)], 'RoofTiles', CLEAN)
                sk.face([at(q * hu, top, -hv), at(q * hu, top, hv), at(q * hu, top + g, 0)], at(q, 0, 0), [(-hv, 0), (hv, 0), (0, g)], WASH.get(wall, 'Plaster'), CLEAN)
    else:
        tinroof(s, -X, X, -Z, Z, top, min(X, Z) * .5, 'x' if w >= d else 'z', .4, tin(('rust', 'red', 'brown')[seed % 3], 3.4), ends=face(wall), under=False)


# ---------------------------------------------------------------- ways under the ground, and small things of the street
def tunnel(s, L, rise, run, w=2.0, h=2.45, lip=.9, arch=True):
    """A way under the ground along +z from z = 0: level for L metres, then stairs up to 'rise' in the open, walls round their
    pit. Land.holes must leave the pit open: pit(L, run)."""
    pic = concrete(h + .4, True)
    a = w / 2
    z1 = L + run
    o0 = L + 1.0                                                # where the pit is open to the sky
    s.slab(-a - .2, a + .2, 0, L + .3, 0, .3, POURED, False)
    s.slab(-a - .3, a + .3, 0, o0, h + .24, .24, EDGE, 'Plaster')
    for q in (-1, 1):
        x = q * (a + .15)
        p0, p1, p2 = (x, 0), (x, o0), (x, z1 + .1)
        go = lambda u, v, top, **k: s.wall(*((v, u) if q > 0 else (u, v)), top, -.4, .3, pic, pic, foot=0, **k)
        go(p0, p1, h + .02, ends=(False, False))
        go(p1, p2, rise + lip, cap=EDGE)
    s.wall((a + .3, o0 + .13), (-a - .3, o0 + .13), rise + lip, h, .26, pic, pic, cap=EDGE, foot=h)
    s.stairs((0, L), (0, z1), 0, rise, w + .02, EDGE, 'Plaster', low=-.3, rise=.21)
    for z in np.arange(1.6, L, 5.5):
        s.mark('lamp', (a - .22, 2.0, z))
    s.mark('lamp', (a - .22, 2.0, L - .3))


def pit(at, yaw, L, run, w=2.0):
    """The hole in the ground over a tunnel's stairs: (x, z, w, d)."""
    from kit import turn
    c = turn(yaw) @ np.array((0, 0, L + 1.0 + (run - 1.0) / 2)) + np.array(at, float)
    d = run - 1.0
    return (c[0], c[2], w + .3, d) if yaw % 180 == 0 else (c[0], c[2], d, w + .3)


def downstair(s, run, h, w=1.5):
    """Stairs along a wall: down along +x from a landing at 0 to -h; the wall on the +z side."""
    X = run / 2
    s.slab(-X - 1.3, -X, -w / 2, w / 2, 0, .22, EDGE, 'Plaster')
    s.stairs((X, 0), (-X, 0), -h, 0, w, EDGE, 'WarConcrete', low=-h - .3, rise=.2)
    s.box((-X - .65, -h / 2 - .1, 0), (1.3, h, w - .06), mat='WarConcrete')
    for a, b, y0, y1 in (((-X - 1.3, -w / 2 + .05), (-X, -w / 2 + .05), 0, 0), ((-X, -w / 2 + .05), (X, -w / 2 + .05), 0, -h)):
        rail(s, a, b, y0, 1.0, y1=y1)


def yardwall(s, L, h=3.0, gates=(), pic=None, t=.35, lintel=True):
    """A wall between two houses with ways through it."""
    hs = [door(x + L / 2, w, q) for x, w, q in gates]
    s.wall((-L / 2, 0), (L / 2, 0), h, -.5, t, pic or brick(h, True), pic or brick(h, True), holes=hs, cap=EDGE, foot=0)
    if lintel:
        for x, w, q in gates:
            s.beam((x, q + .16, 0), (w + .7, .32, t + .08), 0, EDGE)


def gate(s, w=7.0, h=3.0, pic=None):
    """A gate of sheet iron, shut: the end of the town."""
    p = pic or SLIDE
    n = max(1, int(round(w / p.w)))
    u0, v0, u1, v1 = p.r
    for q in (-1, 1):
        abox(s, (q * (w / 2 + .3), h / 2, 0), (.6, h + .6, .6), Atlas(FEN, .62, .02, .99, .54, 1.6, 3.4))
        for sk in (s.near, s.far):
            for i in range(n):
                a, b = -w / 2 + w * i / n, -w / 2 + w * (i + 1) / n
                sk.face([(a, .02, q * .05), (b, .02, q * .05), (b, h, q * .05), (a, h, q * .05)], (0, 0, q), [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], p.mat, CLEAN)
    s.beam((0, h + .06, 0), (w, .14, .2), 0, 'Iron')


def lamppost(s, h=4.6):
    """A street lamp: an iron post with an arm over the street (to -z)."""
    for sk in (s.near, s.far):
        sk.lathe(0, 0, [(.16, 0), (.16, .5), (.085, .62), (.06, h - .2), (.05, h + .3)], 8 if sk is s.near else 5, 'Iron', CLEAN)
    bar(s, (0, h, 0), (0, h + .42, -1.25), .06)
    s.box((0, h + .40, -1.45), (.20, .10, .62), mat='Iron', solid=False)
    s.mark('lamp', (0, h + .22, -1.45))


def bench(s):
    for z, y, w in ((-.14, .45, .16), (.05, .45, .16), (.24, .45, .16)):
        s.beam((0, y, z), (1.8, .05, w), 0, 'Wood')
    for y in (.68, .86):
        s.beam((0, y, .36), (1.8, .13, .04), 0, 'Wood', tilt=-10)
    for x in (-.75, .75):
        s.beam((x, .22, .06), (.08, .44, .44), 0, 'Iron')
        s.beam((x, .66, .37), (.06, .5, .05), 0, 'Iron', tilt=-10)
    s.fences.append((np.array((0, 0, .08)), (1.8, .8, .5), 0.0))


def fountain(s, r=2.9):
    """A round basin of pale concrete with a stem and a bowl in its middle."""
    import alhambra as A
    for sk, n in ((s.near, 24), (s.far, 12)):
        sk.lathe(0, 0, [(r + .15, 0), (r + .15, .12), (r, .14), (r, .5), (r + .12, .52), (r + .12, .64), (r - .28, .64), (r - .28, .10), (.4, .10)], n, 'WarConcrete', CLEAN)
        sk.lathe(0, 0, [(.42, .1), (.42, .35), (.20, .5), (.17, 1.25), (1.05, 1.62), (1.10, 1.74), (.98, 1.74), (.1, 1.55)], n, 'WarConcrete', CLEAN)
    k = r * .69
    A.water(s, -k, k, -k, k, .48)
    for a in range(4):
        t = a * np.pi / 2
        x, z = np.sin(t) * (k + (r - .3 - k) / 2), np.cos(t) * (k + (r - .3 - k) / 2)
        A.water(s, x - (k * .8 if a % 2 == 0 else (r - .3 - k) / 2), x + (k * .8 if a % 2 == 0 else (r - .3 - k) / 2), z - (k * .8 if a % 2 else (r - .3 - k) / 2), z + (k * .8 if a % 2 else (r - .3 - k) / 2), .48)
    s.fences.append((np.array((0, 0, 0)), (r * 1.5, 1.8, r * 1.5), 45.0))


def kiosk(s, w=3.4, d=2.6):
    """A little shop in the park or by the station."""
    h = 2.6
    s.room(-w / 2, w / 2, -d / 2, d / 2, h, -.3, .12, holes=dict(s=[Hole(0, w - .9, 1.0, 1.1)], n=[door(w / 2 - .75, .9, 2.1)]), out=tin('teal', h), inn=PLANKS, foot=0, cap='Iron', reveal='Iron')
    s.slab(-w / 2 + .1, w / 2 - .1, -d / 2 + .1, d / 2 - .1, .06, .2, PLANKS, False)
    s.box((0, .98, -d / 2 - .12), (w - .7, .06, .5), mat='Wood')
    s.slab(-w / 2 - .35, w / 2 + .35, -d / 2 - .8, d / 2 + .2, h + .14, .12, tin('red', 3), PLANKS, side='Iron')
    s.prop('fruit', (-.6, 1.02, -d / 2 - .1), 0)
    s.prop('fruit_b', (.5, 1.02, -d / 2 - .1), 90)
    s.prop('crate', (.9, .06, .6), 90)
    s.mark('lamp', (0, h - .3, 0))


def mouth(s, w=9.0, h=3.2, deep=5.0):
    """Where the canal goes under the town: an arch in a wall across it, dark behind (the wall's face to -z)."""
    s.wall((-w / 2 - .4, 0), (w / 2 + .4, 0), h + 1.0, -.5, .7, concrete(h + 1), 'WarConcrete', holes=[Hole(w / 2 + .4, w - 2.4, 0, 1.2, 'round', fine=12)], cap=EDGE, foot=0)
    for q in (-1, 1):
        s.wall(*(((q * (w / 2 - 1.1), .3), (q * (w / 2 - 1.1), deep)) if q < 0 else ((q * (w / 2 - 1.1), deep), (q * (w / 2 - 1.1), .3))), h + .8, -.5, .3, 'WarConcrete', 'WarConcrete', foot=0)
    s.slab(-w / 2, w / 2, .3, deep, h + .6, .3, 'WarConcrete', 'WarConcrete')
    for sk in (s.near, s.far):
        sk.face([(-w / 2, -.3, deep - .1), (w / 2, -.3, deep - .1), (w / 2, h + .6, deep - .1), (-w / 2, h + .6, deep - .1)], (0, 0, -1), [(0, 0)] * 4, 'Iron', CLEAN)
    for x in np.arange(-w / 2 + 1.6, w / 2 - 1.2, .55):
        bar(s, (x, 0, .1), (x, h - .1, .1), .06)
    s.fences.append((np.array((0, 0, .1)), (w, h, .3), 0.0))


def rails_end(s):
    """A buffer at the end of a track."""
    for q in (-.76, .76):
        bar(s, (0, 0, q), (0, 1.25, q), .16, collide=True)
        bar(s, (1.1, .1, q), (0, 1.1, q), .12)
    s.beam((-.12, 1.1, 0), (2.3, .34, .2), 90, 'Wood', collide=True)


def hall(s, piece, w, d, solid=True):
    """One of Steel City's own halls (or tanks): only its plan is known here."""
    s.prop('CL:' + piece, (0, 0, 0), 0)
    s.prints.append((0, 0, w, d, 0))
