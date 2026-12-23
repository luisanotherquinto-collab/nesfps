"""Musica de los mapas de Duke: la que dice USER.CON; LameDuke no trae MIDI, asi que lleva una pieza original."""
import re
from core.music import P, D, REST, SONGS

R = REST
def _r(g, l, b, d, e, c): return [g, l, b, d, e, c], ['chug', 'lead', 'bass', 'kick', 'lead', 'chug']


G1 = P('A2 . A2 . C3 . A2 . D3 . C3 . A2 . G2 .', 'A2 . A2 . C3 . A2 . Eb3 D3 C3 . A2 . G2 .'); G2 = P('D3 . D3 . F3 . D3 . G3 . F3 . D3 . C3 .', 'E3 . E3 . G3 . E3 . F3 . E3 . D3 . B2 .')
C1 = P('E3 . E3 . G3 . E3 . A3 . G3 . E3 . D3 .', 'E3 . E3 . G3 . E3 . Bb3 A3 G3 . E3 . D3 .'); C2 = P('A3 . A3 . C4 . A3 . D4 . C4 . A3 . G3 .', 'B3 . B3 . D4 . B3 . C4 . B3 . A3 . F#3 .')
B1 = P('A2 . . . A2 . . . D3 . . . A2 . G2 .', 'A2 . . . A2 . . . Eb3 . D3 . C3 . G2 .'); B2 = P('D3 . . . D3 . . . G3 . . . D3 . C3 .', 'E3 . . . E3 . . . F3 . E3 . D3 . B2 .')
L1 = P('A4 . . . . . C5 . D5 . . Eb5 D5 . C5 .', 'A4 . . . x . G4 . A4 . . . . . x .'); L2 = P('D5 . . . F5 . . . E5 . D5 . C5 . . .', 'B4 . . . D5 . . . E5 . . . . . x .')
D1 = D('K.h.S.h.K.K.S.h.', 'K.h.S.h.K.K.S.S.'); D2 = D('K.H.S.h.KKh.S.H.', 'K.H.S.h.K.KKSSSS')
FIGHT = [_r(G1, R, B1, D1, R, C1), _r(G1, L1, B1, D1, R, C1), _r(G2, L2, B2, D2, R, C2), _r(G1, L1, B1, D2, R, C1), _r(G1, R, B1, D1, R, C1), _r(G2, L2, B2, D2, R, C2)]
LAME = [('title', FIGHT[:4], 7, 0), ('fight', FIGHT, 7, 0), SONGS[2]]


def pick(src, name, log):
    """-> canciones para music.pack"""
    from doom import mus
    t = src.text('USER.CON') or src.text('MUSIC.CON'); T = {int(a): re.findall(r'[\w-]+\.mid', b, re.I) for a, b in re.findall(r'\bmusic\s+(\d+)((?:\s+[\w-]+\.mid)+)', t, re.I)}
    m = re.fullmatch(r'E(\d+)L(\d+)', name); v, l = (int(m[1]), int(m[2])) if m else ({'L': 1, 'M': 2, 'N': 3}.get(name[0], 4), int((re.findall(r'\d+', name) or ['1'])[0])); q = T.get(v) or []
    f = next((x for x in [q[(l - 1) % len(q)] if q else ''] + sum(T.values(), []) if x and x in src), None)
    s = mus.convert(src[f], 3300 if f.upper() != 'GRABBAG.MID' else 5500, log) if f else None
    if not s: log('musica: sin MIDI en los datos, va una pieza original'); return LAME
    g = next((x for x in T.get(0, []) if x in src), None); t = mus.convert(src[g], 2100, log) if g and g != f else None
    return [('title', t[1][1], t[1][2], 0) if t else s[0], s[1], s[2]]
