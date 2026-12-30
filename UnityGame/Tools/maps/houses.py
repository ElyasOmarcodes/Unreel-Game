"""
What an Afghan village is built of, each a function that raises it on a Site (kit.py): rooms with beams and deep
windows, houses of several kinds (flat roofed, domed, with an upper room, a pillared porch), the great fort with
its towers and its inner houses, a fort shot to ruins, raisin houses with their pierced walls, shops, a stone
fold, the karez under the ground. Nothing is a copy of its neighbour: every one takes its measures from its own
numbers.
"""
import numpy as np
from kit import Site, noise, smooth

DOOR_W, DOOR_H = 1.35, 2.20
CLOTHS = 16          # pictures on the sheet of cloths


def door(s, x, z, axis, y=0.0, w=DOOR_W, h=DOOR_H, leaf=None, frame=True, arch=0.25, side=1, t=0.6):
    """A doorway in a wall running along 'axis' ('x' or 'z'); leaf None: open hole, 0..1: how far its leaves stand open."""
    yaw = 0 if axis == 'x' else 90
    s.hole((x, y + h / 2 - 0.1, z), (w, h + 0.2, 1.7), yaw, arch=arch if not frame else 0.0)
    dx, dz = (1, 0) if axis == 'x' else (0, 1)
    nx, nz = (0, side) if axis == 'x' else (side, 0)
    if frame:
        for q in (-1, 1):
            s.beam((x + dx * q * (w / 2 - 0.03) + nx * t * 0.18, y + h / 2, z + dz * q * (w / 2 - 0.03) + nz * t * 0.18), (0.13, h, 0.16), yaw)
        s.beam((x + nx * t * 0.18, y + h + 0.02, z + nz * t * 0.18), (w + 0.7, 0.16, 0.22), yaw)
    if leaf is not None:
        a = 100 * leaf
        for q in (-1, 1):
            lw = w / 2 - 0.06
            hx, hz = x + dx * q * (w / 2 - 0.06) + nx * 0.02, z + dz * q * (w / 2 - 0.06) + nz * 0.02
            turned = yaw + q * a * (1 if axis == 'x' else 1) * side
            r = np.radians(turned)
            ax, az = np.cos(r) * -q, -np.sin(r) * -q
            s.beam((hx + ax * lw / 2, y + h / 2 - 0.02, hz + az * lw / 2), (lw, h - 0.08, 0.06), turned, paint(s), uv='full')


def paint(s):
    """The colour of a house's doors: bare wood, or the blue or green paint of the bazaar."""
    if not hasattr(s, 'door_paint'):
        s.door_paint = ('Door', 'DoorBlue', 'DoorGreen')[s.seed % 3]
    return s.door_paint


def window(s, x, z, axis, y=1.05, w=0.8, h=0.95, frame=True, t=0.5):
    yaw = 0 if axis == 'x' else 90
    s.hole((x, y + h / 2, z), (w, h, 1.5), yaw)
    if frame:
        dx, dz = (1, 0) if axis == 'x' else (0, 1)
        s.beam((x, y + h / 2, z), (0.06, h, 0.06), yaw)
        s.beam((x, y + h * 0.55, z), (w, 0.05, 0.05), yaw)
        s.beam((x, y + h + 0.05, z), (w + 0.45, 0.12, t + 0.12), yaw)


def beams(s, x0, x1, z, axis, y, out, every=0.62, r=0.13):
    """The ends of the roof beams standing out of a wall."""
    n = max(1, int((x1 - x0) / every))
    for i in range(n + 1):
        u = x0 + (x1 - x0) * (i + 0.5) / (n + 1) + s.rng.normal(0, 0.05)
        l = 0.75 + s.rng.uniform(0, 0.45)
        c = (u, y + s.rng.normal(0, 0.015), z + out * (l / 2 - 0.15)) if axis == 'x' else (z + out * (l / 2 - 0.15), y + s.rng.normal(0, 0.015), u)
        s.beam(c, (r, r, l), 0 if axis == 'x' else 90)


def rooms(s, x0, x1, z0, z1, y=0.0, h=2.9, t=0.55, mat='Kahgel', parapet=0.55, roof=True, floor=False, beam=None, ruin=0.0):
    """Four walls and a flat mud roof with a low parapet; beam: the sides ('n','s','e','w') where the roof beams stand out."""
    H = h + 0.28 + parapet
    for a, b in (((x0, z0), (x1, z0)), ((x1, z0), (x1, z1)), ((x1, z1), (x0, z1)), ((x0, z1), (x0, z0))):
        s.wall(a, b, y + H, t=t, top=t * 0.8, y0=y - (0.6 if y < 0.5 else 0.05), mat=mat, ruin=ruin, end=t * 0.35, wave=0.05)
    if roof:
        s.box(((x0 + x1) / 2, y + h + 0.13, (z0 + z1) / 2), (abs(x1 - x0), 0.30, abs(z1 - z0)), mat='MudRoof', r=0.03, k=0.06)
    if floor:
        s.box(((x0 + x1) / 2, y - 0.13, (z0 + z1) / 2), (abs(x1 - x0), 0.30, abs(z1 - z0)), mat='MudRoof', r=0.03, k=0.06)
    for q in beam or '':
        if q in 'ns':
            beams(s, min(x0, x1) + 0.4, max(x0, x1) - 0.4, z1 if q == 'n' else z0, 'x', y + h - 0.10, 1 if q == 'n' else -1)
        else:
            beams(s, min(z0, z1) + 0.4, max(z0, z1) - 0.4, x1 if q == 'e' else x0, 'z', y + h - 0.10, 1 if q == 'e' else -1)
    return y + h + 0.28


def niche(s, x, y, z, axis, w=0.7, h=0.8, deep=0.28, out=1):
    """A shelf cut into a wall from the inside."""
    c = (x, y + h / 2, z + out * 0.0) if axis == 'x' else (x, y + h / 2, z)
    s.hole(c, (w, h, deep), 0 if axis == 'x' else 90, arch=0.5)


def furnish(s, x0, x1, z0, z1, y=0.03, rich=True):
    """A lived-in room: a carpet, mattresses along a wall, pots in a corner."""
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    w, d = abs(x1 - x0) - 1.3, abs(z1 - z0) - 1.3
    if w < 1.2 or d < 1.2:
        return
    if rich:
        W, D = min(w, 4.2), min(d, 2.6)
        if W < D:
            s.beam((cx, y + 0.012, cz), (D, 0.02, W), 90, 'Carpet', uv='flat')
        else:
            s.beam((cx, y + 0.012, cz), (W, 0.02, D), 0, 'Carpet', uv='flat')
        s.beam((x0 + 0.75, y + 0.10, cz), (0.75, 0.17, min(d, 3.0)), 0, 'Cloth')
    s.prop(s.rng.choice(['pot_a', 'pot_b', 'pot_c', 'basket']), (x1 - 0.65, y, z1 - 0.65), s.rng.uniform(0, 360))
    s.prop(s.rng.choice(['pot_a', 'pot_b', 'jug', 'crate']), (x1 - 1.25, y, z1 - 0.6), s.rng.uniform(0, 360))


def yard_wall(s, pts, h=2.5, mat='Pakhsa', t=0.62, ruin=0.0, stone=0.0, closed=True, brick=0.0):
    """The wall round a yard; stone: a foot of river stones this high; brick: a head of bare mud bricks."""
    n = len(pts)
    for i in range(n if closed else n - 1):
        a, b = pts[i], pts[(i + 1) % n]
        r = ruin[i % len(ruin)] if isinstance(ruin, (list, tuple)) else ruin
        s.wall(a, b, h * s.rng.uniform(0.94, 1.06), t=t, top=t * 0.66, mat=mat, ruin=r, end=t * 0.3)
        if stone > 0:
            s.wall(a, b, stone * s.rng.uniform(0.9, 1.1), t=t + 0.18, top=t + 0.10, mat='RiverStone', end=t * 0.3, wave=0.05, k=0.03)


def well(s, x, z):
    s.tower((x, z), 0.85, 0.80, 0.75, mat='RiverStone')
    s.round.pop()
    s.drum((x, z), 0.52, -1.6, 1.2)
    for q in (-1, 1):
        s.beam((x + q * 0.95, 1.05, z), (0.13, 2.1, 0.13), 0)
    s.beam((x, 2.05, z), (2.2, 0.13, 0.13), 0)
    s.prop('bucket', (x + 0.35, 0.78, z + 0.55), 20)


def oven(s, x, z):
    """The bread oven (tandoor) of a yard."""
    s.dome((x, 0.0, z), 0.75, 0.80, base=0.5, mat='Kahgel', hollow=False)
    s.drum((x, z), 0.30, 0.25, 1.2)
    s.soot[s._part((x - 0.6, 0.4, z - 0.6), (x + 0.6, 1.1, z + 0.6), 0)[0]] = 0.9


def hay(s, x, z, r=1.3):
    s.heap((x, z), r, r * 0.9, r * 1.15, mat='Rubble', rough=0.5)


# ------------------------------------------------------------------------------------------------ houses

def house_flat(s, w, d, gate='s', upper=False, ruin=0.0, porch=False, wallh=2.5, stone=0.0, mat='Pakhsa', side=1):
    """A yard with one or two rooms along its north side, a stair up to the flat roof, sometimes a room on top."""
    X, Z = w / 2, d / 2
    dep = 4.6
    zr = Z - dep
    yard_wall(s, [(-X, -Z), (X, -Z), (X, Z), (-X, Z)], wallh, mat, ruin=[ruin, ruin * 0.8, 0, ruin * 0.6], stone=stone)
    xs = X - 2.6 if side > 0 else -X + 2.6       # where the stair goes
    x0, x1 = (-X, xs) if side > 0 else (xs, X)
    top = rooms(s, x0, x1, zr, Z, h=2.75, beam='s' if not porch else '')
    split = x0 + (x1 - x0) * s.rng.uniform(0.45, 0.6)
    s.wall((split, zr), (split, Z), 2.9, t=0.45, top=0.45)
    door(s, split, zr + dep * 0.62, 'z', frame=False)
    a, b = x0 + (split - x0) * 0.5, split + (x1 - split) * 0.5
    door(s, a, zr, 'x', leaf=0.9 if not ruin else None, side=-1)
    window(s, b, zr, 'x')
    if split - x0 > 4.4:
        window(s, x0 + 1.0, zr, 'x', w=0.7)
    window(s, x0 if side > 0 else x1, Z - dep * 0.45, 'z', y=1.5, w=0.55, h=0.6, frame=False)
    furnish(s, x0 + 0.3, split - 0.25, zr + 0.3, Z - 0.3)
    furnish(s, split + 0.25, x1 - 0.3, zr + 0.3, Z - 0.3, rich=s.rng.random() < 0.5)
    niche(s, a + 1.4 if a + 2 < split else a - 1.2, 1.1, Z - 0.28, 'x')
    s.weak((b, 0.0, Z), axis='x')                      # an old back door, walled up
    # the stair along the house's end, up to the roof
    xm = xs + (1.15 if side > 0 else -1.15)
    s.stairs((xm, zr - 1.3), (xm, Z - 1.6), 0, top, w=1.35)
    s.box((xm - 0.2 * side, top / 2 - 0.1, Z - 0.9), (1.9, top + 0.2, 1.5), r=0.05)
    s.hole(((xs), top + 0.55, Z - 0.95), (1.3, 1.3, 1.3), 90)
    if upper:
        ux0, ux1 = (x0, split) if side > 0 else (split, x1)
        rooms(s, ux0, ux1, zr, Z, y=top, h=2.5, t=0.48, parapet=0.35, beam='s')
        ex = ux1 if side > 0 else ux0
        door(s, ex, zr + dep * 0.4, 'z', y=top, leaf=None)
        window(s, (ux0 + ux1) / 2, zr, 'x', y=top + 0.9, w=1.0)
        window(s, (ux0 + ux1) / 2, Z, 'x', y=top + 0.95, w=0.7, h=0.8)
    if porch:
        # a pillared porch before the rooms
        n = 4
        for i in range(n):
            s.beam((x0 + 0.5 + (x1 - x0 - 1.0) * i / (n - 1), 1.35, zr - 2.0), (0.2, 2.7, 0.2), 0, collide=True)
        s.beam(((x0 + x1) / 2, 2.76, zr - 2.0), (x1 - x0, 0.2, 0.2), 0)
        m = int((x1 - x0) / 0.7)
        for i in range(m + 1):
            s.beam((x0 + 0.2 + (x1 - x0 - 0.4) * i / m, 2.9, zr - 1.1), (0.12, 0.12, 2.5), 0)
        s.box(((x0 + x1) / 2, 3.03, zr - 1.05), (x1 - x0, 0.22, 2.4), mat='MudRoof', r=0.04, k=0.04)
        s.box(((x0 + x1) / 2, 0.1, zr - 1.0), (x1 - x0, 0.35, 2.3), r=0.05)
    gx = s.rng.uniform(-0.2, 0.2) * w
    if gate == 's':
        door(s, gx, -Z, 'x', w=1.7, h=2.25, leaf=0.95, side=1, t=0.62)
    elif gate == 'e':
        door(s, X, -Z * 0.35, 'z', w=1.7, h=2.25, leaf=0.95, side=-1, t=0.62)
    elif gate == 'w':
        door(s, -X, -Z * 0.35, 'z', w=1.7, h=2.25, leaf=0.95, side=1, t=0.62)
    elif gate == 'n':
        pass
    if s.rng.random() < 0.6:
        oven(s, -X + 1.8 if side > 0 else X - 1.8, -Z + 1.7)
    s.prop('charpoy', (s.rng.uniform(-2, 2), 0.02, zr - (3.4 if porch else 1.9)), s.rng.uniform(-15, 15))
    for _ in range(4):
        s.prop(s.rng.choice(['pot_d', 'pot_b', 'basket', 'crate', 'jerrycan', 'sack', 'sack_b', 'pot_d']), (s.rng.uniform(-X + 1, X - 1), 0.0, -Z + s.rng.uniform(0.8, 1.4)), s.rng.uniform(0, 360))
    s.mark('roof', ((x0 + x1) / 2, top, (zr + Z) / 2))
    return top


def house_domed(s, w, d, domes=3, gate='s', ruin=0.0, stone=0.5):
    """A row of domed rooms, as in the dry west: cool inside, a stepped back way over the haunches of the domes."""
    X, Z = w / 2, d / 2
    dep = min(5.0, w / domes)
    yard_wall(s, [(-X, -Z), (X, -Z), (X, Z), (-X, Z)], 2.4, 'Kahgel', ruin=[ruin, ruin, 0, 0], stone=stone)
    zr = Z - dep
    W = w / domes
    for i in range(domes):
        x0, x1 = -X + i * W, -X + (i + 1) * W
        rooms(s, x0, x1, zr, Z, h=2.45, parapet=0.12, roof=False)
        c = ((x0 + x1) / 2, 2.45, (zr + Z) / 2)
        s.box((c[0], 2.6, c[2]), (W, 0.30, dep), mat='MudRoof', r=0.03)
        r = min(W, dep) / 2 + 0.05
        s.dome(c, r, r * 0.92, base=0.1)
        s.drum((c[0], c[2]), 0.28, c[1] + r * 0.5, c[1] + r + 0.3)     # the smoke hole
        door(s, c[0], zr, 'x', leaf=None if i % 2 else 0.85, side=-1, arch=0.6, frame=i % 2 == 0)
        if i:
            door(s, x0, c[2], 'z', frame=False, arch=0.8)
        furnish(s, x0 + 0.35, x1 - 0.35, zr + 0.35, Z - 0.35, rich=i != 1)
        if i == 0:
            s.weak((c[0], 0.0, Z), axis='x')
    s.stairs((X - 0.95, zr - 4.0), (X - 0.95, zr - 0.3), 0, 2.75, w=1.3)
    s.hole((X - 0.95, 3.35, zr), (1.3, 1.2, 1.4), k=0.03)
    door(s, -X * 0.3, -Z, 'x', w=1.6, h=2.2, leaf=0.9, side=1)
    oven(s, X - 2.4, -Z + 1.8)
    s.prop('basket', (-X + 1.2, 0, 0), 30)
    s.prop('pot_c', (-X + 1.2, 0, 0.9), 80)
    s.mark('roof', (0, 2.8, zr + 0.4))


def house_tower(s, w, d, ruin=0.0):
    """A square dwelling tower of three floors in a small yard: the look-out of the quarter, firing slits round its top."""
    X, Z = w / 2, d / 2
    yard_wall(s, [(-X, -Z), (X, -Z), (X, Z), (-X, Z)], 2.5, 'Pakhsa', ruin=[0, ruin, 0, ruin], stone=0.7)
    a = 5.4
    x0, z0 = X - a - 0.2, Z - a - 0.2
    x1, z1 = x0 + a, z0 + a
    top = rooms(s, x0, x1, z0, z1, h=2.8, t=0.75, parapet=0.0)
    top2 = rooms(s, x0 + 0.05, x1 - 0.05, z0 + 0.05, z1 - 0.05, y=top, h=2.6, t=0.62, parapet=0.0)
    for q0, q1 in (((x0, z0), (x1, z0)), ((x1, z0), (x1, z1)), ((x1, z1), (x0, z1)), ((x0, z1), (x0, z0))):
        s.wall(q0, q1, top2 + 1.15, t=0.55, top=0.5, y0=top2 - 0.2, end=0.2)
    for u in (0.25, 0.5, 0.75):
        for zq in (z0, z1):
            s.hole((x0 + a * u, top2 + 0.62, zq), (0.32, 0.6, 1.4))
        for xq in (x0, x1):
            s.hole((xq, top2 + 0.62, z0 + a * u), (0.32, 0.6, 1.4), 90)
    door(s, x0, z0 + 1.6, 'z', leaf=0.9, side=-1, t=0.75)
    for yy in (0.0, top):
        window(s, (x0 + x1) / 2, z0, 'x', y=yy + 1.1, w=0.6, h=0.8)
        window(s, (x0 + x1) / 2 + 0.6, z1, 'x', y=yy + 1.1, w=0.5, h=0.7, frame=False)
    window(s, x1, (z0 + z1) / 2, 'z', y=top + 1.1, w=0.8)
    s.weak((x0 + 1.35, 0.0, z1 + 0.1), w=1.25, axis='x', deep=2.0)
    # stairs inside, floor to floor, along the far wall and back
    s.stairs((x1 - 0.95, z0 + 0.75), (x1 - 0.95, z1 - 1.5), 0, top, w=1.05, solid=False)
    s.hole((x1 - 0.95, top + 0.05, z0 + 2.7), (1.25, 0.9, 3.0))
    s.stairs((x0 + 0.95, z1 - 0.8), (x0 + 0.95, z0 + 1.6), top, top2, w=1.05, solid=False)
    s.hole((x0 + 0.95, top2 + 0.05, z0 + 2.7), (1.25, 0.9, 3.0))
    s.box((x1 - 0.95, top - 0.02, z1 - 0.95), (1.4, 0.28, 1.6), mat='MudRoof', r=0.03)
    door(s, -X * 0.4, -Z, 'x', w=1.6, h=2.2, leaf=0.95, side=1)
    hay(s, -X + 2.0, Z - 2.2)
    for i in range(5):
        s.prop('log', (-X + 0.9, 0.12 + 0.2 * (i % 2), -Z + 2 + i * 0.3), 90)
    s.mark('roof', ((x0 + x1) / 2, top2, (z0 + z1) / 2))


def house_ruin(s, w, d):
    """A house that took a shell: half its rooms are open to the sky."""
    X, Z = w / 2, d / 2
    yard_wall(s, [(-X, -Z), (X, -Z), (X, Z), (-X, Z)], 2.5, 'Pakhsa', ruin=[0.7, 0.4, 0.15, 0.55], stone=0.5)
    dep = 5.0
    zr = Z - dep
    rooms(s, -X, X, zr, Z, h=2.8, ruin=0.0)
    s.wall((-X * 0.15, zr), (-X * 0.15, Z), 2.9, t=0.45, top=0.45)
    s.wall((X * 0.45, zr), (X * 0.45, Z), 2.9, t=0.45, top=0.45)
    door(s, -X * 0.55, zr, 'x', leaf=None)
    door(s, X * 0.15, zr, 'x', leaf=None, frame=False)
    door(s, -X * 0.15, Z - 2.2, 'z', frame=False)
    door(s, X * 0.45, Z - 2.0, 'z', frame=False)
    s.fallen(X * 0.02, X + 1, zr - 1, Z + 1, 0.2, 5, 1.1)
    s.blast((X * 0.45, 2.2, zr + 0.4), 1.7, soot=0.8)
    s.heap((X * 0.45, zr + 1.0), 2.8, 2.2, 1.1)
    s.heap((X * 0.8, zr - 1.2), 2.2, 1.8, 0.8)
    s.heap((X * 0.1, Z - 1.0), 1.6, 1.3, 0.8)
    for i in range(6):
        s.beam((X * (0.1 + 0.13 * i), s.rng.uniform(0.7, 1.7), zr + s.rng.uniform(0.6, 3.5)), (0.15, 0.15, s.rng.uniform(2.6, 4.2)), s.rng.uniform(-30, 30), tilt=s.rng.uniform(18, 42) * s.rng.choice([-1, 1]))
    s.stairs((-X + 1.0, zr - 4.7), (-X + 1.0, zr - 0.2), 0, 3.08, w=1.25)
    s.hole((-X + 1.0, 3.62, zr), (1.25, 1.1, 1.4), k=0.03)
    s.prop('pot_a', (-X + 2.6, 0, zr + 1.2), 0)
    s.mark('roof', (-X * 0.6, 3.1, Z - 2.2))


def raisin_house(s, w=11, d=7, h=5.0, ruin=0.0):
    """A kishmish khana: a tall barn whose walls are pierced all over so that the wind dries the grapes; good to shoot from."""
    X, Z = w / 2, d / 2
    rooms(s, -X, X, -Z, Z, h=h, t=0.6, parapet=0.25, beam='', mat='Pakhsa', ruin=0.0)
    for row in range(5):
        y = 1.25 + row * 0.72
        n = int(w / 0.85)
        for i in range(n):
            x = -X + 0.8 + (w - 1.6) * (i + 0.5 * (row % 2)) / (n - 0.5)
            if abs(x) < 1.1 and row < 2:
                continue
            for z in (-Z, Z):
                s.hole((x, y, z), (0.24, 0.42, 1.3), k=0.0)
        n = int(d / 0.95)
        for i in range(n):
            z = -Z + 0.9 + (d - 1.8) * (i + 0.5 * (row % 2)) / (n - 0.5)
            for x in (-X, X):
                s.hole((x, y, z), (0.24, 0.42, 1.3), 90, k=0.0)
    door(s, 0, -Z, 'x', w=1.5, h=2.2, leaf=None)
    s.weak((X * 0.4, 0.0, Z), w=1.3, axis='x', kind='boards')
    # poles the grapes hang from, and a gallery to stand on under the upper holes
    for i in range(5):
        for y in (2.9, 4.0):
            s.beam((-X + 1.2 + (w - 2.4) * i / 4, y, 0), (0.09, 0.09, d - 0.6), 0)
    s.box((-X + 1.0, 2.3, 0), (1.5, 0.22, d - 0.8), mat='MudRoof', r=0.04)
    s.stairs((-X + 3.9, Z - 0.95), (-X + 1.9, Z - 0.95), 0, 2.4, w=1.0)
    if ruin:
        s.blast((X - 0.4, h * 0.75, Z - 0.6), 1.9, soot=0.5)
        s.heap((X + 0.6, Z + 0.3), 2.2, 1.7, 0.9)
    s.stairs((X + 0.75, Z - 0.2), (X + 0.75, -Z + 1.0), 0, h + 0.3, w=1.2)
    s.hole((X, h + 0.75, -Z + 0.7), (1.2, 1.2, 1.2), 90)
    s.box((X + 0.75, h * 0.5, -Z + 0.6), (1.3, h + 0.6, 1.1), r=0.05)
    s.mark('roof', (0, h + 0.3, 0))


def shops(s, n, w=3.4, d=4.2, seed=1, gone=(), weak=()):
    """A row of the bazaar: small vaulted-looking shops open to the street (the south, -z), a common mud roof, awnings."""
    L = n * w
    X = L / 2
    s.wall((-X, d / 2), (X, d / 2), 3.7, t=0.6, top=0.5, end=0.2)
    for i in range(n + 1):
        x = -X + i * w
        s.wall((x, -d / 2 + 0.2), (x, d / 2), 3.7 if 0 < i < n else 3.75, t=0.5, top=0.46, mat='MudBrick' if i % 2 else 'Kahgel')
    s.box((0, 3.05, 0.1), (L + 0.2, 0.30, d), mat='MudRoof', r=0.03)
    s.wall((-X, -d / 2 + 0.15), (X, -d / 2 + 0.15), 3.75, t=0.45, top=0.4, y0=2.75, end=0.1)
    s.box((0, 0.16, -0.05), (L + 0.3, 0.55, d + 0.5), mat='Kahgel', r=0.06)             # the shops' floor, a step up
    for i in range(n):
        x = -X + (i + 0.5) * w
        if i in gone:
            s.weak((x, 0.43, -d / 2 + 0.12), w=w - 0.55, h=2.25, kind='boards', deep=0.7)      # given up, nailed shut
            continue
        s.beam((x, 2.72, -d / 2 + 0.12), (w - 0.3, 0.16, 0.26), 0)
        # an awning of reed mats on poles
        s.beam((x, 2.62, -d / 2 - 1.05), (w - 0.35, 0.05, 2.1), 0, 'Reed' if (i + s.seed) % 3 else 'Awning', tilt=-9, uv=None if (i + s.seed) % 3 else 'flat')
        for q in (-1, 1):
            s.beam((x + q * (w / 2 - 0.35), 1.28, -d / 2 - 1.95), (0.09, 2.56, 0.09), 0)
        if i in weak:                                  # a back way out into the lane, walled up
            s.weak((x, 0.43, d / 2), w=1.3, h=2.0)
        else:
            s.beam((x, 0.75, d / 2 - 0.75), (w - 1.0, 0.07, 0.6), 0)
            s.beam((x, 1.45, d / 2 - 0.65), (w - 1.0, 0.06, 0.45), 0)
        for j in range(3 if i in weak else 5):
            what = s.rng.choice(['pot_a', 'pot_b', 'pot_c', 'basket', 'sack', 'crate', 'jug', 'melons', 'fruit', 'fruit_b', 'brass'])
            s.prop(what, (x + s.rng.uniform(-1.0, 1.0), 0.44 if j < 3 else 0.80, d / 2 - (s.rng.uniform(1.1, 1.9) if j < 3 else 0.75)), s.rng.uniform(0, 360), 0.9 if j < 3 else 0.5)
        s.prop(s.rng.choice(['fruit', 'melons', 'fruit_b', 'sack']), (x + s.rng.uniform(-0.9, 0.9), 0.44, -d / 2 + 0.55), s.rng.uniform(0, 360))
    s.stairs((-X + 4.3, d / 2 + 0.92), (-X + 1.2, d / 2 + 0.92), 0, 3.2, w=1.25, rise=0.27)
    s.box((-X + 0.65, 1.5, d / 2 + 0.75), (1.5, 3.4, 1.65), r=0.05)
    s.hole((-X + 0.75, 3.72, d / 2), (1.35, 1.05, 1.5), k=0.03)
    s.mark('roof', (0, 3.25, 0))


# ------------------------------------------------------------------------------------------------ forts

def corner_tower(s, x, z, h=8.6, r=2.9, stair=None, slits=True, ruin=0.0):
    """A round tower of a fort: a room at the walls' walk, another platform on top with a broken crown."""
    s.tower((x, z), r + 0.35, r - 0.15, h + 1.2, mat='Pakhsa', ruin=ruin)
    s.drum((x, z), r - 1.05, h, h + 3)                     # the top, inside its parapet
    if slits:
        for k in range(8):
            a = np.radians(k * 45 + 22)
            s.hole((x + np.sin(a) * (r - 0.4), h + 0.72, z + np.cos(a) * (r - 0.4)), (0.34, 0.75, 1.5), k * 45 + 22)


def great_fort(s, w=44.0, d=40.0):
    """
    The great qala: walls of 7 m with a walk behind their crown, four round towers, the gatehouse in the east. In it a
    wide court with a well and trees; along the north the family's house of two floors with a porch; along the south
    stables and stores, one with the way down to the karez; in the west the ruined guest house, blown open through
    the outer wall (the fort's back door).
    """
    X, Z = w / 2, d / 2
    H, walk = 6.9, 5.6
    for a, b in (((-X, -Z), (X, -Z)), ((X, -Z), (X, Z)), ((X, Z), (-X, Z)), ((-X, Z), (-X, -Z))):
        s.wall(a, b, H, t=1.5, top=0.62, mat='Pakhsa', wave=0.12)
    # crenels worn to stumps along the crown
    for i in range(int(w / 1.9)):
        x = -X + 2.5 + i * 1.9
        if x < X - 2.5:
            for z in (-Z, Z):
                s.box((x, H + 0.10, z), (0.95, 0.75 + s.rng.uniform(-0.25, 0.15), 0.62), mat='Pakhsa', r=0.18)
    for i in range(int(d / 1.9)):
        z = -Z + 2.5 + i * 1.9
        if z < Z - 2.5:
            for x in (-X, X):
                s.box((x, H + 0.10, z), (0.62, 0.75 + s.rng.uniform(-0.25, 0.15), 0.95), mat='Pakhsa', r=0.18)
    # the walk along the inside of the walls, on their own thickness and on the roofs of the ranges
    ww, low = 1.9, 0.5
    for c, size in (((0, -Z + ww / 2), (w, ww)), ((0, Z - ww / 2), (w, ww)), ((X - ww / 2, 0), (ww, d)), ((-X + ww / 2, 0), (ww, d))):
        s.box((c[0], (walk - low) / 2, c[1]), (size[0], walk + low, size[1]), mat='Pakhsa', r=0.12)
    for x, z in ((-X, -Z), (X, -Z), (X, Z), (-X, Z)):
        corner_tower(s, x, z, h=walk + 0.0 + 1.55 * 0 + 0.0, r=3.1)
        # from the walk onto the tower: the same level, through a gap in its inner side
        s.hole((x - np.sign(x) * 2.4, walk + 1.0, z - np.sign(z) * 2.4), (2.6, 2.0, 2.0), 45 if x * z > 0 else -45, k=0.05)
    # ---- the north house: two floors, five rooms below, three above, a deep porch
    nz0, nz1 = Z - 8.0, Z - 1.75
    nx0, nx1 = -X + 6.5, X - 9.5
    top = rooms(s, nx0, nx1, nz0, nz1, h=2.85, t=0.6, parapet=0.0)
    cuts = np.linspace(nx0, nx1, 6)
    for i, x in enumerate(cuts[1:-1]):
        s.wall((x, nz0), (x, nz1), 2.95, t=0.45, top=0.45)
        door(s, x, nz1 - 2.2 if i % 2 else nz0 + 2.0, 'z', frame=False, arch=0.6)
    for i in range(5):
        c = (cuts[i] + cuts[i + 1]) / 2
        if i % 2 == 0:
            door(s, c, nz0, 'x', leaf=0.92, side=-1)
        else:
            window(s, c - 0.9, nz0, 'x')
            window(s, c + 0.9, nz0, 'x')
        furnish(s, cuts[i] + 0.3, cuts[i + 1] - 0.3, nz0 + 0.3, nz1 - 0.3, rich=i % 2 == 0)
        niche(s, c, 1.1, nz1 - 0.27, 'x')
    ux0, ux1 = cuts[1], cuts[4]
    top2 = rooms(s, ux0, ux1, nz0 + 1.9, nz1, y=top, h=2.6, t=0.5, parapet=0.4, beam='s')
    s.wall((cuts[2] + 0.8, nz0 + 1.9), (cuts[2] + 0.8, nz1), top + 2.7, t=0.42, top=0.42, y0=top - 0.05)
    s.wall((cuts[3] - 0.2, nz0 + 1.9), (cuts[3] - 0.2, nz1), top + 2.7, t=0.42, top=0.42, y0=top - 0.05)
    for x in (cuts[1] + 1.8, cuts[2] + 2.8, cuts[3] + 1.6):
        door(s, x, nz0 + 1.9, 'x', y=top, leaf=None if x > cuts[3] else 0.9, side=-1, t=0.5)
    for x in (cuts[1] + 3.9, cuts[2] + 4.6, cuts[3] + 3.4):
        window(s, x, nz0 + 1.9, 'x', y=top + 0.9)
    furnish(s, cuts[2] + 1.1, cuts[3] - 0.5, nz0 + 2.2, nz1 - 0.3, y=top + 0.03)
    door(s, cuts[2] + 0.8, nz1 - 1.6, 'z', y=top, frame=False)
    door(s, cuts[3] - 0.2, nz1 - 1.6, 'z', y=top, frame=False)
    # a low parapet round the terrace before the upper rooms, and the porch under it
    s.wall((nx0, nz0 - 2.2), (nx1, nz0 - 2.2), top + 0.55, t=0.35, top=0.3, y0=top - 0.35)
    s.box(((nx0 + nx1) / 2, top - 0.16, nz0 - 1.1), (nx1 - nx0, 0.32, 2.5), mat='MudRoof', r=0.04)
    s.box(((nx0 + nx1) / 2, 0.12, nz0 - 1.1), (nx1 - nx0 + 0.3, 0.45, 2.7), r=0.06)
    n = 9
    for i in range(n):
        x = nx0 + 0.3 + (nx1 - nx0 - 0.6) * i / (n - 1)
        s.beam((x, 1.55, nz0 - 2.15), (0.24, 2.55, 0.24), 0, collide=True)
        s.beam((x, 2.72, nz0 - 2.15), (0.75, 0.16, 0.26), 0)
    s.beam(((nx0 + nx1) / 2, 2.86, nz0 - 2.15), (nx1 - nx0, 0.16, 0.24), 0)
    for i in range(int((nx1 - nx0) / 0.75)):
        s.beam((nx0 + 0.4 + i * 0.75, 2.75, nz0 - 1.0), (0.12, 0.12, 2.3), 0)
    # up: from the court to the terrace, from the terrace to the walk
    s.stairs((nx1 + 1.1, nz0 - 5.4), (nx1 + 1.1, nz0 - 0.9), 0, top, w=1.5)
    s.box((nx1 + 1.0, top / 2 - 0.1, nz0 + 0.2), (1.8, top + 0.2, 2.4), r=0.05)
    s.hole((nx1, top + 1.0, nz0 - 0.3), (1.3, 2.0, 1.4), 90)
    s.stairs((nx1 + 1.1, nz0 + 1.0), (nx1 + 1.1, nz1 - 1.0), top, walk, w=1.4)
    s.box((nx1 + 1.1, walk / 2, nz1 - 0.2), (1.8, walk, 1.8), r=0.05)
    # ---- the south range: stables and stores, their roof on the walk's level with a stair
    sz0, sz1 = -Z + 1.75, -Z + 7.2
    sx0, sx1 = -X + 7.5, X - 7.0
    stop = rooms(s, sx0, sx1, sz0, sz1, h=3.0, t=0.55, parapet=0.45, beam='n')
    scuts = np.linspace(sx0, sx1, 6)
    for x in scuts[1:-1]:
        s.wall((x, sz0), (x, sz1), 3.1, t=0.45, top=0.45)
    for i in range(5):
        c = (scuts[i] + scuts[i + 1]) / 2
        door(s, c, sz1, 'x', w=1.9 if i in (1, 2) else 1.25, h=2.3, leaf=None if i in (1, 2, 4) else 0.9, side=1)
        if i in (1, 2):
            hay(s, c + 1.0, sz0 + 1.6, 1.1)
            s.box((c - 1.4, 0.3, sz0 + 0.7), (2.2, 0.8, 0.6), r=0.1)               # the manger
        elif i != 3:
            for j in range(4):
                s.prop(s.rng.choice(['sack', 'crate', 'basket', 'pot_c']), (scuts[i] + 0.9 + j * 0.8, 0, sz0 + 0.9 + 0.3 * (j % 2)), s.rng.uniform(0, 360))
    for x in (scuts[1], scuts[3]):
        door(s, x, sz0 + 3.6, 'z', frame=False, arch=0.6)
    for x in (scuts[2], scuts[4]):
        s.weak((x, 0.0, sz0 + 3.5), axis='z')
    # the way down to the karez in the fourth store
    kx = (scuts[3] + scuts[4]) / 2
    s.mark('karez', (kx, 0, (sz0 + sz1) / 2))
    s.stairs((sx1 + 1.0, sz1 + 3.2), (sx1 + 1.0, sz1 - 1.2), 0, stop, w=1.5)
    s.box((sx1 + 1.0, stop / 2 - 0.1, sz1 - 1.9), (1.7, stop + 0.2, 1.7), r=0.05)
    s.hole((sx1, stop + 0.7, sz1 - 1.8), (1.4, 1.5, 1.4), 90)
    s.stairs((sx1 - 1.4, sz0 + 3.7), (sx1 - 1.4, sz0 + 0.05), stop, walk, w=1.4)
    # ---- the guest house in the west, shot open through the outer wall
    gx0, gx1 = -X + 1.75, -X + 7.4
    gz0, gz1 = -7.5, 5.5
    gtop = rooms(s, gx0, gx1, gz0, gz1, h=3.1, t=0.6, parapet=0.5, beam='e')
    s.wall((gx0, -1.2), (gx1, -1.2), 3.2, t=0.45, top=0.45)
    door(s, gx1, 2.2, 'z', leaf=0.9, side=1)
    window(s, gx1, 4.2, 'z')
    door(s, gx1, -4.0, 'z', leaf=None, side=1)
    door(s, gx0 + 3.6, -1.2, 'x', frame=False, arch=0.7)
    furnish(s, gx0 + 0.4, gx1 - 0.4, -0.9, gz1 - 0.4)
    s.stairs((gx1 - 0.1, gz1 + 0.95), (gx0 + 1.5, gz1 + 0.95), 0, gtop, w=1.3, rise=0.27)          # outside, up to its roof
    s.box((gx0 + 0.85, gtop / 2 - 0.1, gz1 + 0.80), (1.6, gtop + 0.2, 1.7), r=0.05)
    s.hole((gx0 + 0.95, gtop + 0.55, gz1), (1.35, 1.1, 1.5), k=0.03)
    s.blast((-X + 0.6, 1.7, -5.0), 2.5, squash=1.05, soot=0.75)
    s.blast((-X + 3.0, 4.1, -5.6), 2.0, soot=0.5)
    s.fallen(-X + 0.8, -X + 5.0, -7.6, -3.0, 2.0, 5.0, 2.4)
    s.heap((-X - 1.6, -5.0), 3.0, 2.6, 1.15)
    s.heap((-X + 3.2, -5.4), 2.4, 2.0, 0.8)
    for i in range(5):
        s.beam((-X + 2.0 + i * 0.7, s.rng.uniform(1.0, 2.2), -5.4 + s.rng.uniform(-1, 1)), (0.15, 0.15, 3.4), s.rng.uniform(-40, 40), tilt=s.rng.uniform(20, 45))
    # ---- the gatehouse in the east
    gy = 5.0
    s.box((X - 0.2, gy / 2 + 0.9, 0), (5.2, gy + 1.8, 9.0), mat='Pakhsa', r=0.2)
    for z in (-5.0, 5.0):
        s.tower((X + 1.2, z), 2.0, 1.65, gy + 3.2, mat='Pakhsa')
    s.hole((X - 0.2, 1.75, 0), (3.6, 3.7, 9.0), 90, arch=0.75)
    for z in (-3.05, 3.05):                                         # guard rooms beside the passage
        s.hole((X - 0.4, 1.15, z), (2.4, 2.3, 1.9))
        s.hole((X - 0.4, 1.0, z - np.sign(z) * 1.2), (1.1, 2.0, 1.4), 0, arch=0.8)
        s.hole((X + 1.6, 1.45, z), (0.3, 0.7, 2.5), 90)
    s.hole((X - 0.2, gy + 2.0, 0), (3.2, 1.9, 7.0), k=0.08)         # the platform over the gate
    s.hole((X - 2.6, gy + 1.6, 0), (3.0, 2.0, 2.0))
    for q in (-1, 1):
        # the great leaves of the gate, folded back
        s.beam((X - 1.5, 1.65, q * 1.72), (2.0, 3.2, 0.12), 0, 'Door', uv='full')
    s.beam((X + 2.2, 3.55, 0), (0.3, 0.3, 4.6), 0)
    # ---- the court
    well(s, 3.0, 1.5)
    oven(s, -X + 9.0, Z - 11.0)
    oven(s, -X + 10.8, Z - 11.0)
    s.wall((-6.5, -4.5), (-6.5, 3.5), 1.25, t=0.5, top=0.4)          # a kitchen garden behind a low wall
    s.wall((-6.5, 3.5), (0.0, 3.5), 1.15, t=0.5, top=0.4, ruin=0.35)
    s.wall((9.0, -6.5), (9.0, 0.5), 1.35, t=0.55, top=0.42, ruin=0.25)
    s.heap((12.5, 6.5), 2.2, 1.6, 0.9, rough=0.6)
    s.prop('cart', (10.5, 0, -9.0), 35)
    s.prop('charpoy', (-2.5, 0, 6.0), 12)
    s.prop('charpoy', (1.0, 0, 9.4), -80)
    for i in range(6):
        s.prop('log', (14.0, 0.12 + 0.22 * (i % 2), 8.4 + 0.27 * i), 90)
    s.mark('roof', (0, walk, Z - 1.5))
    s.mark('court', (0, 0, 0))


def ruined_fort(s, w=36.0, d=34.0):
    """
    The fort that lost: walls broken down to stumps on two sides, one tower standing, the others opened like
    teeth, the halls roofless; its fallen walls are ramps up to what is left of the walk.
    """
    X, Z = w / 2, d / 2
    H = 6.4
    prof = lambda *p: (np.linspace(0, 1, len(p)), np.array(p))
    s.wall((-X, -Z), (X, -Z), H, t=1.5, top=0.6, mat='Pakhsa', profile=prof(1, .92, .55, .25, .18, .2, .5, .75, .8, .95), ruin=0.18)
    s.wall((X, -Z), (X, Z), H, t=1.5, top=0.6, mat='Pakhsa', profile=prof(.95, .9, .95, 1, 1, .9, .7, .4, .3, .3), ruin=0.15)
    s.wall((X, Z), (-X, Z), H, t=1.5, top=0.6, mat='Pakhsa', profile=prof(.3, .5, .85, 1, 1, 1, .95, 1, .9, .9), ruin=0.10)
    s.wall((-X, Z), (-X, -Z), H, t=1.5, top=0.6, mat='Pakhsa', profile=prof(.9, .8, .4, .22, .25, .6, .8, .9, 1, 1), ruin=0.18)
    walk = 4.9
    s.box((1.75, (walk - 0.5) / 2, Z - 0.95), (23.5, walk + 0.5, 1.9), mat='Pakhsa', r=0.12)
    s.box((X - 0.95, (walk - 0.5) / 2, -2.0), (1.9, walk + 0.5, 22.0), mat='Pakhsa', r=0.12)
    corner_tower(s, X, -Z, h=walk, r=2.9)
    s.hole((X - 2.2, walk + 1.0, -Z + 2.2), (2.6, 2.0, 2.0), -45)
    corner_tower(s, -X, Z, h=walk, r=2.8, ruin=0.35, slits=False)
    corner_tower(s, X, Z, h=walk, r=2.8, ruin=0.75, slits=False)
    corner_tower(s, -X, -Z, h=walk, r=2.8, ruin=0.55, slits=False)
    # what the walls became
    s.heap((-3.0, -Z + 0.3), 5.0, 3.4, 1.9)
    s.heap((-2.0, -Z - 2.6), 4.0, 2.6, 1.0)
    s.heap((-X + 0.2, 1.0), 3.2, 4.6, 1.8)
    s.heap((X - 1.0, Z - 1.5), 4.2, 3.6, 2.6)
    s.heap((X + 1.8, Z - 2.0), 3.0, 3.4, 1.3)
    # the great hall in the north, two floors once
    x0, x1, z0, z1 = -9.0, 12.0, Z - 8.6, Z - 2.0
    top = rooms(s, x0, x1, z0, z1, h=3.2, t=0.7, parapet=0.0)
    for x in (-2.0, 5.0):
        s.wall((x, z0), (x, z1), 3.3, t=0.55, top=0.5)
        door(s, x, z0 + 2.4, 'z', frame=False, arch=0.8)
    for x in (-5.5, 1.5, 8.5):
        s.hole((x, 1.25, z0), (1.9, 2.5, 1.8), arch=0.8)
    s.weak((x0, 0.0, z0 + 3.2), axis='z', w=1.45)
    for a, b in (((x0, z0), (x1, z0)), ((x1, z0), (x1, z1)), ((x0, z1), (x0, z0))):
        s.wall(a, b, top + 2.6, t=0.6, top=0.45, y0=top - 0.3, ruin=0.45)
    for x in (-6.5, -3.5, 0.5, 3.5, 7.0, 10.0):
        s.hole((x, top + 1.25, z0), (0.95, 1.6, 1.6), arch=0.8)
    s.fallen(3.5, 9.5, z0 - 1, z0 + 5.0, 2.6, 8, 2.9)
    s.blast((7.0, 3.6, z0 + 0.4), 2.1, soot=0.8)
    s.heap((7.0, z0 + 0.8), 3.2, 2.8, 1.5)
    s.stairs((x1 + 1.1, z0 - 0.6), (x1 + 1.1, z1 - 1.4), 0, top, w=1.5)
    s.box((x1 + 1.0, top / 2 - 0.1, z1 - 0.6), (1.8, top + 0.2, 1.7), r=0.05)
    s.hole((x1, top + 1.0, z1 - 0.7), (1.3, 2.0, 1.4), 90)
    s.stairs((x0 + 1.4, z1 - 4.0), (x0 + 1.4, z1 + 0.10), top, walk, w=1.3)
    # the eastern rooms under the walk
    ex0, ex1 = X - 7.2, X - 1.7
    e = rooms(s, ex0, ex1, -11.0, 6.0, h=2.9, t=0.55, parapet=0.4, beam='w')
    for z in (-5.5, 0.4):
        s.wall((ex0, z), (ex1, z), 3.0, t=0.45, top=0.45)
        door(s, ex0 + 2.6, z, 'x', frame=False, arch=0.6)
    for z, l in ((-8.3, 0.9), (-2.6, None), (3.2, None)):
        door(s, ex0, z, 'z', leaf=l, side=-1)
    window(s, ex0, -0.9, 'z')
    s.stairs((ex0 - 0.9, -10.2), (ex0 - 0.9, -6.0), 0, e, w=1.4)
    s.box((ex0 - 0.9, e / 2 - 0.1, -5.2), (1.5, e + 0.2, 1.7), r=0.05)
    s.hole((ex0, e + 0.6, -5.1), (1.3, 1.3, 1.4), 90)
    s.stairs((ex1 - 0.2, 0.8), (ex1 - 0.2, 4.4), e, walk, w=1.3)
    furnish(s, ex0 + 0.4, ex1 - 0.4, -10.6, -5.9)
    # broken walls across the court: cover from one side to the other
    s.wall((-9.0, -8.0), (-1.0, -8.0), 2.3, t=0.6, top=0.45, mat='Pakhsa', ruin=0.55)
    s.wall((-1.0, -8.0), (-1.0, -2.0), 2.4, t=0.6, top=0.45, mat='Pakhsa', ruin=0.65)
    s.wall((-11.5, 1.0), (-11.5, 6.0), 2.0, t=0.6, top=0.45, mat='Pakhsa', ruin=0.45)
    s.heap((3.0, -1.0), 3.0, 2.2, 1.1)
    for i in range(7):
        s.beam((s.rng.uniform(3, 9), s.rng.uniform(0.9, 2.6), z0 + s.rng.uniform(-1.0, 3.0)), (0.17, 0.17, s.rng.uniform(3, 5)), s.rng.uniform(-60, 60), tilt=s.rng.uniform(15, 40) * s.rng.choice([-1, 1]))
    # the gate in the south, its arch still standing beside the breach
    s.hole((9.5, 1.6, -Z), (3.0, 3.4, 3.4), arch=0.8)
    s.prop('car', (-8.5, 0, -12.0), 118)
    s.mark('roof', (4, walk, Z - 1.0))
    s.mark('court', (0, 0, 0))


def watch_tower(s, ruin=0.2):
    """The old watch tower on its hill: a stair winds up outside it."""
    r, h = 3.2, 7.2
    s.tower((0, 0), r + 0.5, r - 0.2, h + 1.15, mat='Pakhsa', ruin=0.0)
    s.drum((0, 0), r - 1.0, h, h + 3)
    s.drum((0, 0), r - 1.05, 0.0, 2.7)
    s.hole((0, 1.05, -r), (1.2, 2.1, 3.0), arch=0.8)
    n = 26
    for i in range(n):
        a = np.radians(200 + i * 300 / n)
        y = (i + 1) * h / n
        s.box((np.sin(a) * (r + 0.75), y / 2 - 0.3, np.cos(a) * (r + 0.75)), (1.7, y + 0.6, 0.95), np.degrees(a) + 90, mat='Pakhsa', r=0.05, k=0.03)
    a = np.radians(200 + 300)
    s.hole((np.sin(a) * (r - 0.3), h + 1.0, np.cos(a) * (r - 0.3)), (1.4, 2.0, 2.2), np.degrees(a))
    for k in range(6):
        b = np.radians(k * 50 - 100)
        s.hole((np.sin(b) * (r - 0.4), h + 0.70, np.cos(b) * (r - 0.4)), (0.36, 0.7, 1.6), np.degrees(b))
    s.mark('roof', (0, h, 0))


def fold(s, w=14, d=11):
    """A shepherd's fold of dry stones."""
    X, Z = w / 2, d / 2
    for a, b, r in (((-X, -Z), (X * 0.2, -Z), 0.2), ((X * 0.45, -Z), (X, -Z), 0.3), ((X, -Z), (X, Z), 0.25), ((X, Z), (-X, Z), 0.15), ((-X, Z), (-X, -Z), 0.45)):
        s.wall(a, b, 1.55, t=0.75, top=0.55, mat='RiverStone', ruin=r)
    rooms(s, -X + 0.2, -X + 4.6, Z - 3.8, Z - 0.1, h=2.2, t=0.6, parapet=0.1, mat='RiverStone', beam='s')
    door(s, -X + 2.4, Z - 3.8, 'x', h=1.95, leaf=None)
    s.mark('roof', (-X + 2.4, 2.5, Z - 1.9))
