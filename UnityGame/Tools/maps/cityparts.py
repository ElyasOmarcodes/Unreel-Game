"""
The pieces of Steel City (Models/CityLord) for the maps made here: how CityLordKit.cs takes a piece out of its scene (its
foot at y 0, turned back to its own axes), so that a map's preview and its checks see what will stand there in the game.
In a map's file they are places whose model is 'CL:' and the piece's name.
"""
import json, os, re, struct
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, '../../Models/CityLord')
_scene, _pieces = None, {}


def scene():
    global _scene
    if _scene is None:
        _scene = json.load(open(os.path.join(D, 'scene.json')))
    return _scene


def picture(material):
    """The file of a Steel City material's picture."""
    S = scene()
    for m in S['materials'].values():
        if m and m['name'] == material:
            return os.path.join(D, S['textures'][m['textures']['_MainTex']['texture']['key']]['file'])
    raise KeyError(material)


def _mesh(key):
    b = open(os.path.join(D, scene()['meshes'][key]['file']), 'rb').read()
    n, subs, flags = struct.unpack_from('<III', b, 4)
    o, out = 16, {}
    for name, bit, k in (('p', 0, 3), ('n', 1, 3), ('uv', 2, 2), (None, 4, 2), (None, 8, 4), (None, 16, 4)):
        if bit == 0 or flags & bit:
            if name:
                out[name] = np.frombuffer(b, '<f4', n * k, o).reshape(-1, k).astype(np.float64)
            o += n * k * 4
    out['sub'] = []
    for _ in range(subs):
        c = struct.unpack_from('<I', b, o)[0]
        out['sub'].append(np.frombuffer(b, '<u4', c, o + 4).astype(np.int64).reshape(-1, 3))
        o += 4 + 4 * c
    return out


def piece(name):
    """dict(parts=[(material, p, n, uv, f)], solid=(p, f), size, mid)."""
    if name in _pieces:
        return _pieces[name]
    S = scene()
    for o in S['objects']:
        if (o['name'] == name or o['name'].startswith(name + ' (')) and o['path'].startswith('Map_v1') and o['active'] and any(c['type'] == 'MeshRenderer' for c in o['components']):
            break
    else:
        raise KeyError(name)
    r = next(c for c in o['components'] if c['type'] == 'MeshRenderer')
    W = np.array(o['world_matrix'], float)
    sc = np.linalg.norm(W[:3, :3], axis=0)
    R = W[:3, :3] / sc
    m, count = _mesh(r['mesh']), r['static_batch_submesh_count']
    subs = range(r['static_batch_first_submesh'], r['static_batch_first_submesh'] + count) if count else range(len(r['materials']))
    own = (lambda p: (p - W[:3, 3]) @ R) if count else (lambda p: p * sc)
    used = np.unique(np.concatenate([m['sub'][min(i, len(m['sub']) - 1)].ravel() for i in subs]))
    foot = own(m['p'][used])[:, 1].min()
    parts = []
    for j, i in enumerate(subs):
        u, f = np.unique(m['sub'][min(i, len(m['sub']) - 1)], return_inverse=True)
        parts.append((S['materials'][r['materials'][min(j, len(r['materials']) - 1)]]['name'], own(m['p'][u]) - (0, foot, 0), m['n'][u] @ R if count else m['n'][u], m['uv'][u], f.reshape(-1, 3)))
    solid = None
    for c in o['components']:
        if c['type'] == 'MeshCollider' and c.get('mesh') in S['meshes']:
            q = _mesh(c['mesh'])
            solid = (q['p'] * sc - (0, foot, 0), np.concatenate(q['sub']))
            break
        if c['type'] == 'BoxCollider' and not c['is_trigger']:
            solid = box(np.array(c['center']) * sc - (0, foot, 0), np.array(c['size']) * sc)
            break
    allp = np.concatenate([q[1] for q in parts])
    if solid is None:
        solid = box((allp.max(0) + allp.min(0)) / 2, allp.max(0) - allp.min(0))
    _pieces[name] = dict(parts=parts, solid=solid, size=allp.max(0) - allp.min(0), mid=(allp.max(0) + allp.min(0)) / 2)
    return _pieces[name]


def box(c, s):
    p = np.array([(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]) * s + c
    return p, np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)])


if __name__ == '__main__':
    import sys
    for n in sys.argv[1:]:
        q = piece(n)
        print(n, 'size', q['size'].round(2), 'middle', q['mid'].round(2), 'triangles', sum(len(a[4]) for a in q['parts']), 'solid', len(q['solid'][1]), (q['solid'][0].max(0) - q['solid'][0].min(0)).round(2))
