#!/bin/sh
# Uso: ./build_halflife.sh CARPETA_VALVE crossfire [opciones]   sin nivel abre el menu
exec "${PYTHON:-python3}" "$(dirname "$0")/build.py" "$@"
