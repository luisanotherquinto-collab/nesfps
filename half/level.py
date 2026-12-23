"""BSP version 30 (GoldSrc): colision agachado (hull 3), escaleras, puertas, elevadores, y panoramas con luz a color.
Primo del BSP 29 de Quake: el recorrido del arbol y de los hulls es el mismo codigo."""
import math, struct
import numpy as np, numba as nb
from quake.level import _content, _hull, _ink, vec
from .files import miptex

EYE = 64.                                  # ojos sobre el piso; z de un nodo = piso + 18 (jugador agachado)
SOLID = ('func_wall', 'func_door', 'func_plat', 'func_button', 'func_train', 'func_tracktrain', 'func_breakable', 'func_wall_toggle', 'func_conveyor', 'func_rotating', 'func_pushable', 'func_healthcharger', 'func_recharge', 'func_tank', 'func_tanklaser', 'func_tankrocket',
         'func_tankmortar', 'func_guntarget', 'momentary_rot_button', 'func_rot_button', 'func_trackchange', 'func_trackautochange', 'func_platrot', 'func_mortar_field', 'func_vehicle')
SEEN = ('func_illusionary', 'func_water', 'func_pendulum', 'func_detail')      # se ven y se atraviesan
F0 = lambda e, k, d=0.: float((e.get(k) or str(d)).split()[0])


class Level:
    LOOK = dict(target=.2, sat=1.1, gamma=.64, chroma=20, black=False, ramps=['verde', 'azul', 'rojo', 'cafe', 'cafe-gris', 'cafe-oscuro', 'azul-gris', 'azul-noche', 'verde-gris', 'blanco', 'sepia', 'hierro', 'morado', 'oliva'])
    SLICES = 14000; EYE = EYE

    def __init__(s, src, name, log=print, dm=False):
        k = f'maps/{name.lower()}.bsp'; s.name = name; s.src = src; b = src[k]; h = struct.unpack_from('<31i', b)
        if h[0] != 30: raise SystemExit(f'BSP version {h[0]}: Half-Life usa la 30')
        o = [h[1 + 2 * i] for i in range(15)]; n = [h[2 + 2 * i] for i in range(15)]
        if b'classname' not in b[o[0]:o[0] + n[0]]: o[0], o[1], n[0], n[1] = o[1], o[0], n[1], n[0]                       # Blue Shift
        L = lambda i, t: np.frombuffer(b, t, n[i] // np.dtype(t).itemsize, o[i]); s.ent = src.ents(name)
        P = L(1, [('n', '<f4', 3), ('d', '<f4'), ('t', '<i4')]); s.pl = np.concatenate([P['n'], P['d'][:, None]], 1).astype(np.float64)
        V = L(3, '<f4').reshape(-1, 3).astype(np.float64); N = L(5, [('p', '<i4'), ('c', '<i2', 2), ('b', '<i2', 6), ('f', '<u2'), ('n', '<u2')])
        TI = L(6, [('v', '<f4', 8), ('m', '<i4'), ('f', '<i4')]); FA = L(7, [('p', '<u2'), ('s', '<i2'), ('e', '<i4'), ('n', '<i2'), ('t', '<i2'), ('l', 'u1', 4), ('o', '<i4')]); lm = L(8, 'u1'); s.light = lm[:len(lm) // 3 * 3].reshape(-1, 3)
        C = L(9, [('p', '<i4'), ('c', '<i2', 2)]); LF = L(10, [('c', '<i4'), ('v', '<i4'), ('b', '<i2', 6), ('f', '<u2', 2), ('a', 'u1', 4)]); E = L(12, '<u2').reshape(-1, 2); SE = L(13, '<i4')
        MO = L(14, [('mn', '<f4', 3), ('mx', '<f4', 3), ('o', '<f4', 3), ('h', '<i4', 4), ('v', '<i4'), ('f', '<i4'), ('n', '<i4')])
        s.nd = np.concatenate([N['p'][:, None], N['c'], N['f'][:, None], N['n'][:, None]], 1).astype(np.int32); s.cn = np.concatenate([C['p'][:, None], C['c']], 1).astype(np.int32); s.lc = LF['c'].astype(np.int32).copy()
        s._tex(b, o[2], src, log); poly = []; off = []; ext = np.zeros((len(FA), 4), np.int32); fi = np.zeros((len(FA), 5), np.int32)
        for i, f in enumerate(FA):
            q = SE[f['e']:f['e'] + f['n']]; v = np.array([V[E[a, 0]] if a >= 0 else V[E[-a, 1]] for a in q]); t = TI[f['t']]; S = v @ t['v'][:3] + t['v'][3]; T = v @ t['v'][4:7] + t['v'][7]
            off.append(len(poly)); poly.extend(zip(S, T)); s0, t0 = math.floor(S.min() / 16), math.floor(T.min() / 16); ext[i] = s0 * 16, t0 * 16, math.ceil(S.max() / 16) - s0 + 1, math.ceil(T.max() / 16) - t0 + 1
            m = t['m']; ty = s.kind[m]; fi[i] = m, f['o'] // 3 if ty in (0, 3) and f['o'] >= 0 and f['l'][0] != 255 else -1, ty, f['t'], f['n']
        s.poly = np.array(poly); s.off = np.array(off, np.int32); s.ext = ext; s.fi = fi; s.tv = TI['v'].astype(np.float64); s.fn = s.pl[FA['p'], :3]; s.flat = np.abs(s.fn[:, 2]) > .7; s.H = MO['h'].astype(np.int32); s.MO = MO; s._sky(src)
        bk = [e for e in s.ent if e.get('classname') in ('func_breakable', 'func_pushable')]; s._models(MO); s._start(dm)
        if bk:                                                          # vidrios y cajas que tapan el paso: van rotos si abren bastante mapa
            a = s._reach(); s._models(MO, loose=True); c = s._reach()
            if c < a * 1.2: s._models(MO)
            else: log(f'  vidrios y cajas rotos: el recorrido pasa de {a} a {c}')
        log(f'{name}: {len(FA)} caras, {len(s.nd)} nodos, {len(s.tn)} texturas, {len(s.mb)} modelos moviles ({s.nopen} puertas abiertas), {len(s.lad)} escaleras, {len(s.plats)} elevadores')

    def _tex(s, b, o, src, log):
        from core.look import flatten_index
        n = struct.unpack_from('<i', b, o)[0]; s.tn = []; I = []; pal = []; kd = []; lost = []
        for q in struct.unpack_from(f'<{n}i', b, o + 4):
            if q < 0: s.tn.append(''); I.append(np.zeros((16, 16), np.uint8)); pal.append(np.full((256, 3), 110, np.float32)); kd.append(4); continue
            nm = b[o + q:o + q + 16].split(b'\0')[0].decode('latin1').lower(); t = miptex(b, o + q) or src.texture(nm); x = nm.lstrip('+-0123456789~') if nm[:1] in '+-~' else nm
            k = 1 if nm.startswith('sky') else 2 if nm[:1] in '!*' else 4 if x in ('aaatrigger', 'clip', 'null', 'origin', 'skip', 'hint', 'black_hidden', 'bevel', 'cliphullhigh', 'noclip') else 3 if nm[:1] == '{' else 0
            if t is None:
                lost.append(nm); w, h = struct.unpack_from('<2I', b, o + q + 16); im = np.zeros((min(max(h, 16), 1024), min(max(w, 16), 1024)), np.uint8); im[::16] = 1; im[:, ::32] = 1; p = np.full((256, 3), 120, np.float32); p[1] = 70
            else: _, im, p = t
            s.tn.append(nm); I.append(im if k in (1, 3) else flatten_index(im, p, 4)); pal.append(p); kd.append(k)
        if lost: log(f'  faltan {len(lost)} texturas ({" ".join(sorted(set(lost))[:6])}...): pon halflife.wad y los demas WAD junto al mapa')
        s.kind = np.array(kd, np.int32); s.dim = np.array([i.shape for i in I], np.int32); s.to = np.cumsum([0] + [i.size for i in I])[:-1].astype(np.int64); s.tx = np.concatenate([i.ravel() for i in I]); s.pal = np.array(pal, np.float32); s.lost = lost
        s.mean = np.array([p[i[i != 255] if k == 3 and (i != 255).any() else i.ravel()].reshape(-1, 3).mean(0) for i, p, k in zip(I, pal, kd)], np.float32)

    def _sky(s, src):
        """gfx/env si esta; si no, un cielo parecido segun su nombre"""
        n = next((e.get('skyname', '') for e in s.ent if e.get('classname') == 'worldspawn'), '').lower() or 'desert'; s.sky = np.zeros((6, 128, 128, 3), np.float32); f = []
        import io
        from PIL import Image
        for d in ('rt', 'lf', 'bk', 'ft', 'up', 'dn'):
            for e in ('tga', 'bmp'):
                if f'gfx/env/{n}{d}.{e}' in src: f.append(np.asarray(Image.open(io.BytesIO(src[f'gfx/env/{n}{d}.{e}'])).convert('RGB').resize((128, 128)), np.float32)); break
        if len(f) == 6: s.sky[:] = f; return
        night = any(k in n for k in ('night', 'space', 'dark', 'black', 'moon', 'star')); xen = any(k in n for k in ('xen', 'alien', 'neb')); dusk = any(k in n for k in ('dusk', 'morn', 'sun', 'dawn', 'even', 'mars'))
        lo, hi = ((26, 30, 52), (6, 8, 22)) if night else ((96, 60, 110), (22, 14, 48)) if xen else ((190, 120, 70), (60, 60, 110)) if dusk else ((190, 200, 205), (84, 122, 180)); r = np.random.default_rng(4); a = np.linspace(1, -1, 128)[:, None, None]
        for i in range(6):
            e = np.clip(a if i < 4 else np.full((128, 128, 1), 1. if i == 4 else -1.), 0, 1); s.sky[i] = np.array(lo) * (1 - e) + np.array(hi) * e
            if night or xen: q = r.random((128, 128)) > .996; s.sky[i][q & ((a[..., 0] > .05) | (i == 4))] = 215

    def _models(s, MO, loose=False):
        """puertas abiertas; elevadores abajo; trenes en su primera parada"""
        by = {e.get('targetname'): e for e in s.ent if 'targetname' in e}; mb = []; mo = []; mk = []; mc = []; al = []; s.plats = []; tele = []; s.lad = []; s.nopen = 0; s.stops = []
        for e in s.ent:
            m = e.get('model', ''); c = e.get('classname', '')
            if not m.startswith('*'): continue
            i = int(m[1:])
            if not 0 < i < len(MO): continue
            mn, mx = MO[i]['mn'].astype(float), MO[i]['mx'].astype(float); o = np.zeros(3); size = mx - mn - 2; fl = int(F0(e, 'spawnflags')); og = vec(e['origin']) if 'origin' in e and len(e['origin'].split()) == 3 else np.zeros(3)
            if c == 'func_ladder': s.lad.append((*mn, *mx)); continue
            if c == 'trigger_teleport' and e.get('target') in by and 'origin' in by[e['target']]: d = vec(by[e['target']]['origin']); tele.append((*mn, *mx, d[0] + .13, d[1] + .17, d[2] + 10)); continue
            if c in ('func_door_rotating', 'momentary_door'): s.nopen += 1; continue
            if c in ('func_breakable', 'func_pushable') and loose: continue
            if c not in SOLID + SEEN or c == 'func_wall_toggle' and fl & 1: continue
            a = e.get('angles'); yaw = F0(e, 'angle') if a is None else 0.; mv = np.array([0, 0, 1.]) if yaw == -1 else np.array([0, 0, -1.]) if yaw == -2 else None
            if mv is None:
                p, y = (math.radians(float(q)) for q in (a.split() + ['0', '0'])[:2]) if a else (0., math.radians(yaw)); mv = np.array([math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), -math.sin(p)]).round(6)
            if c == 'func_door':
                if not fl & 1: o = mv * max(0, abs(mv) @ size - F0(e, 'lip')); s.nopen += 1
                if abs(mv[2]) > .9 and abs(o[2]) > 30:                       # una puerta que baja o sube tambien sirve de elevador
                    z = o[2]; lo = min(0, z); o[2] = lo; s.plats.append((mn[0] - 14, mn[1] - 14, mx[0] + 14, mx[1] + 14, mx[2] + lo + 17, mx[2] + lo + 17 + abs(z), len(mb), abs(z)))
                    if min(size[0], size[1]) < 40 or z > 0 and size[2] > 48: o[2] = z; s.plats.pop()                                     # delgada: es puerta, no piso
            elif c in ('func_plat', 'func_platrot'):
                z = F0(e, 'height') or size[2] - 8; o[2] = -z; s.plats.append((mn[0] - 14, mn[1] - 14, mx[0] + 14, mx[1] + 14, mx[2] - z + 17, mx[2] + 17, len(mb), z))
            elif c in ('func_train', 'func_tracktrain', 'func_vehicle') and e.get('target') in by:
                q = by[e['target']]; ct = (mn + mx) / 2 if c == 'func_train' else og; w = []
                while q is not None and len(w) < 24 and 'origin' in q and all(q is not k for k in w): w.append(q); q = by.get(q.get('target'))
                w = [vec(k['origin']) for k in w]
                if w:
                    o = w[0] - (ct if c == 'func_train' else og); og = og if c != 'func_train' else np.zeros(3); base = o + og
                    if min(size[0], size[1]) > 40: s.stops.append((len(mb), [k - w[0] for k in w]))
            r = int(F0(e, 'rendermode')); am = F0(e, 'renderamt') / 255; am = 1. if r in (0, 4) else min(.85, am) if r in (1, 2) else min(.5, am * .6)
            if am < .06 and r not in (0, 4): 
                if c in SEEN: continue
            o = o + og; mb.append(np.concatenate([mn + o - 1, mx + o + 1])); mo.append(o); mk.append(i); mc.append(c in SOLID and not (c in ('func_wall', 'func_wall_toggle') and fl & 8 and False)); al.append(am)
        s.mb = np.array(mb).reshape(-1, 6); s.mo = np.array(mo, float).reshape(-1, 3); H = s.H[mk] if mk else np.zeros((0, 4), np.int32); s.mr = H[:, 0].astype(np.int32); s.m1 = H[:, 3].astype(np.int32); s.mc = np.array(mc, np.bool_); s.al = np.array(al, np.float32)
        s.tele = np.array(tele).reshape(-1, 9); s.lad = np.array(s.lad).reshape(-1, 6)

    def _start(s, dm):
        """los mapas se entran por varios lados: gana el inicio que abre mas mapa"""
        P = lambda k: [e for e in s.ent if e.get('classname') == k and 'origin' in e]; d = P('info_player_deathmatch'); a = P('info_player_start'); s.spawns = []
        yaw = lambda e: F0(e, 'angle') if 'angle' in e else float((e.get('angles', '0 0 0').split() + ['0', '0'])[1])
        for e in d: s.spawns.append((*vec(e['origin']), yaw(e)))
        c = (d or a) if dm else (a or d); best = None
        if not c: raise SystemExit('El mapa no tiene punto de inicio')
        for e in c[:6]:
            o = vec(e['origin']); g = next((g for g in (s.drop(o[0] + .13, o[1] + .17, o[2] + k) for k in (1, 10, 20, -16)) if g is not None), None)
            if g is None: continue
            s.start = (o[0] + .13, o[1] + .17, g, yaw(e)); n = s._reach() if len(c) > 1 else 1
            if best is None or n > best[0] * 1.1: best = (n, s.start)
        if best is None: raise SystemExit('El inicio del mapa cae dentro de una pared')
        s.start = best[1]

    def _reach(s):
        from core.grid import flood
        return len(flood(s, 112, s.start[:2], 700)[1])

    # --- caminar
    def tr(s, a, b): return _trace_all(s.cn, s.pl, s.H[0, 3], s.m1, s.mo, s.mb, s.mc, *map(float, a), *map(float, b))

    def drop(s, x, y, z):
        f = s.tr((x, y, z), (x, y, z - 4096)); return None if f < 0 or f >= 1 else z - 4096 * f

    def _plat(s, x, y, z, e): return next((a for a in s.plats if a[0] < x < a[2] and a[1] < y < a[3] and abs(z - a[e]) < 8), None)

    def _up(s, a): k = int(a[6]); mo, mb = s.mo.copy(), s.mb.copy(); mo[k, 2] += a[7]; mb[k, [2, 5]] += a[7]; return mo, mb

    def ride(s, x, y, z):
        """a donde lleva el elevador o tren bajo los pies, o None"""
        for k, w in s.stops:
            b = s.mb[k]
            if len(w) > 1 and b[0] - 14 < x < b[3] + 14 and b[1] - 14 < y < b[4] + 14 and b[2] < z - 17 < b[5] + 4:
                for d in sorted(w[1:], key=lambda d: -np.abs(d).sum()):
                    if np.abs(d).sum() < 40: continue
                    mo, mb = s.mo.copy(), s.mb.copy(); mo[k] += d; mb[k] += np.tile(d, 2); q = (x + d[0], y + d[1], z + d[2])
                    f = _trace_all(s.cn, s.pl, s.H[0, 3], s.m1, mo, mb, s.mc, q[0], q[1], q[2] + 4., q[0], q[1], q[2] - 8.)
                    if 0 <= f < 1 and s.drop(*q) is not None: return q
        a = s._plat(x, y, z, 4); mo, mb = s._up(a) if a else (s.mo, s.mb); t = a[5] if a else None
        if a is None:
            a = s._plat(x, y, z, 5)
            if a is None: return None
            t = a[4]
        f = _trace_all(s.cn, s.pl, s.H[0, 3], s.m1, mo, mb, s.mc, float(x), float(y), t + 10., float(x), float(y), t - 10.)
        return None if f < 0 or f >= 1 or s._wet(x, y, t) else t + 10 - 20 * f

    def move(s, x0, y0, z0, x1, y1):
        a = s._plat(x0, y0, z0, 5) if s._plat(x0, y0, z0, 4) is None else None; mo, mb = s._up(a) if a else (s.mo, s.mb)
        r, x, y, z = _walk(s.nd, s.lc, s.cn, s.pl, s.H[0, 3], s.m1, mo, mb, s.mc, s.tele, s.lad, float(x0), float(y0), float(z0), float(x1), float(y1))
        if r == 1: return None if s._wet(x, y, z) else ('ok', z)
        if r == 2: g = s.drop(x, y, z); return ('tele', (x, y, g)) if g is not None and not s._wet(x, y, g) else None
        return None

    def _wet(s, x, y, z): return _content(s.nd, s.lc, s.pl, x, y, z - 14) in (-4, -5)

    def clear(s, x, y, z): return s.tr((x - 6, y, z + 4), (x + 6, y, z + 4)) >= 1 and s.tr((x, y - 6, z + 4), (x, y + 6, z + 4)) >= 1

    def tight(s, x, y, z): return s.tr((x, y, z + 1), (x, y, z + 3)) >= 1

    def eye(s, x, y, z):
        """de pie; en ductos, hasta donde deje el techo"""
        lo, hi = z, z - 18 + EYE + 6; f = _point(s.nd, s.lc, s.pl, s.mr, s.mo, s.mb, s.mc, x, y, lo, hi); return max(z + 8, lo + (hi - lo) * f - 6)

    def render(s, x, y, z):
        out = np.zeros((176, 1024, 4), np.float32); dep = np.zeros(1024, np.float32); gn = np.zeros((176, 1024, 4), np.float32); x, y, z = map(float, (x, y, z))
        _cyl(x, y, s.eye(x, y, z), z - 18, s.nd, s.pl, s.H[0, 0], s.mr, s.mo, s.mb, s.al, s.fi, s.ext, s.tv, s.poly, s.off, s.flat, s.light, s.tx, s.to, s.dim, s.pal, s.mean, s.fn, s.sky, out, dep, gn)
        return _ink(out[..., :3], gn), out[..., 3] > .5, np.median(dep.reshape(128, 8), 1)


@nb.njit(cache=True)
def _point(nd, lc, pl, mr, mo, mb, mc, x, y, z0, z1):
    for i in range(33):
        z = z0 + (z1 - z0) * i / 32
        if _content(nd, lc, pl, x, y, z) in (-2, -6): return max(0, i - 1) / 32
        for k in range(len(mr)):
            b = mb[k]
            if mc[k] and b[0] < x < b[3] and b[1] < y < b[4] and b[2] < z < b[5]:
                n = mr[k]
                while n >= 0: p = pl[nd[n, 0]]; n = nd[n, 1] if p[0] * (x - mo[k, 0]) + p[1] * (y - mo[k, 1]) + p[2] * (z - mo[k, 2]) - p[3] >= 0 else nd[n, 2]
                if lc[-n - 1] == -2: return max(0, i - 1) / 32
    return 1.


@nb.njit(cache=True)
def _trace_all(cn, pl, root, m1, mo, mb, mc, ax, ay, az, bx, by, bz):
    f = _hull(cn, pl, root, ax, ay, az, bx, by, bz)
    for i in range(len(m1)):
        if not mc[i]: continue
        b = mb[i]
        if min(ax, bx) > b[3] + 17 or max(ax, bx) < b[0] - 17 or min(ay, by) > b[4] + 17 or max(ay, by) < b[1] - 17 or min(az, bz) > b[5] + 19 or max(az, bz) < b[2] - 19: continue
        f = min(f, _hull(cn, pl, m1[i], ax - mo[i, 0], ay - mo[i, 1], az - mo[i, 2], bx - mo[i, 0], by - mo[i, 1], bz - mo[i, 2]))
    return f


@nb.njit(cache=True)
def _walk(nd, lc, cn, pl, root, m1, mo, mb, mc, tele, lad, x, y, z, x1, y1):
    d = math.hypot(x1 - x, y1 - y); n = max(1, int(math.ceil(d / 8))); sx = (x1 - x) / n; sy = (y1 - y) / n
    for i in range(n):
        for t in tele:
            if t[0] - 16 < x + sx < t[3] + 16 and t[1] - 16 < y + sy < t[4] + 16 and t[2] - 18 < z < t[5] + 18: return 2, t[6], t[7], t[8]
        if _trace_all(cn, pl, root, m1, mo, mb, mc, x, y, z, x + sx, y + sy, z) < 1:
            wet = _content(nd, lc, pl, x, y, z) == -3; got = False; u = z; top = -1e9
            for b in lad:                                    # escalera de mano: hasta arriba y adelante
                if b[0] - 22 < x < b[3] + 22 and b[1] - 22 < y < b[4] + 22 and b[2] - 40 < z < b[5]: top = max(top, b[5] + 20 - z)
            for h in (18., 44., 62., 120., 240., top, top + 24):               # escalon, salto, salto agachado, nadar, escalera
                if h <= 0 or h > 65 and h < top - 1 and not wet or h > 65 and top < 0 and not wet: continue
                f = _trace_all(cn, pl, root, m1, mo, mb, mc, x, y, z, x, y, z + h); u = z + h * max(f, 0.)
                if f >= 0 and _trace_all(cn, pl, root, m1, mo, mb, mc, x, y, u, x + sx, y + sy, u) >= 1: got = True; break
            if not got: return 0, x, y, z
            z = u
        x += sx; y += sy; f = _trace_all(cn, pl, root, m1, mo, mb, mc, x, y, z, x, y, z - 4000.)
        if f >= 1 or f < 0: return 0, x, y, z
        z -= 4000. * f
    return 1, x, y, z


@nb.njit(cache=True, fastmath=True)
def _cast(nd, pl, root, fi, ext, tv, poly, off, tx, to, dim, ox, oy, oz, dx, dy, dz, tmax, sn, st):
    """primera cara que toca el rayo -> t, cara, s, t; las rejas '{' dejan pasar por sus huecos"""
    k = 1; sn[0] = root; st[0] = 0.; st[128] = tmax
    while k > 0:
        k -= 1; n = sn[k]; a = st[k]; b = st[128 + k]
        if n < -1:
            hn = -n - 2; p = pl[nd[hn, 0]]; px = ox + dx * a; py = oy + dy * a; pz = oz + dz * a
            for f in range(nd[hn, 3], nd[hn, 3] + nd[hn, 4]):
                if fi[f, 2] == 4: continue
                v = tv[fi[f, 3]]; s = px * v[0] + py * v[1] + pz * v[2] + v[3]; t = px * v[4] + py * v[5] + pz * v[6] + v[7]; e = ext[f]
                if s < e[0] or t < e[1] or s > e[0] + e[2] * 16 or t > e[1] + e[3] * 16: continue
                c = False; m = fi[f, 4]; j = off[f] + m - 1
                for i in range(off[f], off[f] + m):
                    if (poly[i, 1] > t) != (poly[j, 1] > t) and s < (poly[j, 0] - poly[i, 0]) * (t - poly[i, 1]) / (poly[j, 1] - poly[i, 1]) + poly[i, 0]: c = not c
                    j = i
                if c and fi[f, 2] == 3: q = fi[f, 0]; c = tx[to[q] + (int(math.floor(t)) % dim[q, 0]) * dim[q, 1] + int(math.floor(s)) % dim[q, 1]] != 255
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


@nb.njit(cache=True, fastmath=True)
def _shade(f, s, t, bt, fi, ext, flat, light, tx, to, dim, pal, mean, sky, dx, dy, dz, col):
    m = fi[f, 0]; ty = fi[f, 2]
    if ty == 1:
        ax, ay, az = abs(dx), abs(dy), abs(dz)
        if ax >= ay and ax >= az: i = 0 if dx > 0 else 1; u = -dy / ax if dx > 0 else dy / ax; v = dz / ax
        elif ay >= az: i = 2 if dy > 0 else 3; u = dx / ay if dy > 0 else -dx / ay; v = dz / ay
        else: i = 4 if dz > 0 else 5; u = -dy / az; v = -dx / az if dz > 0 else dx / az
        U = min(127, max(0, int((u + 1) * 64))); W = min(127, max(0, int((1 - v) * 64)))
        for z in range(3): col[z] = sky[i, W, U, z]
        return
    h = dim[m, 0]; w = dim[m, 1]; c = tx[to[m] + (int(math.floor(t)) % h) * w + int(math.floor(s)) % w]; g = .66 + .22 * min(1., bt / 800) if not flat[f] else .85
    if ty == 3: g = .3
    e = ext[f]; o = fi[f, 1]; u = (s - e[0]) / 16; v = (t - e[1]) / 16; i0 = min(max(int(u), 0), e[2] - 1); j0 = min(max(int(v), 0), e[3] - 1); i1 = min(i0 + 1, e[2] - 1); j1 = min(j0 + 1, e[3] - 1); u -= i0; v -= j0
    for z in range(3):                                       # con 4 paletas, la luz de color ensucia los grises: se queda en un tercio
        lv = 150. if ty == 2 else 14.
        if o >= 0 and o + (e[3] - 1) * e[2] + e[2] - 1 < len(light): lv = (light[o + j0 * e[2] + i0, z] * (1 - u) + light[o + j0 * e[2] + i1, z] * u) * (1 - v) + (light[o + j1 * e[2] + i0, z] * (1 - u) + light[o + j1 * e[2] + i1, z] * u) * v
        col[z] = max(lv, 12.)
    y = .3 * col[0] + .59 * col[1] + .11 * col[2]
    for z in range(3): col[z] = min(255., (pal[m, c, z] * (1 - g) + mean[m, z] * g) * (y * .67 + col[z] * .33) / 128)


@nb.njit(parallel=True, cache=True, fastmath=True)
def _cyl(px, py, pz, fz, nd, pl, root, mr, mo, mb, al, fi, ext, tv, poly, off, flat, light, tx, to, dim, pal, mean, fn, sky, out, dep, gn):
    F = 1024 / (2 * math.pi); near = np.zeros(len(mr), np.int64); nn = 0
    for i in range(len(mr)):
        if abs((mb[i, 0] + mb[i, 3]) / 2 - px) < 4000 and abs((mb[i, 1] + mb[i, 4]) / 2 - py) < 4000: near[nn] = i; nn += 1
    for X in nb.prange(1024):
        sn = np.empty(128, np.int64); st = np.empty(256); cand = np.empty(max(nn, 1), np.int64); col = np.zeros(3); c2 = np.zeros(3)
        for sub in range(2):
            a = -(X + .25 + .5 * sub - 128) / F; dx = math.cos(a); dy = math.sin(a); nc = 0
            for q in range(nn):
                b = mb[near[q]]; t0 = 0.; t1 = 1e9
                for o, d, l, h in ((px, dx, b[0], b[3]), (py, dy, b[1], b[4])):
                    if abs(d) < 1e-9:
                        if o < l or o > h: t1 = -1.
                    else: u = (l - o) / d; w = (h - o) / d; t0 = max(t0, min(u, w)); t1 = min(t1, max(u, w))
                if t0 <= t1: cand[nc] = near[q]; nc += 1
            for Y in range(176):
                dz = (84 - (Y + .25 + .5 * (1 - sub))) / F; bt, f, s, t = _cast(nd, pl, root, fi, ext, tv, poly, off, tx, to, dim, px, py, pz, dx, dy, dz, 12000., sn, st); gt = 1e9; gf = -1; gs = 0.; gg = 0.; ga = 0.
                for q in range(nc):
                    i = cand[q]; t2, f2, s2, tt2 = _cast(nd, pl, mr[i], fi, ext, tv, poly, off, tx, to, dim, px - mo[i, 0], py - mo[i, 1], pz - mo[i, 2], dx, dy, dz, min(bt, 12000.), sn, st)
                    if f2 < 0 or t2 >= bt: continue
                    if al[i] > .99: bt = t2; f = f2; s = s2; t = tt2
                    elif t2 < gt: gt = t2; gf = f2; gs = s2; gg = tt2; ga = al[i]
                if f < 0: continue
                if sub == 0: gn[Y, X, 0] = fn[f, 0]; gn[Y, X, 1] = fn[f, 1]; gn[Y, X, 2] = fn[f, 2]; gn[Y, X, 3] = bt
                _shade(f, s, t, bt, fi, ext, flat, light, tx, to, dim, pal, mean, sky, dx, dy, dz, col)
                if gf >= 0 and gt < bt:                      # vidrio, agua o reja translucida: se mezcla con lo de atras
                    _shade(gf, gs, gg, gt, fi, ext, flat, light, tx, to, dim, pal, mean, sky, dx, dy, dz, c2)
                    for z in range(3): col[z] = col[z] * (1 - ga) + c2[z] * ga
                for z in range(3): out[Y, X, z] += .5 * col[z]
                if not flat[f] and fi[f, 2] in (0, 3): out[Y, X, 3] += .5
        a = -(X + .5 - 128) / F; dx = math.cos(a); dy = math.sin(a); far = 0.
        for hh in (12., 32., 48., pz - fz + 20):              # tapa sprites solo si estorba a varias alturas
            t, f, s, tt = _cast(nd, pl, root, fi, ext, tv, poly, off, tx, to, dim, px, py, fz + hh, dx, dy, 0., 12000., sn, st)
            for i in near[:nn]:
                if al[i] > .99 and mb[i, 2] < fz + hh < mb[i, 5]: t2, f2, s, tt = _cast(nd, pl, mr[i], fi, ext, tv, poly, off, tx, to, dim, px - mo[i, 0], py - mo[i, 1], fz + hh - mo[i, 2], dx, dy, 0., 12000., sn, st); t = min(t, t2)
            far = max(far, min(t, 12000.))
        dep[X] = far
