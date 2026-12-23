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
    out, positions, cell, slices, wade, preview, dm, frags = OUT, 900, None, 0, False, False, False, 10


def _build(L, mon, o, f, say, sprites, kinds0, info, title, songs, hudf, rival, places):
    """pasos finales, iguales para todos. info: tipo -> (nombre, vida, alcance); rival: dibujos del otro jugador; places: puntos de deathmatch"""
    from core import figure, link, pipeline, sprites as sp
    f += '_DM' * o.dm; pv = lambda s: f'{f}_{s}.png' if o.preview else None; dm = None; sp.SPLIT = o.dm
    G, S, kinds, waves = pipeline.world(L, [] if o.dm else mon, min(max(o.positions, 50), 1020), o.cell, o.slices, pv('vistas'), o.dm); kinds = kinds or kinds0()
    fr, bolt, gun = sprites(kinds)
    if o.dm:
        p = rival()
        if p is None: say('jugador: el juego no trae uno que sirva, va el muneco propio'); p = figure.player()
        q, own = pipeline.spawns(G, places(L), S); dm = dict(spawn=q, frags=min(max(o.frags, 1), 99)); fr = [p[:10], p[10:]]; say(f'deathmatch: {len(q)} puntos de aparicion ({own} del mapa), gana quien llegue a {dm["frags"]} frags')
        if o.preview: import json; n = json.load(open(f + '.nav.json')); n['dm'] = True; json.dump(n, open(f + '.nav.json', 'w'))
    else: waves = waves or pipeline.fill(G); say('monstruos:', ' + '.join(dict.fromkeys(info(k)[0] for k in kinds)), f'en {len(waves)} oleadas')
    U = sp.pack(fr, bolt, gun, say, pv('sprites'), 32 if o.dm else 44); U['hud'] = hudf(S['pal'][:2]); T = title(pv('titulo'))
    sym = link.link(f + '.nes', G, S, U, T, songs(), [info(k)[1] for k in kinds], [info(k)[2] for k in kinds], waves, say, dm)
    if o.preview: link.dump_sym(sym, f + '.sym')
    say('LISTO ->', f + '.nes'); return f + '.nes'


def _name(o, m, game): return (f'{m} - 2P DEATHMATCH' if o.dm else f'{m} - {game} NES MMC5')[:34]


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
                      lambda k: (art.WHO[art.KIND[k][0]], art.KIND[k][1], art.KIND[k][2]), lambda p: art.title(W, _name(o, m, 'DOOM'), p), songs, lambda pal: art.hud(W), lambda: art.player(W), art.spawns)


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
                      lambda p: art.title(P, _name(o, m, 'QUAKE'), p), lambda: song.QUAKE, lambda pal: art.hud(P, pal), lambda: art.player(P), art.spawns)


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
                      lambda p: art.title(A, D, _name(o, m, 'LAMEDUKE' if l else 'DUKE 3D'), p), lambda: song.pick(s.s, m, say), lambda pal: art.hud(A, D, pal), lambda: art.player(A, D, l), art.spawns)


CHAP = {'c0a0': 'Black Mesa Inbound', 'c1a0': 'Anomalous Materials', 'c1a1': 'Unforeseen Consequences', 'c1a2': 'Office Complex', 'c1a3': "We've Got Hostiles", 'c1a4': 'Blast Pit', 'c2a1': 'Power Up', 'c2a2': 'On A Rail', 'c2a3': 'Apprehension', 'c2a4': 'Residue Processing',
        'c2a5': 'Surface Tension', 'c3a1': 'Forget About Freeman', 'c3a2': 'Lambda Core', 'c4a1': 'Xen / Interloper', 'c4a2': "Gonarch's Lair", 'c4a3': 'Nihilanth', 'c5a1': 'Endgame', 't0a0': 'Hazard Course', 'hlde': 'Uplink'}


class HalfLife:
    kind = 'Half-Life'

    def __init__(s, files):
        from half.files import Src
        from half.art import cards
        s.files = files; s.s = Src(files); s.title = 'Half-Life (' + ' + '.join(os.path.basename(os.path.normpath(f)) for f in files) + ')'
        if not s.s.maps(): raise SystemExit('Aqui no hay mapas de Half-Life. El package_valve.pk3 de FreeHL solo trae la logica del juego: abre tambien la carpeta valve de Half-Life o de la demo Uplink, que tiene los mapas y texturas')
        s.C, n = cards(s.s); s.free = n

    def maps(s):
        r = []
        for m in s.s.maps():
            t = CHAP.get(m[:4], '')
            if not t: t = next((e.get('message', '') for e in s.s.ents(m) if e.get('classname') == 'worldspawn'), '')
            r.append((m, t))
        return r

    def plan(s, m):
        k = f'maps/{m}.bsp'; h = struct.unpack('<31i', s.s.head(k, 0, 124)); g = lambda i, t: np.frombuffer(s.s.head(k, h[1 + 2 * i], h[2 + 2 * i]), t); v = g(3, '<f4').reshape(-1, 3); e = g(12, '<u2').reshape(-1, 2)[1:]
        a = np.concatenate([v[e[:, 0], :2], v[e[:, 1], :2]], 1).astype(float); q = (np.abs(v[e[:, 0], 2] - v[e[:, 1], 2]) < 1) & (np.hypot(a[:, 0] - a[:, 2], a[:, 1] - a[:, 3]) > 24)
        E = s.s.ents(m); o = lambda e: [float(x) for x in e['origin'].split()[:2]]; p = [o(e) for c in ('info_player_start', 'info_player_deathmatch') for e in E if e.get('classname') == c and 'origin' in e]
        return a[q], np.zeros(q.sum(), bool), p[0] if p else None, np.array([o(e) for e in E if (e.get('monstertype') or e.get('classname', '')) in s.C and 'origin' in e]).reshape(-1, 2)

    def convert(s, m, o, say):
        from half import art, song
        from half.level import Level
        S, C = s.s, s.C; m = m.lower(); L = Level(S, m, say, o.dm)
        if s.free: say(f'FreeHL: {s.free} fichas de monstruos leidas del paquete')
        no = [k for k, v in C.items() if v[0] not in S and any(e.get('classname') == k for e in L.ent)]
        if no and not o.dm: say('  sin modelo, van con el muneco propio: ' + ' '.join(no))
        return _build(L, art.monsters(L, C), o, os.path.join(o.out, 'HALFLIFE_' + m), say, lambda K: ([art.monster(S, C, k) for k in K], art.bolt(S), art.gun(S)), lambda: ['monster_human_grunt', 'monster_headcrab'], lambda k: C[k][1:4],
                      lambda p: art.title(L, _name(o, m, 'HALF-LIFE'), p), lambda: song.HALF, lambda pal: art.hud(S, pal), lambda: art.player(S), art.spawns)


def split(args):
    """separa archivos de nombres de mapa"""
    f = [a for a in args if os.path.exists(a) or re.search(r'\.(wad|pak|grp|zip|map|art|bsp|pk3)$', a, re.I)]; return f, [a for a in args if a not in f]


def _half(f):
    """hay algo de Half-Life en este archivo o carpeta?"""
    e = f.lower()
    if os.path.isdir(f):
        p = next((x for x in os.listdir(f) if x.lower() == 'pak0.pak'), None)
        if p and _half(os.path.join(f, p)): return True
        q = {x.lower() for x in os.listdir(f)}; return bool(q & {'valve', 'liblist.gam', 'halflife.wad'}) or any(x.endswith('.bsp') for x in q) or 'maps' in q and any(x.lower().endswith('.bsp') for x in os.listdir(os.path.join(f, next(x for x in os.listdir(f) if x.lower() == 'maps'))))
    if e.endswith(('.bsp', '.pk3')): return True
    m = open(f, 'rb').read(12)
    if m[:4] == b'WAD3': return True
    if m[:4] == b'PACK' or m[:2] == b'PK':
        from half.files import Src
        q = Src([f]).f; return 'gfx/palette.lmp' not in q and (any(k.startswith('maps/') and k.endswith('.bsp') for k in q) or 'halflife.wad' in q)
    return False


def load(files):
    """reconoce el juego por el contenido"""
    if not files: raise SystemExit('Falta el archivo del juego')
    for f in files:
        if not os.path.exists(f): raise SystemExit(f'No existe: {f}')
    if any(_half(f) for f in files): return HalfLife(files)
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
    raise SystemExit(f'{f}: no lo reconozco. Va un WAD, un PAK, un GRP, la carpeta valve de Half-Life, o la carpeta o ZIP de LameDuke')
