"""
Pictures of a finished map file, near to what the game shows. Run:
python3 preview.py <Map> <out dir> <picked views, or 'eye x y z to x y z'...>   [--size 960x540] [--samples 10]
"""
import json, os, sys
import cv2
import numpy as np
import bpy
import look
from mapfile import load
from kit import turn

HERE = os.path.dirname(os.path.abspath(__file__))
MAPS = os.path.join(HERE, '../../Models/Maps')
T = look.TEX
args = [a for a in sys.argv[1:] if not a.startswith('--')]
name, out = args[0], args[1]
opt = dict(a[2:].split('=') for a in sys.argv[1:] if a.startswith('--') and '=' in a)
w, h = map(int, opt.get('size', '960x540').split('x'))
info = load(os.path.join(MAPS, name + '.bytes'))
props = load(os.path.join(MAPS, 'Props.bytes'))
S = look.Scene(samples=int(opt.get('samples', 10)), w=w, h=h, sun=(float(opt.get('az', 138)), float(opt.get('el', 41))))
c, a = cv2.imread(os.path.join(T, 'Leaves.jpg')), cv2.imread(os.path.join(T, 'Leaves_a.jpg'), 0)
cv2.imwrite(os.path.join(out, 'Leaves.png'), np.dstack([c, a]))
c, a = cv2.imread(os.path.join(T, 'Blooms.jpg')), cv2.imread(os.path.join(T, 'Blooms_a.jpg'), 0)
cv2.imwrite(os.path.join(out, 'Blooms.png'), np.dstack([c, a]))


def land_material():
    m = bpy.data.materials.new('Land')
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.95
    b.inputs['Specular IOR Level'].default_value = 0.15
    big = N.new('ShaderNodeTexImage')
    big.image = bpy.data.images.load(os.path.join(T, (name if os.path.exists(os.path.join(T, name + '_ground.jpg')) else 'Zahra') + '_ground.jpg'))
    geo = N.new('ShaderNodeNewGeometry')
    mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / 3.0, 1 / 3.0, 1)
    L.new(geo.outputs['Position'], mp.inputs[0])
    g = N.new('ShaderNodeTexImage')
    g.image = bpy.data.images.load(os.path.join(T, 'Dust.jpg'), check_existing=True)
    L.new(mp.outputs[0], g.inputs[0])
    d = N.new('ShaderNodeMix')
    d.data_type, d.blend_type = 'RGBA', 'DIVIDE'
    d.inputs[0].default_value = 1
    L.new(g.outputs[0], d.inputs[6])
    d.inputs[7].default_value = (0.387, 0.296, 0.192, 1)
    x = N.new('ShaderNodeMix')
    x.data_type, x.blend_type = 'RGBA', 'MULTIPLY'
    x.inputs[0].default_value = 0.8
    L.new(big.outputs[0], x.inputs[6])
    L.new(d.outputs[2], x.inputs[7])
    L.new(x.outputs[2], b.inputs['Base Color'])
    n = N.new('ShaderNodeTexImage')
    n.image = bpy.data.images.load(os.path.join(T, 'Dust_n.jpg'), check_existing=True)
    n.image.colorspace_settings.name = 'Non-Color'
    L.new(mp.outputs[0], n.inputs[0])
    nm = N.new('ShaderNodeNormalMap')
    L.new(n.outputs[0], nm.inputs['Color'])
    L.new(nm.outputs[0], b.inputs['Normal'])
    return m


def country_material():
    """The great picture of the country with the grains of crowns and cracks (UA/Country)."""
    grain = dict(Village='Slopes').get(name, 'Crowns')
    m = look.picture_material('Country', os.path.join(T, name + '_country.jpg'))
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N['Principled BSDF']
    big = b.inputs['Base Color'].links[0].from_node
    al = N.new('ShaderNodeTexImage')
    al.image = bpy.data.images.load(os.path.join(T, name + '_country_a.jpg'))
    geo = N.new('ShaderNodeNewGeometry')
    g = []
    for f, metres in ((grain, 62.0 if grain == 'Crowns' else 110.0), ('Cliff', 120.0)):
        mp = N.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1 / metres,) * 3
        L.new(geo.outputs['Position'], mp.inputs[0])
        t = N.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(os.path.join(T, f + '.jpg'), check_existing=True)
        L.new(mp.outputs[0], t.inputs[0])
        g.append(t)
    for t in g + [al]:
        t.image.colorspace_settings.name = 'Non-Color'
    x, y = N.new('ShaderNodeMix'), N.new('ShaderNodeMix')
    x.data_type = y.data_type = 'RGBA'
    y.blend_type, y.inputs[0].default_value, y.clamp_result = 'MULTIPLY', 1.0, False
    rng = []
    for a1 in (0.0, 1.0):                                            # below a half: crowns, above: rock
        q = N.new('ShaderNodeMapRange')
        q.inputs[1].default_value, q.inputs[2].default_value = .5, a1
        L.new(al.outputs[0], q.inputs[0])
        rng.append(q.outputs[0])
    z = N.new('ShaderNodeMix')
    z.data_type = 'RGBA'
    z.inputs[6].default_value = (.5, .5, .5, 1)
    L.new(rng[0], z.inputs[0])
    L.new(g[0].outputs[0], z.inputs[7])
    L.new(z.outputs[2], x.inputs[6])
    L.new(rng[1], x.inputs[0])
    L.new(g[1].outputs[0], x.inputs[7])
    v = N.new('ShaderNodeMix')                                       # 1 + (2 g - 1) * strength
    v.data_type, v.blend_type, v.clamp_result = 'RGBA', 'MIX', False
    v.inputs[0].default_value = 0.8
    v.inputs[6].default_value = (.5, .5, .5, 1)
    L.new(x.outputs[2], v.inputs[7])
    d = N.new('ShaderNodeMix')
    d.data_type, d.blend_type, d.clamp_result = 'RGBA', 'MULTIPLY', False
    d.inputs[0].default_value = 1.0
    d.inputs[7].default_value = (2, 2, 2, 1)
    L.new(v.outputs[2], d.inputs[6])
    L.new(big.outputs[0], y.inputs[6])
    L.new(d.outputs[2], y.inputs[7])
    L.new(y.outputs[2], b.inputs['Base Color'])
    return m


mats = dict(Land=land_material(), Leaves=look.picture_material('Leaves', os.path.join(out, 'Leaves.png'), alpha=True), Props=look.picture_material('Props', os.path.join(T, 'Props.jpg')),
            Bark=look.picture_material('Bark', os.path.join(T, 'Bark.jpg')), Hills=look.picture_material('Hills', os.path.join(T, 'Hillside.jpg')), Water=look.picture_material('Water', None, colour=(0.05, 0.075, 0.06, 1)))
if os.path.exists(os.path.join(T, name + '_country.jpg')):
    mats['Country'] = country_material()
mats['Blooms'] = look.picture_material('Blooms', os.path.join(out, 'Blooms.png'), alpha=True)
mats['Pool'] = look.picture_material('Pool', None, colour=(0.05, 0.13, 0.13, 1))
mats['Pool'].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.04
mats['Pool'].node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0.6
mats['Water'].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.08
models = {}
for src in (info, props):
    for m in src['meshes']:
        mt = mats.get(m['material'])
        if mt is None:
            from kit import MATERIALS
            mt = mats[m['material']] = look.material(m['material'])
        if m['model']:
            if m['lod'] == 0:
                ob = S.add(m['name'], m['data'], mats=mt)
                ob.hide_render = True
                models.setdefault(m['model'], []).append(ob)
        elif m['lod'] != 1:
            S.add(m['name'], m['data'], mats=mt)
from mathutils import Matrix
import cityparts
for name_ in {p['model'] for p in info['places'] if p['model'].startswith('CL:')}:       # Steel City's pieces
    for j, (mat, p_, n_, uv_, f_) in enumerate(cityparts.piece(name_[3:].rstrip('~'))['parts']):
        k_ = 'CL_' + mat
        if k_ not in mats:
            mats[k_] = look.material(k_)
        ob = S.add(f'{name_}{j}', dict(p=p_, n=n_, uv=uv_, f=f_, c=None), mats=mats[k_])
        ob.hide_render = True
        models.setdefault(name_, []).append(ob)
for p in info['places']:
    for ob in models.get(p['model'], []):
        o = bpy.data.objects.new('i', ob.data)
        x, y, z = p['at']
        # a turn to the right about Unity's y is a turn to the right about Blender's z
        o.matrix_world = Matrix.Translation((x, z, y)) @ Matrix.Rotation(-np.radians(p['yaw']), 4, 'Z') @ Matrix.Scale(p['scale'], 4)
        S.sc.collection.objects.link(o)
    if p['model'] not in models:
        print('no model', p['model'])
views = {v['name'].split('-', 1)[1]: v for v in info['views']}
S.sc.render.use_persistent_data = True
i = 2
while i < len(args):
    if args[i] == 'eye':
        e, t = list(map(float, args[i + 1:i + 4])), list(map(float, args[i + 5:i + 8]))
        S.shot(os.path.join(out, f'{name}-eye{i}.jpg'), e, t, fov=62)
        i += 8
    else:
        v = views[args[i]]
        S.shot(os.path.join(out, f'{name}-{args[i]}.jpg'), v['eye'], v['to'], fov=62)
        i += 1
