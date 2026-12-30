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
    # the palace city of Al-Zahra
    Ashlar=(1024, 3.0, 0.30, (0.735, 0.620, 0.440), 0.45),
    RoofTiles=(1024, 2.6, 0.55, (0.640, 0.400, 0.300), 0.25),
    Stucco=(1024, 2.4, 0.55, (0.790, 0.725, 0.610), 0.10),
    Zellige=(512, 0.9, 0.10, None, 0.6),
    Marble=(1024, 3.0, 0.07, (0.800, 0.780, 0.735), 1.0),
    Meadow=(1024, 60.0, 0.30, (0.505, 0.480, 0.330), 1.0),
    Hedge=(512, 1.3, 0.55, (0.205, 0.285, 0.130), 1.0),
    # the houses of the Albaicin and the palaces: clean lime, red walls of rammed earth, carved plaster, floors, ceilings
    Lime=(512, 3.0, 0.07, (0.915, 0.905, 0.870), 1.0),
    Tapia=(1024, 4.8, 0.12, (0.770, 0.565, 0.435), 1.0),
    Pebbles=(512, 1.25, 0.30, (0.610, 0.590, 0.550), 0.5),
    Coffer=(512, 1.2, 0.34, (0.480, 0.335, 0.225), 0.6),
    Sebka=(512, 0.66, 0.42, (0.850, 0.795, 0.700), 0.8),
    Terracotta=(1024, 2.4, 0.16, (0.735, 0.445, 0.320), 0.8),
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
    if name == 'Meadow':                       # white rocks and paths would draw a net over the far hills
        to = np.where(lum > 0.44, 0.44 + (lum - 0.44) * 0.35, 0.44 + (lum - 0.44) * 0.8)
        a = np.clip(a * (to / np.maximum(lum, 1e-3))[..., None], 0, 1)
        lum = to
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


# the palace's doors and its silk carpets
for name, w, h, box, strong in (('DoorPalace', 512, 1024, (0.012, 0.0, 0.988, 0.992), 0.26), ('Silk', 1024, 512, (0.0, 0.0, 1.0, 1.0), 0.0)):
    if ONLY and name not in ONLY:
        continue
    a = cv2.imread(os.path.join(SRC, name + '.png'))
    H, W = a.shape[:2]
    a = cv2.resize(a[int(box[1] * H):int(box[3] * H), int(box[0] * W):int(box[2] * W)], (w, h), interpolation=cv2.INTER_AREA)
    cv2.imwrite(os.path.join(OUT, name + '.jpg'), a, [cv2.IMWRITE_JPEG_QUALITY, 92])
    if strong:
        g = cv2.GaussianBlur(cv2.cvtColor(a, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255, (0, 0), 1.1)
        gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)
        k = strong / np.hypot(gx, gy).mean()
        n = np.dstack([-gx * k, gy * k, np.ones_like(gx)])
        n[..., :2] = np.clip(n[..., :2], -1.0, 1.0)
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        cv2.imwrite(os.path.join(OUT, name + '_n.jpg'), ((n[..., ::-1] * 0.5 + 0.5) * 255 + .5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])


def cut_out(name, box=None):
    im = cv2.imread(os.path.join(SRC, name + '.png'), cv2.IMREAD_UNCHANGED)
    if box:
        im = im[box[1]:box[3], box[0]:box[2]]
    a = im[..., 3]
    ys, xs = np.where(a > 40)
    return im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def lay(sheet, im, x, y, w, h, m=6):
    q = cv2.resize(im.astype(np.float32) / 255 * np.dstack([im[..., 3:].astype(np.float32) / 255] * 3 + [np.ones(im.shape[:2])]), (w - 2 * m, h - 2 * m), interpolation=cv2.INTER_AREA)
    q[..., :3] /= np.maximum(q[..., 3:], 1e-3)
    sheet[y + m:y + h - m, x + m:x + w - m] = q


def sheet_out(name, sheet, grey, dust, cut=0.35):
    """Dust on the leaves: less green, a little warmer and lighter; the colour runs on under the holes (no dark rims)."""
    c, a = sheet[..., :3], sheet[..., 3]
    solid = a > cut
    lum = c @ np.array([0.114, 0.587, 0.299], np.float32)
    c = c * (1 - grey) + lum[..., None] * grey * np.array([0.80, 0.98, 1.06], np.float32)
    c = c * (1 - dust * 0.67) + np.array([0.33, 0.45, 0.52], np.float32) * dust
    w = solid.astype(np.float32)
    fill, ww = c * w[..., None], w.copy()
    acc, aw = np.zeros_like(fill), np.zeros_like(ww)
    for s in (2, 6, 18, 50):
        f, k = cv2.GaussianBlur(fill, (0, 0), s), cv2.GaussianBlur(ww, (0, 0), s)
        need = (aw < 1e-3) & (k > 2e-3)
        acc[need], aw[need] = (f[need] / k[need][:, None]), 1
    c = np.where(solid[..., None], c, np.where(aw[..., None] > 0, acc, (0.2, 0.33, 0.33)))
    cv2.imwrite(os.path.join(OUT, name + '.jpg'), (c * 255).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])
    cv2.imwrite(os.path.join(OUT, name + '_a.jpg'), (a * 255).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(name, os.path.getsize(os.path.join(OUT, name + '.jpg')))


# the garden of the palace: cypress, palm, orange, flowers
if not ONLY or 'Blooms' in ONLY:
    sheet = np.zeros((1024, 2048, 4), np.float32)
    lay(sheet, cut_out('LeafCypress'), 0, 0, 520, 1024)
    lay(sheet, cut_out('LeafPalm'), 520, 0, 376, 1024)
    lay(sheet, cut_out('LeafOrange'), 896, 0, 700, 680)
    for i, (x, y, w, h) in enumerate(((1596, 0, 452, 340), (1596, 340, 452, 340), (896, 680, 420, 344), (1316, 680, 420, 344))):
        lay(sheet, cut_out('Blooms', ((i % 2) * 512, (i // 2) * 512, (i % 2) * 512 + 512, (i // 2) * 512 + 512)), x, y, w, h)
    sheet_out('Blooms', sheet, 0.12, 0.04)

# everything that grows, on one sheet with holes: branches of mulberry, poplar and almond, grass and shrubs, wheat
if not ONLY or 'Leaves' in ONLY:
    sheet = np.zeros((2048, 2048, 4), np.float32)

    put = lambda im, *at: lay(sheet, im, *at)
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
    sheet_out('Leaves', sheet, 0.30, 0.09)
