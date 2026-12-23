"""Modelos .mdl de GoldSrc (version 10): huesos, animaciones, mallas y texturas, dibujados a sprite."""
import math, struct
import numpy as np, numba as nb


def _val(b, o, k):
    """valor animado del cuadro k (cadenas valid/total)"""
    while True:
        v, t = b[o], b[o + 1]
        if t > k: break
        if t == 0: return 0
        k -= t; o += 2 * (v + 1)
    return struct.unpack_from('<h', b, o + 2 * (k + 1 if v > k else v))[0]


def _mat(p, r):
    """angulos XYZ en radianes + posicion -> 3x4"""
    (sx, sy, sz), (cx, cy, cz) = np.sin(r), np.cos(r)
    return np.array([[cy * cz, sx * sy * cz - cx * sz, cx * sy * cz + sx * sz, p[0]], [cy * sz, sx * sy * sz + cx * cz, cx * sy * sz - sx * cz, p[1]], [-sy, sx * cy, cx * cy, p[2]]])


class Mdl:
    def __init__(s, src, path):
        b = s.b = src[path]; g = lambda o, f='<i': struct.unpack_from(f, b, o)
        if b[:4] != b'IDST' or g(4)[0] != 10: raise ValueError(f'{path}: no es un modelo de GoldSrc')
        nb_, bi = g(140, '<2i'); s.bones = [(struct.unpack_from('<32si', b, bi + i * 112), np.array(struct.unpack_from('<6f', b, bi + i * 112 + 64)), np.array(struct.unpack_from('<6f', b, bi + i * 112 + 88))) for i in range(nb_)]; s.par = [q[0][1] for q in s.bones]
        n, si = g(164, '<2i'); ng, gi = g(172, '<2i'); s.seq = []
        for i in range(n):
            o = si + i * 176; s.seq.append(dict(name=b[o:o + 32].split(b'\0')[0].decode('latin1').lower(), act=g(o + 36)[0], w=g(o + 40)[0], n=g(o + 56)[0], blends=g(o + 120)[0], anim=g(o + 124)[0], grp=g(o + 156)[0]))
        s.grp = {0: b}
        for i in range(1, ng):
            k = f'{path[:-4]}{i:02d}.mdl'
            if k in src: s.grp[i] = src[k]
        t = b; nt = g(180)[0]
        if not nt: t = src[path[:-4] + 't.mdl']                          # texturas en archivo aparte
        nt, ti = struct.unpack_from('<2i', t, 180); nr, nf, ri = struct.unpack_from('<3i', t, 192); s.tex = []; s.ref = struct.unpack_from(f'<{nr}h', t, ri) if nr else ()
        for i in range(nt):
            o = ti + i * 80; fl, w, h, d = struct.unpack_from('<4i', t, o + 64); im = np.frombuffer(t, np.uint8, w * h, d).reshape(h, w); p = np.frombuffer(t, np.uint8, 768, d + w * h).reshape(256, 3).astype(np.float32)
            s.tex.append((p[im], ~((im == 255) & bool(fl & 0x40)), fl))
        nbp, pi = g(204, '<2i'); s.parts = [struct.unpack_from('<64s3i', b, pi + i * 76)[1:] for i in range(nbp)]; s.name = path

    def pick(s, acts=(), names=()):
        """secuencia por actividad (la de mas peso) o por nombre"""
        for a in acts:
            q = [i for i, e in enumerate(s.seq) if e['act'] == a and e['grp'] in s.grp]; q = [i for i in q if not any(x in s.seq[i]['name'] for x in ('repel', 'crouch', 'limp', 'hurt'))] or q
            if q: return max(q, key=lambda i: s.seq[i]['w'])
        for n in names:
            for i, e in enumerate(s.seq):
                if n in e['name'] and e['grp'] in s.grp: return i
        return None

    def pose(s, q, f):
        """matrices de los huesos en la secuencia q, fraccion f (0..1), sin desplazamiento horizontal"""
        e = s.seq[q]; b = s.grp[e['grp']]; k = min(e['n'] - 1, max(0, round(f * (e['n'] - 1)))); o = e['anim'] + (e['blends'] // 2) * len(s.bones) * 12; M = []
        for i, (h, v, c) in enumerate(s.bones):
            x = v.copy(); a = struct.unpack_from('<6H', b, o + i * 12)
            for j in range(6):
                if a[j]: x[j] += _val(b, o + i * 12 + a[j], k) * c[j]
            if s.par[i] < 0: x[:2] = v[:2]
            m = _mat(x[:3], x[3:]); p = s.par[i]
            if p >= 0: A = M[p]; m = np.concatenate([A[:, :3] @ m[:, :3], (A[:, :3] @ m[:, 3] + A[:, 3])[:, None]], 1)
            M.append(m)
        return np.array(M)

    def mesh(s, M, body=None):
        """-> [(vertices [n,3,3], normales, uv, textura)] con la pose puesta; body: que variante de cada parte"""
        b = s.b; out = []
        for pi, (nm, base, mi) in enumerate(s.parts):
            o = mi + (body or {}).get(pi, 0) % max(nm, 1) * 112; nme, mei, nv, vi, vx, nn, ni, nx = struct.unpack_from('<8i', b, o + 72)
            if not nv: continue
            vb = np.frombuffer(b, np.uint8, nv, vi); V = np.frombuffer(b, '<f4', nv * 3, vx).reshape(-1, 3); nbn = np.frombuffer(b, np.uint8, nn, ni); N = np.frombuffer(b, '<f4', nn * 3, nx).reshape(-1, 3)
            V = np.einsum('nij,nj->ni', M[vb][:, :, :3], V) + M[vb][:, :, 3]; N = np.einsum('nij,nj->ni', M[nbn][:, :, :3], N)
            for i in range(nme):
                _, tr, sk, _, _ = struct.unpack_from('<5i', b, mei + i * 20); T = []
                while True:
                    c = struct.unpack_from('<h', b, tr)[0]; tr += 2
                    if not c: break
                    a = np.frombuffer(b, '<i2', abs(c) * 4, tr).reshape(-1, 4); tr += abs(c) * 8
                    for j in range(2, len(a)): T.append((a[0], a[j - 1], a[j]) if c < 0 else (a[j - 2], a[j - 1], a[j]) if j % 2 == 0 else (a[j - 1], a[j - 2], a[j]))
                if not T: continue
                T = np.array(T); t = s.tex[s.ref[sk] if sk < len(s.ref) else sk]; out.append((V[T[..., 0]], N[T[..., 1]], T[..., 2:].astype(float), t))
        return out


def _paint(ms, proj, W, H, light, ss):
    im = np.zeros((H * ss, W * ss, 4)); zb = np.full((H * ss, W * ss), 1e18)
    for v, n, uv, (rgb, ok, fl) in ms:
        X, Y, Z = proj(v); lt = np.ones(X.shape) if fl & 4 else light(n); _ras(X * ss, Y * ss, Z, uv, lt, rgb, ok, bool(fl & 2), im, zb)
    q = im.reshape(H, ss, W, ss, 4).mean((1, 3)); M = q[..., 3]; return q[..., :3] / np.maximum(M, 1e-3)[..., None], M


def side(m, q, f, yaw=18., ss=3, gain=1.5, floor=None, body=None):
    """de cuerpo entero, 1 px = 1 unidad, pies en la ultima fila. yaw 0 = de frente"""
    ms = m.mesh(m.pose(q, f), body); a = math.radians(yaw); c, s_ = math.cos(a), math.sin(a); R = lambda v: (v[..., 0] * c - v[..., 1] * s_, v[..., 0] * s_ + v[..., 1] * c, v[..., 2])
    A = [R(v) for v, *_ in ms]; y0 = math.floor(min(p[1].min() for p in A)) - 1; W = int(math.ceil(max(p[1].max() for p in A)) + 1 - y0); top = math.ceil(max(p[2].max() for p in A)) + 1; z0 = min(p[2].min() for p in A) if floor is None else floor; H = max(6, int(math.ceil(top - z0)))
    l = np.array([.72, -.38, .58]); lit = lambda n: .5 + .65 * np.clip(np.stack(R(n), -1) @ l, 0, 1)
    C, M = _paint(ms, lambda v: (lambda p: (p[1] - y0, top - p[2], -p[0]))(R(v)), W, H, lit, ss); return np.clip(C * gain, 0, 255).astype(np.float32), M.astype(np.float32), float(-y0)


def view(m, q, f, ss=3, gain=1.5, F=163., up=0., body=None):
    """arma en primera persona: camara en el origen mirando a +x"""
    ms = m.mesh(m.pose(q, f), body); lit = lambda n: .5 + .65 * np.clip(n @ np.array([-.5, .3, .8]), 0, 1)
    P = lambda v: (120 - v[..., 1] / np.maximum(v[..., 0], 2.5) * F, 88 - (v[..., 2] + up) / np.maximum(v[..., 0], 2.5) * F, v[..., 0])
    ms = [(v[k], n[k], u[k], t) for v, n, u, t in ms for k in [(v[..., 0] > 1.5).all(1)] if k.any()]
    C, M = _paint(ms, P, 240, 176, lit, ss); return np.clip(C * gain, 0, 255).astype(np.float32), M.astype(np.float32), 120.


@nb.njit(cache=True)
def _ras(X, Y, Z, uv, lt, rgb, ok, chrome, im, zb):
    H, W = zb.shape; th, tw = ok.shape
    for t in range(len(X)):
        x0, x1, x2 = X[t]; y0, y1, y2 = Y[t]; d = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(d) < 1e-9: continue
        for y in range(max(0, int(min(y0, y1, y2))), min(H, int(max(y0, y1, y2)) + 2)):
            for x in range(max(0, int(min(x0, x1, x2))), min(W, int(max(x0, x1, x2)) + 2)):
                px = x + .5; py = y + .5; u = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / d; v = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / d; w = 1 - u - v
                if u < -1e-6 or v < -1e-6 or w < -1e-6: continue
                z = Z[t, 0] * w + Z[t, 1] * u + Z[t, 2] * v
                if z >= zb[y, x]: continue
                s = uv[t, 0, 0] * w + uv[t, 1, 0] * u + uv[t, 2, 0] * v; r = uv[t, 0, 1] * w + uv[t, 1, 1] * u + uv[t, 2, 1] * v; l = lt[t, 0] * w + lt[t, 1] * u + lt[t, 2] * v
                if chrome: s = tw * min(.95, l * .8); r = th * .5
                a = min(max(int(r), 0), th - 1); b = min(max(int(s), 0), tw - 1)
                if not ok[a, b]: continue
                zb[y, x] = z
                for q in range(3): im[y, x, q] = rgb[a, b, q] * l
                im[y, x, 3] = 1
