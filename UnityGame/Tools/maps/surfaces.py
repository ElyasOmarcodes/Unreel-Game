"""
The surfaces of the new maps from square pictures that tile already (made with Higgsfield for this game): evened out
so that a repeat does not show, brought to colours that belong together, with a relief (from a height picture
<name>_h.png where there is one, else from the picture's own dark cracks and hollows).
Writes <name>.jpg (colour), <name>_h.jpg (height) and <name>_n.jpg (normals).
Run: python3 -I surfaces.py <pictures> <out dir> [names...]
"""
import os, sys
import cv2
import numpy as np

SRC, OUT, ONLY = sys.argv[1], sys.argv[2], sys.argv[3:]
os.makedirs(OUT, exist_ok=True)
# name: size, metres it covers, mean slope of its relief, mean colour wanted (sRGB, None: as it is), relief from the colour (0..1)
S = dict(
    Kahgel=(1024, 3.0, 0.24, (0.665, 0.575, 0.455), 1.0),
    Pakhsa=(1024, 4.5, 0.27, (0.675, 0.595, 0.485), 0.35),
    MudBrick=(1024, 2.0, 0.4, (0.615, 0.510, 0.390), 0.3),
    RiverStone=(1024, 3.0, 0.52, None, 0.15),
    Dust=(1024, 3.0, 0.22, (0.655, 0.580, 0.475), 1.0),
    Weeds=(1024, 2.5, 0.32, None, 1.0),
    MudRoof=(1024, 4.0, 0.16, (0.650, 0.560, 0.440), 1.0),
    WarPlaster=(1024, 3.5, 0.3, None, 0.25),
    Plaster=(1024, 3.0, 0.15, (0.800, 0.775, 0.720), 1.0),
    WarConcrete=(1024, 4.0, 0.17, None, 1.0),
    Paving=(1024, 3.0, 0.26, (0.605, 0.560, 0.485), 0.3),
    Bark=(512, 1.6, 0.45, None, 1.0),
    OldWood=(1024, 2.6, 0.26, (0.415, 0.345, 0.275), 1.0),
    Hillside=(1024, 60.0, 0.42, (0.60, 0.515, 0.41), 1.0),
)


def blur(a, s):
    k = int(s * 3) | 1
    b = np.pad(a, ((k, k), (k, k)) + (((0, 0),) if a.ndim == 3 else ()), mode='wrap')
    return cv2.GaussianBlur(b, (0, 0), s)[k:-k, k:-k]


for name, (size, metres, slope, want, own) in S.items():
    if ONLY and name not in ONLY:
        continue
    a = cv2.imread(os.path.join(SRC, name + '.png'))[..., ::-1].astype(np.float32) / 255
    a = cv2.resize(a, (size, size), interpolation=cv2.INTER_AREA)
    lum = a @ np.array([0.299, 0.587, 0.114], np.float32)
    even = blur(lum, size / 9)
    a *= (even.mean() / even)[..., None] ** 0.75
    if want is not None:
        a = np.clip(a * (np.array(want) / a.mean((0, 1))), 0, 1)
    lum = a @ np.array([0.299, 0.587, 0.114], np.float32)
    # the picture's own relief: cracks and hollows are darker than what lies round them
    fine = np.zeros_like(lum)
    for s, w in ((1.2, 0.6), (4, 0.9), (14, 0.7)):
        d = lum - blur(lum, s * size / 1024)
        fine += np.tanh(d / (d.std() * 2.2 + 1e-6)) * w
    fine = (fine - fine.min()) / (fine.max() - fine.min())
    hp = os.path.join(SRC, name + '_h.png')
    if os.path.exists(hp):
        h = cv2.imread(hp, 0).astype(np.float32) / 255
        h = cv2.resize(h, (size, size), interpolation=cv2.INTER_AREA)
        lo, hi = np.percentile(h, [1, 99])
        h = np.clip((h - lo) / (hi - lo), 0, 1)
        h = h * (1 - own * 0.4) + fine * own * 0.4
    else:
        h = fine
    lo, hi = np.percentile(h, [0.5, 99.5])
    h = np.clip((h - lo) / (hi - lo), 0, 1)
    hs = blur(h, 0.9) * 0.55 + blur(h, 2.5) * 0.45
    gx = np.roll(hs, -1, 1) - np.roll(hs, 1, 1)
    gy = np.roll(hs, -1, 0) - np.roll(hs, 1, 0)
    g = np.hypot(gx, gy)
    gx, gy, g = (v * slope / g.mean() for v in (gx, gy, g))
    k = np.minimum(1, 1.3 / np.maximum(g, 1e-6))         # no steeper than a phone's normal map can show
    n = np.dstack([-gx * k, gy * k, np.ones_like(gx)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    q = [cv2.IMWRITE_JPEG_QUALITY, 92]
    cv2.imwrite(os.path.join(OUT, name + '.jpg'), (a[..., ::-1] * 255 + .5).clip(0, 255).astype(np.uint8), q)
    cv2.imwrite(os.path.join(OUT, name + '_h.jpg'), cv2.resize((h * 255).astype(np.uint8), (512, 512), interpolation=cv2.INTER_AREA), q)
    cv2.imwrite(os.path.join(OUT, name + '_n.jpg'), ((n[..., ::-1] * 0.5 + 0.5) * 255 + .5).astype(np.uint8), q)
    print(name, 'mean', a.mean((0, 1)).round(3), 'slope', g.mean().round(3))

# pictures of single things, laid whole on a door leaf or a carpet
if not ONLY or 'Door' in ONLY:
    a = cv2.imread(os.path.join(SRC, 'Door.png'))
    h = cv2.imread(os.path.join(SRC, 'Door_h.png'), 0)
    a = cv2.resize(a, (512, 1024), interpolation=cv2.INTER_AREA)
    h = cv2.GaussianBlur(cv2.resize(h, (512, 1024), interpolation=cv2.INTER_AREA).astype(np.float32) / 255, (0, 0), 1.0)
    gx, gy = cv2.Sobel(h, cv2.CV_32F, 1, 0), cv2.Sobel(h, cv2.CV_32F, 0, 1)
    k = 0.30 / np.hypot(gx, gy).mean()
    n = np.dstack([-gx * k, gy * k, np.ones_like(gx)])
    n[..., :2] = np.clip(n[..., :2], -1.2, 1.2)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    cv2.imwrite(os.path.join(OUT, 'Door.jpg'), a, [cv2.IMWRITE_JPEG_QUALITY, 92])
    cv2.imwrite(os.path.join(OUT, 'Door_n.jpg'), ((n[..., ::-1] * 0.5 + 0.5) * 255 + .5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
    c = cv2.imread(os.path.join(SRC, 'Carpet.png'))
    c = c[int(c.shape[0] * .02):int(c.shape[0] * .985), int(c.shape[1] * .03):int(c.shape[1] * .97)]
    cv2.imwrite(os.path.join(OUT, 'Carpet.jpg'), cv2.resize(c, (1024, 512), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 90])

# everything that grows, on one sheet with holes: branches of mulberry, poplar and almond, grass and shrubs, wheat
if not ONLY or 'Leaves' in ONLY:
    def cut_out(name, box=None):
        im = cv2.imread(os.path.join(SRC, name + '.png'), cv2.IMREAD_UNCHANGED)
        if box:
            im = im[box[1]:box[3], box[0]:box[2]]
        a = im[..., 3]
        ys, xs = np.where(a > 40)
        return im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    sheet = np.zeros((2048, 2048, 4), np.float32)

    def put(im, x, y, w, h, m=6):
        q = cv2.resize(im.astype(np.float32) / 255 * np.dstack([im[..., 3:].astype(np.float32) / 255] * 3 + [np.ones(im.shape[:2])]), (w - 2 * m, h - 2 * m), interpolation=cv2.INTER_AREA)
        q[..., :3] /= np.maximum(q[..., 3:], 1e-3)
        sheet[y + m:y + h - m, x + m:x + w - m] = q
    put(cut_out('LeafMulberry'), 0, 0, 1024, 1024)
    put(cut_out('LeafPoplar'), 1024, 0, 1024, 1024)
    put(cut_out('LeafAlmond'), 0, 1024, 1024, 1024)
    for i in range(4):
        x, y = (i % 2) * 512, (i // 2) * 512
        put(cut_out('Tufts', (x, y, x + 512, y + 512)), 1024 + x, 1024 + (i // 2) * 340, 512, 340)
    put(cut_out('Wheat'), 1024, 1024 + 680, 1024, 344, 2)
    # what grows on the ground is dry country grass: never a brighter green than the trees over it
    g = sheet[1024:1024 + 680, 1024:, :3]
    grey = (g @ np.array([0.114, 0.587, 0.299], np.float32))[..., None]
    sheet[1024:1024 + 680, 1024:, :3] = (g * 0.62 + grey * 0.38 * np.array([0.86, 0.98, 1.03], np.float32)) * 0.86
    c, a = sheet[..., :3], sheet[..., 3]
    # dust on the leaves: less green, a little warmer and lighter; the colour runs on under the holes (no dark rims)
    solid = a > 0.35
    lum = c @ np.array([0.114, 0.587, 0.299], np.float32)
    c = c * 0.70 + lum[..., None] * 0.30 * np.array([0.80, 0.98, 1.06], np.float32)
    c = c * 0.94 + np.array([0.33, 0.45, 0.52], np.float32) * 0.09
    w = solid.astype(np.float32)
    fill, ww = c * w[..., None], w.copy()
    acc, aw = np.zeros_like(fill), np.zeros_like(ww)
    for s in (2, 6, 18, 50):
        f, k = cv2.GaussianBlur(fill, (0, 0), s), cv2.GaussianBlur(ww, (0, 0), s)
        need = (aw < 1e-3) & (k > 2e-3)
        acc[need], aw[need] = (f[need] / k[need][:, None]), 1
    c = np.where(solid[..., None], c, np.where(aw[..., None] > 0, acc, (0.2, 0.33, 0.33)))
    cv2.imwrite(os.path.join(OUT, 'Leaves.jpg'), (c * 255).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])
    cv2.imwrite(os.path.join(OUT, 'Leaves_a.jpg'), (a * 255).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])
    print('Leaves', os.path.getsize(os.path.join(OUT, 'Leaves.jpg')))


if not ONLY or 'Cloth' in ONLY:
    rng = np.random.default_rng(12)
    q = [cv2.IMWRITE_JPEG_QUALITY, 92]
    yy, xx = np.mgrid[0:256, 0:256]
    weave = 0.93 + 0.07 * np.sin(xx * np.pi / 2) * np.sin(yy * np.pi / 2)

    def tone(c):
        return np.array(c, np.float32)
    madder, indigo, green, gold, white, black, teal, rose = tone((.52, .10, .08)), tone((.10, .15, .34)), tone((.10, .28, .18)), tone((.72, .50, .16)), tone((.80, .76, .68)), tone((.09, .08, .09)), tone((.10, .38, .40)), tone((.66, .26, .32))
    cells = []

    def stripes(cs, ws, axis):
        t = xx if axis == 0 else yy
        edge = np.cumsum(ws) / sum(ws) * 256
        out = np.zeros((256, 256, 3), np.float32)
        lo = 0
        for c, e in zip(cs, edge):
            out[(t >= lo) & (t < e + 1)] = c
            lo = e
        return out
    for i in range(16):
        base = [madder, indigo, green, white, teal, black, rose, gold][i % 8]
        other = [gold, white, gold, indigo, white, madder, white, madder][i % 8]
        a = np.ones((256, 256, 3), np.float32) * base
        if i % 4 == 0:
            a = stripes([base, other, base, white * 0.9, base, other, base], [6, 1, 3, 1, 3, 1, 6], 0)
        elif i % 4 == 1:
            m = (np.abs((xx + yy) % 32 - 16) + np.abs((xx - yy) % 32 - 16)) < 9
            a[m] = other
            a[(yy < 26) | (yy > 230)] = other * 0.8
        elif i % 4 == 2:
            m = ((xx % 42 - 21) ** 2 + (yy % 42 - 21) ** 2) < 40
            a[m] = other
        fold = 0.90 + 0.10 * np.sin(xx / 256 * 2 * np.pi * rng.integers(2, 5) + rng.uniform(0, 6))
        cells.append(a * (weave * fold)[..., None] * rng.uniform(0.85, 1.05) + 0.03)
    sheet = np.vstack([np.hstack(cells[r * 4:r * 4 + 4]) for r in range(4)])
    sheet *= (1 + 0.05 * cv2.resize(rng.standard_normal((64, 64)).astype(np.float32), (1024, 1024), interpolation=cv2.INTER_CUBIC))[..., None]
    cv2.imwrite(os.path.join(OUT, 'Cloth.jpg'), cv2.resize((sheet[..., ::-1] * 255).clip(0, 255).astype(np.uint8), (512, 512), interpolation=cv2.INTER_AREA), q)
    # a tent cloth patched and bleached
    aw = stripes([white * .92, madder * 1.1, white * .92, madder * 1.1, white * .92, madder * 1.1, white * .92, madder * 1.1], [1] * 8, 0)
    dirt = cv2.resize(rng.random((9, 9)).astype(np.float32), (256, 256), interpolation=cv2.INTER_CUBIC)
    aw = aw * (weave * (0.72 + 0.3 * dirt))[..., None] * 0.9 + np.array((.55, .47, .36), np.float32) * 0.14
    cv2.imwrite(os.path.join(OUT, 'Awning.jpg'), (aw[..., ::-1] * 255).clip(0, 255).astype(np.uint8), q)
    # painted doors: the paint gone from the edges of the carving
    d = cv2.imread(os.path.join(OUT, 'Door.jpg')).astype(np.float32) / 255
    lum = d.mean(2)
    r = lum - cv2.GaussianBlur(lum, (0, 0), 14)
    wear = np.clip((r / r.std()) * 0.28 + 0.12 + 0.35 * cv2.resize(rng.random((24, 12)).astype(np.float32), (512, 1024), interpolation=cv2.INTER_CUBIC) - 0.2, 0, 1)
    for n, c in (('DoorBlue', (0.62, 0.50, 0.20)), ('DoorGreen', (0.34, 0.45, 0.17))):
        p = np.array(c, np.float32) * (0.55 + 1.2 * lum)[..., None]
        cv2.imwrite(os.path.join(OUT, n + '.jpg'), ((p * (1 - wear[..., None]) + d * wear[..., None]) * 255).clip(0, 255).astype(np.uint8), q)
        cv2.imwrite(os.path.join(OUT, n + '_n.jpg'), cv2.imread(os.path.join(OUT, 'Door_n.jpg')), q)
    n = cv2.resize(rng.random((40, 40)).astype(np.float32), (256, 256), interpolation=cv2.INTER_CUBIC)
    sn = np.dstack([0.93 + 0.05 * n, 0.90 + 0.06 * n, 0.88 + 0.07 * n])
    cv2.imwrite(os.path.join(OUT, 'Snow.jpg'), (sn * 255).clip(0, 255).astype(np.uint8), q)
    cv2.imwrite(os.path.join(OUT, 'Snow_n.jpg'), np.full((16, 16, 3), (255, 128, 128), np.uint8), q)
