"""Pasa la musica del mapa (MUS o MIDI) al reproductor de 6 canales"""
import collections, struct
from core.music import SONGS, REST, DR
S1 = ('KICK', 35, 36), ('SNARE', 37, 38, 39, 40)


def mus(b):
    """-> [(tick 140 Hz, canal, nota, duracion, instrumento, volumen)]"""
    n, o = struct.unpack_from('<HH', b, 4); p = o; t = 0; on = {}; ins = [0] * 16; vol = [100] * 16; r = []
    while p < len(b):
        e = b[p]; p += 1; c = e & 15; k = e >> 4 & 7
        if k == 0:
            q = b[p] & 127; p += 1
            if (c, q) in on: a, v, i = on.pop((c, q)); r.append((a, c, q, t - a, i, v))
        elif k == 1:
            q = b[p]; p += 1
            if q & 128: vol[c] = b[p] & 127; p += 1
            q &= 127
            if (c, q) in on: a, v, i = on.pop((c, q)); r.append((a, c, q, t - a, i, v))
            on[c, q] = (t, vol[c], ins[c])
        elif k in (2, 3): p += 1
        elif k == 4:
            if b[p] == 0: ins[c] = b[p + 1]
            p += 2
        elif k == 6: break
        if e & 128:
            d = 0
            while True:
                x = b[p]; p += 1; d = d * 128 + (x & 127)
                if not x & 128: break
            t += d
    for (c, q), (a, v, i) in on.items(): r.append((a, c, q, max(1, t - a), i, v))
    return sorted(r), t


def midi(b):
    nt, div = struct.unpack_from('>HH', b, 10); p = 14; ev = []
    for _ in range(nt):
        l = struct.unpack_from('>I', b, p + 4)[0]; p += 8; e = p + l; t = 0; run = 0
        while p < e:
            d = 0
            while True:
                x = b[p]; p += 1; d = d << 7 | x & 127
                if not x & 128: break
            t += d
            if b[p] & 128: run = b[p]; p += 1
            if run >= 0xF0:
                ty = b[p] if run == 255 else 0; p += run == 255; n = 0
                while True:
                    x = b[p]; p += 1; n = n << 7 | x & 127
                    if not x & 128: break
                if run == 255 and ty == 0x51: ev.append((t, 0, 'T', int.from_bytes(b[p:p + 3], 'big'), 0))
                p += n; continue
            k = run >> 4; n = 1 if k in (12, 13) else 2; ev.append((t, 1 if k == 8 or k == 9 and b[p + 1] == 0 else 2, run, b[p], b[p + 1] if n == 2 else 0)); p += n
        p = e
    ev.sort(key=lambda q: q[:2]); us = 500000; lt = 0; s = 0.; on = {}; ins = [0] * 16; r = []
    for t, _, st, x, y in ev:
        s += (t - lt) * us / div * 140 / 1e6; lt = t
        if st == 'T': us = x; continue
        c = st & 15; c = 15 if c == 9 else 9 if c == 15 else c; k = st >> 4
        if k == 12: ins[c] = x
        elif k in (8, 9):
            if (c, x) in on: a, v, i = on.pop((c, x)); r.append((round(a), c, x, max(1, round(s - a)), i, v))
            if k == 9 and y: on[c, x] = (s, y, ins[c])
    for (c, q), (a, v, i) in on.items(): r.append((round(a), c, q, max(1, round(s - a)), i, v))
    return sorted(r), round(s)


def drum(n): return DR['K'] if n in (35, 36, 41, 43) else DR['S'] if n in (37, 38, 39, 40, 45, 47, 48, 50) else DR['H'] if n in (46, 49, 51, 55, 57, 59) else DR['h'] if n in (42, 44, 54, 69, 70) else DR['A'] if n in (52, 53, 56) else DR['h']


def inst(i, d, row):
    if 24 <= i <= 31: return 'chug' if d <= row * 1.6 else 'saw'
    if i >= 40 and (i < 56 or 88 <= i < 104) or 16 <= i < 24: return 'pad' if d > row * 2.5 else 'lead'
    return 'bell' if i < 16 and d > row * 2 else 'lead'


def convert(b, budget=5700, log=print):
    ev, end = mus(b) if b[:4] == b'MUS\x1a' else midi(b) if b[:4] == b'MThd' else ([], 0)
    if len(ev) < 16: return None
    # paso de la rejilla: el salto mas comun entre ataques, afinado por minimos cuadrados para que no se corra
    at = sorted({e[0] for e in ev}); fr, st = _step(at); row = lambda t: round((t - at[0]) / st); ch = collections.defaultdict(list)
    for e in ev: ch[e[1]].append(e)
    mel = [c for c in ch if c != 15]; mean = {c: sum(e[2] for e in ch[c]) / len(ch[c]) for c in mel}
    bass = min(mel, key=lambda c: mean[c] - (24 if any(32 <= e[4] < 40 for e in ch[c][:4]) else 0)) if mel else None
    rest = sorted((c for c in mel if c != bass), key=lambda c: -sum(min(e[3], 4 * st) for e in ch[c])) or ([bass] if mel else [])
    nr = min(row(end) // 32 + 1, 64); G = [[0] * (nr * 32) for _ in range(6)]; V = [['lead'] * nr for _ in range(6)]; cnt = [[collections.Counter() for _ in range(nr)] for _ in range(6)]

    def put(k, e, sh=0):
        r = row(e[0])
        if not 0 <= r < nr * 32: return
        n = e[2] + sh
        while n < 34: n += 12
        while n > 108: n -= 12
        if G[k][r] > 1 and G[k][r] >= n - 31 and k != 2: return
        G[k][r] = n - 31; q = r + max(1, round(e[3] / st))
        if q < nr * 32 and q - r < 30 and G[k][q] == 0: G[k][q] = 1
        cnt[k][r // 32][inst(e[4], e[3], st)] += 1
    for e in ch.get(bass, ()): put(2, e, 12)                       # el triangulo suena una octava abajo
    slot = [0, 1, 4, 5]
    for i, c in enumerate(rest[:4]):
        for e in ch[c]: put(slot[i], e)
    if len(rest) < 3:                                              # acordes: la nota grave del mismo canal llena un hueco
        for i, c in enumerate(rest):
            by = collections.defaultdict(list)
            for e in ch[c]: by[e[0]].append(e)
            for q in by.values():
                if len(q) > 1: put(slot[2 + i], min(q, key=lambda e: e[2]))
    for e in ch.get(15, ()):
        r = row(e[0]); d = drum(e[2])
        if 0 <= r < nr * 32 and (G[3][r] == 0 or {2: 5, 3: 6, 6: 4, 5: 3, 4: 1}.get(d, 0) > {2: 5, 3: 6, 6: 4, 5: 3, 4: 1}.get(G[3][r], 0)): G[3][r] = d
    song = []; pats = set(); size = 0
    for b_ in range(nr):
        P = [tuple(g[b_ * 32:b_ * 32 + 32]) for g in G]; I = [(cnt[k][b_].most_common(1) or [('lead', 0)])[0][0] for k in range(6)]; I[2], I[3] = 'bass', 'kick'
        new = {p for p in P if p not in pats}; z = len(new) * 34 + 12
        if size + z > budget or len(pats | new) > 250: break
        size += z; pats |= new; song.append((P, I))
    if not song: return None
    log(f'musica: {len(ev)} notas -> {len(song)} compases de 32, {fr} cuadros por paso, {len(song) * 32 * fr / 60:.0f} s, {len(pats)} patrones')
    return [('title', song[:max(1, min(4, len(song)))], fr, 0), ('fight', song, fr, 0), SONGS[2]]


def _step(at):
    F = 60.1 / 140; d = collections.Counter(b - a for a, b in zip(at, at[1:]) if b - a > 4); g = (d.most_common(1) or [(16, 0)])[0][0]; n = [x for x in d.elements() if abs(x - g) <= max(1.5, g * .12)]; g = sum(n) / max(1, len(n)); r = []
    for m in (1, .5, 1 / 3, 2, 2 / 3, .25):
        st = g * m
        if not 3.6 <= st * F <= 16: continue
        for q in (12, 24, 48, 96, 192, 384, 768, len(at)):
            t = [x - at[0] for x in at[:q]]; k = [round(x / st) for x in t]; z = sum(a * a for a in k)
            if z: st = sum(a * b for a, b in zip(k, t)) / z
        e = sum(abs((x - at[0]) / st - round((x - at[0]) / st)) for x in at) / len(at); r.append((e + (.05 if m < 1 else .02 if m > 1 else 0), st))
    st = min(r)[1] if r else 16.; return max(4, round(st * F)), st
