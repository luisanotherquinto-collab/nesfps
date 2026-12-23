"""Explora un nivel 3D caminando desde el inicio y lo pasa a la rejilla que entiende el motor:
bloques de 8x8 celdas, paredes por celda, y saltos entre pisos encimados o teletransportes."""
import collections, math
import numpy as np

D4 = ((1, 0), (0, 1), (-1, 0), (0, -1))          # bits 1 2 4 8 del motor
MAXBLK, MAXWARP = 56, 240
OFFS = [(0, 0)] + [(round(math.cos(a * math.pi / 4) * r, 3), round(math.sin(a * math.pi / 4) * r, 3)) for r in (.16, .3) for a in range(8)]


class Node:
    __slots__ = 'gx gy x y z out dist lay'.split()

    def __init__(s, gx, gy, x, y, z): s.gx, s.gy, s.x, s.y, s.z = gx, gy, x, y, z; s.out = {}; s.dist = 0; s.lay = -1


def _bend(L, a, dx, dy, px, py, st):
    """camino con un quiebre a la mitad: puertas y pasillos que no caen justo en la rejilla"""
    for k in (.3, -.3):
        mx, my = a.x + (dx * .5 - dy * k) * st, a.y + (dy * .5 + dx * k) * st; r = L.move(a.x, a.y, a.z, mx, my)
        if r and r[0] == 'ok' and L.clear(mx, my, r[1]):
            q = L.move(mx, my, r[1], px, py)
            if q and q[0] == 'ok': return q
    return None


def flood(L, st, ph, cap):
    x, y, z = L.start[:3]; N = []; at = collections.defaultdict(list)
    cell = lambda x, y: (math.floor((x - ph[0]) / st + .5), math.floor((y - ph[1]) / st + .5))

    def new(gx, gy, x, y, z): N.append(Node(gx, gy, x, y, z)); at[gx, gy].append(len(N) - 1); return len(N) - 1
    new(*cell(x, y), x, y, z); Q = collections.deque([0])
    while Q:
        i = Q.popleft(); a = N[i]
        if len(N) > cap: break
        for d, (dx, dy) in enumerate(D4):
            hx, hy = a.gx + dx, a.gy + dy; got = None; near = False
            for j in at[hx, hy]:
                b = N[j]; r = L.move(a.x, a.y, a.z, b.x, b.y) or _bend(L, a, dx, dy, b.x, b.y, st)
                if r and r[0] == 'ok' and abs(r[1] - b.z) < 26: got = j; break
            if got is None:
                for ox, oy, ok_ in [(*o, L.clear) for o in OFFS] + ([(*o, L.tight) for o in OFFS] if hasattr(L, 'tight') else []):
                    px, py = hx * st + ph[0] + ox * st, hy * st + ph[1] + oy * st
                    r = L.move(a.x, a.y, a.z, px, py) or _bend(L, a, dx, dy, px, py, st)
                    if not r: continue
                    if r[0] == 'tele':
                        px, py, z = r[1]; g = cell(px, py); got = next((j for j in at[g] if abs(N[j].z - z) < 26), None)
                        if got is None: got = new(*g, px, py, z); N[got].dist = a.dist + 1; Q.append(got)
                        break
                    if not ok_(px, py, r[1]): continue
                    if any(abs(N[j].z - r[1]) < 26 for j in at[hx, hy]): break      # misma celda, otra pared
                    got = new(hx, hy, px, py, r[1]); N[got].dist = a.dist + 1; Q.append(got); break
            if got is not None: a.out[d] = got
        z = L.ride(a.x, a.y, a.z) if hasattr(L, 'ride') else None        # elevador: empujar contra una pared te lleva al otro piso
        X, Y, z = z if isinstance(z, tuple) else (a.x, a.y, z)
        if z is not None and (abs(z - a.z) > 26 or abs(X - a.x) + abs(Y - a.y) > 1) and len(a.out) < 4:
            g = cell(X, Y); got = next((j for j in at[g] if abs(N[j].z - z) < 26), None)
            if got is None: got = new(*g, X, Y, z); N[got].dist = a.dist + 1; Q.append(got)
            for d in range(4): a.out.setdefault(d, got)
    return N, core(N, set(range(len(N))))


def core(N, keep):
    """quita los pozos sin salida: queda lo alcanzable desde donde se llega a una zona conexa grande"""
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import connected_components, breadth_first_order
    while True:
        ids = sorted(keep); q = {i: n for n, i in enumerate(ids)}
        e = [(q[i], q[j]) for i in ids for j in N[i].out.values() if j in q]
        if not e: return {0}
        a, b = np.array(e).T; M = csr_matrix((np.ones(len(a)), (a, b)), shape=(len(ids),) * 2)
        fw = breadth_first_order(M, q[0], return_predecessors=False); lab = connected_components(M, connection='strong')[1]
        n = np.bincount(lab[fw]); fw = set(fw.tolist()); T = M.T.tocsr(); ok = set()
        for b in np.flatnonzero(n >= min(n.max(), max(40, len(fw) // 8))): ok |= fw & set(breadth_first_order(T, np.flatnonzero(lab == b)[0], return_predecessors=False).tolist())
        r = {ids[k] for k in ok} | {0}
        if r == keep: return keep
        keep = r


def crop(N, keep, m):
    """las m celdas mas cercanas al inicio"""
    return core(N, set(sorted(keep, key=lambda i: N[i].dist)[:m]))


def layers(N, keep):
    """reparte los nodos en capas 2D sin encimarse; -> coordenadas virtuales"""
    occ = []; left = set(keep); nb = {i: set() for i in keep}
    for i in keep:
        for d, j in N[i].out.items():
            if j in keep and (N[j].gx, N[j].gy) == (N[i].gx + D4[d][0], N[i].gy + D4[d][1]): nb[i].add(j); nb[j].add(i)
    while left:                                     # cada capa crece todo lo que puede antes de abrir otra: uniones cortas
        o = {}; occ.append(o)
        for s in sorted(left, key=lambda i: N[i].dist):
            if s not in left or (N[s].gx, N[s].gy) in o: continue
            if len(occ) == 1 and s != 0: break
            Q = collections.deque([s]); o[N[s].gx, N[s].gy] = s; left.discard(s)
            while Q:
                for j in sorted(nb[Q.popleft()]):
                    if j in left and (N[j].gx, N[j].gy) not in o: o[N[j].gx, N[j].gy] = j; left.discard(j); Q.append(j)
    V = {}; used = set(); X = 0; Y = 0; H = 0
    for o in occ:                                   # cada capa en su propio rectangulo, alineado a bloques
        gx = [g[0] for g in o]; gy = [g[1] for g in o]; best = None
        for ax in range(8):
            for ay in range(8):
                n = len({((g[0] - min(gx) + ax) >> 3, (g[1] - min(gy) + ay) >> 3) for g in o})
                if best is None or n < best[0]: best = (n, ax, ay)
        n, ax, ay = best; w = (max(gx) - min(gx) + ax + 8) >> 3; h = (max(gy) - min(gy) + ay + 8) >> 3
        if X + w > 32: X = 0; Y += H; H = 0
        if Y + h > 32: return None, 0, len(occ)
        for g, i in o.items(): V[i] = (g[0] - min(gx) + ax + X * 8, g[1] - min(gy) + ay + Y * 8); used.add((V[i][0] >> 3, V[i][1] >> 3))
        X += w; H = max(H, h)
    return V, len(used), len(occ)


def plan(L, maxc, sizes, log=print):
    """prueba tamanos de celda y desfases; gana el mas fino que cubre lo alcanzable"""
    ST = [64, 72, 80, 96, 112, 128] if not sizes else sizes; best = None; area = 0; tries = []
    for st in ST:
        for ph in ((0, 0), (.5, .5), (.5, 0), (0, .5)):
            p = (L.start[0] + ph[0] * st, L.start[1] + ph[1] * st)
            N, ok = flood(L, st, p, int(maxc * 2.2)); full = len(N) <= int(maxc * 2.2)
            tries.append((st, p, N, ok, full))
        c = [t for t in tries if t[0] == st]; log(f'  celda {st}: {[len(t[3]) for t in c]} posiciones{"" if c[0][4] else " (recortado)"}')
        if min(len(t[3]) for t in c) * 1.0 <= maxc and all(t[4] for t in c): break
    for st, p, N, ok, full in tries:
        k = ok if len(ok) <= maxc else crop(N, ok, maxc); a = len(k) * st * st * (1 if st <= 80 else .97)
        while True:
            V, blk, nl = layers(N, k)
            if V and blk <= MAXBLK: break
            k = crop(N, k, int(len(k) * .95)); a = len(k) * st * st
        if best is None or a > best[0] * 1.02: best = (a, st, p, N, k, V, blk, nl)
    _, st, p, N, k, V, blk, nl = best; tot = max(len(t[3]) for t in tries if t[0] == st)
    log(f'rejilla: celda de {st}, {len(k)} posiciones de {tot}, {blk}/{MAXBLK} bloques, {nl} capa(s)')
    return finish(N, k, V, st, log)


def finish(N, keep, V, st, log):
    idx = {i: n for n, i in enumerate(sorted(keep, key=lambda i: (V[i][1] >> 3, V[i][0] >> 3, V[i][1], V[i][0])))}
    m = np.zeros(1024, np.uint8); lo = np.zeros(MAXBLK * 64, np.uint8); hi = np.full(MAXBLK * 64, 255, np.uint8); b = 0; W = []; at = {}
    for i, n in idx.items():
        vx, vy = V[i]; k = (vy >> 3) * 32 + (vx >> 3)
        if not m[k]: b += 1; m[k] = b
        wall = 15
        for d, j in N[i].out.items():
            if j not in idx: continue
            if V[j] == (vx + D4[d][0], vy + D4[d][1]): wall &= ~(1 << d)
            else: W.append((N[i].dist, n & 255, n >> 8 | 16 << d, (V[j][0] - vx - D4[d][0]) & 255, (V[j][1] - vy - D4[d][1]) & 255))
        o = (int(m[k]) - 1) * 64 + (vy & 7) * 8 + (vx & 7); lo[o] = n & 255; hi[o] = n >> 8 | wall << 4; at[n] = o
    W = [w[1:] for w in sorted(W)]
    if len(W) > MAXWARP: log(f'  aviso: {len(W)} saltos, se quedan {MAXWARP}')
    W = W[:MAXWARP]
    for w in W: hi[at[w[0] | (w[1] & 3) << 8]] |= 4
    P = [N[i] for i in idx]; z = np.array([p.z for p in P]); z0 = z.min()
    return dict(st=st, cells=[V[i] for i in idx], pos=np.array([(p.x, p.y, p.z) for p in P]), dist=np.array([p.dist for p in P]),
                gridbank=m.tobytes() + lo.tobytes() + hi.tobytes(), warps=W or [(0, 0, 0, 0)],
                hgt=np.clip((z - z0) / 8, 0, 255).round().astype(np.uint8), start=V[0])


def waves(G, mon, maxw=16):
    """mon: [(tipo, x, y, z)] del mapa. -> 2 tipos mas comunes y oleadas de 4+2 en sus lugares reales"""
    P = G['pos']; r = []
    for t, x, y, z in mon:
        d = (P[:, 0] - x) ** 2 + (P[:, 1] - y) ** 2 + ((P[:, 2] - z) * 1.5) ** 2; i = int(d.argmin())
        if d[i] < (G['st'] * 1.6) ** 2 and G['dist'][i] > 2: r.append((t, i))
    n = collections.Counter(t for t, _ in r); kinds = [t for t, _ in n.most_common(2)]
    if not kinds: kinds = [t for t, _ in collections.Counter(m[0] for m in mon).most_common(2)]
    if not kinds: return None, []
    if len(kinds) < 2: kinds = kinds * 2
    if kinds[0] != kinds[1]: q = [[i for t, i in r if t == k] for k in kinds]
    else: a = [i for t, i in r]; q = [[i for n, i in enumerate(a) if n % 3 < 2], a[2::3]]
    q = [sorted(set(a), key=lambda i: G['dist'][i]) for a in q]
    nw = max(1, min(maxw, max(-(-len(q[0]) // 4), -(-len(q[1]) // 2)))); far = np.argsort(G['dist']); W = []; rng = np.random.default_rng(3)
    for w in range(nw):
        s = []
        for a, k in zip(q, (4, 2)):
            for j in range(k):
                e = w * k + j
                if e < len(a): s.append(a[e]); continue
                # faltan: cerca de la misma distancia que el resto de la oleada
                f = (w + .5) / nw; o = int(np.clip(f + rng.uniform(-.1, .1), .08, .99) * (len(far) - 1)); s.append(int(far[o]))
        W.append(s)
    return kinds, W


def nav(G):
    """a donde lleva cada direccion desde cada celda: [(direccion, celda)]"""
    c = {v: i for i, v in enumerate(G['cells'])}; b = np.frombuffer(G['gridbank'], np.uint8); W = {(w[0] | (w[1] & 3) << 8, {16: 0, 32: 1, 64: 2, 128: 3}.get(w[1] & 240, 9)): w for w in G['warps']}; nav = []
    for i, (x, y) in enumerate(G['cells']):
        o = (int(b[(y >> 3) * 32 + (x >> 3)]) - 1) * 64 + (y & 7) * 8 + (x & 7); wall = int(b[1024 + MAXBLK * 64 + o]) >> 4; r = []
        for d, (dx, dy) in enumerate(D4):
            if not wall >> d & 1: r.append((d, c[x + dx, y + dy]))
            elif (i, d) in W: w = W[i, d]; r.append((d, c[(x + dx + w[2]) & 255, (y + dy + w[3]) & 255]))
        nav.append(r)
    return nav


def united(G):
    """celdas de la zona conectada mas grande: desde cualquiera se llega a cualquiera"""
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import connected_components
    e = [(i, j) for i, v in enumerate(nav(G)) for _, j in v]
    if not e: return np.ones(len(G['cells']), bool)
    a, b = np.array(e).T; l = connected_components(csr_matrix((np.ones(len(a)), (a, b)), shape=(len(G['cells']),) * 2), connection='strong')[1]; return l == np.bincount(l).argmax()


def save_nav(G, path):
    """para verify.py: celdas virtuales y sus salidas"""
    import json
    c = {v: i for i, v in enumerate(G['cells'])}
    json.dump(dict(cells=[list(map(int, v)) for v in G['cells']], nav=nav(G), start=c[G['start']], st=G['st'], dist=[int(d) for d in G['dist']], pos=G['pos'].round(1).tolist()), open(path, 'w'))
