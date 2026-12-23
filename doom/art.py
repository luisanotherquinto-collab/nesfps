"""Monstruos, escopeta, barra y titulo sacados del WAD"""
import numpy as np
from PIL import Image
from core import sprites as sp

# tipo: prefijo, vida (la escopeta quita 3, de cerca 6), alcance (menos de 20 = solo muerde), caminar, atacar, dolor, caer, muerto
KIND = {3004: ('POSS', 6, 60, 'ABCD', 'EF', 'G', 'HJ', 'L'), 9: ('SPOS', 6, 60, 'ABCD', 'EF', 'G', 'HJ', 'L'), 65: ('CPOS', 10, 60, 'ABCD', 'EF', 'G', 'HJ', 'N'), 84: ('SSWV', 8, 60, 'ABCD', 'FG', 'H', 'IK', 'M'),
        3001: ('TROO', 9, 60, 'ABCD', 'EG', 'H', 'IK', 'M'), 3002: ('SARG', 15, 9, 'ABCD', 'EG', 'H', 'IK', 'N'), 58: ('SARG', 15, 9, 'ABCD', 'EG', 'H', 'IK', 'N'), 3006: ('SKUL', 9, 9, 'ABAB', 'CD', 'E', 'FH', 'I'),
        3005: ('HEAD', 30, 60, 'AAAA', 'BD', 'E', 'GI', 'L'), 69: ('BOS2', 40, 60, 'ABCD', 'EG', 'H', 'IK', 'O'), 3003: ('BOSS', 60, 60, 'ABCD', 'EG', 'H', 'IK', 'O'), 68: ('BSPI', 40, 60, 'ABCD', 'GH', 'I', 'JL', 'P'),
        71: ('PAIN', 30, 60, 'ABCB', 'EF', 'G', 'HJ', 'L'), 66: ('SKEL', 24, 60, 'ACDF', 'JK', 'L', 'MO', 'Q'), 67: ('FATT', 45, 60, 'ABCD', 'HI', 'J', 'KN', 'T'), 64: ('VILE', 45, 60, 'ACDE', 'HO', 'Q', 'RU', 'Y'),
        16: ('CYBR', 150, 60, 'ABCD', 'EF', 'G', 'HK', 'P'), 7: ('SPID', 150, 60, 'ABCD', 'GH', 'I', 'JM', 'S')}
WHO = dict(POSS='zombi', SPOS='sargento', CPOS='ametrallador', SSWV='SS', TROO='imp', SARG='demonio', SKUL='alma perdida', HEAD='cacodemonio', BOS2='hell knight', BOSS='baron', BSPI='arachnotron', PAIN='pain elemental', SKEL='revenant', FATT='mancubus', VILE='arch-vile', CYBR='cyberdemon', SPID='spider mastermind')


def draw(W, n):
    p = W.patch(n)
    if p is None or not (p[4] >= 0).any(): return None
    w, h, l, t, a = p; m = a >= 0; c = np.zeros((h, w, 3), np.float32); c[m] = W.pal[a[m]]; return c, m.astype(np.float32), float(l)


def frame(W, pre, f):
    for n in (f'{pre}{f}1', f'{pre}{f}0', f'{pre}{f}1{f}5', f'{pre}{f}1{f}1'):
        d = draw(W, n)
        if d: return d
    for k in W.map:                                      # rotaciones raras: la primera que haya
        if k.startswith(pre + f) and draw(W, k): return draw(W, k)
    return None


def monster(W, t):
    pre, hp, r, *fr = KIND[t]; o = []
    for f in ''.join(fr):
        d = frame(W, pre, f)
        if d is None: d = o[-1] if o else None
        if d is None: return None
        o.append((np.clip(d[0] * 1.32, 0, 255), d[1], d[2]))
    return o


def monsters(L):
    z = lambda x, y: float(L.sec[max(0, L.at(x + .37, y + .41)), 0])
    return [(int(t[3]) if t[3] != 58 else 3002, float(t[0]), float(t[1]), z(t[0], t[1])) for t in L.things if t[3] in KIND and not t[4] & 16 and frame(L.wad, KIND[t[3]][0], 'A')]


def gun(W):
    a = draw(W, 'SHTGA0') or draw(W, 'PISGA0')
    if a is None: raise SystemExit('El WAD no trae ni escopeta ni pistola (SHTGA0/PISGA0)')
    fl = draw(W, 'SHTFA0') or draw(W, 'PISFA0') or (np.full((12, 24, 3), 255., np.float32), np.ones((12, 24), np.float32), 12.)
    r = sp.scaled(a, .8, 1.1); r = (r[0], r[1], r[1].shape[1] / 2); f = sp.scaled(fl, .92, 1.65); f = (f[0][:16], f[1][:16], f[1].shape[1] / 2)
    return dict(rest=r, fire=r, flash=f)


def bolt(W):
    for n in ('BAL1A0', 'BAL2A1A5', 'MISLB0', 'PUFFA0'):
        d = draw(W, n)
        if d: return d
    y, x = np.mgrid[-7.5:8, -7.5:8]; return np.full((16, 16, 3), (255, 150, 30), np.float32), (x * x + y * y < 50).astype(np.float32), 8.


def hud(W):
    b = W.patch('STBAR'); st = W.pal[np.maximum(b[4], 0)][4:12, 8:16] if b and b[1] >= 12 and b[0] >= 16 else np.full((8, 8, 3), 110, np.float32)
    dg = [draw(W, f'STTNUM{i}') for i in range(10)]
    if any(d is None for d in dg):
        from core import font
        dg = [(np.full((14, 10, 3), 230, np.float32), np.kron(font.line(str(i)), np.ones((2, 2))).astype(np.float32), 0) for i in range(10)]
    pn = [(draw(W, n), x, y, p, None) for n, x, y, p in (('STYSNUM2', 152, 13, 1), ('STYSNUM3', 160, 13, 1), ('STGNUM4', 178, 13, 0), ('STGNUM5', 152, 24, 0), ('STGNUM6', 165, 24, 0), ('STGNUM7', 178, 24, 0))]
    return sp.hud(st, dg, draw(W, 'STFST01') or draw(W, 'STFST00'), pn)


def title(W, text, preview):
    d = None
    for n in ('TITLEPIC', 'TITLE', 'INTERPIC', 'CREDIT'):
        d = draw(W, n)
        if d: break
    c = d[0] if d else np.zeros((200, 320, 3), np.float32); h, w = c.shape[:2]
    if w / h > 1.7: k = int(h * 1.6); c = c[:, (w - k) // 2:(w - k) // 2 + k]           # portadas panoramicas
    return sp.title(np.asarray(Image.fromarray(c.astype(np.uint8)).resize((256, 196), Image.LANCZOS), np.float32), text, preview=preview)


def player(W):
    """el otro jugador: 8 direcciones x 2 pasos (0 = te mira, crece hacia tu derecha) + disparo, golpe, caida y muerto"""
    def rot(f, r):
        for k in W.map:
            if k[:4] != 'PLAY': continue
            if k[4:6] == f'{f}{r}' and draw(W, k): return draw(W, k)
            if k[6:8] == f'{f}{r}' and draw(W, k): C, M, l = draw(W, k); return C[:, ::-1], M[:, ::-1], M.shape[1] - l
        return frame(W, 'PLAY', f)
    o = [rot(f, (8 - y) % 8 + 1) for f in 'AC' for y in range(8)] + [rot('F', 1), rot('G', 1), frame(W, 'PLAY', 'J'), frame(W, 'PLAY', 'N')]
    return None if any(d is None for d in o) else [(np.clip(d[0] * 1.32, 0, 255), d[1], d[2]) for d in o]


def spawns(L): return [(float(t[0]), float(t[1]), None, float(t[2])) for t in L.things if t[3] == 11]
