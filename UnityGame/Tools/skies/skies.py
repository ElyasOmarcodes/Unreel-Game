"""
The skies of the maps from real photographed skies (Poly Haven "pure skies", CC0):
  <name>.jpg    the upper half (from 3 degrees under the horizon to the zenith), 4096 x 1024, already through the
                game's film curve (Shaders/UACore.cginc, UAFilmCurve), the sun's own glare kept
  skies.json    per sky: where the sun stands (azimuth, elevation in degrees, Unity's axes), the light of the sky on
                a level surface, and the sky as a small picture (32 x 16 upper half, linear) from which the game
                makes its ambient light and its reflections
Run: python3 -I skies.py <dir with the .hdr files> <out dir>
"""
import json, os, sys
import cv2
import numpy as np
os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
# name in the game: file, target light of the sky on a level surface (linear), saturation, exposure of the picture
SKIES = {
    'Cumulus': ('kloofendal_48d_partly_cloudy_puresky', 0.55, 0.92, 1.0),
    'Clear': ('kloofendal_43d_clear_puresky', 0.5, 0.9, 1.0),
    'Golden': ('kloppenheim_06_puresky', 0.30, 1.05, 1.05),
    'Moon': ('qwantani_moon_noon_puresky', 0.05, 0.75, 1.0),
}
EXPOSURE = 0.72          # the game's exposure (UA.Skies)


def film(x):             # the same curve as UAFilmCurve
    return np.clip(x * (2.51 * x + 0.03) / (x * (2.43 * x + 0.59) + 0.14), 0, 1)


def srgb(x):
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 1e-6), 1 / 2.4) - 0.055)


info = {}
for name, (file, level, sat, bright) in SKIES.items():
    img = cv2.imread(os.path.join(SRC, file + '.hdr'), cv2.IMREAD_UNCHANGED)[..., ::-1].astype(np.float32)
    H, W = img.shape[:2]
    lum = img @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    small = cv2.GaussianBlur(lum, (0, 0), 3)
    sy, sx = np.unravel_index(np.argmax(small[:H // 2]), (H // 2, W))
    elev = 90 - (sy + 0.5) / H * 180
    # u runs with the azimuth from +z over +x (Unity: atan2(x, z)); the picture's middle column is +z
    azim = ((sx + 0.5) / W - 0.5) * 360
    # the sky's own light on level ground, the sun's disc held down to its glare
    rows = np.arange(H // 2)
    th = (rows + 0.5) / H * np.pi
    cap = np.percentile(lum[:H // 2], 99.0) * 1.5
    k = np.minimum(1, cap / np.maximum(lum, 1e-6))[..., None]
    calm = img * k
    dw = (np.pi / H) * (2 * np.pi / W) * np.sin(th)[:, None]
    e = (calm[:H // 2] * (dw * np.cos(th)[:, None])[..., None]).sum((0, 1)) / np.pi
    scale = level / (e @ np.array([0.2126, 0.7152, 0.0722]))
    img, calm = img * scale, calm * scale

    def satur(a):
        l = (a @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
        return np.maximum(0, l + (a - l) * sat)
    img, calm = satur(img), satur(calm)
    if name == 'Cumulus':      # its blue leans to violet: a little towards cyan
        for a in (img, calm):
            blue = np.clip((a[..., 2] - a[..., 0]) / np.maximum(a[..., 2], 1e-6), 0, 1)[..., None]
            a *= 1 + blue * np.array([-0.16, 0.10, -0.05], np.float32)
    # the picture: from -3 degrees to the zenith
    v0, v1 = 0, int(H * (93 / 180))
    top = cv2.resize(img[v0:v1], (4096, 1024), interpolation=cv2.INTER_AREA)
    pic = srgb(film(top * EXPOSURE * bright))
    pic = np.clip(pic * 255 + np.random.default_rng(1).uniform(-0.5, 0.5, pic.shape), 0, 255).astype(np.uint8)
    cv2.imwrite(os.path.join(OUT, name + '.jpg'), pic[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 93])
    low = cv2.resize(calm[:H // 2], (32, 16), interpolation=cv2.INTER_AREA)
    hor = calm[int(H * 0.47):int(H * 0.495)].mean((0, 1))
    info[name] = dict(azimuth=round(float(azim), 2), elevation=round(float(elev), 2), level=level,
                      horizon=[round(float(x), 4) for x in hor], light=[round(float(x), 4) for x in low.ravel()])
    print(name, 'sun az %.1f el %.1f' % (azim, elev), 'horizon', np.round(hor, 3), 'zenith', np.round(low[0].mean(0), 3), 'max', low.max())
json.dump(info, open(os.path.join(OUT, 'skies.json'), 'w'))
