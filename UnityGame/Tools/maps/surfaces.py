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
    Pakhsa=(1024, 4.0, 0.42, (0.675, 0.595, 0.485), 0.35),
    MudBrick=(1024, 2.0, 0.4, (0.615, 0.510, 0.390), 0.3),
    RiverStone=(1024, 3.0, 0.52, None, 0.15),
    Dust=(1024, 3.0, 0.22, (0.655, 0.580, 0.475), 1.0),
    Weeds=(1024, 2.5, 0.32, None, 1.0),
    MudRoof=(1024, 4.0, 0.16, (0.650, 0.560, 0.440), 1.0),
    WarPlaster=(1024, 3.5, 0.3, None, 0.25),
    WarConcrete=(1024, 4.0, 0.17, None, 1.0),
    Paving=(1024, 3.0, 0.26, None, 0.3),
    Bark=(512, 1.6, 0.45, None, 1.0),
    OldWood=(1024, 2.6, 0.26, None, 1.0),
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
