"""
One building by itself, to look at while it is made. Run:
python3 show.py <module> <function> <out.jpg> "<args as python>" [--size=w,d] [--eye=x,y,z --to=x,y,z]...  [--px=960x540] [--samples=8]
"""
import importlib, os, sys
import numpy as np
import cv2
import look
import land as L
from crisp import Block
from kit import MATERIALS

pos = [a for a in sys.argv[1:] if not a.startswith('--')]
opt = [a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--')]
one = dict(opt)
mod, fn, out = pos[:3]
args = eval('dict(' + (pos[3] if len(pos) > 3 else '') + ')')
size = tuple(float(v) for v in one.get('size', '30,30').split(','))
s = Block('one', (0, 0, 0), 0, size, seed=args.get('seed', 1))
getattr(importlib.import_module(mod), fn)(s, **args)
near, seen, far, pools = s.out()
trims = s.trims()
import village as V
A = V.join(near + seen + [t for t in trims])
F = V.join(far)
g = size[0] / 2 + 12
xs = np.linspace(-g, g, 40)
X, Z = np.meshgrid(xs, xs, indexing='ij')
i = np.arange(39)
I, J = np.meshgrid(i, i, indexing='ij')
k = lambda a, b: (a * 40 + b).ravel()
ter = dict(p=np.stack([X.ravel(), 0 * X.ravel(), Z.ravel()], 1).astype(np.float32), n=np.tile(np.array([[0, 1, 0]], np.float32), (1600, 1)), uv=np.stack([X.ravel(), Z.ravel()], 1).astype(np.float32), c=np.tile(np.array([[0, 0, 1, 0]], np.float32), (1600, 1)),
           f=np.concatenate([np.stack([k(I, J), k(I, J + 1), k(I + 1, J + 1)], 1), np.stack([k(I, J), k(I + 1, J + 1), k(I + 1, J)], 1)]), m=np.zeros(39 * 39 * 2, int))
L.shade_corners([A, ter], [A, ter])
print('near', len(A['f']), 'of them trims', sum(len(t['f']) for t in trims), 'far', len(F['f']))
w, h = map(int, one.get('px', '960x540').split('x'))
S = look.Scene(samples=int(one.get('samples', 8)), w=w, h=h, sun=(float(one.get('az', 215)), float(one.get('el', 47))))
src = F if 'far' in one else A
for m in np.unique(src['m']):
    S.add(MATERIALS[m], dict(src, f=src['f'][src['m'] == m]), mats=look.material(MATERIALS[m]))
S.add('ground', ter, mats=look.material('Paving' if mod != 'quarter' else 'WarConcrete'))
import cityparts
from mathutils import Matrix
import bpy
for what, p, yaw, scale in s.props:                      # Steel City's pieces
    if what.startswith('CL:'):
        for j, (mat, p_, n_, uv_, f_) in enumerate(cityparts.piece(what[3:].rstrip('~'))['parts']):
            o = S.add(what, dict(p=p_, n=n_, uv=uv_, f=f_, c=None), mats=look.material('CL_' + mat))
            o.matrix_world = Matrix.Translation((p[0], p[2], p[1])) @ Matrix.Rotation(-np.radians(yaw), 4, 'Z') @ Matrix.Scale(scale, 4)
if pools:
    P = V.join(pools)
    m = look.picture_material('Pool', None, colour=(0.05, 0.13, 0.13, 1))
    m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.05
    S.add('pool', P, mats=m)
if 'ex' in one:
    S.sc.view_settings.exposure = float(one['ex'])
eyes, tos = [[float(q) for q in v.split(',')] for k_, v in opt if k_ == 'eye'], [[float(q) for q in v.split(',')] for k_, v in opt if k_ == 'to']
for n, (e, t) in enumerate(zip(eyes, tos)):
    S.shot(out.replace('.jpg', f'{n}.jpg'), e, t, fov=62)
