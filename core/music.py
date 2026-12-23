"""Formato de musica de DoomNes (6 canales: 2A03 + 2 pulsos MMC5), con el empaquetador abierto a cualquier cancion."""
import re, struct

N = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)


def midi(t):
    m = re.match(r'([A-G])([#b]?)(\d)$', t)
    return 12 * (int(m[3]) + 1) + N[m[1]] + {'#': 1, 'b': -1, '': 0}[m[2]]


def P(*bars):
    r = [0 if t == '.' else 1 if t == 'x' else midi(t) - 31 for b in bars for t in b.split()]
    assert len(r) == 32, (len(r), bars)
    return tuple(r)


def up(p, k):
    return tuple(v if v < 2 else v + k for v in p)


def echo(p, k=3):
    return (0,) * k + p[:-k]


DR = dict(K=2, S=3, h=4, H=5, A=6, R=7)


def D(*bars):
    r = [DR.get(c, 0) for b in bars for c in b]
    assert len(r) == 32, (len(r), bars)
    return tuple(r)


REST = (1,) + (0,) * 31


def I(vol, arp=(0,), pit=(0,), duty=2, hold=None):
    v = list(vol)
    v += [v[-1] if hold is None else hold] * (32 - len(v))
    fill = lambda q: list(q) + [q[-1]] * (32 - len(q))
    return (
        [0x30 | duty << 6 | x for x in v],
        [arp[i % 3] for i in range(32)] if len(arp) == 3 else fill(arp),
        fill(pit),
    )


VIB = [0] * 17 + [0, 1, 2, 2, 2, 1, 0, 0, -1, -2, -2, -2, -1, 0, 0]
INS = dict(
    # Exact v1 25%-duty crunchy metal guitar decay (like v1's $45 Pulse 2!)
    chug=I([9, 8, 6, 5, 4, 3, 2, 1, 0], duty=1),
    saw=I([8, 7, 6, 5, 4, 3, 2, 1, 0], duty=1),
    lead=I([7, 7, 6, 5, 5, 4, 3, 2, 1, 0], duty=2),
    bell=I([8, 7, 6, 5, 4, 4, 3, 3, 2, 2, 1, 0]),
    # Pure punchy Triangle bass (matches v1's $A8 Triangle directly — no pitch arp!)
    bass=I([15]),
    # sostenido: colchones, cuerdas y coros del MUS/MIDI
    pad=I([3, 4, 5, 6, 6, 6, 5, 5, 5, 4], duty=2),
    echo=I([4, 4, 3, 3, 2, 2, 1, 0], pit=[1], duty=1),
    # Subtle MMC5 power-chord 5th backing v1's riff!
    ring=I([4, 4, 3, 2, 2, 1, 1, 0], duty=1),
    minor=I([4, 3, 3, 2, 2, 1, 1, 0], arp=(0, 3, 7), duty=1),
    major=I([4, 3, 3, 2, 2, 1, 1, 0], arp=(0, 4, 7), duty=1),
    kick=I([12, 10, 7, 4, 2, 0], pit=[9, 13, 14, 15]),
    snare=I([11, 9, 7, 5, 4, 3, 2, 1, 0], pit=[4, 6, 5, 6]),
    hat=I([4, 2, 1, 0], pit=[2]),
    open=I([5, 4, 4, 3, 2, 2, 1, 0], pit=[1]),
    anvil=I([8, 6, 7, 5, 5, 4, 3, 2, 1, 0], pit=[0x84, 0x83]),
    rumble=I([3, 4, 5, 6, 5, 4, 3, 2, 1, 0], pit=[14, 15, 15, 14, 15]),
)
ID = {k: i for i, k in enumerate(INS)}
assert len(ID) == 16

# ==============================================================================
# SONG 1: EXACT v1 E1M1 "AT DOOM'S GATE" RIFF (from v1 playable_rom_builder.py!)
# ==============================================================================
# Exact v1 32-step riff (E2=$2A8 -> E3 timer on Pulse, E2 octave on Triangle!)
RIFF_E = P('E3 E3 E4 E3 E3 D4 E3 E3 C4 E3 E3 Bb3 E3 E3 B3 C4',
         'E3 E3 E4 E3 E3 D4 E3 E3 C4 E3 E3 Bb3 G3 A3 B3 C4')
# Classic A-minor turnaround (matching E1M1's bridge in the exact same groove!)
RIFF_A = P('A3 A3 A4 A3 A3 G4 A3 A3 F4 A3 A3 Eb4 A3 A3 E4 F4',
         'A3 A3 A4 A3 A3 G4 A3 A3 F4 A3 A3 Eb4 C4 D4 E4 F4')

# Subtle octave-up lead accents on the chorus pass
L_E = P('E4 . E5 . . D5 . . C5 . . Bb4 . . B4 C5',
        'E4 . E5 . . D5 . . C5 . . Bb4 G4 A4 B4 C5')
L_A = P('A4 . A5 . . G5 . . F5 . . Eb5 . . E5 F5',
        'A4 . A5 . . G5 . . F5 . . Eb5 C5 D5 E5 F5')

D_1 = D('K...S...K.K.S...', 'K...S...K.K.S.KK')
d_hd = D('K.h.S.h.K.K.S.h.', 'K.h.S.h.K.K.S.HK')

long = lambda a, b=None: P(a + ' .' * 15, (b or '.') + ' .' * 15)


def row(g, l, b, d, e, c, gi='chug', li='lead', bi='bass', ei='ring', ci='minor'):
    return [g, l, b, d, e, c], [gi, li, bi, 'kick', ei, ci]


FIGHT = [
    # Bar 1-2: PURE UNMISTAKABLE v1 E1M1 RIFF (25% Pulse + Triangle Bass + crisp v1 drums!)
    row(RIFF_E, REST, RIFF_E, D_1, REST,         REST),
    # Bar 3-4: v1 Riff + subtle MMC5 power-chord 5th!
    row(RIFF_E, REST, RIFF_E, d_hd, up(RIFF_E, 7),  REST),
    # Bar 5-6: A-minor E1M1 bridge!
    row(RIFF_A, L_A,  RIFF_A, d_hd, up(RIFF_A, 7),  REST),
    # Bar 7-8: Return to full-power v1 E1M1 Riff + octave harmony!
    row(RIFF_E, L_E,  RIFF_E, d_hd, up(RIFF_E, 7),  REST),
]

# ==============================================================================
# SONG 0: TITLE SCREEN — Heavy v1 E1M1 Riff (brooding intro -> v1 main riff!)
# ==============================================================================
TITLE = [
    row(RIFF_E, REST, RIFF_E, D_1, REST,         REST),
    row(RIFF_E, L_E,  RIFF_E, d_hd, up(RIFF_E, 7),  REST),
]

# ==============================================================================
# SONG 2: DEATH STING
# ==============================================================================
DEATH = [
    row(
        P('E3 . . . D#3 . . . D3 . . . C#3 . . .', 'C3 . . . B2 . . . . . . . . . x .'),
        P('G4 . . . F#4 . . . F4 . . . E4 . . .', 'D#4 . . . E4 . . . . . . . . . x .'),
        P('E3 . . . D#3 . . . D3 . . . C#3 . . .', 'C3 . . . B2 . . . . . . . . . x .'),
        D('A...A...A...A...', 'A...R...........'),
        REST, REST, 'saw', 'bell', 'bass'
    )
]

# Exact v1 tempo: 8 frames per step (~112 BPM!)
SONGS = [('title', TITLE, 9, 0), ('fight', FIGHT, 8, 0), ('death', DEATH, 8, None)]


def pack(org, SONGS=SONGS):
    s = {}
    d = bytearray()
    at = lambda: org + len(d)
    pats = {}
    assert org % 256 == 0
    s['ENV'] = org
    for k in range(3):
        for i in INS.values():
            d += bytes(x & 255 for x in i[k])
    per = [0, 0] + [min(2047, round(1789773 / (16 * 440 * 2 ** ((n + 31 - 69) / 12))) - 1) for n in range(2, 90)]
    s['PERL'] = at()
    d += bytes(p & 255 for p in per)
    s['PERH'] = at()
    d += bytes(p >> 8 | 8 for p in per)
    s['DRI'] = at() - 2
    d += bytes(ID[k] for k in ('kick', 'snare', 'hat', 'open', 'anvil', 'rumble'))
    for _, S, _, _ in SONGS:
        for p, _ in S:
            for q in p:
                pats.setdefault(q, len(pats))
    pa = at()
    d += b''.join(bytes(p) for p in pats)
    A = [pa + i * 32 for i in range(len(pats))]
    s['PATL'] = at()
    d += bytes(a & 255 for a in A)
    s['PATH'] = at()
    d += bytes(a >> 8 for a in A)
    st = []
    for _, S, sp, lp in SONGS:
        a = at()
        st.append((a, sp))
        for p, i in S:
            d += bytes([pats[q] for q in p] + [ID[k] for k in i])
        d += b'\xfe' if lp is None else b'\xff' + struct.pack('<H', a + lp * 12)
    for k, v in (('SNGL', [a & 255 for a, _ in st]), ('SNGH', [a >> 8 for a, _ in st]), ('SNGT', [t for _, t in st])):
        s[k] = at()
        d += bytes(v)
    return bytes(d), s, len(pats)
