"""
The file a map (or a set of things) is handed to Unity in: a gzipped file with a small description (json) and the
raw numbers of its meshes after it; MapImporter.cs reads it. Points are in Unity's axes and metres.
"""
import gzip
import json
import struct
import numpy as np


class MapFile:
    def __init__(self):
        self.blob = bytearray()
        self.info = dict(meshes=[], models=[], places=[], views=[], points=[], lamps=[], materials=[])

    def _put(self, a):
        while len(self.blob) % 4:
            self.blob.append(0)
        at = len(self.blob)
        self.blob += a.tobytes()
        return at

    def mesh(self, name, m, material, lod=0, group='', collide=True, cast=True, model=''):
        """m: p, n, uv, c, f. lod 0: near, 1: far, -1: always; group: the lods of one thing; model: part of a thing placed many times."""
        p, n, uv, c, f = m['p'], m['n'], m['uv'], m.get('c'), m['f']
        if len(f) == 0:
            return
        u, b = np.unique(f, return_inverse=True)
        p, n, uv = p[u], n[u], uv[u]
        c = np.tile(np.array([[0, 0, 1, 0]], np.float32), (len(u), 1)) if c is None else c[u]
        f = b.reshape(-1, 3)
        n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
        rec = np.zeros(len(p), dtype=[('p', '<f4', 3), ('uv', '<f4', 2), ('n', 'i1', 4), ('c', 'u1', 4)])
        rec['p'], rec['uv'] = p, uv
        rec['n'][:, :3] = np.round(n * 127)
        rec['c'] = np.round(np.clip(c, 0, 1) * 255)
        big = len(p) > 65000
        self.info['meshes'].append(dict(name=name, material=material, vertices=len(p), indices=int(f.size), at=self._put(rec), index=self._put(f.astype('<u4' if big else '<u2')), big=big,
                                        lod=lod, group=group, collide=collide, cast=cast, model=model))

    def save(self, path):
        head = json.dumps(self.info, separators=(',', ':')).encode()
        head += b' ' * (-len(head) % 4)
        with open(path, 'wb') as fh:
            with gzip.GzipFile(filename='', mode='wb', fileobj=fh, mtime=0, compresslevel=9) as g:
                g.write(b'UAM1' + struct.pack('<I', len(head)) + head + bytes(self.blob))


def load(path):
    d = gzip.open(path, 'rb').read()
    n = struct.unpack('<I', d[4:8])[0]
    info = json.loads(d[8:8 + n])
    blob = d[8 + n:]
    rec = np.dtype([('p', '<f4', 3), ('uv', '<f4', 2), ('n', 'i1', 4), ('c', 'u1', 4)])
    for m in info['meshes']:
        r = np.frombuffer(blob, rec, m['vertices'], m['at'])
        m['data'] = dict(p=r['p'].copy(), uv=r['uv'].copy(), n=r['n'][:, :3].astype(np.float32) / 127, c=r['c'].astype(np.float32) / 255,
                         f=np.frombuffer(blob, '<u4' if m['big'] else '<u2', m['indices'], m['index']).astype(np.int64).reshape(-1, 3))
    return info
