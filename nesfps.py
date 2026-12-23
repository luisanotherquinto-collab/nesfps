#!/usr/bin/env python3
"""nesfps - convierte un nivel de Doom, Quake, Half-Life, Duke Nukem 3D o LameDuke en una ROM de NES (MMC5).

  python nesfps.py                               abre el menu de niveles
  python nesfps.py DOOM1.WAD                     lista los niveles
  python nesfps.py DOOM1.WAD E1M1                -> out/DOOM1_E1M1.nes
  python nesfps.py DOOM2.WAD MIWAD.WAD MAP01     PWAD encima de su IWAD
  python nesfps.py PAK0.PAK e1m1 e1m2            una ROM por nivel
  python nesfps.py DUKE3D.GRP E1L1               Duke Nukem 3D
  python nesfps.py DUKE3D.GRP MIMAPA.MAP MIMAPA  mapa de usuario
  python nesfps.py Duke-Nukem-94-game.zip L1     LameDuke (carpeta o ZIP)
  python nesfps.py RUTA/Half-Life/valve c1a0     Half-Life (carpeta valve, PAK, ZIP o un .bsp)
  python nesfps.py RUTA/valve package_valve.pk3 crossfire   con las fichas de monstruos de FreeHL
  python nesfps.py ARCHIVO all                   todos
  python nesfps.py ARCHIVO NIVEL --dm            deathmatch de 2 jugadores en pantalla dividida
"""
import argparse, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    import games
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('args', nargs='*', metavar='ARCHIVO/NIVEL'); p.add_argument('-o', '--out', default=games.OUT, help='carpeta de salida'); p.add_argument('--menu', action='store_true', help='abre el menu con ese archivo'); p.add_argument('--texto', action='store_true', help='menu en la consola')
    p.add_argument('--positions', type=int, default=900, help='maximo de posiciones (200..1020)'); p.add_argument('--cell', type=int, nargs='*', help='tamano de celda (automatico)'); p.add_argument('--slices', type=int, default=0, help='tamano de la biblioteca (automatico)')
    p.add_argument('--dm', '--deathmatch', action='store_true', help='deathmatch para 2 jugadores en pantalla dividida'); p.add_argument('--frags', type=int, default=10, help='frags para ganar el deathmatch')
    p.add_argument('--wade', action='store_true', help='Doom: permite pisar nukage y lava'); p.add_argument('--preview', action='store_true', help='guarda PNG de revision'); a = p.parse_args(); files, maps = games.split(a.args)
    if a.menu or a.texto or not a.args:
        import menu
        return menu.main(files, a.texto)
    g = games.load(files); M = g.maps(); up = {m.upper(): m for m, _ in M}
    if not maps:
        print(g.title); [print(f'  {m:16}{t}') for m, t in M]; return
    maps = [m for m, _ in M] if [m.lower() for m in maps] == ['all'] else maps
    for m in maps:
        if m.upper() not in up: raise SystemExit(f'El nivel {m} no esta. Hay: ' + ' '.join(k for k, _ in M))
    from core.pipeline import say
    os.makedirs(a.out, exist_ok=True); bad = []
    for m in maps:
        try: g.convert(up[m.upper()], a, say)
        except (SystemExit, AssertionError) as e:
            if len(maps) == 1: raise
            say(f'{m}: {e}'); bad.append(m)
    if bad: raise SystemExit('No se pudieron convertir: ' + ' '.join(bad))


if __name__ == '__main__': main()
