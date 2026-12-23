# nesfps

Universal FPS conversor to the NES. Convierte un nivel de **Doom**, **Quake**, **Half-Life**, **Duke Nukem 3D** o **LameDuke (Duke Nukem 94)** en una ROM de NES con mapper MMC5, para un jugador o para **deathmatch de dos en pantalla dividida**.

![Los cinco juegos en la NES](shots/juegos.png)

![Deathmatch de pantalla dividida](shots/deathmatch.png)

## Créditos

**La técnica y el módulo original son de [rfritch](https://github.com/rfritch), autor de [DoomNes v10-v12](https://github.com/rfritch/DoomNes-v10-v12).**
De ahí viene la idea completa: panoramas de 360° ya dibujados, partidos en columnas que se comparten entre posiciones, el giro por scroll de hardware, la tabla de distancias para tapar sprites y el uso del MMC5 con ExGrafix. El motor de `core/` parte de su trabajo. Sin DoomNes este proyecto no existiría.

Lo que agrega nesfps: el convertidor en Python sin cc65, make ni CUDA, la lectura de los cinco juegos, el menú, los pisos encimados, las oleadas con los monstruos de cada mapa y el motor de deathmatch para dos.

También gracias a:

| Quién | Por qué |
| --- | --- |
| id Software | Doom y Quake, y publicar su código fuente |
| Marco "eukara" Cawthorne | [FreeHL / Rad-Therapy](https://github.com/eukara/freehl) (licencia ISC), el Half-Life libre en QuakeC. De sus fichas salen el modelo, el alcance y la hostilidad de cada monstruo |
| Spike y el equipo de FTE | [FTEQW](https://www.fteqw.org), el motor de Quake que corre FreeHL; sirvió para consultar los formatos |
| Valve | Half-Life y su demo gratuita Uplink |
| rfinnie | [HL!UL!SL](https://github.com/rfinnie/hlulsl), de donde salieron los mapas de Uplink para las pruebas |
| Solokiller y TWHL | [Half-Life Unified SDK](https://github.com/twhl-community/halflife-unified-sdk-assets), fuentes de los modelos de prueba |
| 3D Realms / Apogee | Duke Nukem 3D y LameDuke |
| Ken Silverman | Build Engine y la documentación de sus formatos ([advsys.net/ken](http://www.advsys.net/ken)) |
| Smikes | [Duke Nukem 94](https://forums.duke4.net/topic/13153-release-duke-nukem-94/), la restauración de LameDuke |
| SpaseHead | Sprites del Drone en Duke Nukem 94 |
| Freedoom | Los WAD libres usados en las pruebas |
| Sour | El emulador Mesen |

Los juegos, sus gráficos, música y marcas son de sus dueños. Este repositorio **no incluye** WAD, PAK, GRP, BSP, modelos ni ROMs. No copia código de FreeHL ni de FTEQW: cada quien pone sus archivos.

## Empezar

Solo hace falta Python 3.10 o más nuevo. La primera vez se instalan solos numpy, scipy, numba y Pillow.

| Sistema | Abrir el menú |
| --- | --- |
| Windows | doble clic en `menu.bat` |
| Linux / macOS | `./menu.sh` |

![Menú de niveles](shots/menu.png)

1. Abre el archivo del juego. Se reconoce solo.
2. Elige un nivel: se ve su plano, el inicio y los monstruos. Con Espacio marcas varios.
3. Elige el modo: 1 jugador o deathmatch.
4. Pulsa **Convertir**. La ROM queda en `out/`.

Si Python no trae tkinter, o no hay pantalla, sale el mismo menú en la consola.

| Juego | Archivo que se abre |
| --- | --- |
| Doom, Doom II, Freedoom, PWAD | `.WAD` |
| Quake (shareware o completo) | `.PAK` |
| Half-Life | la carpeta `valve`, un `.PAK`, un `.ZIP` o un `.BSP` suelto |
| Duke Nukem 3D | `DUKE3D.GRP`, shareware o completo |
| Mapa de usuario de Duke 3D | el `.GRP` y el `.MAP` |
| LameDuke / Duke Nukem 94 | la carpeta del juego o su `.ZIP` |

### Half-Life

FreeHL (`package_valve.pk3`) solo trae la lógica del juego: **no tiene mapas, texturas ni modelos**. Hace falta la carpeta `valve` de un Half-Life original, o la de la demo gratuita **Uplink**.

- Con la carpeta `valve` salen los mapas de campaña y los de multijugador, como `crossfire` o `stalkyard`.
- Si además abres `package_valve.pk3`, los monstruos se leen de las fichas de FreeHL. Si no, va un resumen incluido.
- Un `.BSP` suelto también sirve. Si le faltan texturas, pon `halflife.wad` y los demás WAD en la misma carpeta.
- Si no hay modelos, entran un muñeco y una escopeta propios.

Cada nivel tarda de 4 a 7 minutos en 2 núcleos y usa unos 2 GB de RAM.

## Sin menú

    build_doom.bat  DOOM1.WAD E1M1
    build_quake.bat PAK0.PAK e1m1
    build_halflife.bat C:\Half-Life\valve crossfire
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
| Deathmatch para dos | `python nesfps.py DOOM1.WAD E1M1 --dm` |
| Deathmatch a 20 frags | `--dm --frags 20` |
| Half-Life con FreeHL | `python nesfps.py C:\Half-Life\valve package_valve.pk3 c1a0` |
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

## Deathmatch en pantalla dividida

Cada nivel sale en su propia ROM, con `_DM` al final del nombre. El jugador 1 ve la mitad de arriba y usa el control 1; el jugador 2, la de abajo y el control 2.

- Funciona con los cinco juegos. El otro jugador se ve en 8 direcciones: el marine, el ranger, Gordon o Duke.
- Se aparece en los puntos de deathmatch del mapa. Si no tiene suficientes, se reparten lejos unos de otros.
- La escopeta quita 60 de vida de cerca, 34 a media distancia y 20 de lejos. No hay que recoger munición ni vida.
- Gana quien llegue primero a 10 frags. Start empieza otra partida.
- No hay monstruos ni bots: es para dos personas.

En un emulador hay que configurar el segundo control.

## Cómo funciona

1. Se recorre el mapa desde el inicio del jugador y se arma una rejilla de hasta 900 posiciones.
2. En cada posición se dibuja un panorama de 360° con las texturas, luces y cielo del juego.
3. Los panoramas se parten en columnas de 8 px. Las parecidas se juntan en una biblioteca compartida.
4. La NES solo pega columnas y gira con scroll. Una distancia por columna decide qué parte del enemigo se tapa.

En deathmatch las dos vistas comparten la pantalla con cortes por IRQ: cada una tiene su scroll, su página de fondo y 88 líneas de alto.

Sale una ROM de 2 MB (1 MB PRG + 1 MB CHR), sin chips inventados.

## Qué sale de cada juego

| | Doom | Quake | Half-Life | Duke Nukem 3D | LameDuke |
| --- | --- | --- | --- | --- | --- |
| Mapas | formato Doom | BSP 29 | BSP 30 | MAP v7 | MAP v5 |
| Texturas y luz | del WAD | del PAK | del BSP y sus WAD | del GRP | de sus ART |
| Monstruos y arma | sprites | modelos MDL | modelos MDL v10 | sprites | sprites |
| Portada | del juego | del juego | una vista del nivel | del juego | del juego |
| Música | la del mapa (MUS o MIDI) | pieza original | pieza original | la del mapa (MIDI) | pieza original |

![Duke Nukem 3D E1L1](shots/duke3d_e1l1.png)

![LameDuke L1](shots/lameduke_l1.png)

![Half-Life: Uplink](shots/halflife_uplink.png)

Quake, Half-Life y LameDuke no traen música que se pueda convertir, por eso llevan una pieza propia.

## Límites

- Una ROM por nivel: un nivel llena casi todo el cartucho.
- Salen los 2 tipos de monstruo más comunes del nivel, en sus lugares reales, por oleadas de 6. Al acabar vuelven a empezar.
- En Half-Life no hay guion: ni secuencias, ni botones, ni cambio de mapa. Los vidrios y cajas van rotos solo si abren camino.
- Las puertas van abiertas. Las corredizas y giratorias de Duke se cruzan de un lado al otro.
- No hay objetos que recoger, llaves, botones, explosiones de pared ni salida de nivel.
- Los disparos y golpes suenan con el APU, no con las muestras originales.
- Si el mapa no cabe, la celda crece y al final se recorta lo más lejano.
- No abre mapas Hexen ni UDMF.

## Probado

Jugados por un bot en Mesen 2.1.1 (recorrido, tiempos de VBlank/HBlank y combate), sin atorarse. En deathmatch juega con los dos controles hasta que alguien llega a 10 frags:

| Juego | Un jugador | Deathmatch | Los demás |
| --- | --- | --- | --- |
| Doom | E1M1, E1M3, Freedoom 2 MAP01 | E1M1 | sin jugar |
| Quake | e1m1, e1m2, e1m8 | e1m1 | cargan y arman su rejilla |
| Half-Life | los 3 mapas de Uplink: hldemo1, hldemo2, hldemo3 | hldemo1, hldemo2 | sin probar |
| Duke Nukem 3D | E1L1 | E1L1 | cargan y arman su rejilla, menos E2L5 |
| LameDuke | L1 | L1 | cargan y arman su rejilla |

**No se ha probado en una consola real, ni los `.bat` en un Windows real.** Half-Life se probó con la demo Uplink y con modelos compilados con el `studiomdl` de Valve; los mapas del juego completo no se han probado.

Niveles que quedan muy cortados, porque el camino pasa por botones, trenes o saltos largos:

- Duke Nukem 3D: E2L5 no sale del primer cuarto y E2L4 solo alcanza una parte.
- LameDuke: en M7 casi ningún monstruo queda al alcance. N3 es muy chico.
- Half-Life: Uplink sale por zonas, porque las puertas con guion no abren.
- Quake: e1m4, e1m6 y e1m7 quedan parciales.

## Archivos

| Archivo | Qué es |
| --- | --- |
| `menu.py`, `menu.bat`, `menu.sh` | menú para elegir el nivel |
| `nesfps.py` | convertidor en línea de comandos |
| `build.py`, `build_*.bat`, `build_*.sh` | instalan lo que falte y convierten |
| `games.py` | reconoce el juego y une todos los pasos |
| `core/` | motor 6502, ensamblador, columnas, sprites, música y enlazador |
| `core/dm.s` | motor de deathmatch para dos |
| `doom/` | WAD, sectores, MUS y MIDI |
| `quake/` | PAK, BSP con lightmaps, modelos MDL |
| `half/` | PAK, WAD3, BSP 30 con luz a color, modelos de GoldSrc, fichas de FreeHL |
| `duke/` | GRP, ART, MAP v5 y v7, sectores de Build |
| `verify.py` | prueba una ROM en Mesen 2 con un bot |

`verify.py` necesita una ROM convertida con `--preview`, la ruta de Mesen en `--mesen`, y en Mesen el permiso de Lua para acceder a archivos.
