"""
What the old city is built of (city.py puts it together): courtyard houses with shops in their fronts and roofs one
can run along, blocks of concrete shot to skeletons, the covered bazaar with its domed crossing, the caravanserai,
the bath, the cinema without a roof, the citadel over it all, the clock tower, the garden pavilion.
"""
import numpy as np
from kit import Site, noise, smooth
from houses import door, window, beams, niche, furnish, well, oven, corner_tower

TOP = 3.40              # the roofs of a row of houses all lie at this height over their terrace: one can run from one to the next
PLASTERS = ('Plaster', 'PlasterOchre', 'PlasterBlue', 'Kahgel', 'PlasterRose', 'WarPlaster', 'Plaster', 'MudBrick')


def ring(s, x0, x1, z0, z1, h, t, mat, y=0.0, sides='nesw', r=0.05, ruin=0.0, top=None, wave=0.03):
    ends = dict(s=((x0, z0), (x1, z0)), e=((x1, z0), (x1, z1)), n=((x1, z1), (x0, z1)), w=((x0, z1), (x0, z0)))
    for q in sides:
        s.wall(*ends[q], h, t=t, top=t * 0.92 if top is None else top, y0=y - (0.6 if y < 0.5 else 0.08), mat=mat, ruin=ruin, end=t * 0.45, wave=wave, r=r)


def slab(s, x0, x1, z0, z1, top, thick=0.28, mat='WarConcrete'):
    s.box(((x0 + x1) / 2, top - thick / 2, (z0 + z1) / 2), (x1 - x0, thick, z1 - z0), mat=mat, r=0.03, k=0.03)


def arch(s, x, z, axis, w=2.4, h=2.75, y=0.0, deep=1.6, a=0.55):
    s.hole((x, y + h / 2 - 0.05, z), (w, h + 0.1, deep), 0 if axis == 'x' else 90, arch=a, k=0.03)


def shop_front(s, x, z, out, w=2.5, open_=True):
    """A shop's wide opening in a street front along x: wooden shutters folded to its sides, a beam, an awning."""
    s.hole((x, 1.25, z), (w, 2.7, 1.3), 0, k=0.03)
    s.beam((x, 2.66, z + out * 0.10), (w + 0.5, 0.18, 0.30), 0)
    for q in (-1, 1):
        for j in range(2):
            s.beam((x + q * (w / 2 + 0.22 + 0.40 * j), 1.3, z + out * (0.30 + 0.05 * j)), (0.40, 2.4, 0.05), 0, s_paint(s), uv='full')
    if open_:
        s.beam((x, 2.78, z + out * 1.05), (w + 0.7, 0.05, 1.7), 0, 'Awning' if s.rng.random() < 0.6 else 'Reed', tilt=out * 13, uv='flat' if s.rng.random() < 0.6 else None)
        for q in (-1, 1):
            s.beam((x + q * (w / 2 + 0.25), 1.30, z + out * 1.75), (0.07, 2.6, 0.07), 0)


def s_paint(s):
    return ('DoorBlue', 'DoorGreen', 'Door')[s.seed % 3]


def wares(s, x, z, dz, y=0.03):
    """What a shop sells: on the floor and on planks at the back."""
    s.beam((x, y + 0.75, z + dz * 1.6), (2.2, 0.07, 0.55), 0)
    s.beam((x, y + 1.45, z + dz * 1.7), (2.2, 0.06, 0.40), 0)
    kinds = [['fruit', 'fruit_b', 'melons', 'basket'], ['pot_a', 'pot_b', 'pot_c', 'jug', 'pot_d'], ['sack', 'sack_b', 'sack', 'basket'], ['brass', 'jug', 'can', 'crate'], ['crate', 'crate_b', 'wood_barrel', 'can']][int(s.rng.integers(5))]
    for j in range(5):
        s.prop(s.rng.choice(kinds), (x + s.rng.uniform(-0.9, 0.9), y if j < 3 else y + 0.79, z + dz * (s.rng.uniform(0.3, 1.0) if j < 3 else 1.6)), s.rng.uniform(0, 360), 0.9 if j < 3 else 0.55)


def balcony(s, x0, x1, z, y, out=-1, deep=1.25, roof=True):
    """The carved wooden balcony of a rich house, hung over the street."""
    n = max(2, int(round((x1 - x0) / 1.15)))
    s.beam(((x0 + x1) / 2, y - 0.05, z + out * deep / 2), (x1 - x0, 0.09, deep), 0, collide=True)
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        s.beam((x, y - 0.2, z + out * deep / 2), (0.12, 0.18, deep + 0.15), 0)
        s.beam((x, y + 1.15, z + out * (deep - 0.07)), (0.10, 2.3, 0.10), 0)
        s.beam((x, y - 0.62, z + out * deep * 0.42), (0.09, 0.09, deep * 1.15), 0, tilt=out * 42)
        if i < n:
            m = x + (x1 - x0) / n / 2
            w = (x1 - x0) / n
            s.beam((m, y + 0.42, z + out * (deep - 0.07)), (w - 0.1, 0.80, 0.04), 0, s_paint(s), uv='full', collide=True)
            s.beam((m, y + 0.86, z + out * (deep - 0.07)), (w, 0.07, 0.11), 0)
            s.beam((m, y + 2.2, z + out * (deep - 0.07)), (w, 0.20, 0.05), 0)
    if roof:
        s.beam(((x0 + x1) / 2, y + 2.38, z + out * (deep / 2 + 0.1)), (x1 - x0 + 0.4, 0.08, deep + 0.4), 0, tilt=-out * 5)


def house(s, w, d, mat=None, front='shops', upper=False, ruin=0.0, balc=False, back=True, stair=1, dep=4.3, gate=None, gaps=(), up=None, weak='', share='', portal=None, attic=True, lime='Kahgel'):
    """
    A house of the old city: rooms to the street (south) and to the lane behind, a court between them, and round it all
    one level roof with a low parapet, reached by a stair in the court.
    """
    X, Z = w / 2, d / 2
    mat = mat or PLASTERS[s.seed % len(PLASTERS)]
    H = TOP + 0.45
    ring(s, -X, X, -Z, Z, H, 0.5, mat, ruin=ruin * 0.25, sides=''.join(q for q in 'nesw' if q not in share))     # (share: the neighbour's wall is this side's wall)
    zf, zb = -Z + dep, Z - dep
    court = zb - zf > 3.2
    if not court:                       # a small house: rooms only
        zf = zb = 0.0
    for z in ((zf, zb) if court else (0.0,)):
        s.wall((-X, z), (X, z), TOP + (0.42 if court else -0.2), t=0.42, top=0.40, mat=lime if court else mat, wave=0.03, r=0.05)
    slab(s, -X, X, -Z, zf, TOP, 0.30, 'MudRoof')
    slab(s, -X, X, zb, Z, TOP, 0.30, 'MudRoof')
    # the way through from the street into the court
    gx = (X - 1.5 if stair < 0 else -X + 1.5) if gate is None else gate
    if portal is None:
        arch(s, gx, -Z, 'x', 1.5, 2.45)
    else:
        portal(s, gx, -Z)
    arch(s, gx, zf, 'x', 1.5, 2.45)
    inner = gx + 1.25 * stair
    s.wall((inner, -Z), (inner, zf), TOP - 0.15, t=0.36, top=0.36, mat=lime, wave=0.0, r=0.04)
    s.beam((gx - 0.68 * stair, 1.15, -Z + 0.65), (0.06, 2.25, 0.9), 0, s_paint(s), uv=None)
    lo, hi = sorted((inner, X * stair))
    n = max(1, int(round((hi - lo) / 3.5)))
    cuts = np.linspace(lo, hi, n + 1)
    for i in range(n):
        c = (cuts[i] + cuts[i + 1]) / 2
        if i:
            s.wall((cuts[i], -Z), (cuts[i], zf), TOP - 0.15, t=0.36, top=0.36, mat=lime, wave=0.0, r=0.04)
        if front == 'plain':
            door(s, c, zf, 'x', w=1.15, leaf=0.9 if i % 2 else None, side=1, t=0.42)
            furnish(s, cuts[i] + 0.3, cuts[i + 1] - 0.3, -Z + 0.4, zf - 0.3)
        elif front == 'shops':
            shop_front(s, c, -Z, -1, min(2.6, cuts[1] - cuts[0] - 0.8), open_=s.rng.random() > ruin)
            wares(s, c, -Z + 0.6, 1.0)
            if i % 2 == s.seed % 2:
                door(s, c, zf, 'x', w=1.1, leaf=None, frame=False, arch=0.6)
        else:
            window(s, c, -Z, 'x', w=1.0, h=1.15)
            door(s, c, zf, 'x', w=1.15, leaf=0.9 if i % 2 else None, side=1, t=0.42)
            furnish(s, cuts[i] + 0.3, cuts[i + 1] - 0.3, -Z + 0.4, zf - 0.3)
    # the rooms behind
    if court:
        m = max(2, int(round(w / 5.2)))
        c2 = np.linspace(-X, X, m + 1)
        for i in range(m):
            c = (c2[i] + c2[i + 1]) / 2
            if i:
                s.wall((c2[i], zb), (c2[i], Z), TOP - 0.15, t=0.36, top=0.36, mat=lime, wave=0.0, r=0.04)
                door(s, c2[i], zb + dep * 0.5, 'z', w=1.15, frame=False, arch=0.6)
            if i % 2 == 0:
                door(s, c, zb, 'x', w=1.2, leaf=0.88, side=-1, t=0.42)
            else:
                window(s, c, zb, 'x', w=1.1, h=1.1)
            furnish(s, c2[i] + 0.3, c2[i + 1] - 0.3, zb + 0.3, Z - 0.35, rich=i % 2 == 0)
        if back == 'windows':
            for i in range(m):
                window(s, (c2[i] + c2[i + 1]) / 2, Z, 'x', w=0.95, h=1.2)
        elif back:
            c = (c2[0] + c2[1]) / 2 if stair > 0 else (c2[-1] + c2[-2]) / 2
            door(s, c, Z, 'x', w=1.25, leaf=0.9, side=1, t=0.5)
        # the stair, and a walk along both sides of the court at the roof's height
        xs = (X - 0.95) * stair
        s.stairs((xs, zf + 0.55), (xs, zb - 0.0), 0, TOP, w=1.25, mat=lime, rise=0.26)
        side = -X * stair
        slab(s, min(side, side + 1.35 * stair), max(side, side + 1.35 * stair), zf - 0.2, zb + 0.2, TOP, 0.26, 'MudRoof')
        s.beam((side + 1.3 * stair, TOP - 0.36, (zf + zb) / 2), (0.16, 0.2, zb - zf), 0)
        s.hole((xs, TOP + 0.35, zb), (1.3, 0.75, 1.2), k=0.03)
        s.hole((side + 0.85 * stair, TOP + 0.35, zf), (1.0, 0.75, 1.0), k=0.03)
        s.hole((side + 0.85 * stair, TOP + 0.35, zb), (1.0, 0.75, 1.0), k=0.03)
        s.prop(s.rng.choice(['pot_d', 'pot_c', 'crate']), (0.4, 0, zb - 0.7), s.rng.uniform(0, 360))
        s.prop('charpoy', (-0.5 * stair, 0, (zf + zb) / 2), s.rng.uniform(-20, 20))
    top2 = None
    if upper and court:
        # a second floor over the rooms at the back
        ux0, ux1 = (-X, X - 3.6) if stair > 0 else (-X + 3.6, X)
        top2 = TOP + 2.95
        ring(s, ux0, ux1, zb, Z, top2 + 0.40, 0.44, mat, y=TOP, ruin=ruin * 0.4)
        slab(s, ux0, ux1, zb, Z, top2, 0.28, 'MudRoof')
        k = max(2, int((ux1 - ux0) / 3.0))
        for i in range(k):
            x = ux0 + (ux1 - ux0) * (i + 0.5) / k
            if i == k // 2:
                door(s, x, zb, 'x', y=TOP, w=1.2, leaf=None, side=-1, t=0.44)
            else:
                window(s, x, zb, 'x', y=TOP + 0.8, w=1.0, h=1.3)
            window(s, x, Z, 'x', y=TOP + 0.85, w=0.9, h=1.2)
        door(s, ux1 if stair > 0 else ux0, zb + 1.9, 'z', y=TOP, w=1.1, leaf=None, t=0.44)
        s.hole((side + 0.85 * stair, TOP + 1.08, zb), (1.05, 2.15, 1.1), k=0.03)              # from the walk over the court into its first room
        e = ux1 if stair > 0 else ux0                                                      # and a steep stair on to its own roof
        if attic:
            s.stairs((e + 3.35 * stair, Z - 0.92), (e - 0.22 * stair, Z - 0.92), TOP, top2, w=1.1, mat='CityBrick', rise=0.25, low=TOP - 0.2)
            s.hole((e, top2 + 0.62, Z - 0.92), (1.05, 1.20, 1.2), 90, k=0.03)
        if balc:
            balcony(s, ux0 + 1.0, ux1 - 1.0, Z + 0.2, TOP + 0.05, 1)
            mid = ux0 + (ux1 - ux0) * (0.5 / k)
            s.hole((mid, TOP + 1.05, Z), (1.1, 2.2, 1.3), k=0.03)
        furnish(s, ux0 + 0.4, (ux0 + ux1) / 2, zb + 0.4, Z - 0.4, y=TOP + 0.03)
    elif s.rng.random() < 0.55:
        # the pigeon loft on the roof
        px = -X * 0.45 * stair
        s.box((px, TOP + 0.9, Z - 1.6), (2.3, 1.9, 2.0), mat=mat, r=0.05)
        s.hole((px, TOP + 0.9, Z - 1.7), (1.8, 1.5, 1.7), k=0.03)
        s.hole((px, TOP + 0.85, Z - 2.5), (0.95, 1.7, 1.2), k=0.03)
        s.hole((px, TOP + 1.2, Z - 1.6), (3.0, 0.4, 0.4), k=0.03)
    if ruin > 0.45:
        # it took a shell: the front corner is gone, one can climb over the heap onto the roof
        cx = X * 0.62 * stair
        s.fallen(cx - 3.0, cx + 4.0, -Z - 1, zf - 0.6, 0.3, 5, 1.0)
        s.blast((cx - 1.2, 2.3, -Z + 1.2), 1.9, soot=0.7)
        s.heap((cx, -Z + 1.2), 3.3, 2.6, 1.7, mat='Rubble')
        s.heap((cx + 0.4, -Z - 1.0), 2.5, 1.5, 0.7)
        for i in range(5):
            s.beam((cx + s.rng.uniform(-2.4, 2.0), s.rng.uniform(1.0, 2.4), -Z + s.rng.uniform(0.5, 3.4)), (0.14, 0.14, s.rng.uniform(2.4, 3.8)), s.rng.uniform(-50, 50), tilt=s.rng.uniform(18, 45) * s.rng.choice([-1, 1]))
    elif ruin > 0:
        s.blast((s.rng.uniform(-0.5, 0.5) * w, s.rng.uniform(2.6, 3.6), -Z), s.rng.uniform(0.8, 1.3), soot=0.6)
        s.blast((s.rng.uniform(-0.5, 0.5) * w, s.rng.uniform(1.4, 2.6), Z), s.rng.uniform(0.6, 1.0), soot=0.6)
    # gaps in the parapets: to the neighbour's roof, to a plank, to the lane above (with a step up from it)
    for side, at in gaps:
        x, z = dict(e=(X, at), w=(-X, at), n=(at, Z), s=(at, -Z))[side]
        s.hole((x, TOP + 0.42, z), (1.5, 0.78, 1.5), 0 if side in 'ns' else 90, k=0.03)
    # walled-up doors to the neighbour's front room: both houses are cut, one of them (capital letter) holds the bricks
    for q in weak:
        s.weak((X if q in 'eE' else -X, 0.0, (-Z + zf) / 2 + 0.2), axis='z', only_hole=q in 'ew')
    if up is not None:                  # brick steps on the roof up to the higher roof before the house
        s.stairs((up, -Z + 1.0), (up + 4.4, -Z + 1.0), TOP, TOP + 2.35, w=1.25, mat='CityBrick', rise=0.24, low=TOP - 0.2)
        s.box((up + 5.1, TOP + 1.05, -Z + 0.55), (1.5, 2.6, 2.2), mat='CityBrick', r=0.05)
    s.mark('roof', (0, TOP, -Z + 2))
    return top2


def skeleton(s, w, d, floors=2, stair=1, open_corner=True):
    """A modern block shot to its bones: columns, floors of concrete, some walls, the bars sticking out."""
    X, Z = w / 2, d / 2
    fh = 3.35
    boards = np.random.default_rng(s.seed + 900)       # which openings someone has nailed shut
    nx, nz = max(2, int(round(w / 4.4))), max(2, int(round(d / 4.6)))
    xs, zs = np.linspace(-X + 0.25, X - 0.25, nx + 1), np.linspace(-Z + 0.25, Z - 0.25, nz + 1)
    top = floors * fh
    for x in xs:
        for z in zs:
            s.box((x, top / 2 - 0.25, z), (0.46, top + 0.5, 0.46), mat='WarConcrete', r=0.03, k=0.02)
    for f in range(1, floors + 1):
        slab(s, -X, X, -Z, Z, f * fh, 0.30)
        for z in zs:
            s.box((0, f * fh - 0.40, z), (w - 0.3, 0.34, 0.34), mat='WarConcrete', r=0.03, k=0.02)
    s.box((0, -0.12, 0), (w + 0.4, 0.45, d + 0.4), mat='WarConcrete', r=0.05)
    # walls between the columns: some whole, some low, some gone
    for f in range(floors):
        y = f * fh
        for k in range(nx):
            for z in (zs[0], zs[-1]):
                q = s.rng.random()
                a, b = xs[k], xs[k + 1]
                if q < 0.26:
                    continue
                h = fh - 0.3 if q > 0.5 else s.rng.uniform(0.8, 1.2)
                s.wall((a, z), (b, z), y + h, t=0.28, top=0.28, y0=y - 0.05, mat='WarPlaster' if s.rng.random() < 0.6 else 'CityBrick', ruin=0.0 if q > 0.5 else 0.3, r=0.03, wave=0.0, k=0.02)
                if h > 2:
                    s.hole(((a + b) / 2, y + (1.55 if f or q < 0.8 else 1.15), z), (min(2.0, b - a - 1.2), 1.25 if f or q < 0.8 else 2.3, 1.0), k=0.02)
                    if boards.random() < 0.42:
                        s.breaks.append(('boards', ((a + b) / 2, y + 0.94 if f or q < 0.8 else y + 0.03, z + 0.11 * np.sign(z)), (min(2.0, b - a - 1.2) + 0.2, 1.15 if f or q < 0.8 else 2.1, 0.05), 0))
        for k in range(nz):
            for x in (xs[0], xs[-1]):
                q = s.rng.random()
                a, b = zs[k], zs[k + 1]
                if q < 0.3:
                    continue
                h = fh - 0.3 if q > 0.55 else s.rng.uniform(0.8, 1.2)
                s.wall((x, a), (x, b), y + h, t=0.28, top=0.28, y0=y - 0.05, mat='WarPlaster' if s.rng.random() < 0.6 else 'CityBrick', ruin=0.0 if q > 0.55 else 0.3, r=0.03, wave=0.0, k=0.02)
                if h > 2:
                    s.hole((x, y + 1.55, (a + b) / 2), (min(1.6, b - a - 1.2), 1.2, 1.0), 90, k=0.02)
        if nx > 2:
            m = xs[1 + (f % (nx - 1))]
            s.wall((m, zs[0]), (m, zs[-1]), y + fh - 0.3, t=0.24, top=0.24, y0=y - 0.05, mat='WarPlaster', r=0.03, wave=0.0, k=0.02)
            s.hole((m, y + 1.05, zs[0] + 2.0), (1.3, 2.25, 1.0), 90, k=0.02)
            s.hole((m, y + 1.05, zs[-1] - 1.7), (1.3, 2.25, 1.0), 90, k=0.02)
    # the stair, floor by floor on alternate runs
    for f in range(floors):
        x = (X - 1.35 - 1.6 * (f % 2)) * stair
        a, b = (-Z + 1.6, -Z + 6.2) if f % 2 == 0 else (-Z + 6.4, -Z + 1.8)
        s.hole((x, (f + 1) * fh - 0.40, (a + b) / 2 - 0.2 * np.sign(b - a)), (1.45, 1.7, abs(b - a) - 0.2), k=0.02)
        s.stairs((x, a), (x, b), f * fh, (f + 1) * fh, w=1.3, mat='WarConcrete', solid=False, rise=0.26)
    # what the shells did
    if open_corner:
        cx, cz = -X * 0.75 * stair, Z * 0.7 * s.rng.choice([-1, 1])
        s.fallen(cx - 3.2, cx + 3.2, cz - 3.0, cz + 3.0, 0.8, top + 1, 1.4)
        s.heap((cx, cz), 3.6, 3.2, 2.0)
        s.heap((cx * 1.25, cz * 1.3), 2.8, 2.4, 0.9)
        # a floor hanging down into the hole
        s.box((cx + 1.6 * stair, fh * 0.62, cz * 0.65), (4.2, 0.26, 3.6), 12, mat='WarConcrete', r=0.03, k=0.02, tilt=26 * np.sign(cz))
        bars(s, cx, cz, top)
    for _ in range(3 + floors):
        s.blast((s.rng.uniform(-X, X), s.rng.uniform(1.0, top), s.rng.choice([-Z, Z])), s.rng.uniform(0.6, 1.25), soot=0.7)
    s.mark('roof', (X * 0.4 * stair, top, 0))


def bars(s, cx, cz, top, n=70):
    """The iron in the concrete, bent out where it broke: it starts inside a broken edge and stands out into the hole."""
    done = 0
    for _ in range(n):
        a = s.rng.uniform(0, 360)
        q = np.radians(a)
        y = float(s.rng.choice([top - 0.15, top / 2 - 0.12, 0.55 * top])) + s.rng.uniform(-0.07, 0.07)
        out = np.array((np.sin(q), 0.0, np.cos(q)))
        ray = np.array((cx, y, cz)) + out * np.arange(0.4, 6.0, 0.06)[:, None]
        hit = np.where(s.at_points(ray) < -0.01)[0]
        if not len(hit) or hit[0] == 0:
            continue
        l = s.rng.uniform(0.5, 1.2)
        c = ray[hit[0]] - out * (l / 2 - 0.15)
        s.beam(c, (0.025, 0.025, l), a, 'Iron', tilt=s.rng.uniform(-14, 14))
        done += 1
        if done > 22:
            break


def cinema(s, w=25.0, d=14.0):
    """The cinema: its front still up with the empty frame of the bill board, the roof down on the rows of seats, the white wall of the screen."""
    X, Z = w / 2, d / 2
    H = 6.3
    prof = lambda *p: (np.linspace(0, 1, len(p)), np.array(p))
    s.wall((-X, -Z), (X, -Z), H, t=0.55, top=0.5, mat='PlasterOchre', profile=prof(1, 1, .62, .5, .55, .9, 1, 1), ruin=0.12, r=0.05, wave=0.02)
    s.wall((X, Z), (-X, Z), H, t=0.55, top=0.5, mat='PlasterOchre', profile=prof(1, 1, .95, .7, .45, .35, .6, .9), ruin=0.12, r=0.05, wave=0.02)
    s.wall((-X, Z), (-X, -Z), H + 0.3, t=0.6, top=0.5, mat='WarPlaster', r=0.05, wave=0.02)
    s.wall((X, -Z), (X, Z), H + 0.9, t=0.6, top=0.55, mat='PlasterOchre', profile=prof(.88, .88, 1, 1, 1, .88, .88), r=0.05, wave=0.0)
    for z in (-Z, -Z / 3, Z / 3, Z):                              # pilasters of the front
        s.box((X + 0.15, H / 2, z), (0.45, H + 0.9, 0.55), mat='WarPlaster', r=0.05)
    s.box((X + 1.25, 3.35, 0), (2.9, 0.26, d * 0.72), mat='WarConcrete', r=0.04)      # the roof over the doors
    for z in (-3.4, 0, 3.4):
        s.hole((X, 1.15, z), (1.8, 2.4, 1.6), 90, k=0.03)
        s.hole((X, 4.75, z), (1.5, 1.3, 1.6), 90, k=0.03)
    # the foyer with the balcony's floor over it
    fx = X - 5.0
    s.wall((fx, -Z), (fx, Z), 3.2, t=0.4, top=0.38, mat='WarPlaster', r=0.04, wave=0.0)
    for z in (-4.2, 4.2):
        s.hole((fx, 1.15, z), (1.6, 2.4, 1.2), 90, k=0.03)
    slab(s, fx - 2.6, X, -Z, Z, 3.45, 0.30)
    s.wall((fx - 2.6, -Z), (fx - 2.6, Z), 4.35, t=0.25, top=0.25, y0=3.1, mat='WarPlaster', r=0.03, wave=0.0, ruin=0.35)
    s.stairs((X - 0.95, -Z + 1.3), (X - 0.95 - 0.01, -Z + 1.3 + 5.0), 0, 3.45, w=1.3, mat='WarConcrete', solid=False, rise=0.25)
    s.hole((X - 0.95, 3.4, -Z + 3.4), (1.45, 1.0, 4.2), k=0.02)
    # the stage and the screen
    s.box((-X + 1.9, 0.45, 0), (3.4, 1.1, d - 1.0), mat='Wood' if False else 'WarConcrete', r=0.05)
    s.stairs((-X + 4.6, -Z + 1.4), (-X + 3.4, -Z + 1.4), 0, 1.0, w=1.2, mat='WarConcrete')
    s.box((-X + 0.45, 3.4, 0), (0.25, 4.0, 8.6), mat='WarPlaster', r=0.03)
    # the seats, thrown about
    for i in range(6):
        for q in (-1, 1):
            if s.rng.random() < 0.22:
                continue
            x, z = -X + 6.2 + i * 1.75, q * 3.3
            yaw = s.rng.normal(0, 5)
            s.beam((x, 0.42, z), (0.45, 0.07, 4.2), yaw, 'Wood', collide=True)
            s.beam((x + 0.22, 0.75, z), (0.06, 0.6, 4.2), yaw, 'Wood')
            for u in (-1.8, 0, 1.8):
                s.beam((x, 0.2, z + u), (0.4, 0.4, 0.06), yaw, 'Iron')
    s.heap((-1.5, 4.0), 3.6, 2.6, 1.7)
    s.heap((0.0, -5.2), 3.4, 2.2, 1.5)
    s.heap((-1.0, -Z - 1.2), 3.2, 1.8, 0.9)
    s.blast((-2.0, 2.8, -Z), 2.3, soot=0.7)
    s.blast((2.0, 3.0, Z), 2.2, soot=0.7)
    # the roof's iron, down on one side
    for i in range(5):
        x = -X + 5.0 + i * 2.6
        q = 1 if i % 2 else -1                                     # the side whose wall holds it
        z = np.linspace(q * Z, q * (Z - 0.1), 2)
        col = np.stack([np.full(80, x), np.linspace(0.5, 7, 80), np.full(80, q * (Z - 0.05))], 1)
        inside = np.where(s.at_points(col) < 0)[0]
        high = float(col[inside[-1], 1]) if len(inside) else 2.0
        low = -q * s.rng.uniform(2.0, 5.0)                         # where its foot stands on the floor
        run = abs(q * Z - low)
        L_ = float(np.hypot(run, high)) + 0.5
        s.beam((x, high / 2 + 0.12, (q * Z + low) / 2), (0.16, 0.30, L_), 0, 'Iron', tilt=-q * np.degrees(np.arctan2(high, run)), collide=True)
    for i in range(3):                                             # the bill board's frame
        s.beam((X + 0.5, H + 1.5, -2.6 + 2.6 * i), (0.09, 2.0, 0.09), 0, 'Iron')
    s.beam((X + 0.5, H + 2.4, 0), (0.08, 0.08, 5.6), 0, 'Iron')
    s.beam((X + 0.5, H + 1.0, 0), (0.08, 0.08, 5.6), 0, 'Iron')
    s.mark('roof', (fx + 2, 3.45, 0))


def bazaar(s, L, w=8.0, crossing=None, holes_n=(), holes_s=(), broken=None, steps=()):
    """The covered bazaar: a long vault of brick with niches for the sellers, light falling through its crown; where a lane crosses it, a dome."""
    X, Z = L / 2, w / 2
    H = 5.35
    s.box((0, H / 2 - 0.3, 0), (L, H + 0.6, w), mat='CityBrick', r=0.08)
    for q in (-1, 1):
        s.wall((-X, q * (Z - 0.18)), (X, q * (Z - 0.18)), H + 0.45, t=0.36, top=0.34, y0=H - 0.2, mat='CityBrick', r=0.05, wave=0.04)

    def vault(X_, Y, Z_):                                           # a pointed vault
        half, spring = 2.55, 2.5
        up = np.maximum(Y - spring, 0)
        R = half * 1.28
        side = np.abs(Z_) + (R - half)
        q = np.where(Y > spring, np.sqrt(side ** 2 + up ** 2) - R, np.abs(Z_) - half)
        rib = 0.17 * smooth(0.32, 0.22, np.abs((X_ + 200) % 3.6 - 1.8))
        return np.maximum(q + rib, -0.02 - Y)
    s.cut(vault, (-X - 1, -0.1, -3), (X + 1, 4.9, 3), k=0.03)
    n = int(L / 3.6)
    for i in range(n + 1):
        x = -X + (X * 2 - n * 3.6) / 2 + (i + 0.0) * 3.6
        if abs(x) > X - 1.4:
            continue
        for q, thru in ((-1, holes_s), (1, holes_n)):
            if crossing is not None and abs(x - crossing) < 4.6:
                continue
            if any(abs(x - h) < 2.35 for h in thru):
                continue
            s.hole((x, 1.35, q * 2.9), (2.4, 2.15, 1.5), arch=0.7, k=0.03)
            if s.rng.random() < 0.85:
                z = q * 3.05
                s.prop(s.rng.choice(['fruit', 'fruit_b', 'melons', 'sack', 'sack_b', 'basket', 'pot_a', 'pot_b', 'crate']), (x - 0.5, 0.30, z), s.rng.uniform(0, 360), 0.9)
                s.prop(s.rng.choice(['fruit', 'pot_c', 'jug', 'brass', 'sack', 'basket', 'crate_b']), (x + 0.5, 0.30, z), s.rng.uniform(0, 360), 0.9)
                if s.rng.random() < 0.4:
                    s.beam((x, 1.55, q * 2.52), (1.5, 1.7, 0.03), 0, 'Carpet' if s.rng.random() < 0.6 else 'Cloth', uv='full')
    for q, thru in ((-1, holes_s), (1, holes_n)):
        for x in thru:
            s.hole((x, 1.2, q * 3.8), (1.7, 2.5, 3.2), arch=0.7, k=0.03)
    for i in range(n):                                              # the lights in the crown
        x = -X + (X * 2 - n * 3.6) / 2 + (i + 0.5) * 3.6
        if i % 2 == 0 and abs(x) < X - 1 and (crossing is None or abs(x - crossing) > 4.5):
            s.dome((x, H, 0), 1.35, 0.55, base=0.2, mat='MudRoof', hollow=False)
            s.drum((x, 0), 0.42, 4.0, H + 1.5)
    if crossing is not None:
        s.box((crossing, H / 2 - 0.3, 0), (9.2, H + 0.6, w + 0.6), mat='CityBrick', r=0.1)
        s.dome((crossing, H - 0.1, 0), 4.1, 2.5, base=0.3, mat='MudRoof', hollow=False)
        s.cut(lambda A, B, C: (np.sqrt(((A - crossing) / 3.4) ** 2 + (np.maximum(B - 3.0, 0) / 3.9) ** 2 + (C / 3.4) ** 2) - 1) * 3.4, (crossing - 3.5, 0.0, -3.5), (crossing + 3.5, 7.2, 3.5), k=0.04)
        s.box((crossing, -0.3, 0), (8.0, 0.6, 7.6), mat='Paving', r=0.02, k=0.0)
        s.hole((crossing, 1.6, 0), (3.6, 3.4, w + 4), arch=0.8, k=0.04)
        s.hole((crossing, 1.6, 0), (w + 4, 3.4, 4.4), arch=0.0, k=0.04) if False else s.hole((crossing, 1.7, 0), (4.4, 3.6, 12), 90, arch=0.8, k=0.04)
        s.drum((crossing, 0), 0.75, 5.0, H + 3.0)
    if broken is not None:
        s.blast((broken, H - 0.4, 0.6), 2.9, squash=0.9, soot=0.6)
        s.fallen(broken - 2.2, broken + 2.0, -1.8, Z + 1.0, 2.2, H + 2, 2.7)
        s.heap((broken, 0.8), 3.4, 2.6, 1.9)
        s.heap((broken + 0.3, 2.9), 2.4, 1.7, 2.9, y=0.0)
    for q, x in steps:                                              # gaps in the parapet where the steps from the houses' roofs arrive
        s.hole((x, H + 0.42, q * (Z - 0.18)), (1.5, 0.85, 1.6), k=0.03)
    s.mark('roof', (0, H, 0))


def serai(s, w=44.0, d=32.0, mat='CityBrick', gate='CityBrick'):
    """
    The caravanserai: a wide court, round it a ring of vaulted rooms with an open gallery on their roof, a gatehouse in
    the west, stairs in the corners; its north east corner lies in ruins, a ramp of brick up to the gallery.
    """
    X, Z = w / 2, d / 2
    dep, h, up = 5.2, 3.5, 3.8
    ring(s, -X, X, -Z, Z, up + 1.15, 0.75, mat, top=0.6)
    for (x0, x1, z0, z1) in ((-X, X, -Z, -Z + dep), (-X, X, Z - dep, Z), (-X, -X + dep, -Z, Z), (X - dep, X, -Z, Z)):
        slab(s, x0, x1, z0, z1, up, 0.36, 'MudRoof')
    ix, iz = X - dep, Z - dep
    ring(s, -ix, ix, -iz, iz, up + 0.55, 0.62, mat, top=0.5)
    nx, nz = 8, 6
    for k in range(nx):
        x = -ix + 2 * ix * (k + 0.5) / nx
        for q in (-1, 1):
            arch(s, x, q * iz, 'x', 2.55, 2.95, a=0.75)
            if k:
                s.wall((x - ix / nx, q * iz), (x - ix / nx, q * Z), h, t=0.5, top=0.5, mat=mat, wave=0.0, r=0.04)
                if k % 2:
                    s.hole((x - ix / nx, 1.05, q * (iz + 2.8)), (1.15, 2.2, 1.1), 90, arch=0.7, k=0.03)
            if (k + (q > 0)) % 3 == 0:
                furnish(s, x - 1.6, x + 1.6, q * iz + (0.4 if q > 0 else -4.6), q * iz + (4.6 if q > 0 else -0.4), rich=k % 2 == 0)
            elif (k + (q > 0)) % 3 == 1:
                for j in range(4):
                    s.prop(s.rng.choice(['sack', 'sack_b', 'crate', 'wood_barrel', 'basket']), (x + s.rng.uniform(-1.3, 1.3), 0, q * (iz + s.rng.uniform(2.6, 4.2))), s.rng.uniform(0, 360))
            if (k, q) in ((2, 1), (6, 1), (1, -1)):       # old doors to the lanes, walled up
                s.weak((x, 0.0, q * Z), w=1.45, axis='x', deep=1.9)
            else:
                s.hole((x, 1.75, q * Z), (0.35, 0.9, 1.5), k=0.03)
    for k in range(nz):
        z = -iz + 2 * iz * (k + 0.5) / nz
        for q in (-1, 1):
            if q < 0 and k in (2, 3):
                continue
            arch(s, q * ix, z, 'z', 2.55, 2.95, a=0.75)
            if k:
                s.wall((q * ix, z - iz / nz), (q * X, z - iz / nz), h, t=0.5, top=0.5, mat=mat, wave=0.0, r=0.04)
            s.hole((q * X, 1.75, z), (0.35, 0.9, 1.5), 90, k=0.03)
    # slits and gaps in the outer parapet of the gallery
    for k in range(18):
        x = -X + 2.4 + k * (w - 4.8) / 17
        for q in (-1, 1):
            s.hole((x, up + 0.72, q * Z), (0.55, 0.62, 1.4), k=0.03)
    for k in range(14):
        z = -Z + 2.4 + k * (d - 4.8) / 13
        for q in (-1, 1):
            s.hole((q * X, up + 0.72, z), (0.55, 0.62, 1.4), 90, k=0.03)
    # the gatehouse
    s.box((-X + 1.9, 3.6, 0), (5.2, 7.4, 8.8), mat=gate, r=0.1)
    s.hole((-X + 1.9, 1.95, 0), (4.0, 4.1, 8.6), 90, arch=0.75, k=0.04)
    s.hole((-X + 2.2, up + 1.75, 0), (3.4, 2.9, 7.2), k=0.04)        # the room over it
    for q in (-1, 1):
        s.hole((-X + 2.2, up + 1.1, q * 4.4), (1.3, 2.2, 1.6), k=0.03)
        s.hole((-X - 0.7, up + 1.7, q * 1.7), (0.9, 1.3, 1.6), 90, k=0.03)
        s.beam((-X + 0.6, 1.75, q * 1.92), (2.0, 3.4, 0.12), 0, 'Door', uv='full')
    s.hole((-X + 4.5, up + 1.6, 0), (2.4, 1.8, 1.6), 90, k=0.03)
    # stairs in the corners of the court
    for q in (-1, 1):
        x = -ix + 1.0 if q < 0 else ix - 1.0
        a, b = (iz - 5.6, iz - 0.2) if q < 0 else (-iz + 5.6, -iz + 0.2)
        s.stairs((x, a), (x, b), 0, up, w=1.5, mat=mat, rise=0.25)
        s.hole((x, up + 0.4, b), (1.5, 0.9, 1.6), k=0.03)
    # ruins of the north east corner
    s.fallen(X - 7.5, X + 1.5, Z - 7.0, Z + 1.5, 0.6, 7, 1.5)
    s.blast((X - 6.0, 3.0, Z - 6.0), 2.6, soot=0.6)
    s.heap((X - 3.0, Z - 3.0), 4.8, 4.4, 3.0)
    s.heap((X - 7.0, Z - 7.0), 3.4, 3.0, 1.3)
    s.heap((X + 1.2, Z - 2.0), 2.6, 3.4, 1.1)
    s.blast((-6.0, 2.0, -Z), 1.6, soot=0.6)
    s.heap((-6.0, -Z + 0.4), 2.0, 1.7, 0.5)
    # the south gate, small, to the stair down to the lower street
    s.hole((6.0, 1.2, -Z), (1.8, 2.6, 2.0), arch=0.7, k=0.03)
    s.hole((6.0, 1.2, -iz), (1.8, 2.6, 2.0), arch=0.7, k=0.03)
    # from the lane behind onto the gallery
    s.hole((0.0, up + 0.72, Z), (1.7, 1.05, 1.6), k=0.03)
    # the court: a well, a trough, troops' things, a wall for cover
    s.box((0, 0.15, 0), (8.6, 0.55, 8.6), mat='Paving', r=0.05)
    well(s, 0, 0)
    s.box((6.2, 0.35, -3.0), (0.9, 0.9, 4.6), mat='RiverStone', r=0.08)
    s.hole((6.2, 0.75, -3.0), (0.5, 0.6, 4.1), k=0.02)
    s.prop('cart', (-7.5, 0, 6.5), 150)
    s.prop('cart', (8.4, 0, 5.4), 20)
    for x, z in ((-8.5, -6.5), (-7.6, -6.9), (-8.2, -5.6), (3.2, 9.0), (4.1, 9.3)):
        s.prop(s.rng.choice(['crate', 'sack', 'wood_barrel']), (x, 0, z), s.rng.uniform(0, 360))
    s.mark('court', (0, 0, 0))
    s.mark('roof', (0, up, -Z + 2.5))


def bath(s, w=13.0, d=13.0):
    """The hammam: low halls under domes with stars of light cut in them, a basin, and down in its floor the old drain to the canal."""
    X, Z = w / 2, d / 2
    ring(s, -X, X, -Z, Z, 3.1, 0.8, 'PlasterRose', top=0.7)
    s.wall((-X, 0.2), (X, 0.2), 3.0, t=0.6, top=0.55, mat='WarPlaster', wave=0.0)
    s.wall((0, 0.2), (0, Z), 3.0, t=0.6, top=0.55, mat='WarPlaster', wave=0.0)
    slab(s, -X, X, -Z, Z, 3.0, 0.42, 'MudRoof')
    for c, r in (((0, -Z / 2), 2.75), ((-X / 2, Z / 2 + 0.1), 2.6), ((X / 2, Z / 2 + 0.1), 2.6)):
        s.dome((c[0], 2.75, c[1]), r + 0.25, r * 0.72, base=0.2, thick=0.34)
        for i in range(7):
            a, q = i * 1.047, 0.0 if i == 6 else r * 0.45
            s.drum((c[0] + q * np.cos(a), c[1] + q * np.sin(a)), 0.17, 2.9, 6.0, k=0.0)
    for z in (0.2,):
        for x in (-X / 2, X / 2):
            s.hole((x, 1.05, z), (1.2, 2.2, 1.4), arch=0.8, k=0.03)
    s.hole((0, 1.05, Z * 0.72), (1.2, 2.2, 1.4), 90, arch=0.8, k=0.03)
    s.hole((0, 1.1, -Z), (1.5, 2.3, 2.0), arch=0.8, k=0.03)
    s.box((-X / 2 - 0.3, 0.2, Z / 2 + 0.6), (3.4, 0.75, 3.2), mat='Paving', r=0.05)
    s.hole((-X / 2 - 0.3, 0.55, Z / 2 + 0.6), (2.7, 0.7, 2.5), k=0.03)
    for q in (-1, 1):
        s.box((q * (X - 1.0), 0.15, -Z / 2), (1.1, 0.75, 3.8), mat='Paving', r=0.05)
    s.hole((X / 2 + 1.6, -0.3, 3.55), (1.6, 1.2, 4.3), k=0.02)             # the way down into the drain
    s.hole((X / 2 + 1.6, -0.55, 0.6), (1.6, 1.2, 2.0), k=0.02)
    s.stairs((X + 0.75, -Z + 0.8), (X + 0.75, Z - 2.4), 0, 3.0, w=1.2, mat='RiverStone')
    s.box((X + 0.75, 1.4, Z - 1.6), (1.4, 3.2, 1.7), mat='RiverStone', r=0.05)
    s.mark('roof', (0, 3.0, 0))


def clock(s):
    """The clock tower on the square, stopped at the hour of the shell."""
    s.box((0, 0.3, 0), (4.6, 1.2, 4.6), mat='RiverStone', r=0.08)
    s.box((0, 4.0, 0), (2.5, 8.2, 2.5), mat='PlasterOchre', r=0.05)
    s.box((0, 8.1, 0), (3.1, 0.35, 3.1), mat='WarPlaster', r=0.05)
    s.box((0, 9.3, 0), (2.2, 2.2, 2.2), mat='WarPlaster', r=0.05)
    s.dome((0, 10.3, 0), 1.25, 1.0, base=0.1, mat='WarConcrete', hollow=False)
    for yaw in (0, 90):
        s.hole((0, 9.2, 0), (1.0, 1.4, 4.0), yaw, arch=1.0, k=0.03)
    for yaw in (0, 90, 180, 270):
        q = np.radians(yaw)
        at = lambda r, u, v: (np.sin(q) * r + np.cos(q) * u, 6.9 + v, np.cos(q) * r - np.sin(q) * u)
        for a in (0, 22.5, 45, 67.5):                           # four squares turned in one another: the round of the dial
            s.beam(at(1.27 + a * 0.0001, 0, 0), (1.32, 1.32, 0.08), yaw, 'Iron', roll=a)
            s.beam(at(1.30 + a * 0.0001, 0, 0), (1.20, 1.20, 0.08), yaw, 'WarPlaster', roll=a)
        for k in range(12):                                     # the hours
            a = np.radians(k * 30)
            l = 0.20 if k % 3 == 0 else 0.11
            s.beam(at(1.355, np.sin(a) * (0.60 - l / 2), np.cos(a) * (0.60 - l / 2)), (0.075 if k % 3 == 0 else 0.045, l, 0.02), yaw, 'Iron', roll=-k * 30)
        for a, l, w_ in ((-52, 0.33, 0.075), (118, 0.50, 0.05)):   # twenty past ten
            b = np.radians(a)
            s.beam(at(1.37, np.sin(b) * l * 0.42, np.cos(b) * l * 0.42), (w_, l, 0.02), yaw, 'Iron', roll=-a)
        s.beam(at(1.375, 0, 0), (0.10, 0.10, 0.03), yaw, 'Iron', roll=45)
        s.beam((np.sin(q) * 2.3, 0.62, np.cos(q) * 2.3), (4.0, 0.16, 0.5), yaw, 'Wood')
    s.blast((1.2, 5.2, 0.7), 1.05, soot=0.7)
    s.blast((-1.2, 7.6, -0.9), 0.8, soot=0.6)


def citadel(s, w=46.0, d=38.0):
    """The citadel on the height, older than the city: thick walls of mud and brick, seven towers, a keep, breaches one climbs through."""
    X, Z = w / 2, d / 2
    H, walk = 5.6, 4.2
    pts = [(-X + 5, -Z), (X - 9, -Z), (X, -Z + 8), (X, Z - 6), (X - 7, Z), (-X + 8, Z), (-X, Z - 9), (-X, -Z + 6)]
    ruin = [0.12, 0.25, 0.1, 0.45, 0.1, 0.3, 0.1, 0.35]
    for i in range(len(pts)):
        a, b = np.array(pts[i], float), np.array(pts[(i + 1) % len(pts)], float)
        s.wall(a, b, H, t=1.4, top=0.65, mat='Pakhsa', ruin=ruin[i], wave=0.10)
        n = np.array([-(b - a)[1], (b - a)[0]]) / np.hypot(*(b - a))          # inwards
        if i not in (3,):
            m, L = (a + b) / 2 + n * 0.9, np.hypot(*(b - a))
            s.box((m[0], (walk - 0.5) / 2, m[1]), (L, walk + 0.5, 1.9), -np.degrees(np.arctan2(*(b - a)[::-1])), mat='Pakhsa', r=0.12)
        k = int(L / 1.8) if i not in (3,) else 0
        for j in range(1, k):
            p = a + (b - a) * j / k
            s.box((p[0], H + 0.05, p[1]), (0.85, 0.75, 0.6), -np.degrees(np.arctan2(*(b - a)[::-1])), mat='CityBrick', r=0.12)
    for i, (x, z) in enumerate(pts):
        if i in (3, 5):
            corner_tower(s, x, z, h=walk, r=2.7, ruin=0.6, slits=False)
        else:
            corner_tower(s, x, z, h=walk, r=2.8)
            q = np.hypot(x, z)
            s.hole((x - x / q * 2.4, walk + 1.0, z - z / q * 2.4), (2.2, 2.0, 2.2), np.degrees(np.arctan2(x, z)), k=0.05)
    # breaches
    s.blast((3.0, 1.8, -Z + 0.4), 2.9, soot=0.5)
    s.fallen(0.4, 5.8, -Z - 1.5, -Z + 2.6, 0.5, 7, 0.9)
    s.heap((3.2, -Z - 1.6), 3.4, 2.6, 0.9)
    s.heap((X - 2.0, Z - 4.0), 3.6, 3.6, 2.2)
    s.blast((-X + 0.6, 2.2, -2.0), 2.3, soot=0.5)
    s.heap((-X + 0.6, -2.0), 2.8, 2.6, 0.9)
    # the gate in the east wall
    s.box((X - 0.2, 3.4, 0.5), (4.4, 7.4, 7.6), mat='CityBrick', r=0.12)
    s.hole((X - 0.2, 1.75, 0.5), (3.3, 3.7, 8.0), 90, arch=0.8, k=0.04)
    s.hole((X - 0.4, walk + 1.6, 0.5), (2.9, 2.4, 9.0), k=0.05)
    # the keep
    kx, kz, a = -9.0, 6.0, 5.6
    ring(s, kx - a, kx + a, kz - a, kz + a, 3.75, 1.0, 'CityBrick', top=0.9)
    slab(s, kx - a, kx + a, kz - a, kz + a, 3.6, 0.45, 'MudRoof')
    s.wall((kx, kz - a), (kx, kz + a), 3.4, t=0.6, top=0.55, mat='CityBrick', wave=0.0)
    s.hole((kx, 1.1, kz + 2.4), (1.3, 2.3, 1.4), 90, arch=0.8, k=0.03)
    ring(s, kx - a, kx + a, kz - a, kz + a, 4.75, 0.8, 'CityBrick', y=3.4, top=0.7, ruin=0.35)
    for q in (-1, 1):
        s.hole((kx + q * 2.7, 1.15, kz - a), (1.5, 2.4, 2.2), arch=0.8, k=0.03)
        s.hole((kx + q * 2.7, 1.7, kz + a), (0.5, 0.9, 2.2), k=0.03)
        s.hole((kx + q * a, 1.7, kz - 1.5), (0.5, 0.9, 2.2), 90, k=0.03)
    s.stairs((kx + a + 1.2, kz - a - 0.6), (kx + a + 1.2, kz + 2.6), 0, 3.6, w=1.5, mat='CityBrick')
    s.box((kx + a + 1.2, 1.6, kz + 3.5), (1.7, 4.0, 2.0), mat='CityBrick', r=0.05)
    s.hole((kx + a, 4.4, kz + 3.5), (1.4, 1.7, 1.6), 90, k=0.04)
    s.prop('crate', (kx - 3.5, 0, kz + 3), 20)
    s.prop('military', (kx + 3.2, 0, kz + 3.6), 75)
    # stairs up to the walk
    s.stairs((8.0, Z - 6.2), (8.0, Z - 1.4), 0, walk, w=1.6, mat='CityBrick')
    s.stairs((-X + 6.4, -Z + 7.0), (-X + 6.4, -Z + 1.4), 0, walk, w=1.6, mat='CityBrick')
    s.stairs((X - 5.0, -7.0), (X - 1.6, -7.0), 0, walk, w=1.6, mat='CityBrick', rise=0.33) if False else s.stairs((X - 2.6, -10.4), (X - 2.6, -4.4), 0, walk, w=1.6, mat='CityBrick')
    # broken inner walls
    s.wall((6.0, -8.0), (14.0, -8.0), 2.1, t=0.7, top=0.5, mat='CityBrick', ruin=0.55)
    s.wall((6.0, -8.0), (6.0, -1.0), 2.2, t=0.7, top=0.5, mat='CityBrick', ruin=0.6)
    s.wall((-16.0, -9.0), (-5.0, -9.0), 1.8, t=0.7, top=0.5, mat='Pakhsa', ruin=0.55)
    s.heap((17.5, -12.5), 2.6, 2.0, 1.0)
    s.heap((-3.0, -4.0), 2.2, 1.8, 0.8)
    s.mark('court', (0, 0, 0))
    s.mark('roof', (kx, 3.6, kz))


def pavilion(s, w=17.0, d=9.0):
    """The garden house: a raised floor under a roof on slender columns, two rooms at its ends."""
    X, Z = w / 2, d / 2
    s.box((0, 0.2, 0), (w + 2.4, 1.0, d + 2.4), mat='Paving', r=0.06)
    y = 0.70
    top = y + 3.3
    slab(s, -X - 0.5, X + 0.5, -Z - 0.5, Z + 0.5, top, 0.34, 'MudRoof')
    for q in (-1, 1):
        a, b = sorted((q * X, q * (X - 4.2)))
        ring(s, a, b, -Z, Z, top - 0.1, 0.45, 'PlasterBlue', y=0.55)
        s.hole((q * (X - 4.2), y + 1.1, 0), (1.3, 2.3, 1.2), 90, arch=0.6, k=0.03)
        for z in (-Z, Z):
            window(s, q * (X - 2.1), z, 'x', y=y + 0.8, w=1.3, h=1.4)
        window(s, q * X, 0, 'z', y=y + 0.8, w=1.3, h=1.4)
    n = 4
    for i in range(n):
        x = -X + 4.2 + (w - 8.4) * (i + 0.5) / n
        for z in (-Z + 0.2, Z - 0.2):
            s.beam((x, y + 1.55, z), (0.20, 3.1, 0.20), 0, collide=True)
            s.beam((x, y + 2.92, z), (0.9, 0.20, 0.24), 0)
    ring(s, -X - 0.4, X + 0.4, -Z - 0.4, Z + 0.4, top + 0.45, 0.3, 'PlasterBlue', y=top)
    for q in (-1, 1):
        s.stairs((q * 2.0 * 0, q * (Z + 2.6)), (0, q * (Z + 0.9)), 0, y, w=4.0, mat='Paving', rise=0.18)
    s.stairs((X + 1.9, -Z - 0.4), (X + 1.9, Z - 0.6), 0, top, w=1.3, mat='RiverStone')
    s.box((X + 1.2, top / 2, Z + 0.4), (2.8, top, 1.6), mat='RiverStone', r=0.05)
    s.hole((X + 0.3, top + 0.4, Z + 0.1), (1.4, 0.9, 1.4), k=0.03)
    s.blast((-X + 1.0, top - 0.6, -Z), 1.4, soot=0.7)
    s.mark('roof', (0, top, 0))


# ---------------------------------------------------------------- what holds the terraces, and the ways between them
def retain(s, L, h, t=3.4, face='stone', every=4.0, depth=2.7, doors=(), mat='RiverStone'):
    """The wall that holds a terrace: its front along x at z = 0, the terrace behind; plain stone with buttresses, or shops vaulted into it."""
    X = L / 2
    s.box((0, h / 2 - 0.3, t / 2), (L, h + 0.6, t), mat=mat, r=0.05)
    s.box((0, h - 0.10, t / 2 + 0.02), (L, 0.24, t + 0.04), mat='Paving', r=0.03, k=0.02)
    if face == 'shops':
        n = max(1, int((L - 1.0) / every))
        for i in range(n):
            x = (i - (n - 1) / 2) * every
            if s.rng.random() < 0.10:
                continue
            s.hole((x, 1.15, depth / 2), (2.7, 2.5, depth), arch=0.35, k=0.03)
            open_ = s.rng.random() < 0.72
            if open_:
                wares(s, x, 0.75, 0.95)
                for q in (-1, 1):
                    s.beam((x + q * 1.62, 1.2, -0.05), (0.42, 2.3, 0.05), 0, s_paint(s), uv='full')
                if s.rng.random() < 0.75:
                    aw = 'Awning' if s.rng.random() < 0.6 else 'Reed'
                    s.beam((x, 2.62, -0.85), (3.0, 0.05, 1.9), 0, aw, tilt=-9, uv='full' if aw == 'Awning' else None)
                    for q in (-1, 1):
                        s.beam((x + q * 1.38, 1.2, -1.7), (0.08, 2.5, 0.08), 0)
            else:                                              # shut: planks over it
                for j in range(6):
                    s.beam((x - 1.15 + 0.46 * j, 1.15, 0.10 + s.rng.uniform(0, 0.04)), (0.43, 2.45, 0.05), 0, 'Wood', roll=s.rng.normal(0, 1.2))
    elif face == 'stone':
        for i in range(int(L / 7)):
            x = -X + 3.5 + i * 7
            s.box((x, h * 0.42, 0.05), (1.0, h * 0.95, 0.9), mat=mat, r=0.10, tilt=5)
        for i in range(int(L / 9)):                            # drains with the marks of water under them
            x = -X + 6.5 + i * 9
            s.hole((x, h * 0.45, 0.2), (0.35, 0.4, 1.0), arch=1.0, k=0.03)
    for x in doors:                                            # the mouth of a tunnel
        s.box((x, 1.5, -0.05), (3.2, 3.2, 0.7), mat='CityBrick', r=0.06)
        s.hole((x, 1.2, t / 2), (2.05, 2.6, t + 2.0), arch=0.8, k=0.03)


def steps(s, w, run, h, ramp=False, wall=0.55, mat='RiverStone', tread='Paving'):
    """A street of steps going up to the north between two cheeks of stone; ramp: the ground itself climbs, for cars."""
    if not ramp:
        n = max(2, int(round(h / 0.19)))
        for i in range(n):
            top = h * (i + 1) / n
            z = run * (i + 0.5) / n
            s.box((0, top / 2 - 0.3, z), (w, top + 0.6, run / n + 0.12), mat=tread, r=0.03, k=0.02)
    for q in (-1, 1):
        s.wall((q * w / 2, -0.1), (q * w / 2, run + 0.2), h + wall, t=0.95, top=0.85, mat=mat, wave=0.02, r=0.06)


def side_stair(s, h, run=6.0, w=1.5, landing=1.6, mat='RiverStone'):
    """A stair of stone along a wall, going up to the east."""
    s.stairs((-run / 2, 0), (run / 2, 0), 0, h, w=w, mat=mat, rise=0.22)
    s.box((run / 2 + landing / 2, h / 2 - 0.3, 0), (landing, h + 0.6, w), mat=mat, r=0.05)


def road_bridge(s, L=14.0, w=6.5, deep=3.5):
    """The road over the dry canal: a slab of concrete on two piers, its rails half gone."""
    s.box((0, -0.16, 0), (w, 0.44, L), mat='WarConcrete', r=0.04)
    for z in (-2.3, 2.3):
        s.box((0, -deep / 2 - 0.3, z), (w - 0.8, deep, 0.8), mat='WarConcrete', r=0.06)
    for q in (-1, 1):
        s.wall((q * (w / 2 - 0.15), -L / 2), (q * (w / 2 - 0.15), L / 2), 0.95, t=0.24, top=0.24, y0=-0.1, mat='WarConcrete', ruin=0.35, wave=0.0, r=0.03)
    s.blast((w / 2 - 0.4, 0.1, 1.0), 1.1, soot=0.6)


def broken_bridge(s, L=13.0, w=4.6, deep=3.5):
    """The old stone bridge, blown up in the middle; one climbs down over it, or goes over on two planks."""
    s.box((0, -0.10, 0), (w, 0.6, L), mat='Paving', r=0.05)
    s.box((0, -deep / 2 - 0.2, 0), (w, deep + 0.6, L - 0.4), mat='RiverStone', r=0.1)
    s.hole((0, -deep / 2 - 0.55, 0), (6.6, deep + 0.5, w + 3), 90, arch=0.9, k=0.05)
    for q in (-1, 1):
        s.wall((q * (w / 2 - 0.2), -L / 2), (q * (w / 2 - 0.2), L / 2), 0.95, t=0.4, top=0.34, y0=0.0, mat='RiverStone', ruin=0.45)
    s.fallen(-w, w, -2.2, 2.0, -1.4, 3, -3.2)
    s.heap((0.4, 0.2), 3.4, 3.2, 1.7, y=-deep)
    for x in (-0.65, -0.2):
        s.beam((x, 0.27, -0.1), (0.40, 0.07, 6.4), 0, 'Wood', collide=True, tilt=float(s.rng.normal(0, 0.6)))


def closed_house(s, w, d, h=6.6, mat=None):
    """A house nobody enters, at the edge of the map: a full front with windows, shutters and a door."""
    mat = mat or PLASTERS[s.seed % len(PLASTERS)]
    s.box((0, h / 2 - 0.3, 0), (w, h + 0.6, d), mat=mat, r=0.06)
    s.hole((0, h + 0.12, 0), (w - 0.8, 0.75, d - 0.8), k=0.03)
    X, Z = w / 2, d / 2
    for f in range(int(h // 3.1)):
        for q in (-1, 1):
            n = int(w / 3.0)
            for i in range(n):
                x = (i - (n - 1) / 2) * 3.0
                s.hole((x, 1.65 + 3.1 * f, q * Z), (1.0, 1.35, 0.7), k=0.03)
                if s.rng.random() < 0.6:
                    s.beam((x + s.rng.choice([-1, 1]) * 0.72, 1.65 + 3.1 * f, q * (Z + 0.03)), (0.5, 1.4, 0.05), 0, s_paint(s), uv='full')
            n = int(d / 3.4)
            for i in range(n):
                s.hole((q * X, 1.65 + 3.1 * f, (i - (n - 1) / 2) * 3.4), (1.0, 1.35, 0.7), 90, k=0.03)
    if s.seed % 3 == 0:
        s.box((X * 0.4, h + 0.8, Z * 0.3), (3.2, 2.8, 3.0), mat=mat, r=0.05)
    if s.seed % 4 == 1:
        s.blast((s.rng.uniform(-X, X), h * 0.7, -Z), 1.4, soot=0.8)


def collapsed(s, w=17.0, d=13.0):
    """A block that came down altogether: slabs lying on one another, stumps of walls, ways through and under."""
    X, Z = w / 2, d / 2
    ring(s, -X, X, -Z, Z, 3.2, 0.45, 'WarPlaster', ruin=0.62, sides='nwse')
    for x, z, yaw, w_ in ((X * 0.72, -Z, 0, 2.6), (-X * 0.35, -Z, 0, 1.7), (-X * 0.62, Z, 0, 2.2), (X * 0.30, Z, 0, 2.8), (-X, -Z * 0.35, 90, 2.0), (X, Z * 0.5, 90, 2.2)):
        s.hole((x, 1.9, z), (w_, 4.0, 1.4), yaw, k=0.06, gone=0.7)         # where the walls gave way: in and out
    s.heap((-2.5, 1.0), 6.2, 4.6, 2.1)
    s.heap((4.6, -2.4), 4.2, 3.6, 1.5)
    for i, (x, y, z, yaw, tilt, a, b) in enumerate(((-3.4, 1.9, 0.6, 24, 17, 6.4, 5.0), (3.6, 1.5, -1.6, -31, -15, 5.6, 4.6), (0.6, 2.7, 1.4, 70, 9, 5.0, 4.2), (6.0, 0.9, 3.4, 12, 22, 4.2, 3.4), (-6.0, 0.62, -3.6, -14, -19, 4.0, 3.6))):
        s.box((x, y, z), (a, 0.28, b), yaw, mat='WarConcrete', r=0.03, k=0.03, tilt=tilt)
        for j in range(5):
            q = np.radians(yaw)
            u = s.rng.uniform(-a / 2, a / 2)
            s.beam((x + u * np.cos(q) + np.sin(q) * b / 2, y - np.sin(np.radians(tilt)) * b / 2, z - u * np.sin(q) + np.cos(q) * b / 2), (0.025, 0.025, s.rng.uniform(0.5, 1.1)), yaw + s.rng.uniform(-20, 20), 'Iron', tilt=tilt + s.rng.uniform(-20, 20))
    for x, z in ((-X + 0.4, 3.0), (2.2, Z - 0.4), (X - 0.4, -1.0)):
        s.box((x, 1.7, z), (0.46, 4.4, 0.46), mat='WarConcrete', r=0.03)


def garden(s, w=22.0, d=38.0):
    """The walled garden: water channels in a cross, a basin, broken walls round it with gates south, west and east."""
    X, Z = w / 2, d / 2
    s.wall((-X, -Z), (X, -Z), 2.4, t=0.6, top=0.45, mat='MudBrick', ruin=0.18)
    s.wall((X, -Z), (X, Z), 2.4, t=0.6, top=0.45, mat='MudBrick', ruin=0.40)
    s.wall((X, Z), (-X, Z), 2.6, t=0.6, top=0.45, mat='MudBrick', ruin=0.10)
    s.wall((-X, Z), (-X, -Z), 2.4, t=0.6, top=0.45, mat='MudBrick', ruin=0.32)
    s.box((0, 1.5, -Z), (4.6, 3.8, 1.3), mat='CityBrick', r=0.07)
    s.hole((0, 1.3, -Z), (2.2, 2.8, 2.4), arch=0.75, k=0.03)
    for q in (-1, 1):
        s.hole((q * X, 1.2, -4.0 + 3 * q), (1.9, 3.6, 1.6), 90, k=0.05)
    zb = -5.0
    for a, b in (((0, -Z + 1.2), (0, zb - 3.0)), ((0, zb + 3.0), (0, 8.2)), ((-X + 1.2, zb), (-3.0, zb)), ((3.0, zb), (X - 1.2, zb))):
        a, b = np.array(a), np.array(b)
        m, l = (a + b) / 2, np.hypot(*(b - a))
        size = (1.5, 0.42, l) if a[0] == b[0] else (l, 0.42, 1.5)
        s.box((m[0], 0.0, m[1]), size, mat='Paving', r=0.04)
        s.hole((m[0], 0.24, m[1]), (0.7, 0.4, l + 0.1) if a[0] == b[0] else (l + 0.1, 0.4, 0.7), k=0.02)
    s.box((0, 0.15, zb), (6.4, 0.85, 6.4), mat='Paving', r=0.06)
    s.hole((0, 0.45, zb), (5.2, 0.75, 5.2), k=0.03)
    s.mark('court', (4, 0, zb))


def barricade(s, w=7.0):
    """What was dragged across a street at the edge of the fighting: rubble, slabs, bags of earth."""
    s.heap((0, 0), w * 0.62, 1.9, 1.9)
    s.heap((w * 0.28, 0.4), w * 0.3, 1.6, 2.5)
    s.box((-w * 0.2, 1.0, -0.4), (3.0, 0.26, 2.2), 18, mat='WarConcrete', r=0.03, tilt=38)
    s.box((w * 0.25, 0.9, -0.9), (2.4, 0.26, 1.9), -25, mat='WarConcrete', r=0.03, tilt=48)
