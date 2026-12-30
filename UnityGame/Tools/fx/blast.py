"""
The explosions as they are in nature: a burst of burning gas and thrown earth, simulated (an incompressible fluid with
heat, soot and earth on a grid; hot gas swells, rises, rolls up, cools and turns to smoke), lit by the sun and the sky
through its own smoke, and photographed as 64 frames on one sheet. The picture is premultiplied: fire adds light,
smoke hides what is behind it.
  python3 blast.py <kind> <out.png> [cells=112] [px=256]        kinds: fire (a grenade, a drum), dust (a wall coming down, a hit), flame (something burning on; best with 128 px)
"""
import sys, time
import cv2
import numpy as np
from numba import njit, prange
from scipy.fft import dctn, idctn, dstn, idstn, dct, idct, dst, idst

KINDS = dict(      # size of the box (m), frames simulated at 30 a second, seed
    fire=dict(size=(7.0, 7.0, 7.0), frames=84, seed=4, power=1.45),
    dust=dict(size=(7.6, 7.6, 7.6), frames=80, seed=11, power=1.25),
    flame=dict(size=(2.6, 2.6, 2.6), frames=150, seed=23, power=1.0),      # a pool that burns on: 64 pictures that go round
)

LICK = dict(swell=0.9, push=10.0, cool=1.75, lift=38.0, draw=1.5)      # how a flame goes: swelling, thrown up, cooling, rising, drawing air in


@njit(parallel=True, fastmath=True, cache=True)
def carry(a, u, v, w, dt, ox, oy, oz):
    """a carried by the wind for dt, back and forth to keep it sharp (MacCormack). ox..: where a's cells sit in the grid of the middles."""
    nx, ny, nz = a.shape
    U, V, W = u.shape, v.shape, w.shape

    def lin(b, x, y, z):
        n0, n1, n2 = b.shape
        x, y, z = min(max(x, 0.0), n0 - 1.001), min(max(y, 0.0), n1 - 1.001), min(max(z, 0.0), n2 - 1.001)
        i, j, k = int(x), int(y), int(z)
        fx, fy, fz = x - i, y - j, z - k
        return ((b[i, j, k] * (1 - fx) + b[i + 1, j, k] * fx) * (1 - fy) + (b[i, j + 1, k] * (1 - fx) + b[i + 1, j + 1, k] * fx) * fy) * (1 - fz) + \
               ((b[i, j, k + 1] * (1 - fx) + b[i + 1, j, k + 1] * fx) * (1 - fy) + (b[i, j + 1, k + 1] * (1 - fx) + b[i + 1, j + 1, k + 1] * fx) * fy) * fz
    f = np.empty_like(a)
    px, py, pz = np.empty_like(a), np.empty_like(a), np.empty_like(a)
    for i in prange(nx):
        for j in range(ny):
            for k in range(nz):
                x, y, z = i + ox, j + oy, k + oz                       # in cells, 0 = the middle of the first one
                a1, b1, c1 = lin(u, x + 0.5, y, z), lin(v, x, y + 0.5, z), lin(w, x, y, z + 0.5)
                hx, hy, hz = x - 0.5 * dt * a1, y - 0.5 * dt * b1, z - 0.5 * dt * c1
                a2, b2, c2 = lin(u, hx + 0.5, hy, hz), lin(v, hx, hy + 0.5, hz), lin(w, hx, hy, hz + 0.5)
                px[i, j, k], py[i, j, k], pz[i, j, k] = dt * a2, dt * b2, dt * c2
                f[i, j, k] = lin(a, i - dt * a2, j - dt * b2, k - dt * c2)
    out = np.empty_like(a)
    for i in prange(nx):
        for j in range(ny):
            for k in range(nz):
                dx, dy, dz = px[i, j, k], py[i, j, k], pz[i, j, k]
                back = lin(f, i + dx, j + dy, k + dz)
                c = f[i, j, k] + 0.5 * (a[i, j, k] - back)
                x, y, z = min(max(i - dx, 0.0), nx - 1.001), min(max(j - dy, 0.0), ny - 1.001), min(max(k - dz, 0.0), nz - 1.001)
                i0, j0, k0 = int(x), int(y), int(z)
                lo, hi = 1e9, -1e9
                for q in range(8):
                    t = a[i0 + (q & 1), j0 + ((q >> 1) & 1), k0 + (q >> 2)]
                    lo, hi = min(lo, t), max(hi, t)
                out[i, j, k] = min(max(c, lo), hi)
    return out


@njit(parallel=True, fastmath=True, cache=True)
def swirl(u, v, w, eps):
    """What the coarse grid loses of the small eddies, given back (vorticity confinement); eps a field."""
    nx, ny, nz = eps.shape
    cx = 0.5 * (u[:-1] + u[1:])
    cy = 0.5 * (v[:, :-1] + v[:, 1:])
    cz = 0.5 * (w[:, :, :-1] + w[:, :, 1:])
    O = np.zeros((3, nx, ny, nz), np.float32)
    m = np.zeros((nx, ny, nz), np.float32)
    for i in prange(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                a = 0.5 * (cz[i, j + 1, k] - cz[i, j - 1, k] - cy[i, j, k + 1] + cy[i, j, k - 1])
                b = 0.5 * (cx[i, j, k + 1] - cx[i, j, k - 1] - cz[i + 1, j, k] + cz[i - 1, j, k])
                c = 0.5 * (cy[i + 1, j, k] - cy[i - 1, j, k] - cx[i, j + 1, k] + cx[i, j - 1, k])
                O[0, i, j, k], O[1, i, j, k], O[2, i, j, k] = a, b, c
                m[i, j, k] = np.sqrt(a * a + b * b + c * c)
    F = np.zeros((3, nx, ny, nz), np.float32)
    for i in prange(2, nx - 2):
        for j in range(2, ny - 2):
            for k in range(2, nz - 2):
                a, b, c = m[i + 1, j, k] - m[i - 1, j, k], m[i, j + 1, k] - m[i, j - 1, k], m[i, j, k + 1] - m[i, j, k - 1]
                l = 1.0 / (np.sqrt(a * a + b * b + c * c) + 1e-4)
                a, b, c = a * l, b * l, c * l
                e = eps[i, j, k]
                F[0, i, j, k] = e * (b * O[2, i, j, k] - c * O[1, i, j, k])
                F[1, i, j, k] = e * (c * O[0, i, j, k] - a * O[2, i, j, k])
                F[2, i, j, k] = e * (a * O[1, i, j, k] - b * O[0, i, j, k])
    return F


class Fluid:
    def __init__(self, size, n):
        self.h = max(size) / n
        self.n = tuple(int(round(s / self.h / 4)) * 4 for s in size)
        nx, ny, nz = self.n
        z = lambda *s: np.zeros(s, np.float32)
        self.u, self.v, self.w = z(nx + 1, ny, nz), z(nx, ny + 1, nz), z(nx, ny, nz + 1)
        self.heat, self.soot, self.earth = z(nx, ny, nz), z(nx, ny, nz), z(nx, ny, nz)
        self.from_ = [a.astype(np.float32) for a in np.meshgrid(np.arange(nx), np.arange(ny), np.arange(nz), indexing='ij')]
        e = lambda n, o: 2 - 2 * np.cos(np.pi * (np.arange(n) + o) / n)
        self.eig = (e(nx, 1.0)[:, None, None] + e(ny, 1.0)[None, :, None] + e(nz, 0.5)[None, None, :]).astype(np.float32)

    def axes(self):
        nx, ny, nz = self.n
        h = self.h
        return (np.arange(nx) + 0.5 - nx / 2) * h, (np.arange(ny) + 0.5 - ny / 2) * h, (np.arange(nz) + 0.5) * h

    def project(self, div):
        """No gas made or lost but where it swells (div): the pressure that sees to it; open sides and sky, solid ground."""
        u, v, w = self.u, self.v, self.w
        w[:, :, 0] = 0
        r = -((u[1:] - u[:-1]) + (v[:, 1:] - v[:, :-1]) + (w[:, :, 1:] - w[:, :, :-1]) - div)
        q = dst(dst(r, type=2, axis=0, workers=4), type=2, axis=1, workers=4)
        q = dct(q, type=4, axis=2, workers=4) / self.eig
        p = idst(idst(idct(q, type=4, axis=2, workers=4), type=2, axis=1, workers=4), type=2, axis=0, workers=4).astype(np.float32)
        u[1:-1] -= p[1:] - p[:-1]
        u[0] -= 2 * p[0]
        u[-1] += 2 * p[-1]
        v[:, 1:-1] -= p[:, 1:] - p[:, :-1]
        v[:, 0] -= 2 * p[:, 0]
        v[:, -1] += 2 * p[:, -1]
        w[:, :, 1:-1] -= p[:, :, 1:] - p[:, :, :-1]
        w[:, :, -1] += 2 * p[:, :, -1]

    def step(self, dt, div, lift=9.0, weight=0.9, curl=0.10):
        """dt in seconds; speeds are kept in m/s."""
        s = dt / self.h
        u, v, w = self.u, self.v, self.w
        nu, nv, nw = carry(u, u, v, w, s, -0.5, 0.0, 0.0), carry(v, u, v, w, s, 0.0, -0.5, 0.0), carry(w, u, v, w, s, 0.0, 0.0, -0.5)
        self.heat, self.soot, self.earth = (carry(a, u, v, w, s, 0.0, 0.0, 0.0) for a in (self.heat, self.soot, self.earth))
        self.from_ = [carry(a, u, v, w, s, 0.0, 0.0, 0.0) for a in self.from_]
        self.u, self.v, self.w = nu, nv, nw
        up = lift * self.heat - weight * (self.soot * 0.5 + self.earth * 1.6)
        self.w[:, :, 1:-1] += dt * 0.5 * (up[:, :, 1:] + up[:, :, :-1])
        F = 1.0 * swirl(self.u, self.v, self.w, (curl * np.clip(self.soot + self.heat + self.earth, 0, 1)).astype(np.float32)) * (dt * 30)
        self.u[1:-1] += 0.5 * (F[0][1:] + F[0][:-1])
        self.v[:, 1:-1] += 0.5 * (F[1][:, 1:] + F[1][:, :-1])
        self.w[:, :, 1:-1] += 0.5 * (F[2][:, :, 1:] + F[2][:, :, :-1])
        drag = np.float32(np.exp(-0.9 * dt))
        for a in (self.u, self.v, self.w):
            for ax in range(3):
                b = np.moveaxis(a, ax, 0)
                b[1:-1] += np.float32(0.055) * (b[2:] - 2 * b[1:-1] + b[:-2])
            a *= drag
        self.project((div * self.h).astype(np.float32))


def fractal(n, seed, lo=3, octaves=5, fall=0.55):
    rng = np.random.default_rng(seed)
    out = np.zeros(n, np.float32)
    from scipy.ndimage import zoom
    for o in range(octaves):
        c = lo * 2 ** o + 1
        if c > min(n):
            break
        a = rng.standard_normal((c, c, c)).astype(np.float32)
        out += fall ** o * zoom(a, [m / c for m in n], order=1)[:n[0], :n[1], :n[2]]
    return out / out.std()


def simulate(kind, cells):
    K = KINDS[kind]
    f = Fluid(K['size'], cells)
    rng = np.random.default_rng(K['seed'])
    x, y, z = f.axes()
    X, Y, Z = np.meshgrid(x, y, z, indexing='ij')
    grain = fractal(f.n, K['seed'])
    grain2 = fractal(f.n, K['seed'] + 1, lo=6)
    jolt = [fractal(f.n, K['seed'] + 5 + i, lo=5, octaves=4, fall=0.75) for i in range(3)]

    def shake(where, speed):
        """The burst is never even: it tears apart in lumps."""
        k = (where * speed * dt * 30).astype(np.float32)
        f.u[:-1] += k * jolt[0]
        f.v[:, :-1] += k * jolt[1]
        f.w[:, :, :-1] += k * jolt[2]
    jets = []
    for i in range(13):
        a, e = i * 2.39996 + rng.uniform(-.3, .3), np.arcsin(rng.uniform(0.12, 0.98))
        jets.append((np.array((np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e))), rng.uniform(0.55, 1.1)))
    dt = 1 / 60
    frames = []
    ang = np.arctan2(Y, X)
    for t in range(K['frames'] * 2):
        now = t * dt
        div = np.zeros(f.n, np.float32)
        if kind == 'fire':
            if now < 0.075:
                r = np.sqrt(X ** 2 + Y ** 2 + (Z - 0.55) ** 2)
                ball = np.clip(1.25 - r / np.clip(0.66 + 0.15 * grain, 0.36, 1.1), 0, 1)
                f.heat = np.maximum(f.heat, np.clip(ball * 1.6, 0, 1.25) * np.clip(0.80 + 0.26 * grain2, 0.25, 1.15))
                f.soot = np.maximum(f.soot, np.clip(ball * 1.5, 0, 1) * np.clip(0.62 - 0.45 * grain2, 0.12, 1.3))
                div += 62 * np.clip(ball * 1.5, 0, 1) * (1 + 0.45 * grain2)
                shake(np.clip(ball * 2, 0, 1), 2.6)
                for d, p in jets:                            # tongues of fire and earth thrown out of it
                    s = X * d[0] + Y * d[1] + (Z - 0.35) * d[2]
                    o = np.sqrt(np.maximum(X ** 2 + Y ** 2 + (Z - 0.35) ** 2 - s ** 2, 0))
                    m = (s > 0.2) & (s < 1.25) & (o < 0.20 + 0.08 * s)
                    k = np.float32(p * 13)
                    cu, cv, cw = m & np.roll(m, 1, 0), m & np.roll(m, 1, 1), m & np.roll(m, 1, 2)
                    f.u[:-1][cu], f.v[:, :-1][cv], f.w[:, :, :-1][cw] = k * d[0], k * d[1], k * d[2]
                    f.heat[m] = np.maximum(f.heat[m], 1.05)
                    f.soot[m] = np.maximum(f.soot[m], 0.6)
                ring = (np.hypot(X, Y) < 1.5) & (Z < 0.30) & (np.hypot(X, Y) > 0.5)
                f.earth[ring] = np.maximum(f.earth[ring], np.clip(0.8 + 0.4 * grain2[ring], 0, 1.3))
            # burning on: hot gas swells a little where fire meets air, cools by its glow, leaves soot
            hot = np.clip(f.heat, 0, 1.4)
            burn = dt * (0.75 + 2.6 * hot ** 3) * np.clip(1 + 0.55 * grain2, 0.3, 2.2)
            f.soot += 1.15 * burn * np.clip(hot, 0, 1) * (hot > 0.04)
            f.heat = np.maximum(0, f.heat - burn * np.clip(hot, 0.12, 1.2) * 0.92).astype(np.float32)
            div += 2.6 * np.exp(-now * 5) * np.clip(hot - 0.35, 0, 1)
            fade = np.exp(-dt * (0.25 + 1.9 * np.clip((now - 0.9) / 1.6, 0, 1)))
            f.soot *= np.float32(fade)
            f.earth *= np.float32(np.exp(-dt * (0.7 + 1.0 * np.clip(now - 0.5, 0, 1))))
            f.step(dt, div)
        elif kind == 'flame':
            # burning stuff on the ground: hot gas given off in patches that wander, licking up, cooling, a little soot
            q = np.roll(grain2, (int(now * 9), int(now * 14), 0), (0, 1, 2)) * 0.6 + 0.5 * np.sin(now * 11 + X * 7) * np.cos(now * 8.3 + Y * 6)
            pool = np.clip(1.4 - np.hypot(X, Y) / np.clip(0.34 + 0.07 * grain, 0.2, 0.5), 0, 1) * (Z < 0.17)
            give = pool * np.clip(0.55 + 0.6 * q, 0, 1.1)
            f.heat = np.maximum(f.heat, (give * 1.12).astype(np.float32))
            f.soot = np.maximum(f.soot, (give * 0.16).astype(np.float32))
            div += LICK['swell'] * give
            lean = [np.roll(j, (int(now * 17), int(now * 23), 0), (0, 1, 2)) for j in jolt]
            for a, j in ((f.u[:-1], lean[0]), (f.v[:, :-1], lean[1])):       # never always to the same side
                a += (give * (j - (j * give).sum() / max(give.sum(), 1e-4)) * 1.1 * dt * 30).astype(np.float32)
            # the air that the fire draws in from all round holds it together
            pull = np.float32(LICK['draw'] * dt) * np.exp(-Z / 0.7).astype(np.float32)
            f.u[1:-1] -= 0.5 * (pull * X)[1:] + 0.5 * (pull * X)[:-1]
            f.v[:, 1:-1] -= 0.5 * (pull * Y)[:, 1:] + 0.5 * (pull * Y)[:, :-1]
            hot = np.clip(f.heat, 0, 1)                                      # and no wind carries it off
            f.u -= np.float32(0.25 * (0.5 * (f.u[1:] + f.u[:-1]) * hot).sum() / max(hot.sum(), 1e-3))
            f.v -= np.float32(0.25 * (0.5 * (f.v[:, 1:] + f.v[:, :-1]) * hot).sum() / max(hot.sum(), 1e-3))
            f.w[:, :, :-1] += np.float32(LICK['push'] * dt) * give
            hot = np.clip(f.heat, 0, 1.4)
            burn = dt * LICK['cool'] * (0.75 + 1.1 * hot ** 2) * np.clip(1 + 0.5 * grain2, 0.35, 2.0)
            f.soot += 0.16 * burn * np.clip(hot, 0, 1) * (hot > 0.05)
            f.heat = np.maximum(0, f.heat - burn * np.clip(hot, 0.2, 1.2)).astype(np.float32)
            f.soot *= np.float32(np.exp(-dt * 1.5))
            f.step(dt, div, lift=LICK['lift'], curl=0.16)
        else:
            if now < 0.10:
                r = np.hypot(np.hypot(X, Y), (Z - 0.5) * 1.25)
                ball = np.clip(1.3 - r / np.clip(0.76 + 0.2 * grain, 0.35, 1.2), 0, 1)
                f.earth = np.maximum(f.earth, ball * np.clip(0.9 + 0.35 * grain2, 0.2, 1.4))
                div += 95 * np.clip(ball * 1.5, 0, 1) * (1 + 0.7 * grain2)
                shake(np.clip(ball * 2, 0, 1), 3.4)
                for d, p in jets:
                    s = X * d[0] + Y * d[1] + (Z - 0.3) * d[2]
                    o = np.sqrt(np.maximum(X ** 2 + Y ** 2 + (Z - 0.3) ** 2 - s ** 2, 0))
                    m = (s > 0.2) & (s < 1.4) & (o < 0.24 + 0.10 * s)
                    for a, c in ((f.u[:-1], 0), (f.v[:, :-1], 1), (f.w[:, :, :-1], 2)):
                        a[m] = np.float32(p * 17 * d[c])
                    f.earth[m] = np.maximum(f.earth[m], 0.9)
            f.earth *= np.float32(np.exp(-dt * (0.35 + 1.5 * np.clip((now - 0.7) / 1.4, 0, 1))))
            f.step(dt, div, weight=0.8, curl=0.12)
        if t % 2 == 1:
            frames.append((f.heat.astype(np.float16), f.soot.astype(np.float16), f.earth.astype(np.float16), *(a.astype(np.float16) for a in f.from_)))
    return f, frames


@njit(parallel=True, fastmath=True, cache=True)
def through(sigma, dx, dy, dz, step, n):
    """How much light comes to each cell from the direction (dx, dy, dz)."""
    nx, ny, nz = sigma.shape
    out = np.empty_like(sigma)
    for i in prange(nx):
        for j in range(ny):
            for k in range(nz):
                t, l = 0.0, step * 0.7
                for q in range(n):
                    x, y, z = i + dx * l, j + dy * l, k + dz * l
                    if x < 0 or y < 0 or z < 0 or x > nx - 1.001 or y > ny - 1.001 or z > nz - 1.001:
                        break
                    i0, j0, k0 = int(x), int(y), int(z)
                    fx, fy, fz = x - i0, y - j0, z - k0
                    a = (sigma[i0, j0, k0] * (1 - fx) + sigma[i0 + 1, j0, k0] * fx) * (1 - fy) + (sigma[i0, j0 + 1, k0] * (1 - fx) + sigma[i0 + 1, j0 + 1, k0] * fx) * fy
                    b = (sigma[i0, j0, k0 + 1] * (1 - fx) + sigma[i0 + 1, j0, k0 + 1] * fx) * (1 - fy) + (sigma[i0, j0 + 1, k0 + 1] * (1 - fx) + sigma[i0 + 1, j0 + 1, k0 + 1] * fx) * fy
                    t += (a * (1 - fz) + b * fz) * step
                    l += step
                out[i, j, k] = np.exp(-t)
    return out


@njit(parallel=True, fastmath=True, cache=True)
def march(F, N, px, cells, fire, h, glowR, glowG, glowB):
    """Every ray from front to back. F: heat, soot, earth, sun, sky, deep, near, and where the gas came from (3):
    the small curls are read from a noise that travels with the gas."""
    nx, ny, nz, nf = F.shape
    m = N.shape[0]
    out = np.zeros((px, px, 4), np.float32)
    ds = 0.5

    def noise(x, y, z):
        i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(z))
        fx, fy, fz = x - i, y - j, z - k
        c = 0.0
        for q in range(8):
            a, b, d = q & 1, (q >> 1) & 1, q >> 2
            c += N[(i + a) % m, (j + b) % m, (k + d) % m] * (fx if a else 1 - fx) * (fy if b else 1 - fy) * (fz if d else 1 - fz)
        return c
    for r in prange(px):
        v = np.empty(nf, np.float32)
        z = min(max((px - r - 0.5) / px * nz - 0.5, 0.0), nz - 1.001)
        k0 = int(z)
        fz = z - k0
        for c in range(px):
            x = min(max((c + 0.5) / px * nx - 0.5, 0.0), nx - 1.001)
            i0 = int(x)
            fx = x - i0
            T, R, G, B = 1.0, 0.0, 0.0, 0.0
            y = 0.0
            while y < ny - 1.01 and T > 0.004:
                j0 = int(y)
                fy = y - j0
                near = 0.0
                for q in range(4):
                    a, b = q & 1, q >> 1
                    near += F[i0 + a, j0 + b, k0, 0] + F[i0 + a, j0 + b, k0, 1] + F[i0 + a, j0 + b, k0, 2]
                    near += F[i0 + a, j0 + b, k0 + 1, 0] + F[i0 + a, j0 + b, k0 + 1, 1] + F[i0 + a, j0 + b, k0 + 1, 2]
                if near < 0.04:
                    y += 1.0
                    continue
                v[:] = 0
                for q in range(8):
                    a, b, d = q & 1, (q >> 1) & 1, q >> 2
                    w = (fx if a else 1 - fx) * (fy if b else 1 - fy) * (fz if d else 1 - fz)
                    for e in range(nf):
                        v[e] += w * F[i0 + a, j0 + b, k0 + d, e]
                n1 = noise(v[7] * 0.62, v[8] * 0.62, v[9] * 0.62)
                n2 = noise(v[7] * 1.45 + 17, v[8] * 1.45 + 5, v[9] * 1.45 + 9)
                n3 = noise(x * 0.55 + 3, y * 0.55, z * 0.55 + 7)
                n = 0.5 + 0.55 * n1 + 0.32 * n2 + 0.12 * n3
                n = min(max(n, 0.0), 1.0)
                soot, earth, heat = v[1], v[2], v[0]
                eat = 0.42 * n
                soot = max(0.0, soot - eat * max(0.0, 1.0 - 0.45 * soot)) * 1.45
                earth = max(0.0, earth - eat * max(0.0, 1.0 - 0.45 * earth)) * 1.45
                heat = max(0.0, heat * (1.28 - 0.62 * n) - 0.03)
                sg = (soot * (12.0 if fire else 0.0) + earth * 8.0) * h * ds
                a1 = 1 - np.exp(-sg)
                q1 = earth / max(earth + soot, 1e-4) if fire else 1.0
                S, A, D, L = v[3], v[4], v[5], v[6]
                sun = S * 0.62 + D * 0.55
                lr = sun * 2.5 + A * 0.63 + 0.05 + L * 7.5
                lg = sun * 2.32 + A * 0.78 + 0.05 + L * 2.3
                lb = sun * 2.05 + A * 1.05 + 0.05 + L * 0.42
                if fire:
                    ar, ag, ab = 0.105 + q1 * 0.235, 0.095 + q1 * 0.18, 0.088 + q1 * 0.117
                else:
                    ar, ag, ab = 0.62, 0.585, 0.54
                gr = gg = gb = 0.0
                if heat > 0.02:
                    t = min(heat, 1.29) / 1.3 * (len(glowR) - 1)
                    ti = int(t)
                    tf = t - ti
                    g = min(heat * 3.2, 1.0) * h * 2.6 * ds
                    gr = (glowR[ti] * (1 - tf) + glowR[ti + 1] * tf) * g
                    gg = (glowG[ti] * (1 - tf) + glowG[ti + 1] * tf) * g
                    gb = (glowB[ti] * (1 - tf) + glowB[ti + 1] * tf) * g
                R += T * (ar * lr * a1 + gr)
                G += T * (ag * lg * a1 + gg)
                B += T * (ab * lb * a1 + gb)
                T *= 1 - a1
                y += ds
            out[r, c, 0], out[r, c, 1], out[r, c, 2], out[r, c, 3] = R, G, B, 1 - T
    return out


GLOW = [np.interp(np.linspace(0, 1.3, 66), (0, .16, .30, .46, .64, .86, 1.3), v).astype(np.float32) for v in
        ((0, .10, .75, 2.9, 6.8, 11.5, 17), (0, .004, .060, .42, 1.75, 4.6, 8.8), (0, .0, .004, .035, .20, .85, 2.6))]


def photograph(f, fr, px, fire, grain):
    """The burst from the south: light through it cell by cell, then every ray from front to back."""
    from scipy.ndimage import zoom, gaussian_filter
    heat, soot, earth, cx, cy, cz = (a.astype(np.float32) for a in fr)
    heat, soot, earth = np.maximum(heat, 0), np.maximum(soot, 0), np.maximum(earth, 0)
    dens = np.clip(soot - 0.1, 0, None) * (10.5 if fire else 0) + np.clip(earth - 0.1, 0, None) * 7
    half = (dens * f.h * 2).astype(np.float32)
    half = 0.125 * sum(half[a::2, b::2, c::2] for a in (0, 1) for b in (0, 1) for c in (0, 1))
    sun = np.array((-0.52, -0.45, 0.73))
    sun = (sun / np.linalg.norm(sun)).astype(np.float32)
    S = through(half, *sun, 1.0, 40)
    A = np.zeros_like(half)
    for dx, dy, dz, w in ((0, 0, 1, .34), (.8, 0, .6, .17), (-.8, 0, .6, .17), (0, -.8, .6, .20), (0, .8, .6, .12)):
        A += w * through(half, np.float32(dx), np.float32(dy), np.float32(dz), 1.6, 16)
    deep = 0.5 * S ** 0.35 + 0.5 * gaussian_filter(S, 2.2)      # light that found its way by many turns
    up = lambda a: np.clip(zoom(a, 2, order=1, grid_mode=True, mode='nearest'), 0, None)
    near = gaussian_filter(np.clip(heat - 0.30, 0, None) ** 1.5, 2.2) if fire else np.zeros_like(heat)
    F = np.stack([heat, soot, earth, up(S), up(A), up(deep), near, cx, cy, cz], -1).astype(np.float32)
    big = march(F, grain, px * 2 if px <= 128 else px, f.n[0], fire, np.float32(f.h), *GLOW)
    return cv2.resize(big, (px, px), interpolation=cv2.INTER_AREA) if big.shape[0] != px else big


def main():
    kind, out = sys.argv[1], sys.argv[2]
    cells, px = (int(sys.argv[3]) if len(sys.argv) > 3 else 112), (int(sys.argv[4]) if len(sys.argv) > 4 else 256)
    t = time.time()
    f, frames = simulate(kind, cells)
    print('simulated %.0f s' % (time.time() - t), f.n, flush=True)
    sheet = np.zeros((px * 8, px * 8, 4), np.float32)
    n = len(frames)
    u = np.abs(np.linspace(-1, 1, px))
    e = np.clip((1 - u) / 0.12, 0, 1)
    e = e * e * (3 - 2 * e)
    low = np.clip((np.arange(px)[::-1] + 1) / (px * 0.03), 0, 1)
    rim = e[None, :] * np.where(np.arange(px) < px / 2, e, low)[:, None]
    grain = fractal((64, 64, 64), 77, lo=16, octaves=2)
    grain = np.pad(grain, 0)
    if kind == 'flame':
        # the last pictures melt into the ones before the first: it goes round without a jump
        shot = [np.maximum(photograph(f, frames[n - 80 + i], px, True, grain), 0) for i in range(80)]
        for i in range(64):
            img = shot[i + 16]
            if i >= 48:
                k = (i - 47) / 17
                img = img * (1 - k) + shot[i - 48] * k
            sheet[(i // 8) * px:(i // 8 + 1) * px, (i % 8) * px:(i % 8 + 1) * px] = img * rim[..., None]
    for i in range(0 if kind == 'flame' else 64):
        at = 1 + (n - 2) * (i / 63) ** KINDS[kind]['power']
        img = photograph(f, frames[int(round(at))], px, kind != 'dust', grain)
        last = np.clip((63.5 - i) / 12, 0, 1)                      # the end thins out to nothing
        sheet[(i // 8) * px:(i // 8 + 1) * px, (i % 8) * px:(i % 8 + 1) * px] = np.maximum(img, 0) * rim[..., None] * last
    # the fire's strength squeezed into 0 .. 1; the shader opens it again: x / (1 - 0.9 x)
    rgb = sheet[..., :3]
    rgb = rgb / (1 + 0.9 * rgb.max(-1, keepdims=True))
    enc = np.where(rgb < 0.0031308, 12.92 * rgb, 1.055 * np.maximum(rgb, 1e-6) ** (1 / 2.4) - 0.055)
    img = np.dstack([enc[..., ::-1], sheet[..., 3:]])
    cv2.imwrite(out, (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8))
    print('photographed %.0f s' % (time.time() - t))


if __name__ == '__main__':
    main()
