# nesfps

Universal FPS conversor to the NES. Convierte un nivel de **Doom**, **Quake**, **Duke Nukem 3D** o **LameDuke (Duke Nukem 94)** en una ROM de NES con mapper MMC5.

![Doom, Quake, Duke Nukem 3D y LameDuke en la NES](shots/juegos.png)

## Créditos

**La técnica y el módulo original son de [rfritch](https://github.com/rfritch), autor de [DoomNes v10-v12](https://github.com/rfritch/DoomNes-v10-v12).**
De ahí viene la idea completa: panoramas de 360° ya dibujados, partidos en columnas que se comparten entre posiciones, el giro por scroll de hardware, la tabla de distancias para tapar sprites y el uso del MMC5 con ExGrafix. El motor de `core/` parte de su trabajo. Sin DoomNes este proyecto no existiría.

Lo que agrega nesfps: el convertidor en Python sin cc65, make ni CUDA, la lectura de los cuatro juegos, el menú, los pisos encimados y las oleadas con los monstruos de cada mapa.

También gracias a:

| Quién | Por qué |
| --- | --- |
| id Software | Doom y Quake, y publicar su código fuente |
| 3D Realms / Apogee | Duke Nukem 3D y LameDuke |
| Ken Silverman | Build Engine y la documentación de sus formatos ([advsys.net/ken](http://www.advsys.net/ken)) |
| Smikes | [Duke Nukem 94](https://forums.duke4.net/topic/13153-release-duke-nukem-94/), la restauración de LameDuke |
| SpaseHead | Sprites del Drone en Duke Nukem 94 |
| Freedoom | Los WAD libres usados en las pruebas |
| Sour | El emulador Mesen |

Los juegos, sus gráficos, música y marcas son de sus dueños. Este repositorio **no incluye** WAD, PAK, GRP ni ROMs: cada quien pone sus archivos.

## Empezar

Solo hace falta Python 3.10 o más nuevo. La primera vez se instalan solos numpy, scipy, numba y Pillow.

| Sistema | Abrir el menú |
| --- | --- |
| Windows | doble clic en `menu.bat` |
| Linux / macOS | `./menu.sh` |

![Menú de niveles](shots/menu.png)

1. Abre el archivo del juego. Se reconoce solo.
2. Elige un nivel: se ve su plano, el inicio y los monstruos. Con Espacio marcas varios.
3. Pulsa **Convertir**. La ROM queda en `out/`.

Si Python no trae tkinter, o no hay pantalla, sale el mismo menú en la consola.

| Juego | Archivo que se abre |
| --- | --- |
| Doom, Doom II, Freedoom, PWAD | `.WAD` |
| Quake (shareware o completo) | `.PAK` |
| Duke Nukem 3D | `DUKE3D.GRP`, shareware o completo |
| Mapa de usuario de Duke 3D | el `.GRP` y el `.MAP` |
| LameDuke / Duke Nukem 94 | la carpeta del juego o su `.ZIP` |

Cada nivel tarda de 4 a 7 minutos en 2 núcleos y usa unos 2 GB de RAM.

## Sin menú

    build_doom.bat  DOOM1.WAD E1M1
    build_quake.bat PAK0.PAK e1m1
    build_duke.bat  DUKE3D.GRP E1L1
    build_duke.bat  Duke-Nukem-94-game.zip L1

En Linux y macOS son los mismos con `.sh`. Si no pones nivel, se abre el menú con ese archivo.
También sirve directo, en cualquier sistema:

| Quiero | Comando |
| --- | --- |
| Ver los niveles | `python nesfps.py DUKE3D.GRP` |
| Varios niveles, una ROM por nivel | `python nesfps.py PAK0.PAK e1m1 e1m2` (o `all`) |
| Un PWAD | `python nesfps.py DOOM2.WAD MIWAD.WAD MAP01` (primero el IWAD) |
| Un mapa de usuario de Duke | `python nesfps.py DUKE3D.GRP MIMAPA.MAP MIMAPA` |
| PNG de revisión | `--preview` |
| Menos posiciones, mejor imagen | `--positions 500` |
| Prueba rápida | `--positions 200` |
| Doom: pisar nukage y lava | `--wade` |

## Controles

| Botón | Acción |
| --- | --- |
| Arriba / abajo | caminar |
| Izquierda / derecha | girar |
| B + izquierda / derecha | paso lateral |
| A | disparar |
| Start | empezar |

En elevadores, y en el agua de Duke para bucear o salir, empuja contra la pared.

## Cómo funciona

1. Se recorre el mapa desde el inicio del jugador y se arma una rejilla de hasta 900 posiciones.
2. En cada posición se dibuja un panorama de 360° con las texturas, luces y cielo del juego.
3. Los panoramas se parten en columnas de 8 px. Las parecidas se juntan en una biblioteca compartida.
4. La NES solo pega columnas y gira con scroll. Una distancia por columna decide qué parte del enemigo se tapa.

Sale una ROM de 2 MB (1 MB PRG + 1 MB CHR), sin chips inventados.

## Qué sale de cada juego

| | Doom | Quake | Duke Nukem 3D | LameDuke |
| --- | --- | --- | --- | --- |
| Mapas | formato Doom | BSP 29 | MAP v7 | MAP v5 |
| Texturas, luz, cielo, arma y portada | del WAD | del PAK | del GRP | de sus ART |
| Música | la del mapa (MUS o MIDI) | pieza original | la del mapa (MIDI) | pieza original |

![Duke Nukem 3D E1L1](shots/duke3d_e1l1.png)

![LameDuke L1](shots/lameduke_l1.png)

El PAK de Quake y LameDuke no traen música que se pueda convertir, por eso llevan una pieza propia.

## Límites

- Una ROM por nivel: un nivel llena casi todo el cartucho.
- Salen los 2 tipos de monstruo más comunes del nivel, en sus lugares reales, por oleadas de 6. Al acabar vuelven a empezar.
- Las puertas van abiertas. Las corredizas y giratorias de Duke se cruzan de un lado al otro.
- No hay objetos que recoger, llaves, botones, explosiones de pared ni salida de nivel.
- Los disparos y golpes suenan con el APU, no con las muestras originales.
- Si el mapa no cabe, la celda crece y al final se recorta lo más lejano.
- No abre mapas Hexen ni UDMF.

## Probado

Jugados por un bot en Mesen 2.1.1 (recorrido, tiempos de VBlank/HBlank y combate), sin atorarse:

| Juego | Niveles jugados | Los demás |
| --- | --- | --- |
| Doom | E1M1, E1M3, Freedoom 2 MAP01 | sin jugar |
| Quake | e1m1, e1m2, e1m8 | cargan y arman su rejilla |
| Duke Nukem 3D | E1L1 | cargan y arman su rejilla, menos E2L5 |
| LameDuke | L1 | cargan y arman su rejilla |

**No se ha probado en una consola real, ni los `.bat` en un Windows real.**

Niveles que quedan muy cortados, porque el camino pasa por botones, trenes o saltos largos:

- Duke Nukem 3D: E2L5 no sale del primer cuarto y E2L4 solo alcanza una parte.
- LameDuke: en M7 casi ningún monstruo queda al alcance. N3 es muy chico.
- Quake: e1m4, e1m6 y e1m7 quedan parciales.

## Archivos

| Archivo | Qué es |
| --- | --- |
| `menu.py`, `menu.bat`, `menu.sh` | menú para elegir el nivel |
| `nesfps.py` | convertidor en línea de comandos |
| `build.py`, `build_*.bat`, `build_*.sh` | instalan lo que falte y convierten |
| `games.py` | reconoce el juego y une todos los pasos |
| `core/` | motor 6502, ensamblador, columnas, sprites, música y enlazador |
| `doom/` | WAD, sectores, MUS y MIDI |
| `quake/` | PAK, BSP con lightmaps, modelos MDL |
| `duke/` | GRP, ART, MAP v5 y v7, sectores de Build |
| `verify.py` | prueba una ROM en Mesen 2 con un bot |

`verify.py` necesita una ROM convertida con `--preview`, la ruta de Mesen en `--mesen`, y en Mesen el permiso de Lua para acceder a archivos.
