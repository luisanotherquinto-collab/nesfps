"""Pieza industrial original para Half-Life: su musica iba en pistas de CD o MP3, que no se pueden pasar al APU."""
from core.music import P, D, REST, SONGS

R = REST
def row(g, l, b, d, e, c, gi='pad', li='bell', ei='pad', ci='pad'): return [g, l, b, d, e, c], [gi, li, 'bass', 'kick', ei, ci]


B1 = P('E2 . . . . . E2 . . . . . G2 . . .', 'E2 . . . . . E2 . . . F2 . . . x .'); B2 = P('E2 . E2 . . E2 . . E2 . E2 . G2 . F2 .', 'E2 . E2 . . E2 . . A#2 . A2 . G2 . F2 .'); B3 = P('C2 . C2 . . C2 . . C2 . C2 . D2 . . .', 'D#2 . D#2 . . D#2 . . D2 . D2 . F2 . . .')
G1 = P('E3 . . . . . . . . . . . . . . .', 'F3 . . . . . . . E3 . . . . . . .'); G2 = P('G3 . . . . . . . . . . . . . . .', 'A#3 . . . . . . . A3 . . . . . . .'); G3 = P('C3 . . . . . . . D3 . . . . . . .', 'D#3 . . . . . . . F3 . . . . . . .')
E1 = P('B3 . . . . . . . . . . . . . . .', 'A#3 . . . . . . . B3 . . . . . . .'); E2 = P('. . . . E4 . . . . . . . . . . .', '. . . . F4 . . . . . . . D#4 . . .')
L1 = P('E5 . . . B4 . . . . . . . E5 . F5 .', '. . . . . . . . B4 . . . A#4 . . .'); L2 = P('. . . . . . G5 . . . E5 . . . . .', '. . . . . . A#5 . . . A5 . . . x .')
D0 = D('R.......h.......', 'R.......h...A...'); D1 = D('K..h..K.S..h..h.', 'K..h..K.S..hK.hh'); D2 = D('K.hhS.hKK.hhS.hh', 'K.hhS.hKK.hhSShh')
C1 = P('E3 . E3 . . E3 . . E3 . E3 . G3 . F3 .', 'E3 . E3 . . E3 . . A#3 . A3 . G3 . F3 .')
FIGHT = [row(G1, L1, B1, D0, E1, R), row(G2, L2, B1, D0, E1, E2), row(G1, L1, B2, D1, E1, R), row(G2, R, B2, D1, E1, E2), row(C1, L2, B2, D2, E1, R, 'chug'), row(C1, L1, B2, D2, E1, E2, 'chug'), row(G3, L2, B3, D1, E1, R), row(G3, L1, B3, D2, R, E2)]
HALF = [('title', FIGHT[:4], 8, 0), ('fight', FIGHT, 7, 0), SONGS[2]]
