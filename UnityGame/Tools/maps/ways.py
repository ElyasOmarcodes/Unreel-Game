"""
Whether one can get everywhere on a map: the same feeling-out as NavMaker.cs does in Unity (a grid of 0.75 m, every
level of it, steps up to 0.48 m, a man's body kept clear), on the map file itself, in a minute instead of a whole
build. Says which places stand apart from the rest, how large, how high; 'python3 ways.py City [x z]' draws them.
"""
import os
import sys
import numpy as np
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from mapfile import load
import cityparts

CELL, STEP = 0.75, 0.48
SHIFTS = ((0.25, 0), (-0.25, 0), (0, 0.25), (0, -0.25), (0.25, 0.25), (-0.25, 0.25), (0.25, -0.25), (-0.25, -0.25))
HERE = os.path.dirname(os.path.abspath(__file__))


def scene(info, bags=True):
    P, F, at = [], [], 0
    for m in info['meshes']:
        if not m['collide'] or m['model'] or m['lod'] == 1:
            continue
        d = m['data']
        P.append(d['p'])
        F.append(d['f'] + at)
        at += len(d['p'])
    for q in info['places']:                       # Steel City's pieces
        if q['model'].startswith('CL:'):
            p, f = cityparts.piece(q['model'][3:].rstrip('~'))['solid']
            a = np.radians(q['yaw'])
            R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
            P.append((R @ (p * q['scale']).T).T + q['at'])
            F.append(f + at)
            at += len(p)
    for q in info['points']:                       # what is walled up stands
        if q['kind'] in ('break', 'boards', 'fence'):
            w, h, t = q['size']
            b = trimesh.creation.box((w, h, t))
            a = np.radians(q['yaw'])
            R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
            P.append((R @ (b.vertices + (0, h / 2, 0)).T).T + q['at'])
            F.append(b.faces + at)
            at += 8
    return trimesh.Trimesh(np.concatenate(P), np.concatenate(F), process=False)


def clear(ray, p, h=(0.30, 0.55, 0.85, 1.2, 1.55), r=0.3):
    """No wall within a man's reach at some heights (instead of Unity's capsule), and room over the head."""
    ok = np.ones(len(p), bool)
    for y in h[2:]:
        for a in np.arange(0, 2 * np.pi, np.pi / 4):
            d = np.array([np.cos(a), 0, np.sin(a)])
            o = p + (0, y, 0)
            hit = ray.intersects_first(o, np.tile(d, (len(p), 1)))
            q = np.where(hit >= 0)[0]
            if len(q):
                n, t = ray.mesh_normals[hit[q]], ray.tri0[hit[q]]
                k = np.einsum('ij,ij->i', n, t - o[q]) / np.where(np.abs(n @ d) < 1e-6, 1e-6, n @ d)
                ok[q[k < r]] = False
    o = p + (0, 0.5, 0)
    hit = ray.intersects_first(o, np.tile([0.0, 1, 0], (len(p), 1)))
    q = np.where(hit >= 0)[0]
    n, t = ray.mesh_normals[hit[q]], ray.tri0[hit[q]]
    k = np.einsum('ij,ij->i', n, t - o[q]) / np.where(np.abs(n[:, 1]) < 1e-6, 1e-6, n[:, 1])
    ok[q[k < 1.32]] = False
    return ok


def run(name, half=None):
    info = load(os.path.join(HERE, '..', '..', 'Models', 'Maps', name + '.bytes'))
    mesh = scene(info)
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    ray = RayMeshIntersector(mesh)
    ray.mesh_normals, ray.tri0 = mesh.face_normals, mesh.triangles[:, 0]
    n = int((half or info['size'][1] - 0.5) / CELL)
    g = np.arange(-n, n + 1)
    gx, gz = (a.ravel() for a in np.meshgrid(g, g, indexing='ij'))
    o = np.stack([gx * CELL, np.full(len(gx), 60.0), gz * CELL], 1)
    loc, idx, tri = ray.intersects_location(o, np.tile([0.0, -1, 0], (len(o), 1)), multiple_hits=True)
    ny = mesh.face_normals[tri][:, 1]
    loc, idx, ny = loc[ny > 0.02], idx[ny > 0.02], ny[ny > 0.02]
    ok = ny > 0.66
    ok[ok] = clear(ray, loc[ok])
    # beside a wall, or on the edge of a step, there may still be room a little to the side (narrow stairs, doorways)
    for dx, dz in SHIFTS:
        i = np.where(~ok)[0]
        p = loc[i] + (dx, 0.6, dz)
        hit = ray.intersects_first(p, np.tile([0.0, -1, 0], (len(p), 1)))
        q = np.where(hit >= 0)[0]
        nn, t = mesh.face_normals[hit[q]], ray.tri0[hit[q]]
        k = -np.einsum('ij,ij->i', nn, t - p[q]) / np.where(np.abs(nn[:, 1]) < 1e-6, 1e-6, nn[:, 1])
        w = (nn[:, 1] > 0.66) & (k < 1.2) & (k > 0.05)
        i, p = i[q[w]], p[q[w]] - np.stack([k[w] * 0, k[w], k[w] * 0], 1)
        w = clear(ray, p)
        loc[i[w]], ok[i[w]] = p[w], True
    loc, idx = loc[ok], idx[ok]
    # the ground inside a thick wall is no place: looking up from it one sees the wall's top from within
    hit = ray.intersects_first(loc + (0, 0.05, 0), np.tile([0.0, 1, 0], (len(loc), 1)))
    out = (hit < 0) | (mesh.face_normals[hit][:, 1] < 0.02)
    loc, idx = loc[out], idx[out]
    print(len(loc), 'places')
    # columns: for each cell its places
    order = np.lexsort((loc[:, 1], idx))
    loc, idx = loc[order], idx[order]
    side = 2 * n + 1
    first = np.searchsorted(idx, np.arange(side * side + 1))
    A, B = [], []
    c = idx
    for dx, dz in ((1, 0), (0, 1), (1, 1), (1, -1)):
        x, z = c // side + dx, c % side + dz
        good = (x < side) & (z >= 0) & (z < side)
        i = np.where(good)[0]
        t = x[i] * side + z[i]
        for k in range(8):                         # every level near enough: under the first step there is ground too
            j = first[t] + k
            has = j < first[t + 1]
            q = np.where(has, np.abs(loc[np.minimum(j, len(loc) - 1), 1] - loc[i, 1]), 9) < 1.0
            A.append(i[q])
            B.append(j[q])
    A, B = np.concatenate(A), np.concatenate(B)
    # walk: nothing between at the chest, and steps no higher than a man takes
    a, b = loc[A] + (0, 1, 0), loc[B] + (0, 1, 0)
    ok = np.ones(len(A), bool)
    for s, e in ((a, b), (b, a)):
        d = e - s
        L = np.linalg.norm(d, axis=1)
        hit = ray.intersects_first(s, d / L[:, None])
        q = np.where(hit >= 0)[0]
        nn, t = mesh.face_normals[hit[q]], ray.tri0[hit[q]]
        k = np.einsum('ij,ij->i', nn, t - s[q]) / np.where(np.abs(np.einsum('ij,ij->i', nn, d[q] / L[q][:, None])) < 1e-6, 1e-6, np.einsum('ij,ij->i', nn, d[q] / L[q][:, None]))
        ok[q[k < L[q]]] = False
    y = loc[A][:, 1].copy()
    steps = 4
    for s in range(1, steps + 1):
        p = loc[A] + (loc[B] - loc[A]) * s / steps
        p[:, 1] = y + 0.75
        hit = ray.intersects_first(p, np.tile([0.0, -1, 0], (len(p), 1)))
        q = hit >= 0
        nn, t = mesh.face_normals[hit], ray.tri0[hit]
        k = np.einsum('ij,ij->i', nn, t - p) / np.where(np.abs(nn[:, 1]) < 1e-6, 1e-6, nn[:, 1]) * -1
        h = p[:, 1] - k
        ok &= q & (np.abs(h - y) <= STEP) & (k < 1.5)
        y = np.where(ok, h, y)
        if s < steps:
            i = np.where(ok)[0]
            ok[i] &= clear(ray, np.stack([p[i, 0], y[i], p[i, 2]], 1))
    ok &= np.abs(y - loc[B][:, 1]) < 0.5
    A, B = A[ok], B[ok]
    m, lab = connected_components(coo_matrix((np.ones(len(A)), (A, B)), (len(loc), len(loc))), directed=False)
    size = np.bincount(lab)
    main = size.argmax()
    print('joined', size[main], 'of', len(loc))
    out = []
    for k in np.argsort(-size)[1:]:
        if size[k] < 25:
            break
        q = loc[lab == k]
        lo, hi = q.min(0), q.max(0)
        out.append((size[k], np.median(q[:, 1]), lo, hi))
        print('apart %4d  high %5.2f  x %6.1f..%6.1f  z %6.1f..%6.1f' % (size[k], np.median(q[:, 1]), lo[0], hi[0], lo[2], hi[2]))
    return loc, lab, main


if __name__ == '__main__':
    import signal
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    loc, lab, main = run(sys.argv[1])
    if 'save' in sys.argv:
        np.savez(sys.argv[sys.argv.index('save') + 1], loc=loc, lab=lab, main=main)
