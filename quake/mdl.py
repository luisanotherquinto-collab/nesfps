"""Modelos .mdl de Quake dibujados a sprite, con su piel y sombreado"""
import math, struct
import numpy as np, numba as nb


class Mdl:
    def __init__(s, b, pal, cm):
        h = struct.unpack_from('<4si3f3ff3fiiiiiiif', b); sc, og = np.array(h[2:5]), np.array(h[5:8]); ns, w, hh, nv, nt, nf = h[12:18]; p = 84; s.w = w; s.skin = None
        for _ in range(ns):
            g = struct.unpack_from('<i', b, p)[0]; p += 4; n = 1
            if g: n = struct.unpack_from('<i', b, p)[0]; p += 4 + 4 * n
            if s.skin is None: s.skin = np.frombuffer(b, np.uint8, w * hh, p).reshape(hh, w)
            p += n * w * hh
        st = np.frombuffer(b, '<i4', nv * 3, p).reshape(-1, 3); p += 12 * nv; tr = np.frombuffer(b, '<i4', nt * 4, p).reshape(-1, 4); p += 16 * nt
        s.tri = tr[:, 1:].astype(np.int64); uv = np.stack([st[s.tri, 1], st[s.tri, 2]], -1).astype(np.float64); uv[..., 0] += ((tr[:, 0] == 0)[:, None] & (st[s.tri, 0] != 0)) * (w // 2); s.uv = uv + .5; s.f = {}
        def one(p): v = np.frombuffer(b, np.uint8, nv * 4, p + 24).reshape(-1, 4)[:, :3]; s.f.setdefault(b[p + 8:p + 24].split(b'\0')[0].decode('latin1'), v * sc + og); return p + 24 + 4 * nv
        for _ in range(nf):
            g = struct.unpack_from('<i', b, p)[0]; p += 4
            if g == 0: p = one(p)
            else:
                k = struct.unpack_from('<i', b, p)[0]; p += 12 + 4 * k
                for _ in range(k): p = one(p)
        s.pal, s.cm = pal, cm

    def frame(s, n): return s.f.get(n) if n in s.f else list(s.f.values())[0]

    def _draw(s, X, Y, Z, V, W, H, gain):
        a = V[s.tri]; n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); vn = np.zeros_like(V)
        for k in range(3): np.add.at(vn, s.tri[:, k], n)
        vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-9)[:, None]; return vn


def side(m, name, yaw=18., ss=3, gain=2.1, floor=-24.):
    """monstruo de frente (un poco girado): 1 px = 1 unidad. -> dibujo con los pies en la ultima fila"""
    V = m.frame(name).astype(np.float64); a = math.radians(yaw); c, s_ = math.cos(a), math.sin(a); x = V[:, 0] * c - V[:, 1] * s_; y = V[:, 0] * s_ + V[:, 1] * c; z = V[:, 2]
    x0 = math.floor(y.min()) - 1; W = int(math.ceil(y.max()) + 1 - x0); top = math.ceil(z.max()) + 1; H = max(8, int(top - floor)); im = np.zeros((H * ss, W * ss, 4), np.float64)
    vn = m._draw(None, None, None, np.stack([x, y, z], 1), 0, 0, 1); lt = np.abs(vn @ np.array([.75, -.35, .56])) if False else np.clip(-(vn @ np.array([.72, -.38, .58])), -1, 1)
    if lt.mean() < 0: lt = -lt
    lt = .55 + .6 * np.clip(lt, 0, 1); _ras((y - x0) * ss, (top - z) * ss, -x, m.tri, m.uv, lt, m.skin, m.pal, im)
    return _down(im, ss, gain) + (float(-x0),)


def view(m, name, ss=3, gain=1.6, F=163., cx=0., up=2.):
    """arma en primera persona, camara en el origen mirando a +x"""
    V = m.frame(name).astype(np.float64); x = np.maximum(V[:, 0] + 0., 3.); X = 80 + cx - V[:, 1] / x * F; Y = 88 - (V[:, 2] + up) / x * F; im = np.zeros((176 * ss, 160 * ss, 4), np.float64)
    vn = m._draw(None, None, None, V, 0, 0, 1); lt = vn @ np.array([-.5, .3, .8]); lt = -lt if lt.mean() < 0 else lt
    _ras(X * ss, Y * ss, x, m.tri, m.uv, .55 + .6 * np.clip(lt, 0, 1), m.skin, m.pal, im); return _down(im, ss, gain) + (80.,)


def _down(im, ss, gain):
    h, w = im.shape[0] // ss, im.shape[1] // ss; q = im.reshape(h, ss, w, ss, 4).mean((1, 3)); M = q[..., 3]; return np.clip(q[..., :3] / np.maximum(M, 1e-3)[..., None] * gain, 0, 255).astype(np.float32), M.astype(np.float32)


@nb.njit(cache=True)
def _ras(X, Y, Z, tri, uv, lt, skin, pal, im):
    H, W = im.shape[:2]; zb = np.full((H, W), 1e18)
    for t in range(len(tri)):
        a, b, c = tri[t]; d = (X[b] - X[a]) * (Y[c] - Y[a]) - (X[c] - X[a]) * (Y[b] - Y[a])
        if abs(d) < 1e-9: continue
        for y in range(max(0, int(min(Y[a], Y[b], Y[c]))), min(H, int(max(Y[a], Y[b], Y[c])) + 2)):
            for x in range(max(0, int(min(X[a], X[b], X[c]))), min(W, int(max(X[a], X[b], X[c])) + 2)):
                px = x + .5; py = y + .5; u = ((px - X[a]) * (Y[c] - Y[a]) - (X[c] - X[a]) * (py - Y[a])) / d; v = ((X[b] - X[a]) * (py - Y[a]) - (px - X[a]) * (Y[b] - Y[a])) / d; w = 1 - u - v
                if u < -1e-6 or v < -1e-6 or w < -1e-6: continue
                z = Z[a] * w + Z[b] * u + Z[c] * v
                if z >= zb[y, x]: continue
                zb[y, x] = z; s = uv[t, 0, 0] * w + uv[t, 1, 0] * u + uv[t, 2, 0] * v; r = uv[t, 0, 1] * w + uv[t, 1, 1] * u + uv[t, 2, 1] * v
                k = skin[min(max(int(r), 0), skin.shape[0] - 1), min(max(int(s), 0), skin.shape[1] - 1)]; l = 1. if k >= 224 else lt[a] * w + lt[b] * u + lt[c] * v
                for q in range(3): im[y, x, q] = pal[k, q] * l
                im[y, x, 3] = 1
