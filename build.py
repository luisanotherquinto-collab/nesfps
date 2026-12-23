#!/usr/bin/env python3
"""build.py - instala lo que falte y convierte. No usa make, cc65 ni CUDA.

  python build.py                              abre el menu de niveles
  python build.py DOOM1.WAD                    abre el menu con ese archivo
  python build.py DOOM1.WAD E1M1               convierte directo
  python build.py DOOM2.WAD MIWAD.WAD MAP01
  python build.py PAK0.PAK e1m1 e1m2
  python build.py DUKE3D.GRP E1L1
  python build.py Duke-Nukem-94-game.zip L1    LameDuke (ZIP o carpeta)
  python build.py ruta/Half-Life/valve crossfire
  python build.py DOOM1.WAD E1M1 --dm          deathmatch para 2 en pantalla dividida

Lo que sigue se pasa tal cual a nesfps.py (--positions, --preview, -o ...).
Si tienes Mesen, pon su ruta en la variable MESEN y la ROM se abre al terminar.
"""
import importlib.util, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)


def deps():
    miss = [p for p, m in (('numpy', 'numpy'), ('scipy', 'scipy'), ('numba', 'numba'), ('Pillow', 'PIL')) if importlib.util.find_spec(m) is None]
    if not miss: return
    print('Instalando:', ' '.join(miss)); c = [sys.executable, '-m', 'pip', 'install'] + miss
    if subprocess.call(c) and subprocess.call(c + ['--user']): raise SystemExit('No se pudo instalar. Prueba a mano: ' + ' '.join(c))
    importlib.invalidate_caches()


def main():
    if sys.version_info < (3, 10): raise SystemExit('Hace falta Python 3.10 o mas nuevo')
    a = sys.argv[1:]
    if a and a[0] in ('-h', '--help', '/?'): print(__doc__); return
    if a and a[0].lower() in ('doom', 'quake', 'duke', 'halflife') and not os.path.exists(a[0]): a.pop(0)      # el juego se reconoce solo
    deps(); import games
    val = ('-o', '--out', '--positions', '--cell', '--slices', '--frags'); pos = [x for i, x in enumerate(a) if not x.startswith('-') and not (i and a[i - 1] in val)]
    maps = games.split(pos)[1]; run = [sys.executable, os.path.join(HERE, 'nesfps.py')]
    if not maps: raise SystemExit(subprocess.call(run + ['--menu'] + a))
    out = next((a[i + 1] for i, x in enumerate(a[:-1]) if x in ('-o', '--out')), games.OUT)
    stat = lambda: {f: os.path.getmtime(os.path.join(out, f)) for f in os.listdir(out) if f.endswith('.nes')} if os.path.isdir(out) else {}
    old = stat(); r = subprocess.call(run + a)
    if r: raise SystemExit(r)
    new = [os.path.join(out, f) for f, t in stat().items() if old.get(f) != t]; m = os.environ.get('MESEN')
    if m and len(new) == 1: subprocess.Popen([m, new[0]])


if __name__ == '__main__': main()
