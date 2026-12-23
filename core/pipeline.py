"""Pasos comunes: nivel -> rejilla -> panoramas -> slices -> ROM"""
import os, time
import numpy as np
from PIL import Image
from . import grid, look, codec, slices, link as lk

T0 = time.time()


def say(*a): print(f'[{time.time() - T0:5.0f}s]', *a, flush=True)


def world(L, monsters, maxc, sizes, K=0, preview=None, dm=False):
    c = os.environ.get('NESFPS_CACHE')                                # solo para desarrollo: reusa los panoramas ya hechos
    if c and os.path.exists(c): import pickle; return pickle.load(open(c, 'rb'))
    r = _world(L, monsters, maxc, sizes, K, preview, dm)
    if c: import pickle; pickle.dump(r, open(c, 'wb'))
    return r


def _world(L, monsters, maxc, sizes, K=0, preview=None, dm=False):
    Y = slice(40, 128) if dm else slice(0, 176); H = Y.stop - Y.start      # pantalla dividida: la franja de en medio
    G = grid.plan(L, maxc, sizes, say); G['ang'] = L.start[3]; G['eye'] = getattr(L, 'EYE', 41.); kinds, W = grid.waves(G, monsters); n = len(G['pos'])
    I = np.empty((n, H, 1024, 3), np.uint8); M = np.empty((n, H, 1024), bool); D = np.empty((n, 128), np.float32)
    ev = np.linspace(0, n - 1, min(n, 14)).astype(int); raw = [L.render(*G['pos'][i])[0][Y] for i in ev]; lk_ = dict(target=.24, black=True, sat=1.25, gamma=.68, chroma=40, ramps=None, fixed=(codec.STEEL, codec.AMBER)) | getattr(L, 'LOOK', {}); gain = look.exposure(raw, lk_['target'], lk_['black']); say(f'exposicion x{gain:.2f}')
    for i, p in enumerate(G['pos']):
        a, m, d = L.render(*p); I[i] = look.grade(a[Y], gain, lk_['sat'], lk_['gamma']); M[i] = m[Y]; D[i] = d
        if i % 100 == 99: say(f'panoramas {i + 1}/{n}')
    pal, nm = codec.pick_palettes([I[i] for i in np.linspace(0, n - 1, min(n, 40)).astype(int)], fixed=lk_['fixed'], chroma=lk_['chroma'], ramps=lk_['ramps']); say('paletas:', ', '.join(nm))
    k = min(lk.MAXK(n, H // 8), K or (19000 if dm else getattr(L, 'SLICES', 12000))); S = slices.build(I, M, D, pal, k, say); S['depth'] = D
    if preview:
        s = G['cells'].index(G['start']); o = []
        for i in [s] + list(np.linspace(0, n - 1, 5).astype(int)): o += [np.asarray(I[i]), slices.preview(S, i)]
        Image.fromarray(np.concatenate(o)).save(preview)
        grid.save_nav(G, preview.replace('_vistas.png', '.nav.json'))
    return G, S, kinds, W



def spawns(G, D, S, most=16):
    """puntos de aparicion [(celda, angulo)]: los del mapa; si faltan, repartidos lo mas lejos posible entre si"""
    P = G['pos']; r = {}; ok = grid.united(G); bad = np.where(ok, 0, 1e12)      # nada de aparecer en una azotea sin regreso
    for x, y, z, a in D:
        d = (P[:, 0] - x) ** 2 + (P[:, 1] - y) ** 2 + (0 if z is None else ((P[:, 2] - z) * 1.5) ** 2) + bad; i = int(d.argmin())
        if d[i] < (G['st'] * 1.8) ** 2: r.setdefault(i, a)
    own = len(r); s = G['cells'].index(G['start']); r = r or {s if ok[s] else int(np.flatnonzero(ok)[0]): G['ang']}
    while len(r) < min(6, int(ok.sum())):
        d = np.min([np.abs(P - P[i]).sum(1) for i in r], 0) - bad; i = int(d.argmax()); c = int(np.convolve(np.tile(S['depth'][i], 2), np.ones(9), 'same')[64:192].argmax() + 64) % 128; r[i] = -(c * 8 + 4 - 128) / 1024 * 360
    q = list(r.items()); a = P[q[0][0]]; f = max(range(1, len(q)), key=lambda k: np.abs(P[q[k][0]] - a).sum()); q[1], q[f] = q[f], q[1]; return q[:most], own


def fill(G):
    """oleadas repartidas por el mapa cuando este no trae monstruos"""
    o = np.argsort(G['dist']); return [[int(o[int((w * 6 + i + 2) / 20 * (len(o) - 1))]) for i in range(6)] for w in range(3)]
