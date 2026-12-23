"""Mapa Build (Duke Nukem 3D v7, LameDuke v5) caminable + panoramas cilindricos por portales.
1 unidad = 16 unidades Build = 256 de altura: queda a la escala de Doom. Norte hacia arriba (la Y de Build va al reves)."""
import collections, math
import numpy as np, numba as nb
from .files import Map, Art, defines

EYE = 40.
DOOR = {9, 20, 21, 22, 23, 25, 26, 28, 29, 31, 32}
LIFT = {15, 16, 17, 18, 19}
BREAK = ('GLASS', 'GLASS2', 'GLASS3', 'STAINGLASS1', 'OJ', 'W_FORCEFIELD', 'BIGFORCE', 'FANSPRITE', 'FAN', 'PLEXIGLASS', 'MASKWALL4', 'SLOTDOOR', 'DOORSHOCK')
# cielo de 8 paneles: que tile extra toca en cada uno
PSKY = {'LA': (0, 1, 2, 1, 3, 4, 0, 2), 'MOONSKY1': (0, 1, 2, 3, 0, 2, 1, 3), 'BIGORBIT1': (0, 0, 4, 0, 0, 1, 2, 3)}


def tag(v): v = int(v); return 0 if v in (32767, -1, 65535) else v & 0x3fff


class Level:
    def __init__(s, src, art, name, log=print):
        k = name.upper() + '.MAP'
        if k not in src: raise SystemExit(f'El mapa {name} no esta')
        s.name = name; s.art = art; M = s.map = Map(src[k], name); s.D = D = defines(src); s.lame = M.ver == 5; S, W, P = M.sec, M.wal, M.spr; s.nw = len(W); s.ns = len(S)
        s.LOOK = dict(target=.17, sat=1.15, gamma=.66, chroma=22, ramps=['verde', 'azul', 'rojo', 'cafe', 'cafe-gris', 'cafe-oscuro', 'azul-gris', 'azul-noche', 'verde-gris', 'morado', 'blanco'], black=False)
        # geometria
        s.vx = np.stack([W['x'] / 16., -W['y'] / 16.], 1); s.p2 = W['p2'].astype(np.int64); s.nx = W['ns'].astype(np.int32); s.nx[(s.nx >= s.ns)] = -1
        s.sw = np.stack([S['wp'], S['wp'].astype(int) + S['wn']], 1).astype(np.int32); own = np.zeros(s.nw, np.int32)
        for i, (a, b) in enumerate(s.sw): own[a:b] = i
        s.own = own; s.z = np.stack([-S['fz'] / 256., -S['cz'] / 256.], 1); se = P[P['pic'] == D.get('SECTOREFFECTOR', 1)]; s.se = se
        s.g = np.zeros((s.ns, 2)); s.g[:, 0] = np.where(S['fst'] & 2, -S['fh'] / 4096., 0); s.g[:, 1] = np.where(S['cst'] & 2, -S['ch'] / 4096., 0)
        s.slid = {i for i in range(s.ns) if tag(S['lo'][i]) in (9, 25, 26)}; s._doors(log); s._links(se); s._tiles(); s._decor()
        # paredes que paran al jugador
        brk = [D[n] for n in BREAK if n in D]; brk = {b + i for b in brk for i in range(3)}; mk = (W['st'] & 1) > 0; s.lf = np.where((s.nx < 0) | (mk & ~np.isin(W['over'], list(brk))), 1, 0).astype(np.int32)
        for i in range(s.nw):
            if s.lf[i] and s.nx[i] >= 0 and (own[i] in s.gone or s.nx[i] in s.gone): s.lf[i] = 0
        void = (S['fst'] & 1) > 0                                 # piso de cielo: es el vacio, no se camina
        if not void[M.start[4]]: s.lf[(s.nx >= 0) & void[np.maximum(s.nx, 0)]] = 1
        x, y, z, a, c = M.start; x, y = x / 16. + .13, -y / 16. + .17; k = s.at(x, y, -z / 256. - EYE); k = c if k < 0 else k; s.start = (x, y, s.floor(k, x, y), -a / 2048 * 360)
        from core.grid import flood                               # ultimo recurso si el inicio queda encerrado: pisos que mueve un SE 31
        if s.ns > 12 and len(flood(s, 64, s.start[:2], 60)[0]) < 40: s.mov[[int(p['sec']) for p in se if p['lo'] == 31]] = True
        log(f'{name}: MAP v{M.ver}, {s.ns} sectores, {s.nw} paredes, {len(P)} sprites, {s.nopen} puertas abiertas, {len(s.tele)} teletransportes, {len(s.lift)} elevadores')

    def _doors(s, log):
        S, W = s.map.sec, s.map.wal; s.gone = set(); s.nopen = 0; s.mov = np.zeros(s.ns, np.bool_); z0 = s.z.copy(); s.alt = {}
        for i in range(s.ns):
            t = tag(S['lo'][i]); a, b = s.sw[i]; nb_ = {int(n) for n in s.nx[a:b] if n >= 0 and n != i}
            if t in LIFT or t == 2: s.mov[i] = True                  # elevador, o nadando: cualquier escalon
            if t == 9: s._startrek(a, b); s.nopen += 1; continue
            if t not in DOOR or not nb_: continue
            op = [n for n in nb_ if z0[n, 1] - z0[n, 0] >= 40]; h = z0[i, 1] - z0[i, 0]; big = min((z0[n, 1] - z0[n, 0] for n in op), default=0)
            if not op or (t not in (23,) and h >= min(big * .75, 44)): continue
            f = max(z0[n, 0] for n in op); c = min(z0[n, 1] for n in op)
            if c - f < 40: n = max(op, key=lambda n: z0[n, 1] - z0[n, 0]); f, c = z0[n]
            if t == 20: f = z0[i, 0] if c - z0[i, 0] >= 40 else f
            s.z[i] = f, c; s.g[i] = 0; s.nopen += 1; s.gone.add(i)
        # pilas de puertas: una pegada a otra que tambien estaba cerrada
        for _ in range(3):
            for i in range(s.ns):
                if s.z[i, 1] - s.z[i, 0] < 24 and tag(S['lo'][i]) in DOOR:
                    op = [int(n) for n in s.nx[s.sw[i, 0]:s.sw[i, 1]] if n >= 0 and s.z[n, 1] - s.z[n, 0] >= 40]
                    if op: s.z[i] = s.z[op[0]]; s.g[i] = 0; s.gone.add(i); s.nopen += 1

    def _startrek(s, a, b):
        """puerta lotag 9: las dos puntas del centro se retraen por el riel"""
        V = s.vx; c = V[a:b].mean(0); f = [i for i in range(a, b) if abs(V[i, 0] - c[0]) < .6 or abs(V[i, 1] - c[1]) < .6][:2]; mv = []
        for j in f:
            p = j - 1 if j > a else b - 1; q = s.p2[j]; r = s.p2[q]; m = (V[p] + V[q]) / 2 - V[j]; k = 0 if abs(m[0]) > .05 else 1; d = V[r][k] - V[q][k]
            for i in (j, p, q): mv.append((V[i].copy(), k, d))
        for v, k, d in mv:
            for i in np.flatnonzero((np.abs(V - v) < .01).all(1)): V[i, k] = v[k] + d

    def _links(s, se):
        """SE 7 (teletransporte y agua) y SE 17 (elevador que salta de piso)"""
        S = s.map.sec; s.tele = {}; s.lift = {}; s.dive = {}
        for lo in (7, 17):
            by = collections.defaultdict(list)
            for p in se[se['lo'] == lo]: by[int(p['hi'])].append(p)
            for q in by.values():
                if len(q) < 2: continue
                for p, o in ((q[0], q[1]), (q[1], q[0])):
                    a, b = int(p['sec']), int(o['sec'])
                    if not (0 <= a < s.ns and 0 <= b < s.ns) or a == b: continue
                    d = (int(o['x']) - int(p['x'])) / 16., -(int(o['y']) - int(p['y'])) / 16.; e = (b, *d, int(o['x']) / 16. + .13, -int(o['y']) / 16. + .17)
                    if lo == 17: s.lift[a] = e; s.mov[a] = True
                    elif tag(S['lo'][a]) in (1, 2): s.dive[a] = e
                    else: s.tele[a] = e

    # ---- caminar
    def at(s, x, y, z): return _find(x, y, z, s.sw, s.vx, s.p2, s.z, s.g)
    def floor(s, k, x, y): return float(_zat(k, 0, x, y, s.z, s.g, s.sw, s.vx, s.p2))

    def move(s, x0, y0, z0, x1, y1):
        k = s.at(x0, y0, z0)
        if k < 0: return None
        r, e, z = _walk(x0, y0, x1, y1, k, s.sw, s.vx, s.p2, s.nx, s.z, s.g, s.lf, s.mov)
        if not r:                                                  # puerta corrediza cerrada (9, 25, 26): se cruza de lado a lado
            if e not in s.slid: return None
            q = s.at(x1, y1, z0)
            if q < 0 or q in s.slid or q == k or not _find1(q, x1, y1, s.sw, s.vx, s.p2) or abs(s.floor(q, x1, y1) - z0) > 34: return None
            return 'ok', s.floor(q, x1, y1)
        if e in s.tele and e != k: b, _, _, x, y = s.tele[e]; return 'tele', (x, y, s.floor(b, x, y))
        return 'ok', z

    def ride(s, x, y, z):
        """elevador SE 17 o zambullida: a donde lleva empujar contra la pared"""
        k = s.at(x, y, z); e = s.lift.get(k) or s.dive.get(k)
        if not e: return None
        b, dx, dy, ox, oy = e; X, Y = x + dx, y + dy
        if _find1(b, X, Y, s.sw, s.vx, s.p2) and s.clear(X, Y, s.floor(b, X, Y)): return X, Y, s.floor(b, X, Y)
        return (ox, oy, s.floor(b, ox, oy)) if k in s.lift else None

    def tight(s, x, y, z): return _clear(x, y, z, 5., s.vx, s.p2, s.nx, s.own, s.z, s.lf)
    def clear(s, x, y, z): return _clear(x, y, z, 11., s.vx, s.p2, s.nx, s.own, s.z, s.lf)

    # ---- dibujo
    def _id(s, pic, pal):
        pic = int(pic); pal = int(pal) if int(pal) in s.art.look else 0
        if (pic, pal) not in s._t:
            a = s.art.tile(pic, pal)
            if a is None: return -1
            from core.look import flatten_index
            m = a == 255; q = flatten_index(np.where(m, np.bincount(a[~m], minlength=256).argmax() if (~m).any() else 0, a).astype(np.uint8), s.art.pal, 5); s._t[pic, pal] = len(s._l); s._l.append(np.where(m, 255, q).astype(np.uint8))
        return s._t[pic, pal]

    def _tiles(s):
        S, W = s.map.sec, s.map.wal; s._t = {}; s._l = []; I = s._id; wp = W['pal'] if 'pal' in W.dtype.names else np.zeros(s.nw, int); q = np.zeros((s.nw, 12), np.int32)
        for i, w in enumerate(W):
            n = int(w['nw']); lw = i if not (w['st'] & 2 and 0 <= n < s.nw) else n; l = W[lw]
            q[i] = I(w['pic'], wp[i]), I(l['pic'], wp[lw]), I(w['over'], wp[i]) if w['st'] & 48 and w['over'] > 0 else -1, w['st'], w['sh'], w['xr'], w['yr'], w['xp'], w['yp'], l['st'], l['sh'], int(l['yp']) * 1000 + int(l['xp'])
        s.wq = q; s.fq = np.zeros((s.ns, 4), np.int32); s.sky = -np.ones((s.ns, 2, 8), np.int32)
        for i, c in enumerate(S):
            s.fq[i] = I(c['fp'], c['fpal']), I(c['cp'], c['cpal']), c['fs'], c['cs']
            for k, (st, p) in enumerate(((c['fst'], c['fp']), (c['cst'], c['cp']))):
                if st & 1:
                    o = next((v for n, v in PSKY.items() if s.D.get(n) == p and not s.lame), (0,) * 8); s.sky[i, k] = [I(int(p) + d, 0) for d in o]

    def _decor(s):
        """sprites de decorado, fijos en el panorama; los que se mueven o se recogen no"""
        from . import art as A
        P = s.map.spr; no = A.skip(s.D, s.lame); F = []; Q = []; h = P['st'] & 32768 if s.map.ver == 7 else np.zeros(len(P)); pal = P['pal'] if 'pal' in P.dtype.names else np.zeros(len(P), int)
        for i, p in enumerate(P):
            pic = int(p['pic'])
            if pic in no or h[i] or p['xr'] < 2 or p['yr'] < 2 or pic not in s.art: continue
            t = s._id(pic, pal[i])
            if t < 0: continue
            _, _, w, hh = s.art.d[pic]; ox, oy = s.art.off[pic]; kx, ky = p['xr'] / 64., p['yr'] / 64.; al = p['st'] >> 4 & 3; z = -p['z'] / 256.; H = hh * ky
            top = z + H + oy * ky if not p['st'] & 128 else z + H / 2 + oy * ky; an = -p['ang'] / 2048 * 2 * math.pi
            F.append((p['x'] / 16., -p['y'] / 16., top, H, w * kx, (w / 2 + (ox if not p['st'] & 4 else -ox)) * kx, math.cos(an), math.sin(an))); Q.append((t, al, p['st'], p['sh']))
        s.sf = np.array(F, np.float64).reshape(-1, 8); s.sq = np.array(Q, np.int32).reshape(-1, 4)
        s.dim = np.array([a.shape for a in s._l], np.int32); s.to = np.cumsum([0] + [a.size for a in s._l])[:-1].astype(np.int64); s.tx = np.concatenate([a.ravel() for a in s._l]); pl = s.art.pal
        s.mean = np.array([pl[a[a != 255]].mean(0) if (a != 255).any() else (0, 0, 0) for a in s._l], np.float32)

    def render(s, x, y, z):
        out = np.zeros((176, 1024, 4), np.float32); dep = np.zeros(1024, np.float32); x += .31; y += .23; k = s.at(x, y, z)
        if k < 0: x -= .31; y -= .23; k = s.at(x, y, z)
        c = _zat(k, 1, x, y, s.z, s.g, s.sw, s.vx, s.p2); f = s.floor(k, x, y); eye = min(f + EYE, max(c - 3, f + 8))
        _cyl(x, y, eye, k, s.sw, s.vx, s.p2, s.nx, s.z, s.g, s.wq, s.fq, s.sky, s.sf, s.sq, s.tx, s.to, s.dim, s.mean, s.art.cm, s.art.pal, out, dep)
        return out[..., :3], out[..., 3] > .5, np.median(dep.reshape(128, 8), 1)


@nb.njit(cache=True)
def _zat(k, w, x, y, z, g, sw, vx, p2):
    if g[k, w] == 0: return z[k, w]
    a = sw[k, 0]; ax = vx[a, 0]; ay = vx[a, 1]; dx = vx[p2[a], 0] - ax; dy = vx[p2[a], 1] - ay; l = math.hypot(dx, dy)
    return z[k, w] - g[k, w] * (dx * (y - ay) - dy * (x - ax)) / l if l > 0 else z[k, w]


@nb.njit(cache=True)
def _find1(k, x, y, sw, vx, p2):
    c = False
    for i in range(sw[k, 0], sw[k, 1]):
        ay = vx[i, 1]; by = vx[p2[i], 1]
        if (ay > y) != (by > y) and x < (vx[p2[i], 0] - vx[i, 0]) * (y - ay) / (by - ay) + vx[i, 0]: c = not c
    return c


@nb.njit(cache=True)
def _find(x, y, zz, sw, vx, p2, z, g):
    best = 1e18; r = -1
    for k in range(len(sw)):
        if not _find1(k, x, y, sw, vx, p2): continue
        f = _zat(k, 0, x, y, z, g, sw, vx, p2); c = _zat(k, 1, x, y, z, g, sw, vx, p2); d = abs(f - zz) + (0 if c > f + 8 else 4000)
        if d < best: best = d; r = k
    return r


@nb.njit(cache=True)
def _exit(cur, x, y, dx, dy, tmin, sw, vx, p2):
    """siguiente pared del sector que cruza el rayo despues de tmin"""
    bt = 1e18; bi = -1
    for i in range(sw[cur, 0], sw[cur, 1]):
        ax = vx[i, 0]; ay = vx[i, 1]; ex = vx[p2[i], 0] - ax; ey = vx[p2[i], 1] - ay; den = dx * ey - dy * ex
        if abs(den) < 1e-9: continue
        t = ((ax - x) * ey - (ay - y) * ex) / den
        if t < tmin or t >= bt: continue
        u = ((ax - x) * dy - (ay - y) * dx) / den
        # en Build el interior queda a la derecha en (x,-y): solo cuentan las paredes que se cruzan hacia afuera
        if -1e-9 <= u <= 1 + 1e-9 and den < 0: bt = t; bi = i
    return bi, bt


@nb.njit(cache=True)
def _walk(x0, y0, x1, y1, cur, sw, vx, p2, nx, z, g, lf, mov):
    dx = x1 - x0; dy = y1 - y0; t = 0.
    for _ in range(64):
        i, u = _exit(cur, x0, y0, dx, dy, t, sw, vx, p2)
        if i < 0 or u > 1: return True, cur, _zat(cur, 0, x1, y1, z, g, sw, vx, p2)
        n = nx[i]
        if n < 0 or lf[i] == 1: break
        x = x0 + dx * u; y = y0 + dy * u; f = _zat(cur, 0, x, y, z, g, sw, vx, p2); nf = _zat(n, 0, x, y, z, g, sw, vx, p2); c = min(_zat(cur, 1, x, y, z, g, sw, vx, p2), _zat(n, 1, x, y, z, g, sw, vx, p2))
        mv = mov[cur] or mov[n]
        if nf - f > 66 and not mv: break                          # con salto
        if c - max(f, nf) < 30 and not mv: break                  # agachado
        if z[n, 1] - z[n, 0] < 24: break
        cur = n; t = u
    return False, cur, 0.


@nb.njit(cache=True)
def _clear(x, y, zz, r, vx, p2, nx, own, z, lf):
    for i in range(len(p2)):
        n = nx[i]; a = own[i]
        if n >= 0 and lf[i] != 1 and min(z[a, 1], z[n, 1]) - max(z[a, 0], z[n, 0]) >= 30: continue
        if z[a, 0] > zz + 60 or z[a, 1] < zz + 4: continue
        ax = vx[i, 0]; ay = vx[i, 1]; ex = vx[p2[i], 0] - ax; ey = vx[p2[i], 1] - ay; t = min(1., max(0., ((x - ax) * ex + (y - ay) * ey) / max(ex * ex + ey * ey, 1e-9))); px = ax + ex * t - x; py = ay + ey * t - y
        if px * px + py * py < r * r: return False
    return True


@nb.njit(cache=True, fastmath=True)
def _sh(s, t): return int(max(0, min(24, max(s, -4) + 2 + t / 90.)))


@nb.njit(parallel=True, cache=True)
def _cyl(px, py, pz, sec0, sw, vx, p2, nx, z, g, wq, fq, sky, sf, sq, tx, to, dim, mean, cm, pal, out, dep):
    F = 1024 / (2 * math.pi); ss = 2; H = 176 * ss; Fs = F * ss; hz = 84 * ss; KEEP = .2; NS = len(sf)
    lum = np.ones(32)
    for i in range(len(cm)): lum[i] = 1 - i / 36.
    for X in nb.prange(1024):
        col = np.zeros((H, 4)); dz_ = np.zeros(H); mw = np.zeros((24, 7)); mi = np.zeros(24, np.int64)
        for sx in range(ss):
            a = -(X + (sx + .5) / ss - 128) / F; dx = math.cos(a); dy = math.sin(a); top = 0; bot = H; cur = sec0; t0 = 1e-4; far = 1e5; col[:] = 0; dz_[:] = 1e9; nm = 0
            for step in range(256):
                i, t = _exit(cur, px, py, dx, dy, t0, sw, vx, p2)
                if i < 0: break
                x = px + dx * t; y = py + dy * t; f1 = _zat(cur, 0, x, y, z, g, sw, vx, p2); c1 = _zat(cur, 1, x, y, z, g, sw, vx, p2)
                yc = hz - (c1 - pz) / t * Fs; yf = hz - (f1 - pz) / t * Fs
                for w in (1, 0):                               # techo y piso de este sector
                    if w: r0 = top; r1 = int(min(max(math.ceil(yc - .5), top), bot)); top = r1
                    else: r1 = bot; r0 = int(max(min(math.ceil(yf - .5), bot), top)); bot = r0
                    if r1 <= r0: continue
                    if sky[cur, w, 0] >= 0:
                        v = (-a / (2 * math.pi) * 8) % 8; T = sky[cur, w, int(v)]; h = dim[T, 0]; wd = dim[T, 1]; u = min(wd - 1, int((v - int(v)) * wd))
                        for r in range(r0, r1):
                            q = tx[to[T] + min(h - 1, max(0, int((r / ss) * .9 + (h - 200) * .5 + 14))) * wd + u]
                            for c in range(3): col[r, c] = pal[q, c] * 1.1
                        continue
                    T = fq[cur, 0 if w == 0 else 1]
                    if T < 0: continue
                    za = _zat(cur, w, px, py, z, g, sw, vx, p2); gr = ((c1 if w else f1) - za) / t; sd = fq[cur, 2 + w]
                    for r in range(r0, r1):
                        s = (hz - r - .5) / Fs; d = (za - pz) / (s - gr) if abs(s - gr) > 1e-7 else 1e5
                        if d < 0 or d > t: d = t
                        dz_[r] = d; q = tx[to[T] + (int(-(py + dy * d)) % dim[T, 0]) * dim[T, 1] + int(px + dx * d) % dim[T, 1]]; b = lum[_sh(sd, 60.)]
                        for c in range(3): col[r, c] = (pal[q, c] * KEEP + mean[T, c] * (1 - KEEP)) * b
                ax = vx[i, 0]; ay = vx[i, 1]; L = math.hypot(vx[p2[i], 0] - ax, vx[p2[i], 1] - ay); fr = min(1., math.hypot(x - ax, y - ay) / max(L, 1e-9)); st = wq[i, 3]; n = nx[i]
                if n >= 0:
                    f2 = _zat(n, 0, x, y, z, g, sw, vx, p2); c2 = _zat(n, 1, x, y, z, g, sw, vx, p2)
                    if min(c1, c2) - max(f1, f2) < 32: far = min(far, t)
                    if st & 32: n = -1; far = min(far, t)          # pared de un solo lado: tapa todo
                    elif st & 16 and wq[i, 2] >= 0 and nm < 24: mw[nm, 0] = t; mw[nm, 1] = fr; mw[nm, 2] = min(c1, c2); mw[nm, 3] = max(f1, f2); mw[nm, 4] = min(z[cur, 1], z[nx[i], 1]); mw[nm, 5] = max(z[cur, 0], z[nx[i], 0]); mi[nm] = i; nm += 1
                if n < 0: far = min(far, t)
                skyb = n >= 0 and sky[cur, 1, 0] >= 0 and sky[n, 1, 0] >= 0
                for part in range(2):
                    if n < 0:
                        if part: break
                        r0 = top; r1 = bot; T = wq[i, 2] if st & 32 and wq[i, 2] >= 0 else wq[i, 0]; base = z[cur, 0] if st & 4 else z[cur, 1]; fl = st; sh = wq[i, 4]; xp = wq[i, 7]; yp = wq[i, 8]
                    elif part == 0:
                        if c2 >= c1 or skyb: continue
                        r0 = top; r1 = int(min(max(math.ceil(hz - (c2 - pz) / t * Fs - .5), top), bot)); top = r1; T = wq[i, 0]; base = z[cur, 1] if st & 4 else z[n, 1]; fl = st; sh = wq[i, 4]; xp = wq[i, 7]; yp = wq[i, 8]
                    else:
                        if f2 <= f1: continue
                        r1 = bot; r0 = int(max(min(math.ceil(hz - (f2 - pz) / t * Fs - .5), bot), top)); bot = r0; T = wq[i, 1]; fl = wq[i, 9]; base = z[cur, 1] if fl & 4 else z[n, 0]; sh = wq[i, 10]; xp = wq[i, 11] % 1000; yp = wq[i, 11] // 1000
                    if T < 0:
                        dz_[r0:r1] = t; continue
                    h = dim[T, 0]; wd = dim[T, 1]; u = (1 - fr if st & 8 else fr) * wq[i, 5] * 8 + xp; k = _sh(sh, t); yr = wq[i, 6] / 8.; h2 = 1
                    while h2 < h: h2 *= 2
                    cu = int(u) % wd
                    for r in range(r0, r1):
                        v = (base - (pz + (hz - r - .5) / Fs * t)) * yr; v = (-v if fl & 256 else v) + yp * h2 / 256.; q = tx[to[T] + (int(math.floor(v)) % h) * wd + cu]
                        if q == 255: q = 0
                        q = cm[k, q]; dz_[r] = t; col[r, 3] = 1
                        for c in range(3): col[r, c] = pal[q, c]
                if n < 0: break
                if top >= bot: far = min(far, t); break
                cur = n; t0 = t + 1e-7
            # paredes enmascaradas y sprites, de lejos a cerca, contra la profundidad
            hit = np.zeros((nm + 40, 3)); nh = 0
            for j in range(nm): hit[nh, 0] = mw[j, 0]; hit[nh, 1] = -1 - j; nh += 1
            for j in range(NS):
                if nh >= nm + 40: break
                rx = sf[j, 0] - px; ry = sf[j, 1] - py; al = sq[j, 1]
                if al == 1:
                    ex = -sf[j, 7]; ey = sf[j, 6]; den = dx * ey - dy * ex            # direccion a lo ancho
                    if abs(den) < 1e-6 or (sq[j, 2] & 64 and dx * sf[j, 6] + dy * sf[j, 7] > 0): continue
                    t = (rx * ey - ry * ex) / den
                    if t <= 1: continue
                    lat = (px + dx * t - sf[j, 0]) * ex + (py + dy * t - sf[j, 1]) * ey; u = lat + sf[j, 5]; t -= 1.5
                elif al == 0:
                    d = math.hypot(rx, ry); cs = (rx * dx + ry * dy) / max(d, 1e-6)
                    if d < 6 or cs < .2: continue
                    lat = (rx * dy - ry * dx) / cs; u = sf[j, 5] + lat; t = d / cs
                else: continue
                if 0 <= u < sf[j, 4] and t > 1: hit[nh, 0] = t; hit[nh, 1] = j; hit[nh, 2] = u; nh += 1
            for q0 in np.argsort(-hit[:nh, 0]):
                t = hit[q0, 0]; j = int(hit[q0, 1])
                if j < 0:
                    j = -1 - j; i = mi[j]; T = wq[i, 2]; st = wq[i, 3]; h = dim[T, 0]; wd = dim[T, 1]; fr = mw[j, 1]; u = (1 - fr if st & 8 else fr) * wq[i, 5] * 8 + wq[i, 7]; cu = int(u) % wd; yr = wq[i, 6] / 8.; base = mw[j, 5] if st & 4 else mw[j, 4]; k = _sh(wq[i, 4], t); zt = mw[j, 2]; zb = mw[j, 3]
                    for r in range(max(0, int(hz - (zt - pz) / t * Fs)), min(H, int(hz - (zb - pz) / t * Fs) + 1)):
                        if dz_[r] < t: continue
                        q = tx[to[T] + (int(math.floor((base - (pz + (hz - r - .5) / Fs * t)) * yr + wq[i, 8] * h / 256.)) % h) * wd + cu]
                        if q == 255: continue
                        q = cm[k, q]; m = .5 if st & 128 else 1.
                        for c in range(3): col[r, c] = col[r, c] * (1 - m) + pal[q, c] * m
                        col[r, 3] = 1
                else:
                    T = sq[j, 0]; h = dim[T, 0]; wd = dim[T, 1]; u = hit[q0, 2] / sf[j, 4]; cu = min(wd - 1, int((1 - u if sq[j, 2] & 4 else u) * wd)); k = _sh(sq[j, 3], t); ztop = sf[j, 2]; hh = sf[j, 3]; m = .5 if sq[j, 2] & 2 else 1.
                    for r in range(max(0, int(hz - (ztop - pz) / t * Fs)), min(H, int(hz - (ztop - hh - pz) / t * Fs) + 1)):
                        if dz_[r] < t: continue
                        v = (ztop - (pz + (hz - r - .5) / Fs * t)) / hh
                        if v < 0 or v >= 1: continue
                        q = tx[to[T] + min(h - 1, int((1 - v if sq[j, 2] & 8 else v) * h)) * wd + cu]
                        if q == 255: continue
                        q = cm[k, q]
                        for c in range(3): col[r, c] = col[r, c] * (1 - m) + pal[q, c] * m
                        col[r, 3] = 1
            if sx == 0: dep[X] = far
            for r in range(H):
                for c in range(4): out[r // ss, X, c] += col[r, c] / (ss * ss)
