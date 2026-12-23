"""PAK, WAD2 (gfx.wad) y dibujos .lmp"""
import struct
import numpy as np


class Pak:
    def __init__(s, paths):
        s.f = {}
        for p in paths:
            d = open(p, 'rb').read(); m, o, n = struct.unpack_from('<4sii', d)
            if m != b'PACK': raise SystemExit(f'{p}: no es un PAK')
            for i in range(o, o + n, 64): a, z = struct.unpack_from('<ii', d, i + 56); s.f[d[i:i + 56].split(b'\0')[0].decode('latin1').lower()] = d[a:a + z]
        if 'gfx/palette.lmp' not in s.f: raise SystemExit('Falta gfx/palette.lmp: pasa PAK0.PAK primero')
        s.pal = np.frombuffer(s.f['gfx/palette.lmp'], np.uint8).reshape(256, 3).astype(np.float32); s.cm = np.frombuffer(s.f['gfx/colormap.lmp'][:16384], np.uint8).reshape(64, 256); s.w = {}
        g = s.f.get('gfx.wad')
        if g:
            _, n, o = struct.unpack_from('<4sii', g)
            for i in range(n): a, z = struct.unpack_from('<ii', g, o + i * 32); s.w[g[o + i * 32 + 16:o + i * 32 + 32].split(b'\0')[0].decode('latin1').upper()] = g[a:a + z]

    def __contains__(s, k): return k in s.f
    def __getitem__(s, k): return s.f[k]
    def maps(s): return [k[5:-4] for k in s.f if k.startswith('maps/') and k.endswith('.bsp') and not k.startswith('maps/b_')]

    def pic(s, n):
        """-> (rgb, mascara, 0) desde gfx/x.lmp o gfx.wad"""
        b = s.f.get(n) or s.w.get(n.upper())
        if not b: return None
        w, h = struct.unpack_from('<ii', b); a = np.frombuffer(b, np.uint8, w * h, 8).reshape(h, w); return s.pal[a], (a != 255).astype(np.float32), 0.
