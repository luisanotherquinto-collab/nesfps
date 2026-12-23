"""Muneco y escopeta propios, hechos de capsulas: para cuando el juego no trae un modelo que sirva."""
import math
import numpy as np


def _caps(parts, W, H, scale=1., light=(.6, -.35, .7)):
    """parts: (a, b, radio a, radio b, color) en x derecha, y arriba, z hacia la camara -> rgb, mascara"""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32) + .5; zb = np.full((H, W), -1e9, np.float32); im = np.zeros((H, W, 3), np.float32); m = np.zeros((H, W), np.float32); l = np.array(light) / np.linalg.norm(light)
    for a, b, ra, rb, c in parts:
        a, b = np.array(a, float) * scale, np.array(b, float) * scale; d = b[:2] - a[:2]; t = np.clip(((x - a[0]) * d[0] + (H - y - a[1]) * d[1]) / max(d @ d, 1e-6), 0, 1); r = (ra + (rb - ra) * t) * scale
        px, py = x - a[0] - d[0] * t, H - y - a[1] - d[1] * t; q = r * r - px * px - py * py; k = np.sqrt(np.maximum(q, 0)); z = a[2] + (b[2] - a[2]) * t + k; w = (q > 0) & (z > zb)
        s = np.clip((px * -l[0] + py * l[2] + k * -l[1] * -1) / np.maximum(r, 1e-3), 0, 1); zb[w] = z[w]; im[w] = (np.array(c, np.float32) * (.45 + .75 * s[..., None]))[w]; m[w] = 1
    return np.clip(im, 0, 255), m


ARMOR, SUIT, VISOR, GUN = (226, 132, 40), (92, 96, 104), (250, 214, 110), (70, 74, 82)


def man(yaw, pose, size=64, armor=ARMOR):
    """yaw 0 = te mira, 90 = hacia tu derecha. pose: 0-3 pasos, 'fire', 'pain', 'fall', 'dead'"""
    s = size / 64.; W = 112
    if pose == 'dead':
        P = [((-22, 3.5, 0), (-6, 4, 0), 3, 3.5, SUIT), ((-6, 5, 0), (10, 5.5, 0), 4.5, 5.5, armor), ((17, 5, 1), (18, 5, 1), 4.2, 4.2, armor), ((2, 3, 4), (12, 2.5, 8), 2, 2, SUIT)]
        C, M = _caps([((a[0] + 56 / s, *a[1:]), (b[0] + 56 / s, *b[1:]), q, r, c) for a, b, q, r, c in P], W, int(14 * s), s); return C, M, W / 2.
    t = {0: 1, 1: 0, 2: -1, 3: 0}.get(pose, 0) * 9.; lift = 3. if pose in (1, 3) else 0.; lean = {'fire': 2, 'pain': -5, 'fall': -14}.get(pose, 2.); dz = -20 if pose == 'fall' else 0
    k = 26 + dz; P = []                                         # adelante = +f, derecha del muneco = +r
    for q, e in ((-1, t), (1, -t)): P += [((0, 4.5 * q, k), (e * .55 + 2, 4.5 * q, k * .52 + (lift if e == 0 and q == (1 if pose == 1 else -1) else 0)), 4.2, 3.4, SUIT), ((e * .55 + 2, 4.5 * q, k * .52), (e - 1, 4.5 * q, 3), 3.4, 2.8, SUIT), ((e - 1, 4.5 * q, 2.6), (e + 4, 4.5 * q, 2.6), 2.6, 2.4, armor)]
    P += [((0, 0, k + 1), (lean * .5, 0, k + 9), 6.2, 6.8, SUIT), ((lean * .5, 0, k + 11), (lean, 0, k + 21), 7.4, 8.2, armor), ((lean - 5, 0, k + 12), (lean - 5, 0, k + 20), 4.5, 4.5, SUIT), ((lean, 0, k + 24), (lean + .5, 0, k + 27), 3, 3, SUIT), ((lean + .6, 0, k + 31.5), (lean + .6, 0, k + 33), 5, 5, armor), ((lean + 3.4, -1.6, k + 32.2), (lean + 3.4, 1.6, k + 32.2), 2.7, 2.7, VISOR)]
    h = k + (17 if pose != 'fall' else 8)
    P += [((lean, 9, k + 21), (lean + 4, 10, k + 13), 3.4, 2.8, armor), ((lean + 4, 10, k + 13), (lean + 11, 5, h), 2.8, 2.4, SUIT), ((lean, -9, k + 21), (lean + 5, -9, k + 14), 3.4, 2.8, armor), ((lean + 5, -9, k + 14), (lean + 15, 2, h + 1), 2.8, 2.4, SUIT), ((lean + 6, 5, h), (lean + 26, 3, h + 1.5), 1.9, 1.5, GUN)]
    if pose == 'fire': P.append(((lean + 29, 3, h + 1.6), (lean + 31, 3, h + 1.6), 4, 3, (255, 220, 110)))
    a = math.radians(yaw); c, v = math.cos(a), math.sin(a); R = lambda p: (p[1] * -c + p[0] * v + 56 / s, p[2], p[0] * c + p[1] * v)
    C, M = _caps([(R(a), R(b), q, r, c) for a, b, q, r, c in P], W, int(math.ceil((k + 39) * s)), s); return C, M, W / 2.


def gun():
    """escopeta en primera persona, 48 x 44"""
    P = [((22, -4, 0), (30, 40, 0), 6.5, 2.6, (96, 100, 110)), ((26, -4, 3), (32, 34, 3), 4.6, 2.2, (60, 63, 72)), ((20, 4, 7), (25, 17, 6), 6.2, 5, (150, 92, 48)), ((14, 6, 9), (22, 10, 11), 5.2, 4.8, (214, 128, 44)), ((6, -6, 6), (15, 6, 9), 6.4, 5.4, (110, 112, 118))]
    C, M = _caps(P, 48, 44); return C, M, 26.


def digits():
    from . import font
    return [(np.full((14, 10, 3), 230., np.float32), np.kron(font.line(str(i)), np.ones((2, 2))).astype(np.float32), 0) for i in range(10)]


def tip(d, a):
    """el mismo dibujo volcado: para juegos sin cuadro de muerto. a en grados"""
    from PIL import Image
    C, M, l = d; h, w = M.shape; n = int(math.hypot(h, w)) + 2; f = lambda x: np.asarray(Image.fromarray(np.pad(x, (((n - h) // 2, n - h - (n - h) // 2), ((n - w) // 2, n - w - (n - w) // 2))).astype(np.float32)).rotate(a, Image.BILINEAR), np.float32)
    m = f(M); c = np.stack([f(C[..., i] * M) for i in range(3)], -1) / np.maximum(m, 1e-3)[..., None]; m = (m > .5).astype(np.float32); y, x = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0)); s = np.s_[y[0]:y[-1] + 1, x[0]:x[-1] + 1]; return c[s], m[s], m[s].shape[1] / 2


def player(armor=ARMOR, size=64):
    """8 direcciones x 2 pasos + disparo, golpe, caida y muerto"""
    return [man(y * 45, p, size, armor) for p in (0, 2) for y in range(8)] + [man(8, p, size, armor) for p in ('fire', 'pain', 'fall', 'dead')]
