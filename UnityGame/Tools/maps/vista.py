"""The country round a map as the eye sees it (country.py's output): python3 vista.py <out of country.py> <picture.jpg> <grain a> <grain b> [sun azimuth, height, eye height]"""
import sys, os
import bpy
import numpy as np
from country import TEX, SRC, R

src, out, ga, gb = sys.argv[1:5]
az, el, high = [float(v) for v in (sys.argv[5:] + ['214', '48', '14'][len(sys.argv) - 5:])]
D = np.load(src + '.npz')
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
u = lambda p: np.stack([p[:, 0], p[:, 2], p[:, 1]], 1)                    # Unity (x, y up, z) to Blender
me = bpy.data.meshes.new('land')
me.from_pydata(u(D['p']).tolist(), [], D['f'][:, ::-1].tolist())
uv = me.uv_layers.new(name='u')
uv.data.foreach_set('uv', D['uv'][D['f'][:, ::-1].ravel()].ravel())
me.normals_split_custom_set_from_vertices(u(D['n']).tolist())
ob = bpy.data.objects.new('land', me)
sc.collection.objects.link(ob)
bpy.ops.mesh.primitive_plane_add(size=208, location=(0, 0, 2))
m = bpy.data.materials.new('m')
m.use_nodes = True
N, L = m.node_tree.nodes, m.node_tree.links
b = N['Principled BSDF']
b.inputs['Roughness'].default_value = .95
b.inputs['Specular IOR Level'].default_value = .1


def img(p, vec=None, data=False):
    n = N.new('ShaderNodeTexImage')
    n.image = bpy.data.images.load(os.path.abspath(p))
    if data:
        n.image.colorspace_settings.name = 'Non-Color'
    if vec:
        L.new(vec, n.inputs[0])
    return n


def mixn(a, c, f, mode='MIX'):
    x = N.new('ShaderNodeMix')
    x.data_type, x.blend_type = 'RGBA', mode
    x.inputs[0].default_value = f if np.isscalar(f) else 0
    if not np.isscalar(f):
        L.new(f, x.inputs[0])
    L.new(a, x.inputs[6])
    if isinstance(c, tuple):
        x.inputs[7].default_value = c
    else:
        L.new(c, x.inputs[7])
    return x.outputs[2]


geo = N.new('ShaderNodeNewGeometry')
g = []
import cv2
for k, metres in ((ga, 62.0), (gb, 120.0)):
    mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / metres,) * 3
    L.new(geo.outputs['Position'], mp.inputs[0])
    t = img(os.path.join(TEX, k + '.jpg'), mp.outputs[0], data=True)
    g.append(mixn(t.outputs[0], (2, 2, 2, 1), 1.0, 'MULTIPLY'))
big, al = img(src + '.jpg'), img(src + '_a.jpg', data=True)
rng = []
for a0, a1 in ((.5, 0.0), (.5, 1.0)):
    q = N.new('ShaderNodeMapRange')
    q.inputs[1].default_value, q.inputs[2].default_value = a0, a1
    L.new(al.outputs[0], q.inputs[0])
    rng.append(q.outputs[0])
half = N.new('ShaderNodeRGB')
half.outputs[0].default_value = (1, 1, 1, 1)
gr = mixn(mixn(half.outputs[0], g[0], rng[0]), g[1], rng[1])
one = N.new('ShaderNodeRGB')
one.outputs[0].default_value = (1, 1, 1, 1)
gr = mixn(one.outputs[0], gr, .8)
L.new(mixn(big.outputs[0], gr, 1.0, 'MULTIPLY'), b.inputs['Base Color'])
for x in N:
    if x.type == 'MIX':
        x.clamp_result = False
ob.data.materials.append(m)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sun.data.energy, sun.data.color, sun.data.angle = 3.6, (1, .95, .85), .01
a, e = np.radians(az), np.radians(el)
from mathutils import Vector
sun.rotation_euler = Vector((np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e))).to_track_quat('Z', 'Y').to_euler()
sc.collection.objects.link(sun)
w = bpy.data.worlds.new('w')
sc.world = w
w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (.42, .58, .85, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = .8
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
cam.data.angle, cam.data.clip_end = np.radians(75), 3000
sc.collection.objects.link(cam)
sc.camera = cam
sc.render.engine = 'CYCLES'
sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = 8, False, 2
sc.render.resolution_x, sc.render.resolution_y = 1200, 420
sc.view_settings.view_transform = 'Standard'
# haze: the colour of distance laid over it afterwards
sc.view_layers[0].use_pass_z = True
pics = []
for k in range(4):
    t = k * np.pi / 2
    cam.location = (0, 0, high)
    cam.rotation_euler = Vector((np.sin(t), np.cos(t), .09)).to_track_quat('-Z', 'Y').to_euler()
    p = f'{out}.{k}.jpg'
    sc.render.filepath = p
    sc.render.image_settings.file_format = 'JPEG'
    bpy.ops.render.render(write_still=True)
    pics.append(cv2.imread(p))
    os.remove(p)
cv2.imwrite(out, np.concatenate(pics), [cv2.IMWRITE_JPEG_QUALITY, 88])
