"""Monstruos, arma, barra y portada de Duke Nukem 3D y LameDuke"""
import re
import numpy as np
from PIL import Image
from core import sprites as sp

# define: nombre, vida (la escopeta quita 3, de cerca 6), alcance (menos de 20 = solo muerde), tiles: 4 pasos, 2 ataque, dolor, 2 caida, muerto
DUKE = {'LIZTROOP': ('assault trooper', 6, 60, (0, 5, 10, 15, 35, 35, 50, 51, 53, 54)), 'PIGCOP': ('pig cop', 12, 60, (0, 5, 10, 15, 30, 35, 55, 56, 58, 60)), 'LIZMAN': ('enforcer', 12, 60, (0, 5, 10, 15, 30, 35, 60, 61, 63, 64)),
        'OCTABRAIN': ('octabrain', 18, 60, (0, 5, 10, 5, 15, 20, 30, 32, 35, 38)), 'COMMANDER': ('assault commander', 30, 60, (0, 5, 10, 5, 20, 20, 30, 32, 35, 38)), 'DRONE': ('protector drone', 12, 9, (0, 0, 0, 0, 0, 0, 0, 0, 0, 0)),
        'BOSS1': ('battlelord', 120, 60, (0, 5, 10, 15, 30, 35, 50, 51, 53, 55)), 'BOSS2': ('overlord', 150, 60, (0, 5, 10, 15, 20, 25, 40, 42, 45, 48)), 'BOSS3': ('cycloid emperor', 150, 60, (0, 5, 10, 15, 20, 30, 40, 42, 45, 48))}
LAME = {'TROOP1': ('trooper', 6, 60, (0, 5, 10, 15, 30, 35, 50, 55, 57, 58)), 'CAPTAIN': ('captain', 20, 60, (0, 5, 10, 15, 20, 25, 40, 45, 47, 49)), 'JELLYFISH': ('octabrain', 18, 60, (0, 5, 10, 5, 15, 20, 30, 32, 35, 37)),
        'FEMANOID': ('femanoid', 6, 60, (32, 33, 34, 35, 40, 48, 64, 65, 67, 68)), 'MANDROID': ('mandroid', 6, 60, (32, 33, 34, 35, 40, 48, 64, 65, 68, 70)), 'DRONE1': ('drone', 9, 60, (0, 0, 0, 0, 0, 0, 0, 0, 0, 0))}
ALIAS = {'LIZTROOPRUNNING': 'LIZTROOP', 'LIZTROOPSTAYPUT': 'LIZTROOP', 'LIZTROOPSHOOT': 'LIZTROOP', 'LIZTROOPJETPACK': 'LIZTROOP', 'LIZTROOPONTOILET': 'LIZTROOP', 'LIZTROOPJUSTSIT': 'LIZTROOP', 'LIZTROOPDUCKING': 'LIZTROOP', 'PIGCOPSTAYPUT': 'PIGCOP', 'PIGCOPDIVE': 'PIGCOP',
         'LIZMANSTAYPUT': 'LIZMAN', 'LIZMANSPITTING': 'LIZMAN', 'LIZMANFEEDING': 'LIZMAN', 'LIZMANJUMP': 'LIZMAN', 'OCTABRAINSTAYPUT': 'OCTABRAIN', 'COMMANDERSTAYPUT': 'COMMANDER', 'BOSS1STAYPUT': 'BOSS1', 'RECON': 'PIGCOP', 'TROOP1STAYPUT': 'TROOP1'}
kinds = lambda lame: LAME if lame else DUKE
HIDE = ('SECTOREFFECTOR', 'ACTIVATOR', 'TOUCHPLATE', 'ACTIVATORLOCKED', 'MUSICANDSFX', 'LOCATORS', 'CYCLER', 'MASTERSWITCH', 'RESPAWN', 'GPSPEED', 'APLAYER', 'CAMERA1', 'CAM1', 'E_SPOT', 'OPERATOREYE', 'WATERBUBBLEMAKER', 'SMALLSMOKEMAKER', 'WATERDRIP', 'WATERDRIPSPLASH', 'DOORSHOCK',
        'RADIUSEXPLOSION', 'BAT', 'SHARK', 'GREENSLIME', 'ROTATEGUN', 'EGG', 'NATURALLIGHTNING', 'RAT', 'CRANE', 'CRANEPOLE', 'WATERBUBBLE', 'BOLT1', 'STEAM', 'CEILINGSTEAM', 'FLOORTURRIT', 'CEILINGTURRIT', 'BOUNCEMINE')
ITEMS = ('AMMO', 'BATTERYAMMO', 'RPGAMMO', 'RPGSPRITE', 'SONICGUNSPRITE', 'FIRSTGUNSPRITE', 'GUN2ASPRITE', 'SIXPAK', 'COLA', 'STEROIDS', 'SHIELD', 'AIRTANK', 'JETPACK', 'HOLODUKE', 'HEAVYHBOMB', 'BOOTS', 'HEATSENSOR', 'ACCESSCARD', 'ATOMICHEALTH', 'FIRSTAID')


def skip(D, lame):
    r = {D[n] for n in HIDE + ITEMS if n in D}
    if not lame: r |= set(range(1, 11)) | set(range(21, 61))
    for k in list(kinds(lame)) + list(ALIAS):
        if k in D: r |= set(range(D[k], D[k] + (75 if not lame else 71))) if k in kinds(lame) and k not in ('DRONE', 'DRONE1') else set(range(D[k], D[k] + 7))
    return r


def monster(A, D, k, lame):
    n = kinds(lame)[k]; o = []; g = 1.35 if not lame else 1.25
    for f in n[3]:
        d = A.draw(D[k] + f, 0, g) or (o[-1] if o else None)
        if d is None: return None
        o.append(d)
    h = max(d[1].shape[0] for d in o[:6]); q = (56 if k not in ('DRONE1', 'DRONE') else 40) / h * (1.45 if k.startswith('BOSS') else 1); return [sp.scaled(d, q) for d in o]        # a la altura de un soldado


def monsters(L):
    by = {L.D[n]: k for n, k in list(ALIAS.items()) + [(k, k) for k in kinds(L.lame)] if n in L.D and k in kinds(L.lame)}
    return [(by[int(p['pic'])], p['x'] / 16., -p['y'] / 16., -p['z'] / 256.) for p in L.map.spr if int(p['pic']) in by and by[int(p['pic'])] in L.D]


def gun(A, D):
    """Duke 3D: su escopeta; LameDuke no trae, va la pistola"""
    s = 'SHOTGUN' in D and A.draw(D['SHOTGUN'] + 3) is not None and A.d[D['SHOTGUN']][2] > 60
    d = A.draw(D['SHOTGUN'], 0, 1.35) if s else A.draw(D['FIRSTGUN'], 0, 1.3); r = sp.scaled(d, 46 / d[1].shape[0] if not s else .52); x = np.flatnonzero(r[1].max(0) > .5)
    r = (r[0][:, x[0]:x[-1] + 1][:, :48], r[1][:, x[0]:x[-1] + 1][:, :48]); r = (*r, r[1].shape[1] * (.5 if not s else .42))
    from quake.art import flash
    return dict(rest=r, fire=r, flash=flash(), lap=5)


def bolt(A, D):
    d = A.draw(D['FIRELASER'], 0, 1.3) if 'FIRELASER' in D else None
    if d is None: from quake.art import bolt as b; return b(None)
    return sp.scaled(d, 16 / max(d[1].shape))


def hud(A, D, pals):
    from core import font
    n = D.get('DIGITALNUM'); dg = [A.draw(n + i, 0, 1.3) for i in range(10)] if n else [None] * 10
    if any(d is None or max(d[1].shape) < 7 for d in dg): dg = [(np.full((14, 10, 3), 230., np.float32), np.kron(font.line(str(i)), np.ones((2, 2))).astype(np.float32), 0) for i in range(10)]
    else:
        k = max(1, 14 // max(d[1].shape[0] for d in dg)); dg = [(np.repeat(np.repeat(d[0], k, 0), k, 1), np.repeat(np.repeat(d[1], k, 0), k, 1), 0) for d in dg]
    t = A.tile(D['MENUSCREEN']) if 'MENUSCREEN' in D else None; st = A.pal[t[40:48, 40:48]] if t is not None and t.shape[0] > 60 else np.full((8, 8, 3), 105., np.float32)
    f = A.draw(D['SPINNINGNUKEICON'], 0, 1.4) if 'SPINNINGNUKEICON' in D else A.draw(D['APLAYER'], 0, 1.4) if 'APLAYER' in D else None
    if f is not None and 'SPINNINGNUKEICON' not in D: f = (f[0][:f[0].shape[0] // 3], f[1][:f[1].shape[0] // 3], 0)
    w = A.draw(D['SHOTGUNSPRITE'], 0, 1.7) if 'SHOTGUNSPRITE' in D and 'SHOTGUN' in D else A.draw(D['FIRSTGUNSPRITE'], 0, 1.7); hh, ww = w[1].shape; k = min(36 / ww, 20 / hh); sz = (max(4, int(ww * k)), max(4, int(hh * k)))
    return sp.hud(st, dg, f, [(w, 168 - sz[0] // 2, 21 - sz[1] // 2, 0, sz)], ('AMMO', 'HEALTH', 'WEAPON', 'KILLS'), (28, 28), pals)


def title(A, D, text, preview):
    for n in ('BETASCREEN', 'TITLE', 'LOADSCREEN', 'DREALMS'):
        t = A.tile(D[n]) if n in D else None
        if t is not None and t.shape[0] >= 100: break
    c = A.pal[np.where(t == 255, 0, t)] if t is not None else np.zeros((200, 320, 3), np.float32); h, w = c.shape[:2]
    if n == 'BETASCREEN' and 'INGAMEDUKETHREEDEE' in D and A.draw(D['INGAMEDUKETHREEDEE']):        # el logo va encima, como en el menu
        l = A.draw(D['INGAMEDUKETHREEDEE'], 0, 1.1); y, x = int(h * .62), (w - l[1].shape[1]) // 2
        if x >= 0: q = c[y:y + l[1].shape[0], x:x + l[1].shape[1]]; q[:] = np.where(l[1][..., None] > 0, l[0], q)
    return sp.title(np.asarray(Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).resize((256, 196), Image.LANCZOS), np.float32), text, preview=preview)


def player(A, D, lame):
    """Duke: 5 vistas y las otras 3 en espejo; el de LameDuke no camina ni cae, se vuelca el dibujo"""
    from core import figure
    a = D.get('APLAYER')
    if a is None: return None

    def rot(f, y):
        k = (8 - y) % 8; m = k > 4; d = A.draw(a + f + (8 - k if m else k), 0, 1.35)
        return d if d is None or not m else (d[0][:, ::-1], d[1][:, ::-1], d[1].shape[1] - d[2])
    o = [rot(f, y) for f in ((0, 0) if lame else (20, 30)) for y in range(8)]
    if any(d is None for d in o): return None
    n = [None] * 4 if lame else [A.draw(a + i, 0, 1.35) for i in (0, 106, 109, 113)]
    e = [o[0], o[0], figure.tip(o[0], 40), figure.tip(o[0], 86)]; o += [d or q for d, q in zip(n, e)]; h = max(d[1].shape[0] for d in o[:16]); return [sp.scaled(d, 56 / h) for d in o]


def spawns(L): p = L.D.get('APLAYER'); return [(q['x'] / 16., -q['y'] / 16., -q['z'] / 256., -float(q['ang']) * 360 / 2048) for q in L.map.spr if int(q['pic']) == p]
