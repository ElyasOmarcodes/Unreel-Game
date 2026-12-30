"""
Things people leave about, for all the new maps: scanned models of Poly Haven (CC0) made light enough for a phone,
all their pictures on two shared sheets (colour and relief), and a few made here (rope bed, cart, sacks, logs).
Writes Props.bytes, Props.jpg and Props_n.jpg. Run: python3 props.py <download dir> <out dir>
"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
import bpy
from mapfile import MapFile

DL, OUT = sys.argv[1], sys.argv[2]
# name in the maps: Poly Haven id, triangles near, height (or longest side with 'L') in metres or None (as scanned), cell on the sheet (px)
THINGS = dict(
    pot_a=('antique_ceramic_vase_01', 420, .55, 256), pot_c=('planter_pot_clay', 300, .38, 256), jug=('jug_01', 420, .34, 256),
    basket=('wicker_basket_02', 700, .40, 256), crate=('wooden_crate_01', 420, None, 256), crate_b=('wooden_crate_02', 420, None, 256),
    bucket=('wooden_bucket_01', 380, .33, 256), jerrycan=('metal_jerrycan', 420, .47, 256), barrel=('Barrel_01', 420, .88, 256), wood_barrel=('wine_barrel_01', 420, .85, 256),
    brass=('brass_pot_01', 380, .30, 128), car=('covered_car', 3000, None, 512), tyre=('old_tyre', 420, None, 256), ladder=('wooden_ladder', 420, None, 128),
    boulder_a=('namaqualand_boulder_02', 420, None, 256), boulder_b=('namaqualand_boulder_03', 420, None, 256), boulder_c=('namaqualand_boulder_05', 420, None, 256), rock=('rock_07', 260, None, 256),
    military=('old_military_crate', 500, None, 256), trunk=('dead_tree_trunk', 900, None, 256),
    barrier=('concrete_road_barrier', 400, None, 256), table=('small_wooden_table_01', 350, None, 128),
    can=('oil_tin', 200, .28, 128), stove=('barrel_stove', 700, None, 256),
)
SHEET = 2048


def fetch(pid):
    d = os.path.join(DL, pid)
    os.makedirs(d, exist_ok=True)
    j = os.path.join(d, 'files.json')
    if not os.path.exists(j):
        subprocess.run(['curl', '-sfL', '-o', j, f'https://api.polyhaven.com/files/{pid}'], check=True)
    g = json.load(open(j))['gltf']['1k']['gltf']
    want = [(g['url'], f'{pid}.gltf')] + [(v['url'], k) for k, v in g['include'].items()]
    for url, name in want:
        p = os.path.normpath(os.path.join(d, name))
        if not p.startswith(d):
            continue
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if not os.path.exists(p):
            subprocess.run(['curl', '-sfL', '-o', p, url], check=True)
    return os.path.join(d, f'{pid}.gltf')


with ThreadPoolExecutor(8) as ex:
    files = dict(zip(THINGS, ex.map(lambda k: fetch(THINGS[k][0]), THINGS)))

sheet = np.full((SHEET, SHEET, 3), 128, np.uint8)
relief = np.zeros((SHEET, SHEET, 3), np.uint8)
relief[:] = (255, 128, 128)
used = np.zeros((SHEET // 128, SHEET // 128), bool)


def cell(px):
    k = px // 128
    for y in range(0, used.shape[0] - k + 1, k):
        for x in range(0, used.shape[1] - k + 1, k):
            if not used[y:y + k, x:x + k].any():
                used[y:y + k, x:x + k] = True
                return x * 128, y * 128
    raise SystemExit('the sheet is full')


def picture(mat, kind):
    """The image behind a material's colour or normal input."""
    b = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    s = b.inputs['Base Color' if kind == 'c' else 'Normal']
    seen = 0
    while s.is_linked and seen < 8:
        n = s.links[0].from_node
        if n.type == 'TEX_IMAGE':
            return n.image
        s = next((i for i in n.inputs if i.is_linked), None)
        if s is None:
            return None
        seen += 1
    return None


mf = MapFile()
report = []
for name, (pid, tris, tall, px) in sorted(THINGS.items(), key=lambda t: -t[1][3]):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=files[name])
    obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    # some scans hold several of a kind side by side: the first is taken
    for o in bpy.context.scene.objects:
        o.select_set(o in obs)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    me = ob.data
    me.calc_loop_triangles()
    have = len(me.loop_triangles)
    mats = [m for m in me.materials if m]
    # each material's picture gets its place on the sheet
    main = mats[:4] if px >= 256 else mats[:1]
    places = {}
    for i, m in enumerate(mats):
        img = picture(m, 'c')
        if img is None or m.name in places:
            continue
        s = px if i == 0 else max(128, px // 2)
        x, y = cell(s)
        w, h = img.size
        a = (np.array(img.pixels[:], np.float32).reshape(h, w, -1)[::-1, :, :3] * 255).astype(np.uint8)
        a = cv2.resize(a, (s, s), interpolation=cv2.INTER_AREA)
        sheet[y:y + s, x:x + s] = a[..., ::-1]
        nimg = picture(m, 'n')
        if nimg is not None:
            w, h = nimg.size
            q = (np.array(nimg.pixels[:], np.float32).reshape(h, w, -1)[::-1, :, :3] * 255).astype(np.uint8)
            relief[y:y + s, x:x + s] = cv2.resize(q, (s, s), interpolation=cv2.INTER_AREA)[..., ::-1]
        places[m.name] = (x, y, s)
    out = []
    for lod, share in ((0, 1.0), (1, 0.22)):
        o2 = ob.copy()
        o2.data = ob.data.copy()
        bpy.context.scene.collection.objects.link(o2)
        want = max(24, int(tris * share))
        if have > want:
            md = o2.modifiers.new('d', 'DECIMATE')
            md.ratio = want / have
            md.use_collapse_triangulate = True
        dg = bpy.context.evaluated_depsgraph_get()
        ev = o2.evaluated_get(dg)
        m2 = ev.to_mesh()
        m2.calc_loop_triangles()
        n = len(m2.loops)
        co = np.zeros(len(m2.vertices) * 3, np.float32)
        m2.vertices.foreach_get('co', co)
        vi = np.zeros(n, np.int32)
        m2.loops.foreach_get('vertex_index', vi)
        no = np.array([c.vector for c in m2.corner_normals], np.float32)
        uv = np.zeros(n * 2, np.float32)
        m2.uv_layers[0].data.foreach_get('uv', uv)
        uv = uv.reshape(-1, 2)
        lt = np.array([t.loops for t in m2.loop_triangles], np.int64)
        mi = np.array([t.material_index for t in m2.loop_triangles], np.int64)
        p = co.reshape(-1, 3)[vi][:, [0, 2, 1]]
        nn = no[:, [0, 2, 1]]
        uv2 = np.zeros_like(uv)
        for k, m in enumerate(me.materials):
            q = np.unique(lt[mi == k])
            if not len(q):
                continue
            pl = places.get(m.name if m else '', None) or next(iter(places.values()))
            x, y, s = pl
            u = uv[q]
            if u.min() < -0.02 or u.max() > 1.02:
                u = u - np.floor(u)
            u = np.clip(u, 0.004, 0.996)
            uv2[q] = np.stack([(x + u[:, 0] * s) / SHEET, 1 - (y + (1 - u[:, 1]) * s) / SHEET], 1)
        out.append(dict(p=p, n=nn, uv=uv2, c=None, f=lt[:, ::-1]))
        ev.to_mesh_clear()
    a = out[0]['p']
    lo, hi = a.min(0), a.max(0)
    k = tall / (hi[1] - lo[1]) if tall else 1.0
    mid = np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2], np.float32)
    for lod, m in enumerate(out):
        m['p'] = (m['p'] - mid) * k
        # points at the same place with the same normal and picture place are one
        key = np.round(np.concatenate([m['p'] * 2000, m['n'] * 30, m['uv'] * 8000], 1)).astype(np.int64)
        _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
        m = dict(p=m['p'][first], n=m['n'][first], uv=m['uv'][first], c=None, f=back.ravel()[m['f']])
        out[lod] = m
        mf.mesh(name, m, 'Props', lod=lod, group=name, collide=lod == 0, model=name)
    size = (hi - lo) * k
    mf.info['models'].append(dict(name=name, size=[round(float(v), 3) for v in size]))
    report.append(f"{name} {have}->{len(out[0]['f'])}/{len(out[1]['f'])} size {size.round(2)}")
print('\n'.join(report))
cv2.imwrite(os.path.join(OUT, 'textures', 'Props.jpg'), sheet, [cv2.IMWRITE_JPEG_QUALITY, 92])
cv2.imwrite(os.path.join(OUT, 'textures', 'Props_n.jpg'), relief, [cv2.IMWRITE_JPEG_QUALITY, 92])

# ---------------------------------------------------------------- made here
HERE = os.path.join(OUT, 'textures')
rng = np.random.default_rng(4)


def patch(px, img, n=None):
    x, y = cell(px)
    sheet[y:y + px, x:x + px] = cv2.resize(img, (px, px), interpolation=cv2.INTER_AREA)
    if n is not None:
        relief[y:y + px, x:x + px] = cv2.resize(n, (px, px), interpolation=cv2.INTER_AREA)
    return x, y, px


def bump(h, k):
    gx, gy = np.roll(h, -1, 1) - np.roll(h, 1, 1), np.roll(h, -1, 0) - np.roll(h, 1, 0)
    n = np.dstack([-gx * k, gy * k, np.ones_like(gx)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return ((n[..., ::-1] * .5 + .5) * 255).astype(np.uint8)


wood = patch(256, cv2.imread(os.path.join(HERE, 'OldWood.jpg'))[:640, :640], cv2.imread(os.path.join(HERE, 'OldWood_n.jpg'))[:640, :640])
barkp = patch(256, cv2.imread(os.path.join(HERE, 'Bark.jpg')), cv2.imread(os.path.join(HERE, 'Bark_n.jpg')))
k = cv2.imread(os.path.join(HERE, 'Kahgel.jpg')).astype(np.float32)
clay = patch(256, (k * np.array([0.62, 0.78, 1.10])).clip(0, 255).astype(np.uint8), cv2.imread(os.path.join(HERE, 'Kahgel_n.jpg')))
yy, xx = np.mgrid[0:512, 0:512]
# sacking: over and under
w = (np.sin(xx * np.pi / 4) * np.sin(yy * np.pi / 4)) * 0.5 + 0.5
spot = cv2.GaussianBlur(rng.random((512, 512)).astype(np.float32), (0, 0), 30)
spot = (spot - spot.mean()) / spot.std()
jute = patch(256, (np.array([92, 128, 158]) * (0.72 + 0.32 * w + 0.08 * spot)[..., None]).clip(0, 255).astype(np.uint8), bump(w.astype(np.float32), 0.6))
# the net of ropes of a charpoy, with its dark gaps
u, v = (xx + yy) % 64, (xx - yy) % 64
r = np.maximum(np.abs(u - 32) < 23, np.abs(v - 32) < 23).astype(np.float32)
r = cv2.GaussianBlur(r, (0, 0), 1.2)
tw = 0.85 + 0.15 * np.sin((xx * 1.0 + yy * 0.3) * 0.9)
rope = patch(256, (np.array([120, 160, 186]) * (r * tw * (1 + 0.06 * spot))[..., None] + np.array([18, 24, 30]) * (1 - r)[..., None]).clip(0, 255).astype(np.uint8), bump(r, 1.2))


class Thing:
    def __init__(self):
        self.p, self.n, self.uv, self.f = [], [], [], []

    def _uv(self, pl, a, b):
        x, y, s = pl
        return (x + 3 + (a % 1.0) * (s - 6)) / SHEET, 1 - (y + 3 + (1 - b % 1.0) * (s - 6)) / SHEET

    def quad(self, q, pl, uv, n=None):
        q = [np.array(v, float) for v in q]
        c = np.cross(q[1] - q[0], q[2] - q[0])
        c /= np.linalg.norm(c)
        n = -c if n is None else np.array(n, float)
        b = len(self.p)
        self.p += q
        self.n += [n] * 4
        self.uv += [self._uv(pl, *t) for t in uv]
        self.f += [(b, b + 1, b + 2), (b, b + 2, b + 3)] if c @ n > 0 else [(b, b + 2, b + 1), (b, b + 3, b + 2)]

    def box(self, c, s, pl, yaw=0, tilt=0):
        from kit import box_mesh, turn, _rx
        b = box_mesh(s)
        R = turn(yaw) @ _rx(tilt)
        k = len(self.p)
        self.p += list((R @ b['p'].T).T + np.array(c, float))
        self.n += list((R @ b['n'].T).T)
        o = rng.uniform(0.05, 0.4, 2)
        long = max(s)
        self.uv += [self._uv(pl, min(0.98, max(0.01, o[0] * 0.3 + (t[0] + long / 2) / max(1.7, long) * 0.65)), o[1] + (t[1] % 0.37) * 0.5) for t in b['uv']]
        self.f += [tuple(np.array(t) + k) for t in b['f']]

    def lathe(self, prof, pl, seg=14, c=(0, 0, 0), sq=1.0, turns=1):
        b, prof = len(self.p), np.array(prof, float)
        d = np.gradient(prof, axis=0)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
        for i, (r, y) in enumerate(prof):
            for j in range(seg + 1):
                a = 2 * np.pi * j / seg
                self.p.append(np.array([np.sin(a) * r, y, np.cos(a) * r * sq]) + c)
                n = np.array([np.sin(a) * d[i][1], -d[i][0], np.cos(a) * d[i][1]])
                self.n.append(n / max(np.linalg.norm(n), 1e-6))
                self.uv.append(self._uv(pl, 0.01 + 0.98 * j / seg, 0.01 + 0.98 * L[i] / L[-1]))
        for i in range(len(prof) - 1):
            for j in range(seg):
                q, t = b + i * (seg + 1) + j, b + (i + 1) * (seg + 1) + j
                self.f += [(q, q + 1, t), (q + 1, t + 1, t)]

    def out(self):
        m = dict(p=np.array(self.p, np.float32), n=np.array(self.n, np.float32), uv=np.array(self.uv, np.float32), c=None, f=np.array(self.f, np.int64))
        t = m['p'][m['f']]
        c = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        bad = (c * m['n'][m['f']].mean(1)).sum(1) < 0
        m['f'][bad] = m['f'][bad][:, ::-1]
        return m


def give(name, t, far=None):
    m = t.out()
    mf.mesh(name, m, 'Props', lod=0, group=name, model=name)
    mf.mesh(name, (far or t).out(), 'Props', lod=1, group=name, collide=False, model=name)
    s = m['p'].max(0) - m['p'].min(0)
    mf.info['models'].append(dict(name=name, size=[round(float(v), 3) for v in s]))
    print(name, len(m['f']), s.round(2))


# the rope bed
t = Thing()
for x in (-0.42, 0.42):
    for z in (-0.92, 0.92):
        t.lathe([(0.03, 0), (0.045, 0.06), (0.032, 0.16), (0.05, 0.30), (0.045, 0.52), (0.0, 0.54)], wood, 6, (x, 0, z))
for x in (-0.42, 0.42):
    t.box((x, 0.42, 0), (0.07, 0.07, 1.8), wood)
for z in (-0.92, 0.92):
    t.box((0, 0.42, z), (0.8, 0.07, 0.07), wood)
for i in range(2):
    z0, z1 = -0.9 + 0.9 * i, 0.9 * i
    y0, y1 = (0.43, 0.39) if i == 0 else (0.39, 0.43)
    t.quad([(-0.4, y0, z0), (0.4, y0, z0), (0.4, y1, z1), (-0.4, y1, z1)], rope, [(0.01, 0.01), (0.98, 0.01), (0.98, 0.98), (0.01, 0.98)], (0, 1, 0))
    t.quad([(-0.4, y0 - .01, z0), (0.4, y0 - .01, z0), (0.4, y1 - .01, z1), (-0.4, y1 - .01, z1)], rope, [(0.01, 0.01), (0.98, 0.01), (0.98, 0.98), (0.01, 0.98)], (0, -1, 0))
give('charpoy', t)
# a full sack leaning on nothing
for name, h, r in (('sack', 0.72, 0.27), ('sack_b', 0.5, 0.30)):
    t = Thing()
    t.lathe([(0.0, 0.0), (r * 0.85, 0.02), (r * 1.05, h * 0.2), (r, h * 0.55), (r * 0.72, h * 0.8), (r * 0.30, h * 0.90), (r * 0.42, h), (0.0, h * 0.97)], jute, 12, sq=0.78)
    give(name, t)
# clay water jars
for name, prof in (('pot_b', [(0.0, 0), (0.11, 0.0), (0.20, 0.10), (0.235, 0.22), (0.20, 0.34), (0.10, 0.43), (0.075, 0.48), (0.105, 0.53), (0.085, 0.53), (0.055, 0.47)]),
                   ('pot_d', [(0.0, 0), (0.14, 0.0), (0.30, 0.18), (0.36, 0.42), (0.32, 0.64), (0.20, 0.78), (0.23, 0.84), (0.19, 0.84), (0.16, 0.76)])):
    t = Thing()
    t.lathe(prof, clay, 14)
    give(name, t)
# crates of fruit, heaps of melons: balls on the sheet's own colours
def ball_patch(c0, c1):
    a = np.zeros((128, 128, 3), np.float32)
    t = np.linspace(0, 1, 128)[:, None, None]
    a[:] = np.array(c0) * (1 - t) + np.array(c1) * t
    a *= 1 + 0.10 * cv2.resize(rng.standard_normal((32, 32)).astype(np.float32), (128, 128), interpolation=cv2.INTER_CUBIC)[..., None]
    return patch(128, a.clip(0, 255).astype(np.uint8))


reds, oranges, greens = ball_patch((40, 50, 190), (30, 90, 200)), ball_patch((20, 130, 235), (40, 160, 235)), ball_patch((70, 165, 190), (60, 130, 150))


def heap_of(t, pl, r, w, d, y, n, squash=1.0):
    pos = []
    for lay in range(3):
        for i in range(n):
            x, z = rng.uniform(-w / 2 + r + lay * r, w / 2 - r - lay * r), rng.uniform(-d / 2 + r + lay * r, d / 2 - r - lay * r)
            if all((x - a) ** 2 + (z - b) ** 2 + (lay - c) ** 2 * r * r * 2.2 > (1.8 * r) ** 2 for a, b, c in pos):
                pos.append((x, z, lay))
                t.lathe([(0.0, -r * squash), (r * 0.8, -r * 0.6 * squash), (r, 0), (r * 0.75, r * 0.66 * squash), (0.0, r * squash)], pl, 6, (x, y + r + lay * r * 1.35, z))


for name, pl in (('fruit', reds), ('fruit_b', oranges)):
    t = Thing()
    for x, z, a, b in ((0, 0.19, 0.6, 0.025), (0, -0.19, 0.6, 0.025), (0.29, 0, 0.025, 0.36), (-0.29, 0, 0.025, 0.36)):
        t.box((x, 0.11, z), (a, 0.2, b), wood)
    t.box((0, 0.02, 0), (0.58, 0.03, 0.38), wood)
    heap_of(t, pl, 0.05, 0.56, 0.36, 0.09, 30)
    far = Thing()
    far.box((0, 0.10, 0), (0.6, 0.2, 0.4), wood)
    far.box((0, 0.22, 0), (0.5, 0.06, 0.3), pl)
    give(name, t, far)
t = Thing()
heap_of(t, greens, 0.13, 1.0, 0.8, 0.0, 16)
far = Thing()
far.lathe([(0.45, 0), (0.35, 0.25), (0.0, 0.4)], greens, 7)
give('melons', t, far)
# a log, a cart
t = Thing()
t.lathe([(0.0, -1.3), (0.10, -1.3), (0.105, 0), (0.09, 1.3), (0.0, 1.3)], barkp, 7)
m = t
m.p = [np.array([q[0], q[2] + 0.10, q[1]]) for q in m.p]
m.n = [np.array([q[0], q[2], q[1]]) for q in m.n]
give('log', m)
t = Thing()
for i in range(6):
    t.box((-0.5 + i * 0.2, 0.78, 0), (0.19, 0.04, 2.1), wood)
for x in (-0.52, 0.52):
    t.box((x, 0.70, 0.45), (0.09, 0.11, 3.4), wood)
    t.box((x * 1.12, 1.0, 0), (0.05, 0.12, 2.1), wood)
    for z in (-0.9, 0, 0.9):
        t.box((x * 1.08, 0.92, z), (0.06, 0.40, 0.06), wood)
t.box((0, 0.62, -0.1), (1.5, 0.09, 0.09), wood)
for x in (-0.72, 0.72):
    n = 14
    for i in range(n):
        a = 2 * np.pi * (i + 0.5) / n
        t.box((x, 0.62 + np.sin(a) * 0.57, -0.1 + np.cos(a) * 0.57), (0.08, 0.10, 0.27), wood, tilt=np.degrees(-a) + 90)
    for i in range(5):
        t.box((x, 0.62, -0.1), (0.05, 1.08, 0.05), wood, tilt=i * 36)
give('cart', t)
cv2.imwrite(os.path.join(OUT, 'textures', 'Props.jpg'), sheet, [cv2.IMWRITE_JPEG_QUALITY, 92])
cv2.imwrite(os.path.join(OUT, 'textures', 'Props_n.jpg'), relief, [cv2.IMWRITE_JPEG_QUALITY, 92])
mf.save(os.path.join(OUT, 'Props.bytes'))
print(os.path.getsize(os.path.join(OUT, 'Props.bytes')))
