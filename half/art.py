"""Monstruos, arma, barra y portada de Half-Life. Que monstruo es cual sale de las fichas de FreeHL."""
import io, re
import numpy as np
from PIL import Image
from core import sprites as sp, figure
from quake.art import _crop, flash, bolt as _bolt
from quake.level import vec
from .files import freehl
from .mdl import Mdl, side, view

# resumen de def/monsters/*.def de FreeHL (ISC, Marco "eukara" Cawthorne): clase -> modelo, nombre, alcance a distancia, vida normal
CARDS = {'monster_human_grunt': ('hgrunt', 'Grunt', 1024, 50), 'monster_headcrab': ('headcrab', 'Headcrab', 180, 10), 'monster_zombie': ('zombie', 'Zombie', 0, 50), 'monster_houndeye': ('houndeye', 'Houndeye', 192, 20),
         'monster_alien_slave': ('islave', 'Vortigaunt', 512, 30), 'monster_alien_grunt': ('agrunt', 'Alien Grunt', 512, 90), 'monster_bullchicken': ('bullsquid', 'Bullsquid', 512, 40), 'monster_human_assassin': ('hassassin', 'Assassin', 512, 50),
         'monster_alien_controller': ('controller', 'Alien Controller', 512, 60), 'monster_gargantua': ('garg', 'Gargantua', 512, 800), 'monster_bigmomma': ('big_mom', 'Big Momma', 512, 150), 'monster_babycrab': ('baby_headcrab', 'Babycrab', 0, 5),
         'monster_sentry': ('sentry', 'Turret', 512, 40)}
SAME = {'monster_grunt_repel': 'monster_human_grunt', 'monster_vortigaunt': 'monster_alien_slave'}


def cards(src):
    """clase -> (modelo, nombre, vida del motor, alcance del motor). La escopeta quita 3, de cerca 6"""
    F = freehl(src); sk = dict(re.findall(r'(?m)^\s*"?sk_(\w+?_health)2"?\s+"?([\d.]+)', src['skill.cfg'].decode('latin1'))) if 'skill.cfg' in src else {}; r = {}
    for k, (m, n, g, hp) in CARDS.items():
        q = F.get(k)
        if q:
            m = q['model'].split('/')[-1][:-4].lower(); n = q.get('netname', n); g = float(q.get('attack_ranged_range', g) or 0); h = q.get('health', '')
            if h.startswith('skill:'): hp = float(sk.get(h[6:].split()[0], hp))
        r[k] = (f'models/{m}.mdl', n, int(min(150, max(4, round(hp / 6)))), 60 if g >= 500 else 9)
    return r, len(F)


def _body(m):
    """arma en la mano: primera variante que no este vacia"""
    import struct
    r = {}
    for i, (n, _, o) in enumerate(m.parts):
        r[i] = next((j for j in range(n) if struct.unpack_from('<i', m.b, o + j * 112 + 80)[0] > 0), 0)
    return r


_M = {}


def load(src, p):
    k = (id(src), p)
    if k not in _M:
        try: _M[k] = Mdl(src, p) if p in src else None
        except (ValueError, KeyError) as e: print(f'  {p}: {e}'); _M[k] = None
    return _M[k]


def poses(m):
    w = m.pick((3, 4, 5, 51), ('walk', 'run', 'idle')); a = m.pick((28, 30, 31, 8, 74), ('shoot', 'attack', 'jump')); h = m.pick((26, 27, 79), ('flinch', 'pain')); d = m.pick((36, 37, 38, 39), ('die', 'death')); w = 0 if w is None else w; a, h, d = (w if q is None else q for q in (a, h, d))
    return [(w, i / 4) for i in range(4)] + [(a, .15), (a, .4), (h, .5), (d, .3), (d, .6), (d, 1.)]


def monster(src, C, k):
    m = load(src, C[k][0])
    if m is None: o = [figure.man(18, p, 66, (118, 128, 92)) for p in (0, 1, 2, 3, 'fire', 'fire', 'pain', 'fall', 'fall', 'dead')]; return o
    b = _body(m); return [side(m, q, f, 14, body=b) for q, f in poses(m)]


def monsters(L, C):
    r = []
    for e in L.ent:
        c = e.get('classname', ''); c = e.get('monstertype', '') if c == 'monstermaker' else c; c = SAME.get(c, c)
        if c in C and 'origin' in e: r.append((c, *vec(e['origin'])))
    return r


def player(src):
    """el otro jugador: 8 direcciones x 2 pasos + disparo, golpe, caida y muerto"""
    m = next((m for p in ('models/player.mdl', 'models/player/gordon/gordon.mdl', 'models/player/hgrunt/hgrunt.mdl', 'models/hgrunt.mdl') for m in [load(src, p)] if m), None)
    if m is None: return None
    b = _body(m); w = m.pick((), ('run', 'walk')); w = m.pick((4, 3)) if w is None else w; a = m.pick((), ('ref_shoot_shotgun', 'ref_shoot_mp5', 'ref_shoot', 'shoot')); a = w if a is None else a; d = m.pick((), ('death1', 'die_simple', 'death', 'die')); d = m.pick((36, 37, 38)) if d is None else d; d = w if d is None else d
    return [side(m, w, p, y * 45., body=b) for p in (.1, .6) for y in range(8)] + [side(m, a, .1, 8, body=b), side(m, d, .15, 8, body=b), side(m, d, .5, 8, body=b), side(m, d, 1., 8, body=b)]


def gun(src):
    for p in ('v_shotgun', 'v_9mmar', 'v_9mmhandgun'):
        m = load(src, f'models/{p}.mdl')
        if m is None: continue
        i = m.pick((), ('idle',)) or 0; f = m.pick((), ('shoot', 'fire')) or i; r, q = _crop(view(m, i, 0.)), _crop(view(m, f, .12)); o = []
        for C, M, _ in (r, q):                                   # no mas ancha que 6 sprites
            x = np.flatnonzero(M.max(0) > .5); C, M = C[:, x[0]:x[-1] + 1], M[:, x[0]:x[-1] + 1]
            if M.shape[1] > 48: C, M, _ = sp.scaled((C, M, 0), 48 / M.shape[1])
            top = np.flatnonzero(M[:4].max(0) > .5); o.append((C, M, float(top.mean()) if len(top) else M.shape[1] / 2))
        return dict(rest=o[0], fire=o[1], flash=flash(), lap=6)
    g = figure.gun(); return dict(rest=g, fire=g, flash=flash(), lap=6)


bolt = _bolt


def _icon(src):
    m = load(src, 'models/w_shotgun.mdl') or load(src, 'models/w_9mmar.mdl')
    if m is None: g = gun(src)['rest']; return g
    d = max((side(m, 0, 0., y, gain=2.) for y in (0, 90)), key=lambda d: d[1].shape[1]); return d


def hud(src, pals):
    st = np.full((8, 8, 3), 58., np.float32); st[::2, ::2] = 84; x = np.zeros((30, 30), np.float32); x[10:20, 1:29] = x[1:29, 10:20] = 1; c = np.zeros((30, 30, 3), np.float32) + (255, 170, 40); c[12:18, 3:27] = c[3:27, 12:18] = (255, 222, 120)
    w = _icon(src); pn = []
    if w is not None: h, q = w[1].shape; k = min(38 / q, 20 / h); z = (max(4, int(q * k)), max(4, int(h * k))); pn = [(w, 168 - z[0] // 2, 21 - z[1] // 2, 1, z)]
    return sp.hud(st, figure.digits(), (c, x, 15.), pn, ('AMMO', 'HEALTH', 'WEAPON', 'KILLS'), (28, 28), pals)


def title(L, text, preview):
    """una vista del nivel con el nombre del juego; si el juego trae su portada, esa"""
    from core import font
    for n in ('gfx/shell/splash.bmp',):
        if n in L.src:
            try: c = np.asarray(Image.open(io.BytesIO(L.src[n])).convert('RGB').resize((256, 196), Image.LANCZOS), np.float32); return sp.title(c, text, preview=preview)
            except OSError: pass
    x, y, z, a = L.start; v = L.render(x, y, z)[0]; b = None
    for i in range(0, 1024, 32):                                    # hacia donde hay mas que ver
        q = np.roll(v, -i, 1)[:, :256]; s = np.abs(np.diff(q.mean(-1), axis=1)).mean() + min(60, q.mean()) * .05
        if b is None or s > b[0]: b = (s, q)
    c = np.asarray(Image.fromarray(np.clip(b[1] * 1.5, 0, 255).astype(np.uint8)).resize((284, 196), Image.LANCZOS), np.float32)[:, 14:270].copy(); c *= np.linspace(.75, .55, 196)[:, None, None]
    m = np.kron(font.line('HALF-LIFE'), np.ones((5, 4))) > 0; h, w = m.shape; Y, X = 118, (256 - w) // 2
    for d, k in ((3, (10, 8, 6)), (0, (255, 150, 28))): c[Y + d:Y + d + h, X + d:X + d + w][m] = k
    return sp.title(c, text, preview=preview)


def spawns(L): return L.spawns
