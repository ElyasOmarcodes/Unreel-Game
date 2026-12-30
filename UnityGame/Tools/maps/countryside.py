"""
Pictures of the country from above (made with Higgsfield) into tiles without a seam: laid over themselves half a picture
further, the border between the two running round the crowns and stones.  python3 -I countryside.py <pictures> country ../../Models/Maps/textures
"""
import os, sys
import cv2
import numpy as np

SRC, OUT = sys.argv[1], sys.argv[2]
GRAINS = dict(pines=('Crowns', 62.0), crag=('Cliff', 120.0), desert=('Slopes', 110.0))     # picture -> texture, metres


def wrap_blur(a, s):
    """(a wide blur, worked out on a small copy)"""
    n, m = a.shape[0], 128
    b = cv2.resize(a, (m, m), interpolation=cv2.INTER_AREA)
    k = m // 2
    b = cv2.GaussianBlur(cv2.copyMakeBorder(b, k, k, k, k, cv2.BORDER_WRAP), (0, 0), s * m / n)
    e = cv2.resize(b, (n * 2, n * 2), interpolation=cv2.INTER_CUBIC)
    return e[n // 2:n // 2 + n, n // 2:n // 2 + n]


def join(a, axis):
    n = a.shape[0]
    b = np.roll(a, n // 2, axis)
    t = np.abs((np.arange(n) + .5) / n * 2 - 1)                      # 1 at the borders
    t = t[:, None] if axis == 0 else t[None, :]
    lum = lambda q: cv2.GaussianBlur(q.mean(2), (0, 0), n / 200)
    # the border goes where the two pictures are alike
    d = np.abs(lum(a) - lum(b))
    rng = np.random.default_rng(3)
    wav = cv2.GaussianBlur(rng.normal(0, 1, (n, n)).astype(np.float32), (0, 0), n / 40)
    wav /= wav.std()
    w = 1 / (1 + np.exp(-((.62 - t) * 2 + .10 * wav + 1.2 * (lum(a) - lum(b))) * 34))
    return a * w[..., None] + b * (1 - w[..., None])


for f in sorted(os.listdir(SRC)):
    a = cv2.imread(os.path.join(SRC, f)).astype(np.float32) / 255
    a = cv2.resize(a, (1536, 1536), interpolation=cv2.INTER_AREA)
    if not f.startswith('olives'):
        a = join(join(a, 0), 1)
    else:                                                             # the rows go on: cut to whole rows
        c = int(round(1536 * 11 / 12.02))
        a = cv2.resize(a[8:8 + c, 40:40 + c], (1536, 1536), interpolation=cv2.INTER_AREA)
    even = wrap_blur(a, 1536 / 7)
    a = a / even * (even.mean((0, 1)) * .75 + even * .25)              # light and dark ends evened out
    a = cv2.resize(np.clip(a, 0, 1), (1024, 1024), interpolation=cv2.INTER_AREA)
    if f.startswith('maquis'):                                        # its white stones would look like snow from afar
        lum = a.mean(2)
        bare = np.clip((lum - .40) * 6 + (.20 - (a.max(2) - a.min(2))) * 5, 0, 1)
        bare = cv2.GaussianBlur(cv2.dilate(bare, np.ones((5, 5))), (0, 0), 3)[..., None]
        green = wrap_blur(a * (1 - bare), 40) / np.maximum(wrap_blur(np.repeat(1 - bare, 3, 2), 40), .05)
        a = a * (1 - bare) + green * (lum / np.maximum(wrap_blur(np.repeat(lum[..., None], 3, 2), 6)[..., 0], .05))[..., None].clip(.6, 1.4) * bare
    if f[:-4] in GRAINS and len(sys.argv) > 3:                         # what the great picture is too coarse for: crowns and cracks close up
        lum = (a ** 2.2) @ np.array([.11, .59, .30], np.float32)
        g = lum / np.repeat(wrap_blur(np.repeat(lum[..., None], 3, 2), 1024 * 2.2 / GRAINS[f[:-4]][1])[..., :1], 1, 2)[..., 0]
        g = np.clip(.5 + .5 * np.tanh((np.log(np.maximum(g, .02))) * .85), 0, 1)
        cv2.imwrite(os.path.join(sys.argv[3], GRAINS[f[:-4]][0] + '.jpg'), (g * 255 + .5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 88])
    cv2.imwrite(os.path.join(OUT, f[:-4] + '.jpg'), (a * 255 + .5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])
