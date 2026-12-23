"""Mapa de Doom como nivel caminable + panoramas cilindricos (sobre wadview.py de DoomNes, sin rutas fijas)."""
import math, struct
import numpy as np, numba as nb
from .wad import Wad, nm

EYE, F = 41., 1024 / (2 * math.pi)
MANUAL = (1, 26, 27, 28, 31, 32, 33, 34, 117, 118)
LOWER = {19, 23, 36, 37, 38, 45, 60, 70, 71, 82, 83, 84, 98, 102}
DAMAGE = (4, 5, 7, 11, 16)
TELE = (39, 97)


class Level:
    def __init__(s, wad, name, wade=False, log=print):
        M = wad.maps()
        if name not in M: raise SystemExit(f'El mapa {name} no esta. Mapas: {" ".join(M)}')
        i = M[name]; L = {k: b for k, b in wad.lumps[i + 1:i + 11]}
        if 'TEXTMAP' in L or 'BEHAVIOR' in L: raise SystemExit('Mapa en formato Hexen/UDMF: solo se admite el formato Doom')
        s.wad, s.name = wad, name; s.things = np.frombuffer(L['THINGS'], '<i2').reshape(-1, 5)
        ld = np.frombuffer(L['LINEDEFS'], '<u2').reshape(-1, 7).astype(np.int32); s.vx = np.frombuffer(L['VERTEXES'], '<i2').reshape(-1, 2).astype(np.float64)
        ld[:, 5:][ld[:, 5:] == 65535] = -1; s.ld = ld[(ld[:, 5] >= 0) | (ld[:, 6] >= 0)].copy()
        T = {}; tex = []; s.tname = []

        def tid(b, d, kind):
            n = nm(b)
            if n in ('', '-') or n not in d: return -1
            if (n, kind) not in T: T[n, kind] = len(tex); tex.append(np.maximum(d[n], 0).astype(np.uint8)); s.tname.append((n, kind))
            return T[n, kind]
        S = []; D = []
        for k in range(len(L['SECTORS']) // 26):
            fh, ch, ff, cf, li, sp, tg = struct.unpack_from('<hh8s8shhh', L['SECTORS'], k * 26)
            S.append([fh, ch, tid(ff, wad.flats, 'f'), -2 if nm(cf) == 'F_SKY1' else tid(cf, wad.flats, 'f'), li, sp, tg])
        for k in range(len(L['SIDEDEFS']) // 30):
            xo, yo, u, lo, m, se = struct.unpack_from('<hh8s8s8sh', L['SIDEDEFS'], k * 30); D.append([xo, yo, tid(u, wad.textures, 't'), tid(lo, wad.textures, 't'), tid(m, wad.textures, 't'), se])
        sky = {'E1': 'SKY1', 'E2': 'SKY2', 'E3': 'SKY3', 'E4': 'SKY4'}.get(name[:2], 'SKY1')
        if name.startswith('MAP') and name[3:].isdigit(): sky = 'SKY1' if int(name[3:]) < 12 else 'SKY2' if int(name[3:]) < 21 else 'SKY3'
        s.sky = tid((sky if sky in wad.textures else 'SKY1').encode(), wad.textures, 't')
        s.sec = np.array(S, np.int32); s.sd = np.array(D, np.int32)
        H = max(t.shape[0] for t in tex); W = max(t.shape[1] for t in tex); s.tex = np.zeros((len(tex), H, W), np.uint8); s.dim = np.zeros((len(tex), 2), np.int32)
        for k, t in enumerate(tex): s.tex[k, :t.shape[0], :t.shape[1]] = t; s.dim[k] = t.shape
        s.pal, s.cm = wad.pal, wad.cm; s.open(); s.flags(wade); s.look()
        p = [t for t in s.things if t[3] == 1] or [t for t in s.things if t[3] == 11]
        if not p: raise SystemExit('El mapa no tiene inicio de jugador')
        p = p[0]; x, y = p[0] + .37, p[1] + .41; s.start = (x, y, float(s.sec[s.at(x, y), 0]), float(p[2]))
        if s.hurt.any():                          # si el camino cruza nukage a fuerza, se puede pisar
            from core.grid import flood
            a = len(flood(s, 64, s.start[:2], 2500)[1]); h = s.hurt; s.hurt = np.zeros_like(h); b = len(flood(s, 64, s.start[:2], 2500)[1])
            if a < .6 * b: log(f'{name}: el camino cruza nukage, se permite pisarlo')
            else: s.hurt = h
        log(f'{name}: {len(s.ld)} lineas, {len(s.sec)} sectores, {len(tex)} texturas, {s.ndoor} puertas abiertas')

    def at(s, x, y): return _sector(x, y, s.vx, s.ld, s.sd)

    def open(s):
        """puertas arriba; elevadores y pisos moviles quedan como 'movil': se cruzan sin importar el escalon"""
        nbr = {}; man = set(); tags = {}
        for l in s.ld:
            if l[5] >= 0 and l[6] >= 0:
                a, b = s.sd[l[5], 5], s.sd[l[6], 5]
                if a != b: nbr.setdefault(a, set()).add(b); nbr.setdefault(b, set()).add(a)
                if l[3] in MANUAL: man.add(b)
            if l[3] and l[4]: tags.setdefault(int(l[4]), set()).add(int(l[3]))
        s.mov = np.zeros(len(s.sec), np.bool_); s.ndoor = 0; o = s.sec[:, 1].copy()
        for k in range(len(s.sec)):
            tg = tags.get(int(s.sec[k, 6]), set()) - {39, 97, 125, 126, 35, 12, 13, 79, 80, 81, 17, 104, 138, 139} if s.sec[k, 6] else set()
            if s.sec[k, 6] == 666 and s.name in ('E1M8', 'E4M8', 'MAP07'): tg = {23}
            if tg & LOWER and nbr.get(k): s.sec[k, 0] = min(s.sec[k, 0], min(s.sec[q, 0] for q in nbr[k])); s.mov[k] = True; continue
            shut = s.sec[k, 1] - s.sec[k, 0] < 40
            if k in man or (tg and shut):
                h = [o[q] for q in nbr.get(k, ()) if o[q] - s.sec[q, 0] >= 40]
                if h: s.sec[k, 1] = max(min(h) - 4, s.sec[k, 1]); s.ndoor += 1
            elif tg: s.mov[k] = True

    def flags(s, wade):
        """por linea: 1 cerrada siempre, 2 teletransporte"""
        s.lf = np.zeros(len(s.ld), np.int32); s.tele = np.zeros((len(s.ld), 3)); s.hurt = np.isin(s.sec[:, 5], DAMAGE) & (not wade)
        if s.hurt[s.at(*(s.things[s.things[:, 3] == 1][0][:2] + .4))] if (s.things[:, 3] == 1).any() else False: s.hurt[:] = False
        for i, l in enumerate(s.ld):
            if l[5] < 0 or l[6] < 0 or l[2] & 1: s.lf[i] = 1
            elif l[3] in TELE:
                for t in s.things:
                    if t[3] == 14:
                        k = s.at(t[0] + .37, t[1] + .41)
                        if k >= 0 and s.sec[k, 6] == l[4]: s.lf[i] = 2; s.tele[i] = (t[0] + .37, t[1] + .41, s.sec[k, 0]); break

    def move(s, x0, y0, z0, x1, y1):
        k = s.at(x0, y0)
        if k < 0: return None
        r, z, t = _move(x0, y0, z0, x1, y1, k, s.vx, s.ld, s.sd, s.sec, s.lf, s.mov, s.hurt)
        if r == 0: return None
        return ('tele', tuple(s.tele[t])) if r == 2 else ('ok', z)

    def clear(s, x, y, z): return _clear(x, y, 13., s.vx, s.ld, s.sd, s.sec, s.lf)

    def look(s):
        """texturas a pocos tonos firmes y pisos casi lisos: menos ruido, menos costuras"""
        from core.look import flatten_index
        for k, (n, kind) in enumerate(s.tname):
            h, w = s.dim[k]; s.tex[k, :h, :w] = flatten_index(s.tex[k, :h, :w], s.pal, 5)
        s.mean = np.array([s.pal[s.tex[k, :h, :w]].reshape(-1, 3).mean(0) for k, (h, w) in enumerate(s.dim)], np.float32)

    def render(s, x, y, z, bill=()):
        """-> RGB [176,1024,3], mascara de pared, distancia por columna de 8 px"""
        out = np.zeros((176, 1024, 4), np.float32); dep = np.zeros(1024, np.float32)
        x += 1.; k = s.at(x, y)
        _cyl(x, y, s.sec[k, 0] + EYE, k, 1024, 176, 84, 2, s.vx, s.ld, s.sd, s.sec, s.tex, s.dim, s.cm, s.pal, s.mean, s.sky, out, dep)
        return out[..., :3], out[..., 3] > .5, np.median(dep.reshape(128, 8), 1)


@nb.njit(cache=True)
def _sector(x, y, vx, ld, sd):
    best = 1e18; r = -1; dx = math.cos(.1234); dy = math.sin(.1234)
    for i in range(len(ld)):
        ax = vx[ld[i, 0], 0]; ay = vx[ld[i, 0], 1]; ex = vx[ld[i, 1], 0] - ax; ey = vx[ld[i, 1], 1] - ay; den = dx * ey - dy * ex
        if abs(den) < 1e-9: continue
        t = ((ax - x) * ey - (ay - y) * ex) / den
        if t <= 1e-6 or t >= best: continue
        u = ((ax - x) * dy - (ay - y) * dx) / den
        if 0 <= u <= 1:
            best = t; q = ld[i, 5 if den < 0 else 6]; r = sd[q, 5] if q >= 0 else -1
    return r


@nb.njit(cache=True)
def _move(x0, y0, z0, x1, y1, cur, vx, ld, sd, sec, lf, mov, hurt):
    dx = x1 - x0; dy = y1 - y0; ts = np.empty(len(ld)); ids = np.empty(len(ld), np.int64); m = 0; f = float(sec[cur, 0])
    if abs(f - z0) > 26: return 0, 0., 0
    for i in range(len(ld)):
        ax = vx[ld[i, 0], 0]; ay = vx[ld[i, 0], 1]; ex = vx[ld[i, 1], 0] - ax; ey = vx[ld[i, 1], 1] - ay; den = dx * ey - dy * ex
        if abs(den) < 1e-9: continue
        t = ((ax - x0) * ey - (ay - y0) * ex) / den; u = ((ax - x0) * dy - (ay - y0) * dx) / den
        if 0 < t <= 1 and 0 <= u <= 1: ts[m] = t; ids[m] = i; m += 1
    od = np.argsort(ts[:m])
    for q in range(m):
        i = ids[od[q]]; l = ld[i]
        if lf[i] == 1: return 0, 0., 0
        ax = vx[l[0], 0]; ay = vx[l[0], 1]; side = 0 if dx * (vx[l[1], 1] - ay) - dy * (vx[l[1], 0] - ax) < 0 else 1
        if lf[i] == 2 and side == 0: return 2, 0., i
        n = sd[l[6 - side], 5]
        if sd[l[5 + side], 5] != cur: cur = sd[l[5 + side], 5]
        nf = sec[n, 0]
        if hurt[n] or min(sec[cur, 1], sec[n, 1]) - max(f, nf) < 56 and not (mov[n] or mov[cur]): return 0, 0., 0
        if nf - f > 24 and not (mov[n] or mov[cur]): return 0, 0., 0
        if sec[n, 1] - nf < 50 and not mov[n]: return 0, 0., 0
        f = float(nf); cur = n
    return 1, f, 0


@nb.njit(cache=True)
def _clear(x, y, r, vx, ld, sd, sec, lf):
    for i in range(len(ld)):
        l = ld[i]
        if lf[i] != 1:
            a = sec[sd[l[5], 5]]; b = sec[sd[l[6], 5]]
            if min(a[1], b[1]) - max(a[0], b[0]) >= 50: continue
        ax = vx[l[0], 0]; ay = vx[l[0], 1]; ex = vx[l[1], 0] - ax; ey = vx[l[1], 1] - ay
        t = min(1., max(0., ((x - ax) * ex + (y - ay) * ey) / max(ex * ex + ey * ey, 1e-9))); px = ax + ex * t - x; py = ay + ey * t - y
        if px * px + py * py < r * r: return False
    return True


@nb.njit(cache=True, fastmath=True)
def _shade(light, dist):
    v = (255 - min(255, light + 26)) / 8.0; k = min(v * 1.35 + dist / 62.0 - 4.0, v * 1.35 + 14)
    return int(max(0, min(31, k)))


@nb.njit(parallel=True, cache=True)
def _cyl(px, py, pz, sec0, w, h, hor, ss, vx, ld, sd, sec, tex, dim, cm, pal, mean, sky, out, dep):
    F = 1024 / (2 * math.pi); n = len(ld); H = h * ss; Fs = F * ss; hz = hor * ss; KEEP = .12
    for X in nb.prange(w):
        ts = np.empty(n); us = np.empty(n); ids = np.empty(n, np.int64); pr = np.zeros((3, 4), np.int64); col = np.zeros((H, 4))
        for sx in range(ss):
            a = -(X + (sx + .5) / ss - 128) / F; dx = math.cos(a); dy = math.sin(a); m = 0
            for i in range(n):
                ax = vx[ld[i, 0], 0]; ay = vx[ld[i, 0], 1]; ex = vx[ld[i, 1], 0] - ax; ey = vx[ld[i, 1], 1] - ay; den = dx * ey - dy * ex
                if abs(den) < 1e-9: continue
                t = ((ax - px) * ey - (ay - py) * ex) / den
                if t <= .5: continue
                u = ((ax - px) * dy - (ay - py) * dx) / den
                if 0 <= u <= 1: ts[m] = t; us[m] = u; ids[m] = i; m += 1
            od = np.argsort(ts[:m]); top = 0; bot = H; cur = sec0; col[:] = 0; far = 1e5
            for q in range(m + 1):
                if q < m: i = ids[od[q]]; t = ts[od[q]]; u = us[od[q]]
                else: i = 0; t = 1e6; u = 0.
                fh = sec[cur, 0]; ch = sec[cur, 1]; li = sec[cur, 4]; yc = hz - (ch - pz) / t * Fs; yf = hz - (fh - pz) / t * Fs
                e = int(min(max(math.ceil(yc - .5), top), bot)); f = sec[cur, 3]
                for y in range(top, e):
                    if f == -2:
                        c = tex[sky, int(max(0, min(dim[sky, 0] - 1, (y / ss) * .78 + 8))), int(-a * F) % dim[sky, 1]]
                        for z in range(3): col[y, z] = pal[c, z] * 1.15
                    elif f >= 0:
                        d = (ch - pz) / max((hz - y - .5) / Fs, 1e-6); c = tex[f, int(-(py + dy * d)) & 63, int(px + dx * d) & 63]; g = _shade(li, 200.)
                        c = cm[g, c]; b = 1 - g / 40
                        for z in range(3): col[y, z] = pal[c, z] * KEEP + mean[f, z] * b * (1 - KEEP)
                top = max(top, e); e = int(max(min(math.ceil(yf - .5), bot), top)); f = sec[cur, 2]
                for y in range(e, bot):
                    if f >= 0:
                        d = (pz - fh) / max((y + .5 - hz) / Fs, 1e-6); g = _shade(li, 160.); c = cm[g, tex[f, int(-(py + dy * d)) & 63, int(px + dx * d) & 63]]; b = 1 - g / 40
                        for z in range(3): col[y, z] = pal[c, z] * KEEP + mean[f, z] * b * (1 - KEEP)
                bot = min(bot, e)
                if q == m: break
                l = ld[i]; ax = vx[l[0], 0]; ay = vx[l[0], 1]; ex = vx[l[1], 0] - ax; ey = vx[l[1], 1] - ay
                side = 0 if dx * ey - dy * ex < 0 else 1; L = math.sqrt(ex * ex + ey * ey)
                if l[5 + side] < 0: side = 1 - side
                S = sd[l[5 + side]]; other = l[6 - side]; uo = (u if side == 0 else 1 - u) * L + S[0]
                kk = _shade(li + (8 if abs(ex) < 1 else -8 if abs(ey) < 1 else 0), t); pn = 0; ns = -1
                if S[5] != cur and other >= 0 and sd[other, 5] == cur: continue
                if other < 0:
                    far = min(far, t); pr[0, 0] = top; pr[0, 1] = bot; pr[0, 2] = S[4]; pr[0, 3] = (ch if not (l[2] & 16) or S[4] < 0 else fh + dim[S[4], 0]) + S[1]; pn = 1; nt = nbot = 0
                else:
                    ns = sd[other, 5]; nc = sec[ns, 1]; nf = sec[ns, 0]; nt = top; nbot = bot
                    if min(nc, ch) - max(nf, fh) < 32: far = min(far, t)
                    if nc < ch and not (sec[cur, 3] == -2 and sec[ns, 3] == -2):
                        nt = int(min(max(math.ceil(hz - (nc - pz) / t * Fs - .5), top), bot)); pr[pn, 0] = top; pr[pn, 1] = nt; pr[pn, 2] = S[2]; pr[pn, 3] = (ch if l[2] & 8 or S[2] < 0 else nc + dim[S[2], 0]) + S[1]; pn += 1
                    if nf > fh:
                        nbot = int(max(min(math.ceil(hz - (nf - pz) / t * Fs - .5), bot), nt)); pr[pn, 0] = nbot; pr[pn, 1] = bot; pr[pn, 2] = S[3]; pr[pn, 3] = (nf if not (l[2] & 16) else ch) + S[1]; pn += 1
                for z0 in range(pn):
                    tx = pr[z0, 2]; zt = pr[z0, 3]
                    for y in range(pr[z0, 0], pr[z0, 1]):
                        c = 0
                        if tx >= 0: c = tex[tx, int(zt - (pz + (hz - y - .5) / Fs * t)) % dim[tx, 0], int(uo) % dim[tx, 1]]
                        c = cm[kk, c]; col[y, 3] = 1
                        for z in range(3): col[y, z] = pal[c, z]
                if ns < 0: break
                top = nt; bot = nbot; cur = ns
                if top >= bot: far = min(far, t); break
            if sx == 0: dep[X] = far
            for y in range(H):
                for z in range(4): out[y // ss, X, z] += col[y, z] / (ss * ss)
