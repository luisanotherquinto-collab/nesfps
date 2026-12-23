"""Ambiente oscuro original para los mapas de Quake: el PAK shareware no trae musica (iba en pistas de CD)."""
from core.music import P, D, REST, SONGS

R = REST
def row(g, l, b, d, e, c, gi='pad', li='bell', ei='pad', ci='pad'): return [g, l, b, d, e, c], [gi, li, 'bass', 'kick', ei, ci]


B1 = P('D3 . . . . . . . . . . . x . . .', 'D3 . . . . . Eb3 . . . D3 . . . x .'); B2 = P('Bb2 . . . . . . . . . . . x . . .', 'A2 . . . . . . . Bb2 . . . A2 . x .')
G1 = P('D3 . . . . . . . . . . . . . . .', 'Eb3 . . . . . . . D3 . . . . . . .'); G2 = P('F3 . . . . . . . . . . . . . . .', 'E3 . . . . . . . Eb3 . . . . . . .')
E1 = P('A3 . . . . . . . . . . . . . . .', 'Ab3 . . . . . . . A3 . . . . . . .'); E2 = P('. . . . D4 . . . . . . . . . . .', '. . . . Eb4 . . . . . . . C#4 . . .')
L1 = P('. . . . . . . . D5 . . . . . . .', '. . . . . . . . . . Eb5 . . . . .'); L2 = P('A5 . . Ab5 . . . . . . . . . . . .', '. . . . D5 . . . . . . . C#5 . . .')
D0 = D('R...............', '........R.......'); D1 = D('A...........R...', '....A.......R...'); D2 = D('K.....K.S.......', 'K.....K.S...A...'); D3 = D('K..hK..hS..hK..h', 'K..hK..hS..hA.hh')
C1 = P('D3 . D3 . . D3 . . D3 . D3 . . Eb3 . .', 'D3 . D3 . . D3 . . C3 . C3 . . C#3 . .')
FIGHT = [row(G1, R, B1, D0, E1, R), row(G2, L1, B1, D1, E1, E2), row(G1, L2, B2, D0, E1, R), row(G2, R, B2, D1, R, E2),
         row(C1, R, B1, D2, E1, R, 'chug'), row(C1, L1, B1, D3, E1, E2, 'chug'), row(C1, L2, B2, D3, E1, E2, 'chug'), row(G1, R, B2, D1, E1, R)]
QUAKE = [('title', FIGHT[:4], 9, 0), ('fight', FIGHT, 9, 0), SONGS[2]]
