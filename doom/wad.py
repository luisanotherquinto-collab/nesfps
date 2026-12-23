"""Lector de WAD: IWAD + los PWAD que quieras encima (gana el ultimo)."""
import re, struct
import numpy as np

nm = lambda b: b.split(b'\0')[0].decode('latin1').upper()


class Wad:
    def __init__(s, paths):
        s.lumps = []; s.map = {}; s.flats = {}; s.sprites = {}; s._p = {}
        for f in paths:
            d = open(f, 'rb').read(); m, n, o = struct.unpack_from('<4sii', d)
            if m not in (b'IWAD', b'PWAD'): raise SystemExit(f'{f}: no es un WAD')
            sec = None
            for i in range(n):
                a, z, q = struct.unpack_from('<ii8s', d, o + i * 16); k = nm(q); b = d[a:a + z]; s.map[k] = len(s.lumps); s.lumps.append((k, b))
                if re.fullmatch(r'F\d?_START|FF_START', k): sec = 'F'
                elif re.fullmatch(r'S\d?_START|SS_START', k): sec = 'S'
                elif k.endswith('_END'): sec = None
                elif sec == 'F' and z == 4096: s.flats[k] = np.frombuffer(b, np.uint8).reshape(64, 64)
        if 'PLAYPAL' not in s.map: raise SystemExit('Falta PLAYPAL: un PWAD necesita su IWAD (pasalo primero)')
        s.pal = np.frombuffer(s['PLAYPAL'][:768], np.uint8).reshape(256, 3).astype(np.float32)
        s.cm = np.frombuffer(s['COLORMAP'][:34 * 256], np.uint8).reshape(-1, 256)
        s.textures = {}; pn = s['PNAMES']; pn = [nm(pn[4 + i * 8:12 + i * 8]) for i in range(struct.unpack_from('<i', pn)[0])]
        for t in ('TEXTURE1', 'TEXTURE2'):
            if t not in s.map: continue
            r = s[t]
            for o in struct.unpack_from(f'<{struct.unpack_from("<i", r)[0]}i', r, 4):
                w, h, _, n = struct.unpack_from('<HHIH', r, o + 12); im = np.full((h, w), -1, np.int16)
                for k in range(n):
                    x, y, p = struct.unpack_from('<hhH', r, o + 22 + k * 10); q = s.patch(pn[p]) if p < len(pn) else None
                    if q is None: continue
                    a = q[4]; x0, y0 = max(0, x), max(0, y); a = a[y0 - y:, x0 - x:][:max(0, h - y0), :max(0, w - x0)]; v = im[y0:y0 + a.shape[0], x0:x0 + a.shape[1]]; v[a >= 0] = a[a >= 0]
                s.textures[nm(r[o:o + 8])] = im

    def __contains__(s, k): return k in s.map
    def __getitem__(s, k): return s.lumps[s.map[k]][1]

    def patch(s, k):
        """-> ancho, alto, izq, arriba, indices (-1 = transparente)"""
        k = k.upper()
        if k in s._p: return s._p[k]
        r = s[k] if k in s.map else b''; s._p[k] = None
        if len(r) < 12: return None
        w, h, l, t = struct.unpack_from('<HHhh', r)
        if not (0 < w <= 4096 and 0 < h <= 1024) or len(r) < 8 + 4 * w: return None
        im = np.full((h, w), -1, np.int16)
        for x, p in enumerate(struct.unpack_from(f'<{w}I', r, 8)):
            top = -1
            while p < len(r) and r[p] != 255:
                top = top + r[p] if r[p] <= top else r[p]                       # parches altos (DeePsea)
                n = r[p + 1]; c = r[p + 3:p + 3 + n]; c = c[:max(0, h - top)]; im[top:top + len(c), x] = np.frombuffer(c, np.uint8); p += n + 4
        s._p[k] = (w, h, l, t, im); return s._p[k]

    def maps(s):
        r = {}
        for i, (k, _) in enumerate(s.lumps):
            if i + 1 < len(s.lumps) and s.lumps[i + 1][0] == 'THINGS': r[k] = i
        return r
