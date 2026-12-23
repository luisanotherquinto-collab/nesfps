"""BSP version 29: colision con los hulls del propio mapa y panoramas trazados contra caras + lightmaps."""
import math, re, struct
import numpy as np, numba as nb

F = 1024 / (2 * math.pi)
VIEW, STEP = 22., 18.
SOLID = ('func_wall', 'func_door', 'func_door_secret', 'func_plat', 'func_button', 'func_train', 'func_bossgate', 'func_episodegate')


def vec(s): return np.array([float(x) for x in s.split()])


class Level:
    # Quake es cafe y oscuro: poca exposicion, sin saturar, y que mande la luz del mapa sobre la textura
    LOOK = dict(target=.165, sat=1.05, gamma=.58, chroma=14, ramps=['sepia', 'oxido', 'sangre', 'pasto', 'cielo'], fixed=([0x0F, 0x07, 0x00, 0x10], [0x0F, 0x07, 0x17, 0x27]))
    SLICES = 14500

    def __init__(s, pak, name, log=print):
        k = f'maps/{name.lower()}.bsp'
        if k not in pak: raise SystemExit(f'El mapa {name} no esta. Mapas: {" ".join(pak.maps())}')
        b = pak[k]; h = struct.unpack_from('<31i', b); s.name = name; s.pak = pak
        if h[0] != 29: raise SystemExit(f'BSP version {h[0]}: solo Quake original (29)')
        L = lambda i, t: np.frombuffer(b, t, h[2 + 2 * i] // np.dtype(t).itemsize, h[1 + 2 * i])
        s.ent = [dict(re.findall(r'"([^"]*)"\s+"([^"]*)"', e)) for e in re.findall(r'\{([^}]*)\}', b[h[1]:h[1] + h[2]].decode('latin1'))]
        P = L(1, [('n', '<f4', 3), ('d', '<f4'), ('t', '<i4')]); s.pl = np.concatenate([P['n'], P['d'][:, None]], 1).astype(np.float64)
        V = L(3, '<f4').reshape(-1, 3).astype(np.float64); N = L(5, [('p', '<i4'), ('c', '<i2', 2), ('b', '<i2', 6), ('f', '<u2'), ('n', '<u2')])
        TI = L(6, [('v', '<f4', 8), ('m', '<i4'), ('f', '<i4')]); FA = L(7, [('p', '<i2'), ('s', '<i2'), ('e', '<i4'), ('n', '<i2'), ('t', '<i2'), ('l', 'u1', 4), ('o', '<i4')]); s.light = L(8, 'u1')
        C = L(9, [('p', '<i4'), ('c', '<i2', 2)]); LF = L(10, [('c', '<i4'), ('v', '<i4'), ('b', '<i2', 6), ('f', '<u2', 2), ('a', 'u1', 4)]); E = L(12, '<u2').reshape(-1, 2); SE = L(13, '<i4')
        MO = L(14, [('mn', '<f4', 3), ('mx', '<f4', 3), ('o', '<f4', 3), ('h', '<i4', 4), ('v', '<i4'), ('f', '<i4'), ('n', '<i4')])
        s.nd = np.concatenate([N['p'][:, None], N['c'], N['f'][:, None], N['n'][:, None]], 1).astype(np.int32); s.cn = np.concatenate([C['p'][:, None], C['c']], 1).astype(np.int32); s.lc = LF['c'].astype(np.int32).copy()
        s._tex(b, h, pak); poly = []; off = []; ext = np.zeros((len(FA), 4), np.int32); fi = np.zeros((len(FA), 5), np.int32)
        for i, f in enumerate(FA):
            q = SE[f['e']:f['e'] + f['n']]; v = np.array([V[E[a, 0]] if a >= 0 else V[E[-a, 1]] for a in q]); t = TI[f['t']]; S = v @ t['v'][:3] + t['v'][3]; T = v @ t['v'][4:7] + t['v'][7]
            off.append(len(poly)); poly.extend(zip(S, T)); s0, t0 = math.floor(S.min() / 16), math.floor(T.min() / 16); ext[i] = s0 * 16, t0 * 16, math.ceil(S.max() / 16) - s0 + 1, math.ceil(T.max() / 16) - t0 + 1
            m = t['m']; ty = 1 if s.tn[m].startswith('sky') else 2 if s.tn[m].startswith('*') else 0; fi[i] = m, f['o'] if not ty else -1, ty, f['t'], f['n']
        s.poly = np.array(poly); s.off = np.array(off, np.int32); s.ext = ext; s.fi = fi; s.tv = TI['v'].astype(np.float64); nm = s.pl[FA['p'], 2]; s.flat = np.abs(nm) > .7; s.fn = s.pl[FA['p'], :3]
        s.H = MO['h'].astype(np.int32); s._models(MO, log); p = next((e for e in s.ent if e.get('classname') == 'info_player_start'), None) or next((e for e in s.ent if e.get('classname', '').startswith('info_player')), None)
        if p is None: raise SystemExit('El mapa no tiene info_player_start')
        o = vec(p['origin']); g = s.drop(o[0] + .13, o[1] + .17, o[2] + 1); s.start = (o[0] + .13, o[1] + .17, o[2] if g is None else g, float(p.get('angle', 0)))
        log(f'{name}: {len(FA)} caras, {len(s.nd)} nodos, {len(s.tn)} texturas, {len(s.mb)} modelos moviles ({s.nopen} puertas abiertas)')

    def _tex(s, b, h, pak):
        from core.look import flatten_index
        o = h[1 + 4]; n = struct.unpack_from('<i', b, o)[0]; s.tn = []; I = []
        for q in struct.unpack_from(f'<{n}i', b, o + 4):
            if q < 0: s.tn.append(''); I.append(np.zeros((16, 16), np.uint8)); continue
            nm = b[o + q:o + q + 16].split(b'\0')[0].decode('latin1').lower(); w, hh, a = struct.unpack_from('<iii', b, o + q + 16); im = np.frombuffer(b, np.uint8, w * hh, o + q + a).reshape(hh, w)
            s.tn.append(nm); I.append(im if nm.startswith('sky') else flatten_index(im, pak.pal, 4))
        s.dim = np.array([i.shape for i in I], np.int32); s.to = np.cumsum([0] + [i.size for i in I])[:-1].astype(np.int64); s.tx = np.concatenate([i.ravel() for i in I]); s.pal, s.cm = pak.pal, pak.cm
        s.mean = np.array([pak.pal[i].reshape(-1, 3).mean(0) for i in I], np.float32)

    def _models(s, MO, log):
        """puertas en su posicion abierta, plataformas abajo; trenes donde empiezan"""
        by = {e.get('targetname'): e for e in s.ent if 'targetname' in e}; mb = []; mo = []; mk = []; mh = []; s.plats = []; s.tele = []; s.nopen = 0; dest = {e.get('targetname'): e for e in s.ent if e.get('classname') == 'info_teleport_destination'}
        for e in s.ent:
            m = e.get('model', ''); c = e.get('classname', '')
            if not m.startswith('*'): continue
            i = int(m[1:]); mn, mx = MO[i]['mn'].astype(float), MO[i]['mx'].astype(float); o = np.zeros(3); size = mx - mn - 2
            if c == 'trigger_teleport' and e.get('target') in dest:
                d = vec(dest[e['target']]['origin']); s.tele.append((*mn, *mx, d[0] + .13, d[1] + .17, d[2] + 27)); continue
            if c not in SOLID: continue
            a = float(e.get('angle', 0)); mv = np.array([0, 0, 1.]) if a == -1 else np.array([0, 0, -1.]) if a == -2 else np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0]).round(6); fl = int(e.get('spawnflags', 0))
            if c == 'func_door' and not fl & 1: o = mv * max(0, abs(mv @ size) - float(e.get('lip', 8))); s.nopen += 1
            elif c == 'func_door_secret': o = np.array([0, 0, 0.]); o = mv * 0; s.nopen += 1; o[2] = 4096              # secretas: fuera de camino
            elif c in ('func_bossgate', 'func_episodegate'): o[2] = 4096
            elif c == 'func_plat':
                z = float(e.get('height', 0)) or size[2] - 8; o[2] = -z; s.plats.append((mn[0] - 16, mn[1] - 16, mx[0] + 16, mx[1] + 16, mx[2] - z + 23, mx[2] + 23, len(mb), z))
            elif c == 'func_train' and e.get('target') in by: o = vec(by[e['target']].get('origin', '0 0 0')) - mn - 1
            if c == 'func_door' and abs(mv[2]) == 1 and 0 != abs(o[2]) < 4000: z = min(0, o[2]); s.plats.append((mn[0] - 16, mn[1] - 16, mx[0] + 16, mx[1] + 16, mx[2] + o[2] + 23, mx[2] + 23 if o[2] < 0 else mx[2] + 23, len(mb), -o[2]))
            if o[2] > 4000: continue
            mb.append(np.concatenate([mn + o - 1, mx + o + 1])); mo.append(o); mk.append(i); mh.append(c)
        s.mb = np.array(mb).reshape(-1, 6); s.mo = np.array(mo).reshape(-1, 3); s.mr = s.H[mk][:, 0].astype(np.int32) if mk else np.zeros(0, np.int32); s.m1 = s.H[mk][:, 1].astype(np.int32) if mk else np.zeros(0, np.int32); s.tele = np.array(s.tele).reshape(-1, 9)
        s.mc = np.array([c in ('func_wall', 'func_door', 'func_plat', 'func_train') for c in mh], np.bool_)

    # --- caminar (z = origen del jugador, 24 sobre el piso)
    def tr(s, a, b): return _trace_all(s.cn, s.pl, s.H[0, 1], s.m1, s.mo, s.mb, s.mc, *map(float, a), *map(float, b))

    def drop(s, x, y, z):
        f = s.tr((x, y, z), (x, y, z - 2048)); return None if f < 0 or f >= 1 else z - 2048 * f

    def _plat(s, x, y, z, e):
        """elevador bajo los pies, visto desde un extremo (4 = donde esta, 5 = el otro)"""
        return next((a for a in s.plats if a[0] < x < a[2] and a[1] < y < a[3] and abs(z - a[e]) < 8), None)

    def _up(s, a):
        k = int(a[6]); mo, mb = s.mo.copy(), s.mb.copy(); mo[k, 2] += a[7]; mb[k, [2, 5]] += a[7]; return mo, mb

    def ride(s, x, y, z):
        """altura al otro extremo del elevador, o None"""
        a = s._plat(x, y, z, 4); mo, mb = s._up(a) if a else (s.mo, s.mb); t = a[5] if a else None
        if a is None:
            a = s._plat(x, y, z, 5)
            if a is None: return None
            t = a[4]
        f = _trace_all(s.cn, s.pl, s.H[0, 1], s.m1, mo, mb, s.mc, float(x), float(y), t + 10., float(x), float(y), t - 10.)
        return None if f < 0 or f >= 1 or s._wet(x, y, t) else t + 10 - 20 * f

    def move(s, x0, y0, z0, x1, y1):
        a = s._plat(x0, y0, z0, 5) if s._plat(x0, y0, z0, 4) is None else None; mo, mb = s._up(a) if a else (s.mo, s.mb)
        r, x, y, z = _walk(s.nd, s.lc, s.cn, s.pl, s.H[0, 1], s.m1, mo, mb, s.mc, s.tele, float(x0), float(y0), float(z0), float(x1), float(y1))
        if r == 1: return None if s._wet(x, y, z) else ('ok', z)
        if r == 2:
            g = s.drop(x, y, z); return ('tele', (x, y, g)) if g is not None and not s._wet(x, y, g) else None
        return None

    def _wet(s, x, y, z):
        """lava y acido nunca"""
        return _content(s.nd, s.lc, s.pl, x, y, z - 20) in (-4, -5)

    def clear(s, x, y, z): return s.tr((x - 6, y, z + 7), (x + 6, y, z + 7)) >= 1 and s.tr((x, y - 6, z + 7), (x, y + 6, z + 7)) >= 1

    def render(s, x, y, z):
        out = np.zeros((176, 1024, 4), np.float32); dep = np.zeros(1024, np.float32)
        gn = np.zeros((176, 1024, 4), np.float32)
        _cyl(float(x), float(y), float(z + VIEW), s.nd, s.pl, s.H[0, 0], s.mr, s.mo, s.mb, s.fi, s.ext, s.tv, s.poly, s.off, s.flat, s.light, s.tx, s.to, s.dim, s.cm, s.pal, s.mean, s.fn, out, dep, gn)
        return _ink(out[..., :3], gn), out[..., 3] > .5, np.median(dep.reshape(128, 8), 1)


def _ink(im, g, dark=.38):
    """contorno oscuro donde cambia el plano o salta la profundidad: a 256x176 es lo que hace legible la geometria"""
    e = np.zeros(im.shape[:2], bool); z = np.log(np.maximum(g[..., 3], 1)); n = g[..., :3]
    for ax in (0, 1):
        dz = z - np.roll(z, 1, ax); c = (np.abs((n * np.roll(n, 1, ax)).sum(-1)) < .86) | (np.abs(dz) > .16)
        if ax == 0: c[0] = False
        far = c & (dz >= 0); e |= far | np.roll(c & (dz < 0), -1, ax)
        if ax == 1: e |= np.roll(far, 1, 1) & (z > 0)                 # 2 px a lo ancho: que sobreviva al promedio
    return im * np.where(e, dark, 1.)[..., None].astype(np.float32)


@nb.njit(cache=True)
def _content(nd, lc, pl, x, y, z):
    n = 0
    while n >= 0: p = pl[nd[n, 0]]; n = nd[n, 1] if p[0] * x + p[1] * y + p[2] * z - p[3] >= 0 else nd[n, 2]
    return lc[-n - 1]


@nb.njit(cache=True)
def _solid(cn, pl, n, x, y, z):
    while n >= 0: p = pl[cn[n, 0]]; n = cn[n, 1] if p[0] * x + p[1] * y + p[2] * z - p[3] >= 0 else cn[n, 2]
    return n == -2


@nb.njit(cache=True)
def _hull(cn, pl, root, ax, ay, az, bx, by, bz):
    """fraccion libre de a a b en un hull de clipnodes (-1 = empieza en solido)"""
    if _solid(cn, pl, root, ax, ay, az): return -1.
    sn = np.empty(128, np.int64); s0 = np.empty(128); s1 = np.empty(128); k = 1; sn[0] = root; s0[0] = 0.; s1[0] = 1.; dx = bx - ax; dy = by - ay; dz = bz - az; L = max(1e-6, math.sqrt(dx * dx + dy * dy + dz * dz))
    while k > 0:
        k -= 1; n = sn[k]; a = s0[k]; b = s1[k]
        while n >= 0:
            p = pl[cn[n, 0]]; da = p[0] * ax + p[1] * ay + p[2] * az - p[3]; dd = p[0] * dx + p[1] * dy + p[2] * dz; ta = da + dd * a; tb = da + dd * b
            if ta >= 0 and tb >= 0: n = cn[n, 1]
            elif ta < 0 and tb < 0: n = cn[n, 2]
            else:
                t = min(b, max(a, -da / dd)); near = 1 if ta >= 0 else 2; sn[k] = cn[n, 3 - near]; s0[k] = t; s1[k] = b; k += 1; n = cn[n, near]; b = t
        if n == -2: return max(0., a - .04 / L)
    return 1.


@nb.njit(cache=True)
def _trace_all(cn, pl, root, m1, mo, mb, mc, ax, ay, az, bx, by, bz):
    f = _hull(cn, pl, root, ax, ay, az, bx, by, bz)
    for i in range(len(m1)):
        if not mc[i]: continue
        b = mb[i]
        if min(ax, bx) > b[3] + 17 or max(ax, bx) < b[0] - 17 or min(ay, by) > b[4] + 17 or max(ay, by) < b[1] - 17 or min(az, bz) > b[5] + 25 or max(az, bz) < b[2] - 33: continue
        f = min(f, _hull(cn, pl, m1[i], ax - mo[i, 0], ay - mo[i, 1], az - mo[i, 2], bx - mo[i, 0], by - mo[i, 1], bz - mo[i, 2]))
    return f


@nb.njit(cache=True)
def _walk(nd, lc, cn, pl, root, m1, mo, mb, mc, tele, x, y, z, x1, y1):
    d = math.hypot(x1 - x, y1 - y); n = max(1, int(math.ceil(d / 8))); sx = (x1 - x) / n; sy = (y1 - y) / n
    for i in range(n):
        for t in tele:
            if t[0] - 16 < x + sx < t[3] + 16 and t[1] - 16 < y + sy < t[4] + 16 and t[2] - 32 < z < t[5] + 24: return 2, t[6], t[7], t[8]
        if _trace_all(cn, pl, root, m1, mo, mb, mc, x, y, z, x + sx, y + sy, z) < 1:
            wet = _content(nd, lc, pl, x, y, z) == -3; got = False
            for h in (18., 42., 120., 240.):                  # escalon, salto, nadar hacia arriba
                if h > 50 and not wet: break
                f = _trace_all(cn, pl, root, m1, mo, mb, mc, x, y, z, x, y, z + h); u = z + h * max(f, 0.)
                if f >= 0 and _trace_all(cn, pl, root, m1, mo, mb, mc, x, y, u, x + sx, y + sy, u) >= 1: got = True; break
            if not got: return 0, x, y, z
            z = u
        x += sx; y += sy; f = _trace_all(cn, pl, root, m1, mo, mb, mc, x, y, z, x, y, z - 2000.)
        if f >= 1 or f < 0: return 0, x, y, z
        z -= 2000. * f
    return 1, x, y, z


@nb.njit(cache=True, fastmath=True)
def _cast(nd, pl, root, fi, ext, tv, poly, off, ox, oy, oz, dx, dy, dz, tmax, sn, st):
    """primera cara que toca el rayo -> t, cara, s, t"""
    k = 1; sn[0] = root; st[0] = 0.; st[128] = tmax
    while k > 0:
        k -= 1; n = sn[k]; a = st[k]; b = st[128 + k]; hn = -1
        if n < -1:                                          # -(nodo) - 2: plano por revisar antes de seguir del otro lado
            hn = -n - 2; p = pl[nd[hn, 0]]; px = ox + dx * a; py = oy + dy * a; pz = oz + dz * a
            for f in range(nd[hn, 3], nd[hn, 3] + nd[hn, 4]):
                v = tv[fi[f, 3]]; s = px * v[0] + py * v[1] + pz * v[2] + v[3]; t = px * v[4] + py * v[5] + pz * v[6] + v[7]; e = ext[f]
                if s < e[0] or t < e[1] or s > e[0] + e[2] * 16 or t > e[1] + e[3] * 16: continue
                c = False; m = fi[f, 4]; j = off[f] + m - 1
                for i in range(off[f], off[f] + m):
                    if (poly[i, 1] > t) != (poly[j, 1] > t) and s < (poly[j, 0] - poly[i, 0]) * (t - poly[i, 1]) / (poly[j, 1] - poly[i, 1]) + poly[i, 0]: c = not c
                    j = i
                if c: return a, f, s, t
            continue
        while n >= 0:
            p = pl[nd[n, 0]]; da = p[0] * ox + p[1] * oy + p[2] * oz - p[3]; dd = p[0] * dx + p[1] * dy + p[2] * dz; ta = da + dd * a; tb = da + dd * b
            if ta >= 0 and tb >= 0: n = nd[n, 1]
            elif ta < 0 and tb < 0: n = nd[n, 2]
            else:
                t = min(b, max(a, -da / dd)); near = 1 if ta >= 0 else 2
                sn[k] = nd[n, 3 - near]; st[k] = t; st[128 + k] = b; k += 1
                if nd[n, 4] > 0: sn[k] = -n - 2; st[k] = t; k += 1
                n = nd[n, near]; b = t
    return 1e9, -1, 0., 0.


@nb.njit(parallel=True, cache=True, fastmath=True)
def _cyl(px, py, pz, nd, pl, root, mr, mo, mb, fi, ext, tv, poly, off, flat, light, tx, to, dim, cm, pal, mean, fn, out, dep, gn):
    F = 1024 / (2 * math.pi); near = np.zeros(len(mr), np.int64); nn = 0
    for i in range(len(mr)):
        if abs((mb[i, 0] + mb[i, 3]) / 2 - px) < 2600 and abs((mb[i, 1] + mb[i, 4]) / 2 - py) < 2600: near[nn] = i; nn += 1
    for X in nb.prange(1024):
        sn = np.empty(128, np.int64); st = np.empty(256); cand = np.empty(max(nn, 1), np.int64)
        for sub in range(2):
            a = -(X + .25 + .5 * sub - 128) / F; dx = math.cos(a); dy = math.sin(a); nc = 0
            for q in range(nn):                              # modelos que cruza esta columna
                b = mb[near[q]]; t0 = 0.; t1 = 1e9
                for o, d, l, h in ((px, dx, b[0], b[3]), (py, dy, b[1], b[4])):
                    if abs(d) < 1e-9:
                        if o < l or o > h: t1 = -1.
                    else: u = (l - o) / d; w = (h - o) / d; t0 = max(t0, min(u, w)); t1 = min(t1, max(u, w))
                if t0 <= t1: cand[nc] = near[q]; nc += 1
            for Y in range(176):
                dz = (84 - (Y + .25 + .5 * (1 - sub))) / F; bt, f, s, t = _cast(nd, pl, root, fi, ext, tv, poly, off, px, py, pz, dx, dy, dz, 8192., sn, st)
                for q in range(nc):
                    i = cand[q]; z0 = mb[i, 2]; z1 = mb[i, 5]; ox = px - mo[i, 0]; oy = py - mo[i, 1]; oz = pz - mo[i, 2]
                    t2, f2, s2, tt2 = _cast(nd, pl, mr[i], fi, ext, tv, poly, off, ox, oy, oz, dx, dy, dz, min(bt, 8192.), sn, st)
                    if t2 < bt: bt = t2; f = f2; s = s2; t = tt2
                if f < 0: continue
                if sub == 0: gn[Y, X, 0] = fn[f, 0]; gn[Y, X, 1] = fn[f, 1]; gn[Y, X, 2] = fn[f, 2]; gn[Y, X, 3] = bt
                m = fi[f, 0]; ty = fi[f, 2]; h = dim[m, 0]; w = dim[m, 1]
                if ty == 1:
                    z3 = dz * 3; l = 6 * 63 / math.sqrt(dx * dx + dy * dy + z3 * z3); c = tx[to[m] + (int(dy * l) & 127) * w + (int(dx * l) & 127)]; c2 = tx[to[m] + (int(dy * l) & 127) * w + (int(dx * l) & 127) + 128]
                    if c != 0: c2 = c
                    for z in range(3): out[Y, X, z] += pal[c2, z] * .5
                    continue
                c = tx[to[m] + (int(math.floor(t)) % h) * w + int(math.floor(s)) % w]; lv = 120.
                if fi[f, 1] >= 0:                            # lightmap con interpolacion
                    e = ext[f]; u = (s - e[0]) / 16; v = (t - e[1]) / 16; i0 = min(max(int(u), 0), e[2] - 1); j0 = min(max(int(v), 0), e[3] - 1); i1 = min(i0 + 1, e[2] - 1); j1 = min(j0 + 1, e[3] - 1); u -= i0; v -= j0; o = fi[f, 1]
                    lv = (light[o + j0 * e[2] + i0] * (1 - u) + light[o + j0 * e[2] + i1] * u) * (1 - v) + (light[o + j1 * e[2] + i0] * (1 - u) + light[o + j1 * e[2] + i1] * u) * v
                elif ty == 0: lv = 0.
                lv = max(lv, 26.); r = int(min(63, max(0, (255 - lv) / 4))); g = .66 + .22 * min(1., bt / 600) if not flat[f] else .85; k = lv / 128
                for z in range(3): out[Y, X, z] += .5 * (pal[cm[r, c], z] * (1 - g) + min(255., mean[m, z] * k) * g)
                if not flat[f] and ty == 0: out[Y, X, 3] += .5
        a = -(X + .5 - 128) / F; dx = math.cos(a); dy = math.sin(a); far = 0.
        for hh in (-34., -14., 0., 30.):                      # tapa sprites solo si estorba a varias alturas
            t, f, s, tt = _cast(nd, pl, root, fi, ext, tv, poly, off, px, py, pz + hh, dx, dy, 0., 8192., sn, st)
            for i in near[:nn]:
                if mb[i, 2] < pz + hh < mb[i, 5]: t2, f2, s, tt = _cast(nd, pl, mr[i], fi, ext, tv, poly, off, px - mo[i, 0], py - mo[i, 1], pz + hh - mo[i, 2], dx, dy, 0., 8192., sn, st); t = min(t, t2)
            far = max(far, min(t, 8000.))
        dep[X] = far
