"""Monstruos, escopeta, barra y titulo sacados del PAK"""
import numpy as np
from PIL import Image
from core import sprites as sp
from .mdl import Mdl, side, view
from .level import vec

fr = lambda a, *n: [f'{a}{i}' for i in n]
# clase: modelo, nombre, vida (la escopeta quita 3, de cerca 6), alcance (menos de 20 = solo muerde), 4 pasos, 2 ataque, dolor, 2 caida, muerto
KIND = {'monster_army': ('soldier', 'grunt', 6, 60, fr('run', 1, 3, 5, 7) + fr('shoot', 3, 5) + ['pain3'] + fr('death', 3, 6, 10)), 'monster_dog': ('dog', 'rottweiler', 5, 9, fr('run', 1, 4, 7, 10) + fr('attack', 3, 5) + ['pain2'] + fr('death', 3, 6, 9)),
        'monster_ogre': ('ogre', 'ogro', 24, 60, fr('walk', 1, 5, 9, 13) + fr('shoot', 2, 4) + ['pain3'] + fr('death', 4, 9, 14)), 'monster_knight': ('knight', 'caballero', 12, 9, fr('runb', 1, 3, 5, 7) + fr('attackb', 3, 7) + ['pain2'] + fr('death', 3, 7, 10)),
        'monster_demon1': ('demon', 'fiend', 30, 9, fr('walk', 1, 3, 5, 7) + fr('attacka', 5, 10) + ['pain3'] + fr('death', 3, 6, 9)), 'monster_shambler': ('shambler', 'shambler', 60, 60, fr('walk', 1, 4, 7, 10) + fr('magic', 4, 6) + ['pain3'] + fr('death', 4, 8, 11)),
        'monster_wizard': ('wizard', 'scrag', 12, 60, fr('hover', 1, 4, 8, 12) + fr('magatt', 3, 6) + ['pain2'] + fr('death', 3, 5, 8)), 'monster_zombie': ('zombie', 'zombi', 12, 60, fr('walk', 1, 6, 11, 16) + fr('atta', 7, 11) + ['paina6'] + fr('paine', 4, 8, 11)),
        'monster_boss': ('boss', 'Chthon', 150, 60, fr('walk', 1, 8, 16, 24) + fr('attack', 8, 14) + ['shocka3'] + fr('death', 3, 6, 9))}


def monster(P, c):
    f = f'progs/{KIND[c][0]}.mdl'
    if f not in P: return None
    m = Mdl(P[f], P.pal, P.cm); return [side(m, n, floor=min(-24., m.frame(KIND[c][4][0])[:, 2].min())) for n in KIND[c][4]]


def monsters(L): return [(e['classname'], *vec(e['origin'])) for e in L.ent if e.get('classname') in KIND and 'origin' in e and f"progs/{KIND[e['classname']][0]}.mdl" in L.pak]


def _crop(d, rows=44):
    C, M, _ = d; y = np.flatnonzero(M.max(1) > .5); x = np.flatnonzero(M[y[0]:y[0] + rows].max(0) > .5); s = np.s_[y[0]:y[0] + rows, x[0]:x[-1] + 1]; return C[s], M[s], 80. - x[0]


def flash():
    y, x = np.mgrid[-10:11, -17:18] + .0; a = np.arctan2(y, x); r = np.hypot(x * .62, y) / (6 + 4 * np.abs(np.cos(a * 3.5))); c = np.stack([np.full(r.shape, 255.), 255 - 190 * np.clip(r, 0, 1), 90 - 90 * np.clip(r * 1.4, 0, 1)], -1); return c.astype(np.float32), (r < 1).astype(np.float32), 17.5


def gun(P):
    m = Mdl(P['progs/v_shot.mdl'], P.pal, P.cm); n = list(m.f); r = _crop(view(m, n[0])); f = _crop(view(m, n[1] if len(n) > 1 else n[0])); return dict(rest=r, fire=f, flash=flash(), lap=6)


def bolt(P):
    y, x = np.mgrid[-7.5:8, -7.5:8]; r = np.hypot(x, y) / 7.5; c = np.stack([np.full(r.shape, 255.), 230 - 190 * np.clip(r, 0, 1), 60 - 60 * np.clip(r, 0, 1)], -1); return c.astype(np.float32), (r < 1).astype(np.float32), 8.


def hud(P, pals):
    sb = P.pic('BACKTILE') or P.pic('SBAR'); st = sb[0][8:16, 8:16] * 1.6 if sb else np.full((8, 8, 3), 110.); g = lambda n: P.pic(n)
    lift = lambda d: None if d is None else (np.clip(d[0] * 1.5, 0, 255), d[1], 0.)
    pn = [(lift(g('INV_SHOTGUN')), 150, 12, 0, (22, 15)), (lift(g('SB_SHELLS')), 168, 12, 1, (20, 20))]
    return sp.hud(st, [g(f'NUM_{i}') for i in range(10)], lift(g('FACE1')), pn, ('SHELLS', 'HEALTH', 'WEAPON', 'FRAGS'), (30, 30), pals)


def title(P, text, preview):
    c = P.pic('gfx/conback.lmp')[0].copy(); q = P.pic('gfx/ttl_main.lmp'); return sp.title(np.asarray(Image.fromarray(c.astype(np.uint8)).resize((256, 196), Image.LANCZOS), np.float32), text, preview=preview, gain=1.7)


def player(P):
    if 'progs/player.mdl' not in P: return None
    m = Mdl(P['progs/player.mdl'], P.pal, P.cm); return [side(m, n, yaw=y * 45.) for n in ('rockrun1', 'rockrun4') for y in range(8)] + [side(m, n, yaw=8.) for n in ('shotatt1', 'pain3', 'deatha4', 'deatha11')]


def spawns(L): return [(*vec(e['origin']), float(e.get('angle', 0))) for e in L.ent if e.get('classname') == 'info_player_deathmatch' and 'origin' in e]
