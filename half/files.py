"""Archivos de Half-Life: carpeta valve, PAK, ZIP/PK3 o un .bsp suelto; texturas WAD3 y miptex con su paleta."""
import io, os, re, struct, zipfile
import numpy as np

TOP = {'maps', 'models', 'gfx', 'sprites', 'sound', 'def', 'decls', 'events', 'media', 'resource'}


def bsp_version(b): return struct.unpack_from('<i', b)[0] if len(b) >= 4 else 0


class Src:
    """nombre en minusculas -> trozo de archivo, leido solo cuando hace falta"""
    def __init__(s, paths):
        s.f = {}; s.only = None; s._w = None
        for p in paths: s.add(p)

    def add(s, p):
        if os.path.isdir(p):
            q = {x.lower(): x for x in os.listdir(p)}
            if 'valve' in q and 'maps' not in q: p = os.path.join(p, q['valve'])
            for r, _, F in os.walk(p):
                k = os.path.relpath(r, p).replace(os.sep, '/').lower(); k = '' if k == '.' else k + '/'
                for f in F: s.f[k + f.lower()] = (os.path.join(r, f), 0, None)
            for f in sorted(k for k in s.f if re.fullmatch(r'pak\d+\.pak', k)): s._pak(s.f[f][0], over=False)      # lo suelto manda sobre el PAK
            return
        m = open(p, 'rb').read(4); e = p.lower()
        if m == b'PACK': s._pak(p)
        elif m[:2] == b'PK': s._zip(zipfile.ZipFile(p))
        elif e.endswith('.bsp'):
            d = os.path.dirname(os.path.abspath(p)); u = os.path.dirname(d) if os.path.basename(d).lower() == 'maps' else d; k = 'maps/' + os.path.basename(e)
            if u != d: s.add(u)                                       # viene de una carpeta valve o de un mod: trae sus WAD y modelos
            else: s.f.update({f.lower(): (os.path.join(d, f), 0, None) for f in os.listdir(d) if f.lower().endswith('.wad')})
            v = os.path.join(os.path.dirname(u), 'valve')
            if os.path.isdir(v) and os.path.abspath(v) != u: q = s.f; s.f = {}; s.add(v); s.f.update(q)
            s.f[k] = (p, 0, None); s.only = (s.only or []) + [k]
        elif e.endswith('.wad'): s.f[os.path.basename(e)] = (p, 0, None)
        else: raise SystemExit(f'{p}: no es de Half-Life')

    def _pak(s, p, over=True):
        with open(p, 'rb') as h:
            o, n = struct.unpack('<4xii', h.read(12)); h.seek(o); d = h.read(n)
        for i in range(0, n, 64):
            k = d[i:i + 56].split(b'\0')[0].decode('latin1').lower().replace('\\', '/'); a, z = struct.unpack_from('<ii', d, i + 56)
            if over or k not in s.f: s.f[k] = (p, a, z)

    def _zip(s, z):
        for i in z.infolist():
            if i.is_dir(): continue
            q = i.filename.lower().split('/'); j = next((j for j, x in enumerate(q[:-1]) if x in TOP), None); k = '/'.join(q[j:]) if j is not None else q[-1]
            if k.endswith('.pk3'): s._zip(zipfile.ZipFile(io.BytesIO(z.read(i))))
            elif k.endswith('.pak'):
                b = z.read(i)
                if b[:4] != b'PACK': continue
                o, n = struct.unpack_from('<4xii', b)
                for t in range(o, o + n, 64): a, w = struct.unpack_from('<ii', b, t + 56); s.f[b[t:t + 56].split(b'\0')[0].decode('latin1').lower()] = b[a:a + w]
            else: s.f[k] = (z, i, None)

    def __contains__(s, k): return k.lower() in s.f

    def head(s, k, o, n):
        e = s.f[k.lower()]
        if isinstance(e, bytes): return e[o:o + n]
        if isinstance(e[0], str):
            with open(e[0], 'rb') as h: h.seek(e[1] + o); return h.read(n)
        with e[0].open(e[1]) as h: h.read(o); return h.read(n)

    def __getitem__(s, k):
        e = s.f[k.lower()]
        if isinstance(e, bytes): return e
        if isinstance(e[0], str):
            with open(e[0], 'rb') as h: h.seek(e[1]); return h.read() if e[2] is None else h.read(e[2])
        return e[0].read(e[1])

    def maps(s): return [k[5:-4] for k in sorted(s.only or [k for k in s.f if k.startswith('maps/') and k.endswith('.bsp')]) if bsp_version(s.head(k, 0, 4)) == 30]

    def ents(s, m):
        k = f'maps/{m.lower()}.bsp'; h = struct.unpack('<5i', s.head(k, 0, 20)); t = s.head(k, h[1], h[2])
        if b'classname' not in t: t = s.head(k, h[3], h[4])            # Blue Shift trae los dos primeros bloques al reves
        return [dict(re.findall(r'"([^"]*)"\s+"([^"]*)"', e)) for e in re.findall(r'\{([^}]*)\}', t.split(b'\0')[0].decode('latin1'))]

    def wads(s):
        """textura -> (archivo, inicio, largo) de todos los WAD3"""
        if s._w is None:
            s._w = {}
            for k in [k for k in s.f if k.endswith('.wad')]:
                h = s.head(k, 0, 12)
                if h[:4] != b'WAD3': continue
                n, o = struct.unpack('<ii', h[4:]); d = s.head(k, o, n * 32)
                for i in range(n):
                    a, z, _, ty = struct.unpack_from('<iiib', d, i * 32)
                    if ty == 0x43: s._w.setdefault(d[i * 32 + 16:i * 32 + 32].split(b'\0')[0].decode('latin1').lower(), (k, a, z))
        return s._w

    def texture(s, n):
        e = s.wads().get(n.lower()); return miptex(s.head(*e)) if e else None


def miptex(b, o=0):
    """-> (nombre, indices, paleta) o None si solo trae el nombre"""
    n = b[o:o + 16].split(b'\0')[0].decode('latin1').lower(); w, h, a, _, _, d = struct.unpack_from('<6I', b, o + 16)
    if not a or not 0 < w <= 4096 or not 0 < h <= 4096: return None
    im = np.frombuffer(b, np.uint8, w * h, o + a).reshape(h, w); p = o + d + (w // 8) * (h // 8) + 2
    return n, im, np.frombuffer(b, np.uint8, 768, p).reshape(256, 3).astype(np.float32)


def freehl(src):
    """fichas de monstruos de FreeHL (def/monsters/*.def): modelo, nombre y si pega de lejos o de cerca"""
    r = {}
    for k in [k for k in src.f if re.search(r'def/monsters/\w+\.def$', k)]:
        t = src[k].decode('latin1')
        for m in re.finditer(r'entityDef\s+(monster_\w+)\s*\{(.*?)\n\}', t, re.S):
            q = dict(re.findall(r'"(\w+)"\s+"([^"\n]*)"', m[2]))
            if 'model' in q: r[m[1]] = q
    return r
