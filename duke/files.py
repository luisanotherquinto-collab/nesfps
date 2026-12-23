"""Archivos del motor Build: GRP, carpeta o ZIP; TILES*.ART, PALETTE.DAT, LOOKUP.DAT, CON y MAP v5/v7.
Lector propio a partir de los formatos publicos; no contiene codigo fuente de Build."""
import glob, io, os, re, struct, zipfile
import numpy as np

SEC5 = [('wp', '<u2'), ('wn', '<u2'), ('cp', '<i2'), ('fp', '<i2'), ('ch', '<i2'), ('fh', '<i2'), ('cz', '<i4'), ('fz', '<i4'), ('cs', 'i1'), ('fs', 'i1'), ('cx', 'u1'), ('fx', 'u1'), ('cy', 'u1'), ('fy', 'u1'),
        ('cst', 'u1'), ('fst', 'u1'), ('cpal', 'u1'), ('fpal', 'u1'), ('vis', 'u1'), ('lo', '<i2'), ('hi', '<i2'), ('ex', '<i2')]
WAL5 = [('x', '<i4'), ('y', '<i4'), ('p2', '<i2'), ('pic', '<i2'), ('over', '<i2'), ('sh', 'i1'), ('st', '<u2'), ('xr', 'u1'), ('yr', 'u1'), ('xp', 'u1'), ('yp', 'u1'), ('ns', '<i2'), ('nw', '<i2'), ('ns2', '<i2'), ('nw2', '<i2'), ('lo', '<i2'), ('hi', '<i2'), ('ex', '<i2')]
SPR5 = [('x', '<i4'), ('y', '<i4'), ('z', '<i4'), ('st', 'u1'), ('sh', 'i1'), ('xr', 'u1'), ('yr', 'u1'), ('pic', '<i2'), ('ang', '<i2'), ('v', '<i2', 3), ('own', '<i2'), ('sec', '<i2'), ('stat', '<i2'), ('lo', '<i2'), ('hi', '<i2'), ('ex', '<i2')]
SEC7 = [('wp', '<i2'), ('wn', '<i2'), ('cz', '<i4'), ('fz', '<i4'), ('cst', '<u2'), ('fst', '<u2'), ('cp', '<i2'), ('ch', '<i2'), ('cs', 'i1'), ('cpal', 'u1'), ('cx', 'u1'), ('cy', 'u1'), ('fp', '<i2'), ('fh', '<i2'), ('fs', 'i1'), ('fpal', 'u1'), ('fx', 'u1'), ('fy', 'u1'),
        ('vis', 'u1'), ('fil', 'u1'), ('lo', '<i2'), ('hi', '<i2'), ('ex', '<i2')]
WAL7 = [('x', '<i4'), ('y', '<i4'), ('p2', '<i2'), ('nw', '<i2'), ('ns', '<i2'), ('st', '<u2'), ('pic', '<i2'), ('over', '<i2'), ('sh', 'i1'), ('pal', 'u1'), ('xr', 'u1'), ('yr', 'u1'), ('xp', 'u1'), ('yp', 'u1'), ('lo', '<i2'), ('hi', '<i2'), ('ex', '<i2')]
SPR7 = [('x', '<i4'), ('y', '<i4'), ('z', '<i4'), ('st', '<u2'), ('pic', '<i2'), ('sh', 'i1'), ('pal', 'u1'), ('clip', 'u1'), ('fil', 'u1'), ('xr', 'u1'), ('yr', 'u1'), ('xo', 'i1'), ('yo', 'i1'), ('sec', '<i2'), ('stat', '<i2'), ('ang', '<i2'), ('own', '<i2'), ('v', '<i2', 3), ('lo', '<i2'), ('hi', '<i2'), ('ex', '<i2')]


class Src:
    """un juego Build visto como {NOMBRE: bytes}, venga de donde venga"""
    def __init__(s, path):
        s.f = {}; s.path = path; lo = path.lower()
        if os.path.isdir(path): s._dir(path)
        elif lo.endswith('.zip'):
            with zipfile.ZipFile(path) as z:
                for n in z.namelist():
                    if s._want(n): s._add(n, z.read(n))
        else: s._grp(open(path, 'rb').read())
        if 'TILES000.ART' not in s.f: raise SystemExit(f'{path}: no encontre TILES000.ART (ni suelto ni dentro de un GRP)')
        if 'PALETTE.DAT' not in s.f: raise SystemExit(f'{path}: falta PALETTE.DAT')

    def _want(s, n): return re.search(r'\.(art|map|dat|con|mid|grp|json)$', n, re.I) and not re.search(r'(^|[/\\])(original|restored)[/\\]', n, re.I)

    def _add(s, n, b):
        k = re.split(r'[/\\]', n)[-1].upper()
        if k.endswith('.GRP'): s._grp(b)
        else: s.f.setdefault(k, b)

    def _dir(s, d):
        for r, ds, fs in os.walk(d):
            ds[:] = [x for x in ds if x.lower() not in ('original', 'restored', 'node_modules', '.git')]
            for n in sorted(fs):
                if s._want(os.path.join(r, n)): s._add(n, open(os.path.join(r, n), 'rb').read())

    def _grp(s, b):
        if b[:12] != b'KenSilverman': raise SystemExit('No es un GRP de Build')
        n = struct.unpack_from('<i', b, 12)[0]; o = 16 + 16 * n
        for i in range(n):
            z = struct.unpack_from('<i', b, 28 + 16 * i)[0]; s.f[re.split(r'[/\\]', b[16 + 16 * i:28 + 16 * i].split(b'\0')[0].decode('latin1'))[-1].upper()] = b[o:o + z]; o += z

    @staticmethod
    def extra(path):
        q = Src.__new__(Src); q.f = {}; q._grp(open(path, 'rb').read()); return q.f

    def __contains__(s, k): return k.upper() in s.f
    def __getitem__(s, k): return s.f[k.upper()]
    def text(s, k): return re.sub(r'//[^\n]*', '', s.f.get(k.upper(), b'').decode('latin1').replace('\r', ''))


class Art:
    def __init__(s, src):
        s.d = {}; s.off = {}; s.anm = {}; s._c = {}
        for k in sorted(src.f):
            if not re.fullmatch(r'TILES\d+\.ART', k): continue
            b = src[k]; v, _, a, z = struct.unpack_from('<4i', b); n = z - a + 1; w = np.frombuffer(b, '<i2', n, 16); h = np.frombuffer(b, '<i2', n, 16 + 2 * n); p = np.frombuffer(b, '<i4', n, 16 + 4 * n); o = 16 + 8 * n
            for i in range(n):
                q = int(w[i]) * int(h[i])
                if q > 0 and o + q <= len(b): s.d[a + i] = (b, o, int(w[i]), int(h[i])); x = int(p[i]) & 0xffffffff; g = lambda v: v - 256 if v > 127 else v; s.off[a + i] = (g(x >> 8 & 255), g(x >> 16 & 255))
                o += max(q, 0)
        b = src['PALETTE.DAT']; c = np.frombuffer(b, np.uint8, 768).reshape(256, 3).astype(np.float32); s.pal = c * (4 if c.max() < 64 else 1); m = struct.unpack_from('<H', b, 768)[0]
        o = 770 if 1 < m <= 256 and b[770:774] == bytes((0, 1, 2, 3)) else 768; r = min(32, (len(b) - o) // 256); s.cm = np.frombuffer(b, np.uint8, r * 256, o).reshape(r, 256); s.look = {}
        if 'LOOKUP.DAT' in src:
            l = src['LOOKUP.DAT']
            for i in range(l[0]):
                if len(l) >= 1 + (i + 1) * 257: s.look[l[1 + i * 257]] = np.frombuffer(l, np.uint8, 256, 2 + i * 257)

    def __contains__(s, i): return i in s.d

    def tile(s, i, pal=0):
        """indices [alto, ancho]; 255 = transparente"""
        if (i, pal) not in s._c:
            if i not in s.d: return None
            b, o, w, h = s.d[i]; a = np.frombuffer(b, np.uint8, w * h, o).reshape(w, h).T
            if pal in s.look: a = np.where(a == 255, 255, s.look[pal][a]).astype(np.uint8)
            s._c[i, pal] = a
        return s._c[i, pal]

    def draw(s, i, pal=0, gain=1.):
        """dibujo (rgb, mascara, x del ancla) como los usa core.sprites"""
        a = s.tile(i, pal)
        if a is None or not (a != 255).any(): return None
        return np.clip(s.pal[a] * gain, 0, 255), (a != 255).astype(np.float32), a.shape[1] / 2 + s.off[i][0]


class Map:
    def __init__(s, b, name='?'):
        v, x, y, z, a, c = struct.unpack_from('<4i2h', b)
        if v not in (5, 7): raise SystemExit(f'{name}: MAP version {v}; se admiten 5 (LameDuke) y 7 (Duke 3D)')
        T = (SEC5, WAL5, SPR5) if v == 5 else (SEC7, WAL7, SPR7); s.ver = v; s.start = (x, y, z, a, c); o = 20; r = []
        for t in T:
            t = np.dtype(t); n = struct.unpack_from('<H', b, o)[0]; o += 2
            if o + n * t.itemsize > len(b): raise SystemExit(f'{name}: MAP truncado')
            r.append(np.frombuffer(b, t, n, o).copy()); o += n * t.itemsize
        s.sec, s.wal, s.spr = r
        if not len(s.sec) or not 0 <= c < len(s.sec): raise SystemExit(f'{name}: MAP sin sector de inicio')


def defines(src):
    return {k: int(v) for k, v in re.findall(r'define\s+(\w+)\s+(-?\d+)', src.text('DEFS.CON'))}
