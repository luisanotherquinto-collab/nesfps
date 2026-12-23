"""Junta todo en una ROM MMC5 de 2 MB (1 MB PRG + 1 MB CHR), sin cc65 ni make."""
import math, os, re, struct
import numpy as np
from .codec import planar, NES
from .asm import Asm
from . import music

HERE = os.path.dirname(os.path.abspath(__file__))
NB = 128
PER = {22: 182, 11: 256}                # slices por banco, segun las filas de la vista
B_HGH = 7                              # bancos fijos al final
MAXK = lambda n, R=22: (NB - B_HGH - 1 - -(-n // 32) - -(-n // 64)) * PER[R]      # slices que caben con n posiciones


def take(text, rd):
    """renglones '%take archivo inicio | fin': trae ese pedazo del motor de un jugador"""
    def f(m):
        s = rd(m[1]); a, b = (x.replace('\\n', '\n') for x in m[2].split(' | ')); i = s.index(a); return s[i:] if '--fin--' in b else s[i:s.index(b, i + 1)]
    return re.sub(r'(?m)^%take (\S+) (.*)$', f, text)


def link(path, G, W, U, T, songs, hp, rng, waves, log=print, dm=None):
    """dm: None, o dict(spawn=[(celda, angulo)], frags) para dos jugadores en pantalla dividida"""
    RW = len(W['ti']); per = PER[RW]; SZ = RW * 32; CH = 118 if dm else 141
    C = len(G['cells']); prg = bytearray(b'\xff' * (NB * 8192)); chr_ = bytearray(1 << 20); st = G['st']

    def putp(b, o, d): assert o + len(d) <= 8192, (b, o, len(d)); prg[b * 8192 + o:b * 8192 + o + len(d)] = d
    def putc(t, p): d = planar(p).tobytes(); chr_[t * 16:t * 16 + len(d)] = d
    n = W['ti'].shape[1]; nl = -(-n // per); B_LIB = 0; B_POS = nl; B_DEP = B_POS - (-C // 32); used = B_DEP - (-C // 64)
    B_MUS, B_GRD, B_TIT, B_SPR, B_NTC, B_EXC, B_DAT, B_MAIN = range(NB - 8, NB); assert used <= B_MUS, f'no cabe: {used} bancos'
    Z = 16384
    for z, p in zip((0, 2, 3), W['chr']): assert len(p) <= 63 * 256; putc(z * Z, p)
    ti, tk = W['ti'], W['tk']; nt = (ti & 255).astype(np.uint8); ex = ((ti >> 8) | (tk.astype(np.int64) << 6)).astype(np.uint8)
    dq = lambda q: np.clip(np.asarray(q) * 8 / st, 1, 255).astype(np.uint8)            # distancias en octavos de celda
    for b in range(nl):
        q = np.zeros((2 * RW + 1, per), np.uint8); s = slice(b * per, min(n, (b + 1) * per)); k = s.stop - s.start
        q[:RW, :k] = nt[:, s]; q[RW:2 * RW, :k] = ex[:, s]; q[2 * RW, :k] = dq(W['sdepth'][s]); putp(b, 0, q.tobytes())
    for i, l in enumerate(W['lists']): putp(B_POS + i // 32, i % 32 * 256, (l % per).astype(np.uint8).tobytes() + (l // per).astype(np.uint8).tobytes())
    for i, q in enumerate(W['depth']): putp(B_DEP + i // 64, i % 64 * 128, dq(q).tobytes())
    putp(B_GRD, 0, G['gridbank'])
    c = bytearray(); at = []
    for i in range(SZ):
        if i % CH == 0: at.append(0xA000 + len(c))
        c += struct.pack('<BHBH', 0xAD, 0x6000 + i, 0x8D, 0x2007)
        if i % CH == CH - 1 or i == SZ - 1: c.append(0x60)
    putp(B_NTC, 0, c); xc = [b''.join(struct.pack('<BHBH', 0xAD, 0x6300 + i, 0x8D, 0x5C00 + o + i) for i in range(SZ)) + b'\x60' for o in ((0, 384) if dm else (0,))]; putp(B_EXC, 0, b''.join(xc))
    a0 = round(-G['ang'] / 360 * 1024) % 1024
    sym = dict(B_LIB=B_LIB, B_POS=B_POS, B_DEP=B_DEP, B_SPR=B_SPR, B_NTC=B_NTC, B_EXC=B_EXC, B_DAT=B_DAT, B_MAIN=B_MAIN, B_GRD=B_GRD, B_MUS=B_MUS, B_TIT=B_TIT,
               STARTX=G['start'][0], STARTY=G['start'][1], STARTA=a0, SDEP=0x8000 + 2 * RW * per, SPLIT1=W['bands'][1] * 8 - 1, SPLIT2=W['bands'][2] * 8 - 1,
               NWAVE=len(waves), EXC1=0xA000 + len(xc[0]), NWARP=len(G['warps']), **{f'NTC{i}': a for i, a in enumerate(at)})
    d = bytearray()

    def S(k, v): sym[k] = 0xC000 + len(d); d.extend(bytes(int(x) & 255 for x in v))
    dx = [round(256 * math.cos(i * math.pi / 64)) for i in range(128)]; dy = [round(-256 * math.sin(i * math.pi / 64)) for i in range(128)]
    for k, v in (('DXL', dx), ('DXH', [a >> 8 for a in dx]), ('DYL', dy), ('DYH', [a >> 8 for a in dy])): S(k, v)
    PA = len(d); S('PALS', [0] * 64); S('HGT', G['hgt'])
    for j, k in enumerate(('WPL', 'WPH', 'WPX', 'WPY')): S(k, [w[j] for w in G['warps']])
    if dm:
        P = dm['spawn']; A = [round(-a / 360 * 1024) % 1024 for _, a in P]; sym.update(NSP=len(P), FRAGS=dm['frags'], SEPT=U['hud']['sept'])
        for k, v in (('SPX', [G['cells'][i][0] for i, _ in P]), ('SPY', [G['cells'][i][1] for i, _ in P]), ('SPA', A), ('SPB', [a >> 8 for a in A]), ('MSGT', U['hud']['msg'])): S(k, v)
    else:
        w = [i for q in waves for i in q]; S('SPX', [G['cells'][i][0] for i in w]); S('SPY', [G['cells'][i][1] for i in w]); S('SPZ', [G['hgt'][i] for i in w])
        S('EHP', [hp[0]] * 4 + [hp[1]] * 2); S('ERNG', [rng[0]] * 4 + [rng[1]] * 2)
    H = U['hud']
    for z in range(4): putc(z * Z + 63 * 256, H['tiles']); putc(z * Z + 63 * 256 + 200, H['digits'])
    for i, (m, t) in enumerate(U['mon']): putc(Z + i * 128, t)
    gb = [210, 212]; assert len(U['mon']) * 2 <= 210
    for b, q in zip(gb, U['gun']): putc(Z + b * 64, q[2])
    e = bytearray()

    def ml(m):
        a = 0x8000 + len(e); e.append(len(m))
        for x, col in m:
            e.extend((x & 255, len(col)))
            for y, t, p in col: e.extend((y & 255, t, p))
        assert len(e) - (a - 0x8000) < 256; return a
    ma = [ml(m) for m, _ in U['mon']]; ga = [ml(q[0]) for q in U['gun']]; ca = [ml(q[1]) for q in U['gun']]; fa = ml(U['gun'][1][3]); putp(B_SPR, 0, e)
    for k, v in (('MONL', ma), ('MONH', [a >> 8 for a in ma]), ('GUNL', ga), ('GUNH', [a >> 8 for a in ga]), ('GUNB', gb), ('FLL', [fa]), ('FLH', [fa >> 8]), ('CRL', ca), ('CRH', [a >> 8 for a in ca])): S(k, v)
    dd = [max(1, i) * st / 8 for i in range(256)]; from .sprites import SCALES as sc
    S('SIZET', [min(range(5), key=lambda j: abs(math.log(sc[j] * q / 163))) for q in dd]); S('FOOT', [min(160, round(84 + G.get('eye', 41.) * 163 / q)) for q in dd])
    S('BOLTY', [min(130, round(84 + 8 * 163 / q)) for q in dd]); S('FKZ', [min(255, round(8 * 8 * 163 / q)) for q in dd]); S('HALFW', [round(20 * s + 4) for s in sc])
    S('ATAN', [round(math.atan(i / 256) * 512 / math.pi) for i in range(256)]); S('HYP', [round((math.sqrt(1 + (i / 256) ** 2) - 1) * 256) for i in range(256)])
    S('DX8', [round(16 * math.cos(i * math.pi / 64)) for i in range(128)]); S('DY8', [round(-16 * math.sin(i * math.pi / 64)) for i in range(128)])
    S('HUDX', [H['lay'][k][0] for k in (('HP1', 'HP2', 'FR1', 'FR2') if dm else ('HEALTH', 'AMMO', 'KILLS'))]); S('HUDNT', H['nt'].ravel()); S('HUDEX', H['ex'].ravel()); S('BOBX', [128, 129, 131, 132, 132, 131, 129, 128])
    S('SPALS', [x for p in U['pals'] for x in p]); S('TFIRE', T['fire']); S('TMID', T['mid']); S('THOT', T['hot'])
    up = lambda c: {0x0F: 0x0F, 0x2D: 0x00, 0x00: 0x10, 0x10: 0x20, 0x3D: 0x20}.get(c, c + 0x10 if c < 0x20 else 0x30)
    lum = lambda c: NES[c].mean(); red = lambda c: 0x0F if c == 0x0F else 0x06 if lum(c) < 85 else 0x16 if lum(c) < 130 else 0x26
    base = [x for p in W['pal'] for x in p]; d[PA:PA + 64] = bytes(base + [red(c) for c in base] + [up(c) for c in base] + [0x0F if c == 0x0F else 0x06 if lum(c) < 130 else 0x16 for c in base]); putp(B_DAT, 0, d)
    R = range(RW); L = lambda r: 0x8000 + r * per; o2 = 384
    rep = dict(COLCOPY=''.join(f' lda {L(r)},x\n sta {0x6620 + r}\n lda {L(RW + r)},x\n sta {0x6640 + r}\n' for r in R),
               VIEWCOPY=''.join(f' lda {L(r)},x\n sta {0x6000 + r * 32},y\n lda {L(RW + r)},x\n sta {0x6300 + r * 32},y\n' for r in R),
               EXCOL=''.join(f' lda {0x6640 + r}\n sta {0x5C00 + r * 32},y\n' for r in R), NTCOL=''.join(f' lda {0x6620 + r}\n sta $2007\n' for r in R))
    t0, t1, t2 = T['base']
    for a, q in ((t0, T['spr']), (t1, T['txt']), (t2, T['pic'])): putc(Z + a, q)
    putp(B_TIT, 0, T['nt'].tobytes() + bytes(64) + T['ex'].tobytes() + bytes([x for p in T['pal'] for x in p] + T['spal'] * 4 + [0] * 32))
    r, k, m, x = T['press']; sym.update(T_SPRB=t0 // 64, TXT=x, TLEN=m, TPOS=(r * 32 + k) & 255); rd = lambda f: open(os.path.join(HERE, f), encoding='utf-8').read()
    if dm:
        rep = dict(VIEWCOPY=rep['VIEWCOPY'])
        for j in (0, 1):
            c = 0x6620 + j * 64; rep[f'COLCOPY{j}'] = ''.join(f' lda {L(r)},x\n sta {c + r}\n lda {L(RW + r)},x\n sta {c + 32 + r}\n' for r in R)
            rep[f'EXCOL{j}'] = ''.join(f' lda {c + 32 + r}\n sta {0x5C00 + j * o2 + r * 32},y\n' for r in R); rep[f'NTCOL{j}'] = ''.join(f' lda {c + r}\n sta $2007\n' for r in R)
        src = take(rd('dm.s'), rd) + rd('title.s')
        for a, b in ((' inc steps\n lda #0\n sta phase\n', ' inc steps\n lda pl\n sta own\n lda #0\n sta phase\n'), (' cmp #161\n bcs @sn\n ldx oamp\n', ' cmp #113\n bcs @sn\n cmp #32\n bcc @sn\n clc\n adc voff\n ldx oamp\n'), (' ldx #2\n@l: lda hp,x\n', ' ldx #3\n@l: lda hpa,x\n')): assert src.count(a) == 1, a; src = src.replace(a, b)
    else: src = rd('eng.s') + rd('combat.s') + rd('title.s')
    for k, v in rep.items(): assert src.count(k + '\n') == 1, k; src = src.replace(k + '\n', v)
    A = Asm(sym); code = A.run(src, 0xE000, 0x1FFA); putp(B_MAIN, 0, code + struct.pack('<3H', A.sym['nmi'], A.sym['reset'], A.sym['irq']))
    mus, ms, _ = music.pack(0xA200, songs); PL = Asm({**A.sym, **ms}); putp(B_MUS, 0, PL.run(rd('player.s'), 0xA000, 0x200) + mus)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    open(path, 'wb').write(b'NES\x1a' + (bytes((NB // 2, 128, 0x50, 8, 0, 0, 7, 0, 0, 0, 0, 1)) if dm else bytes((NB // 2, 128, 0x50, 0, 1)) + bytes(7)) + prg + chr_)
    log(f'codigo {A.used}/8186 B, zp {A.zp}/256, datos {len(d)}/8192, sprites {len(e)}/8192, musica {len(mus)}/7680, PRG {used + 8}/{NB} bancos, {n} slices')
    return A.sym


def dump_sym(sym, path):
    open(path, 'w', encoding='utf-8', newline='\n').write(''.join(f'{v:04X} {k}\n' for k, v in sorted(sym.items(), key=lambda q: (q[1], q[0])) if isinstance(v, int)))
