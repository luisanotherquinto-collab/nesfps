"""RGB -> NES: 4 sub-paletas, tiles 2bpp y un codebook de tiles compartido.
Misma tecnica de DoomNes v12 (codec.py + test10.py) pero en numpy puro: no pide CUDA ni torch."""
import numpy as np

NES = np.array([
 [102,102,102],[0,42,136],[20,18,167],[59,0,164],[92,0,126],[110,0,64],[108,6,0],[86,29,0],[51,53,0],[11,72,0],[0,82,0],[0,79,8],[0,64,77],[0,0,0],[0,0,0],[0,0,0],
 [173,173,173],[21,95,217],[66,64,255],[117,39,254],[160,26,204],[183,30,123],[181,49,32],[153,78,0],[107,109,0],[56,135,0],[12,147,0],[0,143,50],[0,124,141],[0,0,0],[0,0,0],[0,0,0],
 [255,254,255],[100,176,255],[146,144,255],[198,118,255],[243,106,255],[254,110,204],[254,129,112],[234,158,34],[188,190,0],[136,216,0],[92,228,48],[69,224,130],[72,205,222],[79,79,79],[0,0,0],[0,0,0],
 [255,254,255],[192,223,255],[211,210,255],[232,200,255],[251,194,255],[254,196,234],[254,204,197],[247,216,165],[228,229,148],[207,239,150],[189,244,171],[179,243,204],[181,235,242],[184,184,184],[0,0,0],[0,0,0]], np.float32)
BAYER = np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]], np.int32)
PAIRS = [(0,1),(0,2),(0,3),(1,2),(1,3),(2,3)]
G = 32


def lin(c):
    """espacio de color oponente (luma, r-y, b-y)"""
    c = np.asarray(c, np.float32) / 255.
    y = c @ np.array([.30, .59, .11], np.float32)
    return np.stack([y * 1.35, c[..., 0] - y, (c[..., 2] - y) * .75], -1).astype(np.float32)


GRID = lin(np.stack(np.meshgrid(*[np.arange(G)] * 3, indexing='ij'), -1).reshape(-1, 3) * 255. / (G - 1))
tol = lambda c: (np.asarray(c, np.float32) / 255.) ** 2.2
tog = lambda c: np.clip(c, 0, 1) ** (1 / 2.2) * 255.


def gidx(img):
    q = np.clip(np.asarray(img, np.float32) * (G - 1) / 255. + .5, 0, G - 1).astype(np.int32)
    return (q[..., 0] * G + q[..., 1]) * G + q[..., 2]


class Lut:
    """color -> mejor par de tonos + nivel de tramado, mezclando como lo hace la luz"""
    cache = {}

    def __new__(cls, sub, pen=.13):
        k = (tuple(int(x) for x in sub), pen)
        if k in cls.cache: return cls.cache[k]
        s = super().__new__(cls)
        P = NES[list(k[0])]; g = lin(P); T = tol(P); C = []; I = []
        for a, b in PAIRS:
            c = ((g[a] - g[b]) ** 2 * (1, .6, .6)).sum()
            for l in range(9):
                f = l / 8
                C.append(np.append(lin(tog(T[a] * (1 - f) + T[b] * f)), pen * c * f * (1 - f) * 4)); I.append((a, b, l))
        C = np.array(C, np.float32); I = np.array(I, np.uint8)
        e = ((GRID[:, None] - C[None, :, :3]) ** 2 * np.array([1, 3, 3], np.float32)).sum(-1) + C[None, :, 3]
        m = e.argmin(1); s.a, s.b, s.l = I[m].T; s.e = e[np.arange(len(m)), m].astype(np.float32)
        cls.cache[k] = s
        return s


def encode(img, pals, pen=.13):
    """-> (tiles [n,8,8] 0..3, paleta [n]) en orden de lectura"""
    gi = gidx(img); h, w = gi.shape
    gt = gi.reshape(h // 8, 8, w // 8, 8).swapaxes(1, 2).reshape(-1, 8, 8)
    L = [Lut(p, pen) for p in pals]
    pi = np.stack([l.e[gt].sum((1, 2)) for l in L]).argmin(0).astype(np.uint8)
    th = np.tile(BAYER, (2, 2)); out = np.zeros(gt.shape, np.uint8)
    for k, l in enumerate(L):
        m = pi == k; g = gt[m]
        out[m] = np.where(l.l[g] * 2 > th, l.b[g], l.a[g])
    return out, pi


def feats(pat, pi, pals):
    P = NES[np.array(pals)]; n = len(pat); r = []
    TP, YP = tol(P), lin(P)[..., 0]
    for s in range(0, n, 20000):
        p, k = pat[s:s + 20000], pi[s:s + 20000]; m = len(p)
        c = TP[k[:, None, None], p]; y = YP[k[:, None, None], p]
        lo = c.reshape(-1, 4, 2, 4, 2, 3).mean((2, 4)); v = lo.reshape(-1, 2, 2, 2, 2, 3).mean((2, 4))
        r.append(np.concatenate([lin(tog(lo)).reshape(m, -1), lin(tog(v)).reshape(m, -1) * 2,
                                 y.reshape(m, -1) * .22, np.eye(4, dtype=np.float32)[k] * .5], 1).astype(np.float32))
    return np.concatenate(r)


def nearest(X, C, step=4096):
    """(indice, distancia) del centro mas cercano"""
    c2 = (C * C).sum(1); I = np.empty(len(X), np.int64); D = np.empty(len(X), np.float32)
    for s in range(0, len(X), step):
        x = X[s:s + step]; d = x @ C.T; d *= -2; d += c2
        i = d.argmin(1); I[s:s + step] = i
        D[s:s + step] = np.sqrt(np.maximum(d[np.arange(len(x)), i] + (x * x).sum(1), 0))
    return I, D


def group_mean(X, a, k, w=None):
    """media por grupo; los grupos vacios se quedan en NaN"""
    from scipy.sparse import csr_matrix
    w = np.ones(len(X), np.float32) if w is None else w.astype(np.float32)
    M = csr_matrix((w, (a, np.arange(len(X)))), shape=(k, len(X)))
    n = np.bincount(a, w, k).astype(np.float32)
    with np.errstate(all='ignore'):
        return np.asarray(M @ X, np.float32) / n[:, None]


def codebook(pat, pi, pals, limit, weight, log=print, iters=5):
    """funde tiles parecidos hasta que queden `limit`; -> (tiles, indice, paleta)"""
    rng = np.random.default_rng(1); n = len(pat); key = pat.reshape(n, -1)
    full = np.concatenate([key, pi[:, None]], 1)
    v = np.ascontiguousarray(full).view(np.dtype((np.void, full.shape[1]))).ravel()
    _, first, inv = np.unique(v, return_index=True, return_inverse=True); inv = inv.ravel()
    cw = np.bincount(inv, weight).astype(np.float32); up = pat[first]; upi = pi[first]
    kv = np.ascontiguousarray(up.reshape(len(up), -1)).view(np.dtype((np.void, 64))).ravel()
    _, pf, pinv = np.unique(kv, return_index=True, return_inverse=True); pinv = pinv.ravel()
    log(f'  celdas {n}, tiles distintos {len(pf)}, limite {limit}')
    if len(pf) <= limit: return up[pf], pinv[inv], pi
    X = feats(up, upi, pals)
    p = np.minimum(cw, 20); c = rng.choice(len(X), limit // 2, replace=False, p=p / p.sum())
    while len(c) < limit:
        _, d = nearest(X, X[c]); k = min(limit - len(c), max(limit // 4, 1))
        p = d * d * np.minimum(cw, 30) + 1e-12; p[c] = 0; p = p.astype(np.float64)
        c = np.concatenate([c, rng.choice(len(X), k, replace=False, p=p / p.sum())])
    C = X[c].copy()
    for _ in range(iters):
        a, _d = nearest(X, C); m = group_mean(X, a, len(C), cw); ok = ~np.isnan(m[:, 0]); C[ok] = m[ok]
    med = np.unique(nearest(C, X, 1024)[0])
    cp = np.unique(up[med].reshape(len(med), -1), axis=0).reshape(-1, 8, 8)
    if len(cp) < limit:
        _, d = nearest(X, X[med]); have = {x.tobytes() for x in cp}; ex = []
        for i in np.argsort(-(d * d * cw)):
            if len(cp) + len(ex) >= limit: break
            b = up[i].tobytes()
            if b not in have: have.add(b); ex.append(up[i])
        if ex: cp = np.concatenate([cp, np.array(ex)])
    allp = np.concatenate([cp] * 4); allk = np.repeat(np.arange(4, dtype=np.uint8), len(cp))
    a, d = nearest(X, feats(allp, allk, pals), 1024)
    log(f'  -> {len(cp)} tiles, error rms {np.sqrt((d * d * cw).sum() / cw.sum()):.3f}')
    return cp, (a % len(cp))[inv], allk[a][inv]


def planar(pat):
    p = np.asarray(pat, np.uint8).reshape(-1, 8, 8)
    return np.concatenate([np.packbits(p & 1, axis=2)[..., 0], np.packbits(p >> 1, axis=2)[..., 0]], 1).astype(np.uint8)


# ---- sub-paletas: rampas elegidas a ojo; la busqueda libre se iba a oliva, turquesa y rosa
STEEL, AMBER = [0x0F, 0x2D, 0x00, 0x10], [0x0F, 0x2D, 0x17, 0x27]
RAMPS = {
    'verde': [0x0F, 0x2D, 0x1A, 0x2A], 'azul': [0x0F, 0x2D, 0x11, 0x3D], 'rojo': [0x0F, 0x06, 0x16, 0x26],
    'cafe': [0x0F, 0x07, 0x17, 0x27], 'cafe-gris': [0x0F, 0x07, 0x17, 0x10], 'cafe-oscuro': [0x0F, 0x2D, 0x07, 0x17],
    'lava': [0x0F, 0x16, 0x27, 0x37], 'oliva': [0x0F, 0x08, 0x18, 0x28], 'verde-oscuro': [0x0F, 0x09, 0x19, 0x10],
    'azul-gris': [0x0F, 0x01, 0x2D, 0x10], 'morado': [0x0F, 0x04, 0x14, 0x10],
    'blanco': [0x0F, 0x00, 0x10, 0x30], 'sepia': [0x0F, 0x07, 0x00, 0x37], 'hierro': [0x0F, 0x07, 0x00, 0x10], 'oxido': [0x0F, 0x07, 0x17, 0x37], 'sangre': [0x0F, 0x07, 0x16, 0x26], 'pasto': [0x0F, 0x07, 0x19, 0x29], 'pantano': [0x0F, 0x07, 0x18, 0x28], 'cielo': [0x0F, 0x07, 0x00, 0x21],
    'verde-gris': [0x0F, 0x2D, 0x0B, 0x1A], 'azul-noche': [0x0F, 0x02, 0x12, 0x22],
}


OLD = [k for k in RAMPS if k not in ('blanco', 'sepia', 'hierro', 'oxido', 'sangre', 'pasto', 'pantano', 'cielo')]


def pick_palettes(imgs, fixed=(STEEL, AMBER), pen=.13, sample=9000, chroma=40, ramps=None):
    """paletas 0 y 1 fijas (las usa la barra de estado); 2 y 3 salen de RAMPS por menor error"""
    T = np.concatenate([i.reshape(i.shape[0] // 8, 8, i.shape[1] // 8, 8, 3).swapaxes(1, 2).reshape(-1, 8, 8, 3) for i in imgs])
    T = T[np.random.default_rng(0).permutation(len(T))[:sample]]
    # lo muy colorido pesa mas: que el nukage siga verde y la alfombra azul
    q = T / 255.; y = q @ np.array([.3, .59, .11], np.float32); w = 1 + chroma * np.clip(np.abs(q - y[..., None]).max(-1).mean((1, 2)) - .12, 0, 1)
    gi = gidx(T).reshape(len(T), -1); err = lambda p: Lut(p, pen).e[gi].sum(1) * w
    E = {k: err(RAMPS[k]) for k in ramps or OLD}; b = np.min([err(p) for p in fixed], 0); best = None; K = list(ramps or OLD)
    for i in range(len(K)):
        for j in range(i + 1, len(K)):
            e = np.minimum(np.minimum(b, E[K[i]]), E[K[j]]).sum()
            if best is None or e < best[0]: best = (e, K[i], K[j])
    return [list(p) for p in fixed] + [RAMPS[best[1]], RAMPS[best[2]]], best[1:]
