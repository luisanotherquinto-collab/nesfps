"""Juegos que se pueden convertir. Cada uno sabe listar sus niveles, dibujar su plano y sacar la ROM."""
import os, re, struct
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
DOOM1 = '''Hangar|Nuclear Plant|Toxin Refinery|Command Control|Phobos Lab|Central Processing|Computer Station|Phobos Anomaly|Military Base
Deimos Anomaly|Containment Area|Refinery|Deimos Lab|Command Center|Halls of the Damned|Spawning Vats|Tower of Babel|Fortress of Mystery
Hell Keep|Slough of Despair|Pandemonium|House of Pain|Unholy Cathedral|Mt. Erebus|Limbo|Dis|Warrens
Hell Beneath|Perfect Hatred|Sever the Wicked|Unruly Evil|They Will Repent|Against Thee Wickedly|And Hell Followed|Unto the Cruel|Fear'''.split('\n')
DOOM2 = '''Entryway|Underhalls|The Gantlet|The Focus|The Waste Tunnels|The Crusher|Dead Simple|Tricks and Traps|The Pit|Refueling Base|Circle of Death|The Factory|Downtown|The Inmost Dens|Industrial Zone|Suburbs|Tenements|The Courtyard|The Citadel|Gotcha!|Nirvana|The Catacombs|Barrels o' Fun|The Chasm|Bloodfalls|The Abandoned Mines|Monster Condo|The Spirit World|The Living End|Icon of Sin|Wolfenstein|Grosse'''.split('|')


class Opt:
    out, positions, cell, slices, wade, preview = OUT, 900, None, 0, False, False


def _build(L, mon, o, f, say, sprites, kinds0, info, title, songs, hudf):
    """pasos finales, iguales para todos. info: tipo -> (nombre, vida, alcance)"""
    from core import link, pipeline, sprites as sp
    pv = lambda s: f'{f}_{s}.png' if o.preview else None
    G, S, kinds, waves = pipeline.world(L, mon, min(max(o.positions, 50), 1020), o.cell, o.slices, pv('vistas'))
    if not kinds: kinds = kinds0()
    if not waves: waves = pipeline.fill(G)
    say('monstruos:', ' + '.join(dict.fromkeys(info(k)[0] for k in kinds)), f'en {len(waves)} oleadas')
    fr, bolt, gun = sprites(kinds); U = sp.pack(fr, bolt, gun, say, pv('sprites')); U['hud'] = hudf(S['pal'][:2]); T = title(pv('titulo'))
    sym = link.link(f + '.nes', G, S, U, T, songs(), [info(k)[1] for k in kinds], [info(k)[2] for k in kinds], waves, say)
    if o.preview: link.dump_sym(sym, f + '.sym')
    say('LISTO ->', f + '.nes'); return f + '.nes'


class Doom:
    kind = 'Doom'

    def __init__(s, files):
        from doom.wad import Wad
        s.files = files; s.w = Wad(files); s.tag = re.sub(r'\W', '_', os.path.splitext(os.path.basename(files[-1]))[0]); s.title = 'Doom (' + ' + '.join(os.path.basename(f) for f in files) + ')'

    def maps(s):
        r = []
        own = len(s.files) == 1 and re.fullmatch(r'(?i)doom\w*\.wad', os.path.basename(s.files[0]))
        for m in s.w.maps():
            e = re.fullmatch(r'E([1-4])M([1-9])', m); n = re.fullmatch(r'MAP(\d\d)', m); t = ''
            if own: t = DOOM1[int(e[1]) - 1].split('|')[int(e[2]) - 1] if e else DOOM2[int(n[1]) - 1] if n and 0 < int(n[1]) < 33 else ''
            r.append((m, t))
        return r

    def plan(s, m):
        i = s.w.maps()[m]; L = {k: b for k, b in s.w.lumps[i + 1:i + 11]}
        if 'BEHAVIOR' in L or 'LINEDEFS' not in L: return None
        v = np.frombuffer(L['VERTEXES'], '<i2').reshape(-1, 2).astype(float); l = np.frombuffer(L['LINEDEFS'], '<u2').reshape(-1, 7); t = np.frombuffer(L['THINGS'], '<i2').reshape(-1, 5)
        from doom.art import KIND
        p = t[t[:, 3] == 1]; return np.concatenate([v[l[:, 0]], v[l[:, 1]]], 1), l[:, 6] == 65535, p[0][:2] if len(p) else None, t[np.isin(t[:, 3], list(KIND))][:, :2]

    def convert(s, m, o, say):
        from doom import art, mus
        from doom.level import Level
        from core import music
        W = s.w; L = Level(W, m, o.wade, say); f = os.path.join(o.out, f'{s.tag}_{m}')

        def songs():
            D2 = 'RUNNIN STALKS COUNTD BETWEE DOOM THE_DA SHAWN DDTBLU IN_CIT DEAD STLKS2 THEDA2 DOOM2 DDTBL2 RUNNI2 DEAD2 STLKS3 ROMERO SHAWN2 MESSAG COUNT2 DDTBL3 AMPIE THEDA3 ADRIAN MESSG2 ROMER2 TENSE SHAWN3 OPENIN EVIL ULTIMA'.split()
            n = re.fullmatch(r'MAP(\d\d)', m); c = [f'D_{m}'] + ([f'D_{D2[int(n[1]) - 1]}'] if n and 0 < int(n[1]) < 33 else []) + ['D_E1M1', 'D_RUNNIN']; k = next((k for k in c if k in W), None); r = mus.convert(W[k], log=say) if k else None
            if not r: say('musica: sin MUS/MIDI util, va el riff incluido')
            return r or music.SONGS
        return _build(L, art.monsters(L), o, f, say, lambda K: ([art.monster(W, k) for k in K], art.bolt(W), art.gun(W)), lambda: [t for t in art.KIND if art.monster(W, t)][:2],
                      lambda k: (art.WHO[art.KIND[k][0]], art.KIND[k][1], art.KIND[k][2]), lambda p: art.title(W, f'{m} - DOOM NES MMC5', p), songs, lambda pal: art.hud(W))


class Quake:
    kind = 'Quake'

    def __init__(s, files):
        from quake.pak import Pak
        s.files = files; s.p = Pak(files); s.title = 'Quake (' + ' + '.join(os.path.basename(f) for f in files) + ')'

    def _ents(s, m):
        b = s.p[f'maps/{m}.bsp']; o, n = struct.unpack_from('<2i', b, 4); return [dict(re.findall(r'"([^"]*)"\s+"([^"]*)"', e)) for e in re.findall(r'\{([^}]*)\}', b[o:o + n].decode('latin1'))]

    def maps(s): return [(m, next((e.get('message', '') for e in s._ents(m) if e.get('classname') == 'worldspawn'), '').replace('\\n', ' ').title()) for m in sorted(s.p.maps(), key=lambda m: (m != 'start', m))]

    def plan(s, m):
        b = s.p[f'maps/{m}.bsp']; h = struct.unpack_from('<31i', b); g = lambda i, t: np.frombuffer(b, t, h[2 + 2 * i] // np.dtype(t).itemsize, h[1 + 2 * i])
        v = g(3, '<f4').reshape(-1, 3); e = g(12, '<u2').reshape(-1, 2)[1:]; a = np.concatenate([v[e[:, 0], :2], v[e[:, 1], :2]], 1).astype(float); k = (np.abs(v[e[:, 0], 2] - v[e[:, 1], 2]) < 1) & (np.hypot(a[:, 0] - a[:, 2], a[:, 1] - a[:, 3]) > 20)
        E = s._ents(m); o = lambda e: [float(x) for x in e['origin'].split()[:2]]; p = [o(e) for e in E if e.get('classname') == 'info_player_start']
        return a[k], np.zeros(k.sum(), bool), p[0] if p else None, np.array([o(e) for e in E if e.get('classname', '').startswith('monster') and 'origin' in e]).reshape(-1, 2)

    def convert(s, m, o, say):
        from quake import art, song
        from quake.level import Level
        P = s.p; L = Level(P, m, say)
        return _build(L, art.monsters(L), o, os.path.join(o.out, 'QUAKE_' + m), say, lambda K: ([art.monster(P, k) for k in K], art.bolt(P), art.gun(P)), lambda: ['monster_army', 'monster_dog'], lambda k: art.KIND[k][1:4],
                      lambda p: art.title(P, f'{m} - QUAKE NES MMC5', p), lambda: song.QUAKE, lambda pal: art.hud(P, pal))


class Duke:
    def __init__(s, files):
        from duke.files import Src, defines
        import json
        s.files = files; s.s = Src(files[0])
        for f in files[1:]:                                        # .MAP sueltos o un segundo GRP encima
            if f.lower().endswith('.map'): s.s.f[os.path.basename(f).upper()] = open(f, 'rb').read()
            else: s.s.f.update(Src.extra(f))
        s.D = defines(s.s); v = {struct.unpack_from('<i', b)[0] for k, b in s.s.f.items() if k.endswith('.MAP')}; s.lame = 7 not in v; s.kind = 'LameDuke' if s.lame else 'Duke Nukem 3D'; s.title = f'{s.kind} ({os.path.basename(os.path.normpath(files[0]))})'; s.nm = {}
        for a, b, n in re.findall(r'definelevelname\s+\d+\s+\d+\s+(\S+)\.map\s+\S+\s+(\S+)\s+([^\n]+)', s.s.text('USER.CON'), re.I): s.nm[a.upper()] = n.strip().title()
        if 'LEVEL-NAMES.JSON' in s.s: s.nm.update({k: v for k, v in json.loads(s.s['LEVEL-NAMES.JSON']).items() if isinstance(v, str)})
        s._a = None

    def maps(s):
        key = lambda k: [int(x) if x.isdigit() else x for x in re.split(r'(\d+)', k)]; r = []
        for k in sorted((k[:-4] for k in s.s.f if k.endswith('.MAP') and struct.unpack_from('<i', s.s.f[k])[0] in (5, 7)), key=key): b = k.replace('-REMASTERED', ''); r.append((k, s.nm.get(b, '') + (' (remaster)' if b != k else '')))
        return r

    def plan(s, m):
        from duke.files import Map
        from duke import art
        M = Map(s.s[m + '.MAP'], m); w = M.wal; e = w[w['p2']]; a = np.stack([w['x'], -w['y'], e['x'], -e['y']], 1) / 16.; D = s.D; K = {D[k] for k in list(art.kinds(s.lame)) + list(art.ALIAS) if k in D}; q = M.spr[np.isin(M.spr['pic'], list(K))]
        return a, w['ns'] < 0, (M.start[0] / 16., -M.start[1] / 16.), np.stack([q['x'] / 16., -q['y'] / 16.], 1)

    def convert(s, m, o, say):
        from duke import art, song
        from duke.files import Art
        from duke.level import Level
        s._a = s._a or Art(s.s); A, D, l = s._a, s.D, s.lame; L = Level(s.s, A, m, say); K = art.kinds(l); g = 'LAMEDUKE' if l else 'DUKE3D'
        return _build(L, art.monsters(L), o, os.path.join(o.out, f'{g}_{m}'), say, lambda k: ([art.monster(A, D, x, l) for x in k], art.bolt(A, D), art.gun(A, D)), lambda: list(K)[:2], lambda k: K[k][:3],
                      lambda p: art.title(A, D, f'{m} - {"LAMEDUKE" if l else "DUKE 3D"} NES MMC5'[:34], p), lambda: song.pick(s.s, m, say), lambda pal: art.hud(A, D, pal))


def split(args):
    """separa archivos de nombres de mapa"""
    f = [a for a in args if os.path.exists(a) or re.search(r'\.(wad|pak|grp|zip|map|art)$', a, re.I)]; return f, [a for a in args if a not in f]


def load(files):
    """reconoce el juego por el contenido"""
    if not files: raise SystemExit('Falta el archivo del juego')
    for f in files:
        if not os.path.exists(f): raise SystemExit(f'No existe: {f}')
    f = files[0]
    if os.path.isdir(f):
        q = sorted(os.listdir(f)); c = lambda e: [os.path.join(f, x) for x in q if x.lower().endswith(e)]
        for K, e in ((Duke, '.grp'), (Quake, '.pak'), (Doom, '.wad')):
            if c(e): return K(c(e) if e == '.pak' else c(e)[:1])
        return Duke([f])
    m = open(f, 'rb').read(12)
    if m[:4] in (b'IWAD', b'PWAD'): return Doom(files)
    if m[:4] == b'PACK': return Quake(files)
    if m[:12] == b'KenSilverman' or m[:2] == b'PK': return Duke(files)
    if f.lower().endswith('.art'): return Duke([os.path.dirname(os.path.abspath(f))] + files[1:])
    raise SystemExit(f'{f}: no lo reconozco. Va un WAD, un PAK, un GRP, o la carpeta o ZIP de LameDuke')
