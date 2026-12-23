"""Hojas de sprites 8x16 en 5 tamanos, arma, barra de estado y titulo (sprites.py + title.py de DoomNes, generalizados).
Un dibujo es (rgb [h,w,3] float, mascara [h,w] 0..1, x del ancla)."""
import itertools
import numpy as np
from PIL import Image
from .codec import NES, lin, Lut, gidx, BAYER, STEEL, AMBER, RAMPS
from . import font

SCALES, HALF = (1.30, 0.96, 0.70, 0.48, 0.32), (24, 20, 16, 12, 8)
METAL, FIRE = [0x0F, 0x0F, 0x2D, 0x10], [0x0F, 0x06, 0x16, 0x28]
SKINS = [[0x0F, 0x07, 0x17, 0x27], [0x0F, 0x09, 0x19, 0x29], [0x0F, 0x07, 0x17, 0x37], [0x0F, 0x08, 0x18, 0x28], [0x0F, 0x06, 0x16, 0x26], [0x0F, 0x0F, 0x00, 0x10],
         [0x0F, 0x04, 0x15, 0x36], [0x0F, 0x01, 0x11, 0x31], [0x0F, 0x07, 0x00, 0x37], [0x0F, 0x0F, 0x07, 0x17], [0x0F, 0x07, 0x18, 0x38]]
BAY = np.array([[0, 2], [3, 1]], np.float32) / 4 - .375


def scaled(d, s, gain=1.):
    C, M, l = d; h, w = M.shape; tw, th = max(1, round(w * s)), max(1, round(h * s))
    f = lambda x: np.asarray(Image.fromarray(x.astype(np.float32)).resize((tw, th), Image.BOX), np.float32)
    m = f(M); c = np.stack([f(C[..., i] * M) for i in range(3)], -1) / np.maximum(m, 1e-3)[..., None]
    return np.clip(c * gain, 0, 255), m, l * s


def tuck(C, M, l, half):
    """encoge lo que sobresale (brazos, armas) para no pasar de 8 sprites por linea"""
    w = M.shape[1]; e = max(l, w - l)
    if e <= half: return C, M, l
    core = half * .62; k = (e - core) / (half - core); X = np.arange(2 * int(half)) + .5 - half
    o = lambda x: np.sign(x) * np.where(abs(x) < core, abs(x), core + (abs(x) - core) * k) + l
    P = C * M[..., None]; c = np.zeros((len(M), len(X), 3), np.float32); m = np.zeros((len(M), len(X)), np.float32)
    for i, (u, v) in enumerate(zip(o(X - .5), o(X + .5))):
        u, v = int(np.floor(u + .5)), int(np.floor(v + .5)); v = max(v, u + 1); u, v = max(0, u), min(w, v)
        if v > u: m[:, i] = M[:, u:v].max(1); c[:, i] = P[:, u:v].sum(1) / np.maximum(M[:, u:v].sum(1), 1e-3)[:, None]
    return c, m, half


class Sheet:
    """banco de 2 KB: hasta 64 sprites 8x16"""
    def __init__(s, SP): s.t = []; s.SP = SP

    def add(s, C, M, ox, oy, pals, least=2, room=64):
        def cost(k):
            m = np.pad(M, ((-len(M) % 16, 0), (k, -(M.shape[1] + k) % 8))) > .5
            n = m.reshape(-1, 16, m.shape[1] // 8, 8).sum((1, 3)) >= least; return n.sum(1).max(), n.sum()
        k = min(range(8), key=cost); C = np.pad(C, ((0, 0), (k, 0), (0, 0))); M = np.pad(M, ((0, 0), (k, 0))); ox += k
        h, w = M.shape; pw, ph = -w % 8, -h % 16; C = np.pad(C, ((ph, 0), (0, pw), (0, 0))); M = np.pad(M, ((ph, 0), (0, pw))); cols = []
        for x in range(0, w + pw, 8):
            col = []
            for y in range(0, h + ph, 16):
                m = M[y:y + 16, x:x + 8] > .5
                if m.sum() < least: continue
                c = lin(np.clip(C[y:y + 16, x:x + 8] + np.tile(BAY, (8, 4))[..., None] * 34, 0, 255)); best = None
                for p in pals:
                    d = ((c[:, :, None] - lin(NES[s.SP[p][1:]])[None, None]) ** 2).sum(-1); e = d.min(-1)[m].sum()
                    if best is None or e < best[0]: best = (e, p, np.where(m, d.argmin(-1) + 1, 0))
                b = best[2].astype(np.uint8).tobytes()
                if b not in s.t:
                    if len(s.t) >= room: continue
                    s.t.append(b)
                col.append((y - ph - round(oy), s.t.index(b) * 2, best[1]))
            if col: cols.append((x - round(ox), col[-9:]))
        return cols

    def data(s): return np.array([np.frombuffer(b, np.uint8).reshape(2, 8, 8) for b in s.t] or [np.zeros((2, 8, 8), np.uint8)]).reshape(-1, 8, 8)


def show(cols, pats, cv, x, y, SP):
    for dx, col in cols:
        for dy, t, p in col:
            for q in range(2):
                a = pats[t + q]; Y, X = y + dy + q * 8, x + dx
                if 0 <= Y <= cv.shape[0] - 8 and 0 <= X <= cv.shape[1] - 8: v = cv[Y:Y + 8, X:X + 8]; v[a > 0] = NES[SP[p]][a][a > 0]


def pick_skins(frames, gun):
    """2 paletas de sprite que mejor visten a los monstruos y las manos"""
    P = []; W = []
    for fr in frames:
        c = np.concatenate([scaled(d, .7)[0][scaled(d, .7)[1] > .5] for d in fr[:6]]); P.append(c); W.append(np.full(len(c), 1. / len(c)))
    if gun is not None: c = gun[0][gun[1] > .5]; P.append(c); W.append(np.full(len(c), .35 / len(c)))
    P = lin(np.concatenate(P)); W = np.concatenate(W); er = lambda p: ((P[:, None] - lin(NES[p[1:]])[None]) ** 2 * np.array([1, 3, 3], np.float32)).sum(-1).min(1)
    b = er(METAL); E = [er(p) for p in SKINS]
    i, j = min(itertools.combinations(range(len(SKINS)), 2), key=lambda q: (np.minimum(np.minimum(b, E[q[0]]), E[q[1]]) * W).sum())
    return [METAL, SKINS[i], SKINS[j], FIRE]


def pack(frames, bolt, gun, log=print, sheet=None, rows=44):
    """frames: [10 dibujos] x 2 tipos; bolt: dibujo; gun: dict(rest, fire, flash)"""
    SP = pick_skins(frames, gun['rest']); mon = []; most = 0; cv = np.full((1010, 1010, 3), 55, np.uint8); y = 0
    for fr in frames:
        top = max(d[1].shape[0] for d in fr[:6]); k = min(1., 88 / top)
        for i, s in enumerate(SCALES):
            y += int(s * 68) + 12
            for j, d in enumerate(fr):
                sh = Sheet(SP); C, M, l = tuck(*scaled(d, s * k), HALF[i]); m = sh.add(C, M, l, M.shape[0], [0, 1, 2, 3] if j > 5 else [0, 1, 2])
                if not m: m = [(0, [])]
                m = [q for q in m if q[1]][:7]; most = max(most, sum(len(c[1]) for c in m)); mon.append((m, sh.data())); show(m, mon[-1][1], cv, 48 + j * 92, y, SP)
        y += 16
    for i, s in enumerate(SCALES):
        sh = Sheet(SP); C, M, _ = scaled(bolt, s, 1.15); m = sh.add(C, M, M.shape[1] / 2, M.shape[0] / 2, [3]); mon.append((m, sh.data())); show(m, mon[-1][1], cv, 970, 60 + i * 70, SP)
    G = []
    for f in (0, 1):
        sh = Sheet(SP); C, M, l = gun['fire' if f else 'rest']; C, M = C[:rows], M[:rows]; fl = []
        if f: c2, m2, l2 = gun['flash']; fl = sh.add(c2, m2, l2, m2.shape[0] + M.shape[0] - gun.get('lap', 8), [3], room=16)
        g = sh.add(C, M, l, M.shape[0], [0, 1, 2], room=60)
        x = np.zeros((16, 8), np.float32); x[[4, 5, 9, 10], 3] = 1; x[7, [0, 1, 5, 6]] = 1
        cr = sh.add(np.full((16, 8, 3), 255, np.float32), x, 0, 0, [3]); G.append((g, cr, sh.data(), fl)); show(fl, sh.data(), cv, 760 + f * 120, 980, SP); show(g, sh.data(), cv, 760 + f * 120, 980, SP)
    log(f'sprites: {len(mon)} hojas, maximo {most} por monstruo, arma {sum(len(c[1]) for c in G[0][0])}')
    if sheet: Image.fromarray(cv).save(sheet)
    return dict(mon=mon, gun=G, pals=SP)


# ---- barra de estado (256 x 64, filas 22..29)
def quant(d, pal, size=None):
    C, M = d[0], d[1]
    if size:
        w, h = size; f = lambda x: np.asarray(Image.fromarray(x.astype(np.float32)).resize((w, h), Image.BILINEAR if w > M.shape[1] else Image.BOX), np.float32)
        m = f(M); C = np.stack([f(C[..., i] * M) for i in range(3)], -1) / np.maximum(m, 1e-3)[..., None]; M = m
    i = ((lin(C)[:, :, None] - lin(NES[np.array(pal)])[None, None]) ** 2).sum(-1).argmin(-1).astype(np.uint8); m = M > .5; i[~m] = 0; return i, m


def _digits(digits):
    """10 dibujos -> 40 tiles de 2 x 2"""
    G = []
    for d in digits:
        g = np.zeros((16, 16), np.uint8); C, M = d[0], d[1]
        if M.shape[0] > 16 or M.shape[1] > 16: k = 16 / max(M.shape); C, M, _ = scaled((C, M, 0), k)
        h, w = M.shape; pk = C.max(-1); hi, md = np.percentile(pk[M > .5], (62, 25)); q = np.where(M > .5, np.where(pk >= hi, 3, np.where(pk >= md, 2, 1)), 0)
        g[(16 - h) // 2:(16 - h) // 2 + h, (16 - w) // 2:(16 - w) // 2 + w] = q; G.append(g.reshape(2, 8, 2, 8).swapaxes(1, 2).reshape(4, 8, 8))
    return np.concatenate(G)


SPLIT = False                      # True: la barra sale en version de dos jugadores


def hud(steel, digits, face, panel, labels=('AMMO', 'HEALTH', 'ARMS', 'KILLS'), face_size=(24, 32), pals=(STEEL, AMBER)):
    """steel: textura de fondo; digits: 10 dibujos; panel: [(dibujo, x, y, paleta 0/1, tam)] dentro de x 148..187, y 10..32"""
    if SPLIT: return hud2(steel, digits, pals)
    P0, P1 = pals
    t = quant((np.asarray(steel, np.float32), np.ones(steel.shape[:2])), P0)[0]; a = np.tile(t[:8, :8], (8, 32)).astype(np.uint8)
    for y, v in ((0, 0), (1, 0), (2, 3), (3, 2), (4, 1), (49, 0), (50, 3), (51, 2)): a[y] = v
    a[52:62] = 1; a[62:] = 0; a[5, 4::16] = 3; a[6, 4::16] = 0; a[55, 4::16] = 2; a[56, 4::16] = 0
    for x in (56, 110, 144, 192): a[5:49, x - 1] = 0; a[5:49, x] = 3; a[5:49, x + 1] = 1

    def label(s, cx):
        m = font.line(s); x = cx - m.shape[1] // 2; a[38:45, x + 1:x + 1 + m.shape[1]][m] = 0; a[37:44, x:x + m.shape[1]][m] = 3
    lay = dict(AMMO=(1, 2), HEALTH=(8, 2), KILLS=(25, 2))
    for (cx, cy), n in zip(lay.values(), (labels[0], labels[1], labels[3])):
        x, y = cx * 8, cy * 8; a[y - 2, x - 1:x + 49] = 0; a[y - 1, x - 1:x + 49] = 1; a[y:y + 16, x:x + 48] = 0; a[y + 16, x - 1:x + 49] = 3; a[y + 17, x - 1:x + 49] = 2
        a[y - 1:y + 17, x - 1] = 0
        if x + 48 < 256: a[y - 1:y + 17, x + 48] = 3
        label(n, x + 24)
    a[8:48, 112:144] = 1; a[9:46, 113:143] = 0
    if face is not None:
        i, m = quant(face, P1, face_size); h, w = m.shape; y, x = 27 - h // 2, 128 - w // 2; a[y:y + h, x:x + w][m] = i[m]
    a[10:33, 148:188] = 0; a[9, 148:188] = 1; a[33, 148:188] = 3; a[10:33, 188] = 3; ex = np.full((8, 32), 63, np.uint8)
    for d, x, y, p, sz in panel:
        if d is None: continue
        i, m = quant(d, P1 if p else P0, sz); i = np.where(m & (i < 2), 2, i) if sz is None else i; h, w = m.shape; a[y:y + h, x:x + w][m] = i[m]
        if p: ex[y // 8:(y + h + 7) // 8, x // 8:(x + w + 7) // 8] = 63 | 64
    label(labels[2], 168)
    T = a.reshape(8, 8, 32, 8).swapaxes(1, 2).reshape(-1, 64); u, inv = np.unique(T, axis=0, return_inverse=True); assert len(u) <= 200, f'barra: {len(u)} tiles'
    G = _digits(digits)
    for x, y in lay.values(): ex[y:y + 2, x:x + 6] = 63 | 64
    ex[1:6, 14:18] = 63 | 64
    return dict(tiles=u.reshape(-1, 8, 8), nt=inv.reshape(8, 32).astype(np.uint8), ex=ex, digits=G, lay=lay)


# ---- titulo
TEXTPAL = [0x0F, 0x01, 0x11, 0x30]
TRAMPS = [[0x0F, 0x06, 0x16, 0x27], [0x0F, 0x09, 0x1A, 0x27], [0x0F, 0x16, 0x27, 0x37], [0x0F, 0x07, 0x17, 0x37], [0x0F, 0x08, 0x17, 0x28], [0x0F, 0x0C, 0x1C, 0x2C]] + list(RAMPS.values()) + [STEEL]


def title(im, lines, T_PIC=14208, T_TXT=13952, T_SPR=13696, preview=None, gain=1., fire=True):
    """im: dibujo de 256x196 (float); lines: 2 textos cortos"""
    f = np.clip((im * gain + 6) / 261, 0, 1) ** .84 * 255; y = (f @ np.array([.3, .59, .11], np.float32))[..., None]; f = np.clip(y + (f - y) * 1.28, 0, 255)
    cv = np.zeros((240, 256, 3), np.float32); cv[:196] = f
    for r in range(188, 196): cv[r] *= (196 - r) / 8
    gi = gidx(cv); gt = gi.reshape(30, 8, 32, 8).swapaxes(1, 2).reshape(960, -1); E = [Lut(p, .05).e[gt].sum(1) for p in TRAMPS]; b = Lut(TEXTPAL, .05).e[gt].sum(1)
    k = min(itertools.combinations(range(len(TRAMPS)), 3), key=lambda q: np.minimum(np.minimum(np.minimum(b, E[q[0]]), E[q[1]]), E[q[2]]).sum())
    k = sorted(k, key=lambda i: TRAMPS[i][3] in (0x37, 0x27) and TRAMPS[i][1] == 0x16); PAL = [TRAMPS[k[0]], TRAMPS[k[1]], TEXTPAL, TRAMPS[k[2]]]
    pi = np.argmin([Lut(p, .05).e[gt].sum(1) for p in PAL], 0).reshape(30, 32).astype(np.uint8); nt = np.zeros((30, 32), int); pats = {}; th = np.tile(BAYER, (2, 2))
    for r in range(30):
        for c in range(32):
            l = Lut(PAL[pi[r, c]], .05); g = gi[r * 8:r * 8 + 8, c * 8:c * 8 + 8]; q = np.where(l.l[g] * 2 > th, l.b[g], l.a[g]).astype(np.uint8); nt[r, c] = T_PIC + pats.setdefault(q.tobytes(), len(pats))
    TX = np.zeros((256, 8, 8), np.uint8); W = (12, 26)
    for r, s, w, t in ((25, 'PRESS START', 12, 32), (27, lines, 26, 64)):
        a = np.zeros((16, w * 8), np.uint8); m = font.line(s[:34]); x = (w * 8 - m.shape[1]) // 2; a[4:11, x:x + m.shape[1]] = m * 3
        TX[t:t + w * 2] = a.reshape(2, 8, w, 8).swapaxes(1, 2).reshape(-1, 8, 8); c = (32 - w) // 2; pi[r:r + 2, c:c + w] = 2; nt[r:r + 2, c:c + w] = T_TXT + t + np.arange(2 * w).reshape(2, w)
    P = np.frombuffer(b''.join(pats), np.uint8).reshape(-1, 8, 8); e = np.zeros((64, 8, 8), np.uint8); e[0][3:5, 3:5] = 3; e[0][2, 3] = e[0][5, 4] = 2; e[2][3, 3:5] = 2; e[2][4, 3] = 1; e[4][3, 3] = 1
    if preview:
        al = {T_TXT + i: q for i, q in enumerate(TX)} | {T_PIC + i: q for i, q in enumerate(P)}; o = np.zeros((240, 256, 3), np.uint8); C = NES[np.array(PAL)].astype(np.uint8)
        for r in range(30):
            for c in range(32): o[r * 8:r * 8 + 8, c * 8:c * 8 + 8] = C[pi[r, c]][al[nt[r, c]]]
        Image.fromarray(o).resize((768, 720), 0).save(preview)
    up = {0x27: [0x27, 0x37, 0x27, 0x17], 0x37: [0x37, 0x37, 0x30, 0x30]}; g = lambda c: (up.get(c, [c] * 4) if fire else [c] * 4) * 2
    return dict(pic=P, txt=TX, spr=e, nt=(nt & 255).astype(np.uint8), ex=((nt >> 8) | pi.astype(int) << 6).astype(np.uint8), pal=PAL, spal=FIRE, base=(T_SPR, T_TXT, T_PIC),
                press=(25, 10, 12, (T_TXT + 32) & 255), fire=g(PAL[0][3]), mid=[PAL[3][2]] * 8, hot=g(PAL[3][3]))


# ---- pantalla dividida
def hud2(steel, digits, pals=(STEEL, AMBER)):
    """barra de deathmatch, 256 x 56 (filas 23..29): vida y frags de cada jugador"""
    t = quant((np.asarray(steel, np.float32), np.ones(steel.shape[:2])), pals[0])[0]; a = np.tile(t[:8, :8], (8, 32)).astype(np.uint8); ex = np.full((8, 32), 63, np.uint8)
    for y, v in ((0, 0), (1, 3), (2, 2), (50, 1), (51, 0)): a[y] = v
    a[52:] = 0; a[1:52, 126] = 0; a[1:52, 127] = 3; a[1:52, 128] = 1; a[1:52, 129] = 0; lay = {}

    def label(s, cx, y, c=3): m = font.line(s); x = cx - m.shape[1] // 2; a[y + 1:y + 8, x + 1:x + 1 + m.shape[1]][m] = 0; a[y:y + 7, x:x + m.shape[1]][m] = c
    for p in (0, 1):
        for n, c in (('HP', 1), ('FR', 9)):
            cx = c + p * 16; x = cx * 8; lay[f'{n}{p + 1}'] = (cx, 1); a[6, x - 1:x + 49] = 0; a[7, x - 1:x + 49] = 1; a[8:24, x:x + 48] = 0; a[24, x - 1:x + 49] = 3; a[7:25, x - 1] = 0; a[8:25, x + 48] = 3; ex[1:3, cx:cx + 6] = 63 | 64
            label('HEALTH' if n == 'HP' else 'FRAGS', x + 24, 28)
        a[39:49, p * 128 + 30:p * 128 + 98] = 0; a[40:48, p * 128 + 32:p * 128 + 96] = 0; m = font.line(f'PLAYER {p + 1}'); a[40:47, p * 128 + 40:p * 128 + 40 + m.shape[1]][m] = 3; ex[5, 4 + p * 16:12 + p * 16] = 63 | 64
    S = np.zeros((8, 8), np.uint8); S[2] = 1; S[3] = 3; S[4] = 2; S[5] = 1; M = np.zeros((3, 8, 64), np.uint8)       # separador y letreros del final
    for i, s in enumerate(('WINNER!', 'LOSER')): m = font.line(s); x = (64 - m.shape[1]) // 2; M[i, :7, x:x + m.shape[1]] = m * (3 if i == 0 else 2)
    T = np.concatenate([a[:56].reshape(7, 8, 32, 8).swapaxes(1, 2).reshape(-1, 64), S.reshape(1, 64), M[:2].reshape(2, 8, 8, 8).swapaxes(1, 2).reshape(-1, 64)]); u, inv = np.unique(T, axis=0, return_inverse=True); inv = inv.ravel(); assert len(u) <= 200, f'barra: {len(u)} tiles'
    w, l = [int(x) for x in inv[225:233]], [int(x) for x in inv[233:241]]
    return dict(tiles=u.reshape(-1, 8, 8), nt=inv[:224].reshape(7, 32).astype(np.uint8), ex=ex[:7], digits=_digits(digits), lay=lay, sept=int(inv[224]), msg=w + l + l + w)
