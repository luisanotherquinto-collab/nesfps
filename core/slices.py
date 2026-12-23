"""Biblioteca de slices: cada columna de 8 px de cada panorama se cambia por la mas parecida de K,
cuidando con Viterbi que las orillas vecinas empaten. Port a CPU de world.py de DoomNes v12."""
import numpy as np, numba as nb
from . import codec

BANDS = {22: (0, 6, 12, 22), 11: (0, 4, 7, 11)}      # 3 franjas -> 3 zonas CHR de 256 KB = 48384 tiles; 11 filas = pantalla dividida
LIMIT, EDGE, DIM, EDIM = 63 * 256, .8, 144, 40


def _raw(img, wall):
    h = len(img) // 2; x = codec.lin(img.reshape(h, 2, 512, 2, 3).astype(np.float32).mean((1, 3)))
    w = wall.reshape(h, 2, 512, 2).mean((1, 3), dtype=np.float32)[..., None] * EDGE
    return np.concatenate([x, w], -1).reshape(h, 128, 4, 4).transpose(1, 0, 2, 3)    # 128,alto,4,4


def _pca(S, d):
    S = S - S.mean(0); _, V = np.linalg.eigh(S.T @ S); return V[:, ::-1][:, :d].astype(np.float32).copy()


@nb.njit(cache=True)
def _viterbi(dv, lf, rt, tl, tr, w):
    n, M, D = lf.shape; cost = dv[0].copy(); bk = np.zeros((n, M), np.int64)
    for i in range(1, n):
        new = np.empty(M, np.float32)
        for b in range(M):
            be = np.float32(1e30)
            for a in range(M):
                s = np.float32(0)
                for k in range(D):
                    q = rt[i - 1, a, k] - lf[i, b, k] - tr[i - 1, k] + tl[i, k]; s += q * q
                s = cost[a] + s * w
                if s < be: be = s; bk[i, b] = a
            new[b] = be + dv[i, b]
        cost = new
    r = np.zeros(n, np.int64); r[-1] = cost.argmin()
    for i in range(n - 1, 0, -1): r[i - 1] = bk[i, r[i]]
    return r


def build(imgs, walls, depth, pals, K, log=print, pen=.13):
    n = len(imgs); R = imgs.shape[1] // 8; bands = BANDS[R]; rng = np.random.default_rng(1)
    s = [_raw(imgs[i], walls[i]) for i in rng.permutation(n)[:min(n, 60)]]
    S = np.concatenate(s); P = _pca(S.reshape(len(S), -1), DIM); Q = _pca(np.concatenate([S[:, :, 0], S[:, :, 3]]).reshape(-1, S.shape[1] * 4), EDIM)
    X = np.empty((n * 128, DIM), np.float32); E0 = np.empty((n * 128, EDIM), np.float32); E3 = E0.copy()
    for i in range(n):
        r = _raw(imgs[i], walls[i]); j = slice(i * 128, i * 128 + 128)
        X[j] = r.reshape(128, -1) @ P; E0[j] = r[:, :, 0].reshape(128, -1) @ Q; E3[j] = r[:, :, 3].reshape(128, -1) @ Q
    K = min(K, len(X) // 2)
    c = X[rng.choice(len(X), K // 3, replace=False)]
    while len(c) < K:
        _, d = codec.nearest(X, c); p = (d * d + 1e-9).astype(np.float64)
        c = np.concatenate([c, X[rng.choice(len(X), min(K - len(c), K // 4 + 1), replace=False, p=p / p.sum())]])
    for _ in range(6):
        a, d = codec.nearest(X, c); m = codec.group_mean(X, a, len(c)); ok = ~np.isnan(m[:, 0]); c[ok] = m[ok]
    mm = np.unique(codec.nearest(c, X, 512)[0]); B = X[mm]; b2 = (B * B).sum(1)
    log(f'biblioteca: {len(mm)} slices para {len(X)} columnas')
    M = min(12, len(mm)); lists = np.empty((n, 128), np.int64); lf, rt = E0[mm], E3[mm]
    for i in range(n):
        j = slice(i * 128, i * 128 + 128); x = X[j]; d = (x @ B.T) * -2 + b2 + (x * x).sum(1)[:, None]
        di = np.argpartition(d, M - 1, axis=1)[:, :M]; dv = np.take_along_axis(d, di, 1).astype(np.float32)
        r = _viterbi(dv, lf[di], rt[di], E0[j], E3[j], 1.5); lists[i] = di[np.arange(128), r]
    log('listas con costuras (Viterbi) listas')
    # tiles
    m = len(mm); strip = np.stack([imgs[q // 128][:, (q % 128) * 8:(q % 128) * 8 + 8] for q in mm], 1).reshape(R * 8, -1, 3)
    p, q = codec.encode(strip, pals, pen); p = p.reshape(R, m, 8, 8); q = q.reshape(R, m)
    use = np.bincount(lists.ravel(), minlength=m); w = (1 + np.minimum(use, 40) * .1).astype(np.float32)
    ti = np.zeros((R, m), np.int64); tk = np.zeros((R, m), np.uint8); cp = []
    for a, b in zip(bands, bands[1:]):
        u, t, k = codec.codebook(p[a:b].reshape(-1, 8, 8), q[a:b].ravel(), pals, LIMIT, np.tile(w, b - a), log)
        ti[a:b] = t.reshape(b - a, m); tk[a:b] = k.reshape(b - a, m); cp.append(u)
    return dict(lists=lists, ti=ti, tk=tk, chr=cp, sdepth=depth.reshape(-1)[mm], bands=bands, pal=pals)


def preview(W, i):
    """panorama i tal como lo va a ensenar la NES """
    o = np.zeros((len(W['ti']) * 8, 1024, 3), np.uint8); B = W['bands']; C = codec.NES[np.array(W['pal'])].astype(np.uint8)
    for b, (r0, r1) in enumerate(zip(B, B[1:])):
        for r in range(r0, r1):
            t = W['chr'][b][W['ti'][r, W['lists'][i]]]; k = W['tk'][r, W['lists'][i]]
            o[r * 8:r * 8 + 8] = C[k[:, None, None], t].transpose(1, 0, 2, 3).reshape(8, 1024, 3)
    return o
