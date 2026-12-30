"""
A look at a map while it is being made (Blender's Cycles through the bpy module): the meshes as they go to the
game, with materials that do what the game's shaders do (UA/Layers, UA/Terrain), under the game's own sky.
"""
import os
import numpy as np
import bpy
from mathutils import Matrix, Vector
from kit import MATERIALS

TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../Models/Maps/textures')
# face, metres it covers, what is under it, metres of that
LAYERS = dict(Kahgel=('Kahgel', 3.0, 'MudBrick', 2.0), Pakhsa=('Pakhsa', 4.5, 'Pakhsa', 2.8), MudBrick=('MudBrick', 2.0, 'Kahgel', 3.0), RiverStone=('RiverStone', 3.0, 'Pakhsa', 4.0),
              MudRoof=('MudRoof', 4.0, 'Dust', 3.0), Rubble=('Pakhsa', 2.6, 'Dust', 3.0), WarPlaster=('WarPlaster', 3.5, 'MudBrick', 2.0), WarConcrete=('WarConcrete', 4.0, 'Dust', 3.0),
              Paving=('Paving', 3.0, 'Dust', 3.0), Wood=('OldWood', 2.6, None, 1), Door=('Door', 1.0, None, 1), Carpet=('Carpet', 1.0, None, 1), Floor=('Dust', 3.0, None, 1), Cloth=('Cloth', 1.0, None, 1), DoorBlue=('DoorBlue', 1.0, None, 1), DoorGreen=('DoorGreen', 1.0, None, 1), Awning=('Awning', 1.0, None, 1), Peaks=('Hillside', 1.0, 'Snow', 1.0), Plaster=('Plaster', 3.0, 'WarPlaster', 3.5), PlasterBlue=('Plaster', 3.0, 'WarPlaster', 3.5), PlasterOchre=('Plaster', 3.0, 'WarPlaster', 3.5), PlasterRose=('Plaster', 3.0, 'WarPlaster', 3.5), CityBrick=('MudBrick', 1.7, 'WarPlaster', 3.0), Ashlar=('Ashlar', 3.0, 'Pakhsa', 4.5), RoofTiles=('RoofTiles', 2.6, None, 1), Stucco=('Stucco', 2.4, None, 1), Zellige=('Zellige', 0.9, None, 1), Marble=('Marble', 3.0, None, 1), Hedge=('Hedge', 1.3, None, 1), Meadow=('Meadow', 1.0, 'Hillside', 0.8), MeadowPeaks=('Meadow', 1.0, 'Snow', 1.0),
              Almagra=('Lime', 3.0, None, 1), MarblePink=('Marble', 3.0, None, 1), MarbleBlue=('Marble', 3.0, None, 1), Reed=('OldWood', 1.3, None, 1),
              Lime=('Lime', 3.0, None, 1), Tapia=('Tapia', 4.8, None, 1), Pebbles=('Pebbles', 1.25, None, 1), Coffer=('Coffer', 1.2, None, 1), Sebka=('Sebka', 0.66, None, 1), Terracotta=('Terracotta', 2.4, None, 1), DoorPalace=('DoorPalace', 1.0, None, 1), Silk=('Silk', 1.0, None, 1), AzulBlue=('Lime', 3.0, None, 1), MeadowGreen=('Meadow', 1.0, 'Hillside', 0.8), Ochre=('Lime', 3.0, None, 1), Iron=(None, 1, None, 1))


# the coloured washes of the city's plaster (linear)
TINTS = dict(PlasterBlue=(0.50, 0.80, 0.86), PlasterOchre=(1.0, 0.76, 0.42), PlasterRose=(0.98, 0.66, 0.54), CityBrick=(0.95, 0.80, 0.68),
             Almagra=(0.62, 0.17, 0.10), MarblePink=(0.92, 0.62, 0.55), MarbleBlue=(0.50, 0.60, 0.70), AzulBlue=(0.10, 0.24, 0.55), Ochre=(0.80, 0.42, 0.10), MeadowGreen=(0.74, 1.04, 0.60))


def _img(name, data=False):
    p = os.path.join(TEX, name + '.jpg')
    i = bpy.data.images.load(p, check_existing=True)
    if data:
        i.colorspace_settings.name = 'Non-Color'
    return i


def material(name, extra=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.92
    b.inputs['Specular IOR Level'].default_value = 0.2
    face, tile, under, utile = LAYERS.get(name, (None, 1, None, 1))
    if name.startswith('CL_'):
        import cityparts
        return picture_material(name, cityparts.picture(name[3:]))
    if face is None:
        b.inputs['Base Color'].default_value = dict(Iron=(0.08, 0.08, 0.09, 1), Gold=(0.80, 0.52, 0.16, 1)).get(name, (0.4, 0.35, 0.3, 1))
        return m
    uv = N.new('ShaderNodeUVMap')

    def tex(img, t, data=False):
        mp = N.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1 / t, 1 / t, 1)
        L.new(uv.outputs[0], mp.inputs[0])
        n = N.new('ShaderNodeTexImage')
        n.image = _img(img, data)
        L.new(mp.outputs[0], n.inputs[0])
        return n

    def mix(a, c, f, mode='MIX'):
        x = N.new('ShaderNodeMix')
        x.data_type, x.blend_type = 'RGBA', mode
        for s, v in ((x.inputs[0], f), (x.inputs[6], a), (x.inputs[7], c)):
            if isinstance(v, (float, int)):
                s.default_value = v
            elif isinstance(v, tuple):
                s.default_value = v
            else:
                L.new(v, s)
        return x.outputs[2]

    def math_(op, a, c):
        x = N.new('ShaderNodeMath')
        x.operation = op
        x.use_clamp = op == 'MULTIPLY' and False
        for s, v in ((x.inputs[0], a), (x.inputs[1], c)):
            if isinstance(v, (float, int)):
                s.default_value = v
            else:
                L.new(v, s)
        return x.outputs[0]
    col = tex(face, tile).outputs[0]
    nr = None
    if os.path.exists(os.path.join(TEX, face + '_n.jpg')):
        nr = tex(face + '_n', tile, True).outputs[0]
    vc = N.new('ShaderNodeVertexColor')
    vc.layer_name = 'Col'
    sep = N.new('ShaderNodeSeparateColor')
    L.new(vc.outputs[0], sep.inputs[0])
    if under:
        h = tex(face + '_h', tile, True).outputs[0]
        k = math_('SUBTRACT', math_('SUBTRACT', math_('MULTIPLY', sep.outputs[0], 1.35), math_('MULTIPLY', h, 0.75)), 0.12)
        k = N.new('ShaderNodeClamp').outputs[0] if False else math_('MINIMUM', math_('MAXIMUM', math_('MULTIPLY', k, 6.0), 0.0), 1.0)
        col = mix(col, tex(under, utile).outputs[0], k)
        nr = mix(nr, tex(under + '_n', utile, True).outputs[0], k)
    if name in TINTS:
        col = mix(col, tuple(TINTS[name]) + (1,), 1.0, 'MULTIPLY')
    col = mix(col, (0.32, 0.27, 0.23, 1), sep.outputs[1], 'MULTIPLY')
    col = mix(col, (0.46, 0.36, 0.25, 1), math_('MULTIPLY', vc.outputs[1], 0.45))
    L.new(col, b.inputs['Base Color'])
    if nr is not None:
        nm = N.new('ShaderNodeNormalMap')
        L.new(nr, nm.inputs['Color'])
        L.new(nm.outputs[0], b.inputs['Normal'])
    return m


def picture_material(name, path, alpha=False, two=False, colour=None, repeat=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.9
    b.inputs['Specular IOR Level'].default_value = 0.2
    if path:
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(path, check_existing=True)
        nt.links.new(t.outputs[0], b.inputs['Base Color'])
        if alpha:
            nt.links.new(t.outputs[1], b.inputs['Alpha'])
            # both sides lit alike, some light through the leaf (as UA/Foliage does)
            N, L = nt.nodes, nt.links
            d1, d2, mx, tr, m2 = N.new('ShaderNodeBsdfDiffuse'), N.new('ShaderNodeBsdfTranslucent'), N.new('ShaderNodeMixShader'), N.new('ShaderNodeBsdfTransparent'), N.new('ShaderNodeMixShader')
            vc = N.new('ShaderNodeVertexColor')
            vc.layer_name = 'Col'
            sp = N.new('ShaderNodeSeparateColor')
            L.new(vc.outputs[0], sp.inputs[0])
            mu = N.new('ShaderNodeMix')
            mu.data_type, mu.blend_type = 'RGBA', 'MULTIPLY'
            mu.inputs[0].default_value = 1.0
            L.new(t.outputs[0], mu.inputs[6])
            L.new(sp.outputs[0], mu.inputs[7])
            for q in (d1, d2):
                L.new(mu.outputs[2], q.inputs[0])
            mx.inputs[0].default_value = 0.5
            L.new(d1.outputs[0], mx.inputs[1])
            L.new(d2.outputs[0], mx.inputs[2])
            gt = N.new('ShaderNodeMath')
            gt.operation = 'GREATER_THAN'
            gt.inputs[1].default_value = 0.45
            L.new(t.outputs[1], gt.inputs[0])
            L.new(gt.outputs[0], m2.inputs[0])
            L.new(tr.outputs[0], m2.inputs[1])
            L.new(mx.outputs[0], m2.inputs[2])
            L.new(m2.outputs[0], N['Material Output'].inputs[0])
    if colour:
        b.inputs['Base Color'].default_value = colour
    return m


# the game's axes (x right, y up, z forward, left-handed) to Blender's (x, y forward, z up)
def _b(p):
    return p[:, [0, 2, 1]]


class Scene:
    def __init__(self, sky=None, sun=(138, 41), power=4.2, w=960, h=540, samples=24):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.sc = bpy.context.scene
        self.sc.render.engine = 'CYCLES'
        self.sc.cycles.samples = samples
        self.sc.cycles.use_denoising = True
        self.sc.cycles.max_bounces = 4
        self.sc.render.resolution_x, self.sc.render.resolution_y = w, h
        self.sc.view_settings.view_transform = 'AgX'
        self.sc.view_settings.look = 'AgX - Medium High Contrast'
        self.mats = {}
        world = bpy.data.worlds.new('W')
        self.sc.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes['Background']
        if sky:
            t = world.node_tree.nodes.new('ShaderNodeTexEnvironment')
            t.image = bpy.data.images.load(sky)
            c = world.node_tree.nodes.new('ShaderNodeTexCoord')
            mp = world.node_tree.nodes.new('ShaderNodeMapping')
            mp.inputs['Rotation'].default_value = (0, 0, np.radians(sun[0] + 126))
            world.node_tree.links.new(c.outputs['Generated'], mp.inputs[0])
            world.node_tree.links.new(mp.outputs[0], t.inputs[0])
            world.node_tree.links.new(t.outputs[0], bg.inputs[0])
            bg.inputs[1].default_value = 0.55
        else:
            bg.inputs[0].default_value = (0.42, 0.55, 0.75, 1)
            bg.inputs[1].default_value = 0.7
        ld = bpy.data.lights.new('Sun', 'SUN')
        ld.energy = power
        ld.angle = 0.012
        ld.color = (1, 0.90, 0.76)
        lo = bpy.data.objects.new('Sun', ld)
        self.sc.collection.objects.link(lo)
        az, el = np.radians(sun[0]), np.radians(sun[1])
        to = Vector((np.sin(az) * np.cos(el), np.cos(az) * np.cos(el), np.sin(el)))
        lo.rotation_euler = to.to_track_quat('Z', 'Y').to_euler()
        self.cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
        self.cam.data.sensor_fit = 'VERTICAL'
        self.cam.data.angle = np.radians(60)
        self.cam.data.clip_end = 3000
        self.sc.collection.objects.link(self.cam)
        self.sc.camera = self.cam

    def add(self, name, mesh, mats=None):
        """mesh: p, n, uv, c, f (triangles), m (material numbers) or one material object in mats."""
        me = bpy.data.meshes.new(name)
        f = mesh['f'][:, ::-1]
        nf = len(f)
        me.vertices.add(len(mesh['p']))
        me.vertices.foreach_set('co', _b(mesh['p']).astype(np.float32).ravel())
        me.loops.add(nf * 3)
        me.loops.foreach_set('vertex_index', f.astype(np.int32).ravel())
        me.polygons.add(nf)
        me.polygons.foreach_set('loop_start', np.arange(0, nf * 3, 3, dtype=np.int32))
        me.polygons.foreach_set('use_smooth', np.ones(nf, bool))
        uvl = me.uv_layers.new(name='UVMap')
        uvl.data.foreach_set('uv', mesh['uv'][f.ravel()].astype(np.float32).ravel())
        if 'c' in mesh and mesh['c'] is not None:
            ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
            ca.data.foreach_set('color', mesh['c'].astype(np.float32).ravel())
        if mats is None:
            used = np.unique(mesh['m'])
            slot = np.zeros(256, np.int32)
            for i, k in enumerate(used):
                n = MATERIALS[k]
                if n not in self.mats:
                    self.mats[n] = material(n)
                me.materials.append(self.mats[n])
                slot[k] = i
            me.polygons.foreach_set('material_index', slot[mesh['m']])
        else:
            me.materials.append(mats)
        me.update()
        if 'n' in mesh:
            me.normals_split_custom_set_from_vertices(_b(mesh['n']).tolist())
        ob = bpy.data.objects.new(name, me)
        self.sc.collection.objects.link(ob)
        return ob

    def shot(self, path, eye, to, fov=60, ortho=None):
        e, t = Vector((eye[0], eye[2], eye[1])), Vector((to[0], to[2], to[1]))
        self.cam.location = e
        self.cam.rotation_euler = (t - e).to_track_quat('-Z', 'Y').to_euler()
        if ortho:
            self.cam.data.type = 'ORTHO'
            self.cam.data.ortho_scale = ortho
        else:
            self.cam.data.type = 'PERSP'
            self.cam.data.angle = np.radians(fov)
        self.sc.render.filepath = path
        self.sc.render.image_settings.file_format = 'JPEG'
        bpy.ops.render.render(write_still=True)
