"""
What falls away when a map is made: every piece of a building that nothing holds up is dropped (kit.Site._grounded), and it
should only ever be crumbs. Run: python3 lost.py <zahra|city|village> [cubic metres, 0.15]      (about a minute)
"""
import importlib, os, sys
from multiprocessing import get_context


class Done(Exception):
    pass


def look(job):
    name, j = job
    import kit
    m = importlib.import_module(name)

    def mesh(self, *a, **k):
        self._grounded(self.d)
        raise Done(self)
    kit.Site.mesh = mesh
    try:
        m.raise_site(j)
    except Done as e:
        s = e.args[0]
        return s.name, [(round(v, 2), at, [round(float(q), 1) for q in s.to_world([at])[0]]) for v, at in s.lost]
    return str(j), []


if __name__ == '__main__':
    name, least = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 0.15
    m = importlib.import_module(name)
    jobs = [('site', i) for i in range(len(getattr(m, 'S', None) or m.SITES))] + [('extra', i) for i in range(len(getattr(m, 'EXTRA', [])))]
    os.environ['NUMBA_NUM_THREADS'] = '1'
    with get_context('spawn').Pool(int(os.environ.get('WORKERS', 4))) as pool:
        n = 0
        for who, lost in pool.imap_unordered(look, [(name, j) for j in jobs], chunksize=1):
            for v, at, w in sorted(lost, reverse=True):
                if v >= least:
                    n += 1
                    print(f'{who}: {v} m3 at {at} (in the map {w})', flush=True)
    print(f'{name}: {len(jobs)} buildings, {n} pieces of {least} m3 or more fell away')
