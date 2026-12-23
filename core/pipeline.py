"""Pasos comunes: nivel -> rejilla -> panoramas -> slices -> ROM"""
import os, time
import numpy as np
from PIL import Image
from . import grid, look, codec, slices, link as lk

T0 = time.time()


def say(*a): print(f'[{time.time() - T0:5.0f}s]', *a, flush=True)


def world(L, monsters, maxc, sizes, K=0, preview=None):
    c = os.environ.get('NESFPS_CACHE')                                # solo para desarrollo: reusa los panoramas ya hechos
    if c and os.path.exists(c): import pickle; return pickle.load(open(c, 'rb'))
    r = _world(L, monsters, maxc, sizes, K, preview)
    if c: import pickle; pickle.dump(r, open(c, 'wb'))
    return r


def _world(L, monsters, maxc, sizes, K=0, preview=None):
    G = grid.plan(L, maxc, sizes, say); G['ang'] = L.start[3]; kinds, W = grid.waves(G, monsters); n = len(G['pos'])
    I = np.empty((n, 176, 1024, 3), np.uint8); M = np.empty((n, 176, 1024), bool); D = np.empty((n, 128), np.float32)
    ev = np.linspace(0, n - 1, min(n, 14)).astype(int); raw = [L.render(*G['pos'][i])[0] for i in ev]; lk_ = dict(target=.24, black=True, sat=1.25, gamma=.68, chroma=40, ramps=None, fixed=(codec.STEEL, codec.AMBER)) | getattr(L, 'LOOK', {}); gain = look.exposure(raw, lk_['target'], lk_['black']); say(f'exposicion x{gain:.2f}')
    for i, p in enumerate(G['pos']):
        a, m, d = L.render(*p); I[i] = look.grade(a, gain, lk_['sat'], lk_['gamma']); M[i] = m; D[i] = d
        if i % 100 == 99: say(f'panoramas {i + 1}/{n}')
    pal, nm = codec.pick_palettes([I[i] for i in np.linspace(0, n - 1, min(n, 40)).astype(int)], fixed=lk_['fixed'], chroma=lk_['chroma'], ramps=lk_['ramps']); say('paletas:', ', '.join(nm))
    k = min(lk.MAXK(n), K or getattr(L, 'SLICES', 12000)); S = slices.build(I, M, D, pal, k, say); S['depth'] = D
    if preview:
        s = G['cells'].index(G['start']); o = []
        for i in [s] + list(np.linspace(0, n - 1, 5).astype(int)): o += [np.asarray(I[i]), slices.preview(S, i)]
        Image.fromarray(np.concatenate(o)).save(preview)
        grid.save_nav(G, preview.replace('_vistas.png', '.nav.json'))
    return G, S, kinds, W


def fill(G):
    """oleadas repartidas por el mapa cuando este no trae monstruos"""
    o = np.argsort(G['dist']); return [[int(o[int((w * 6 + i + 2) / 20 * (len(o) - 1))]) for i in range(6)] for w in range(3)]
