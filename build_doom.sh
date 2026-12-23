#!/bin/sh
# Uso: ./build_doom.sh ARCHIVO.WAD E1M1 [opciones]   sin nivel abre el menu
exec "${PYTHON:-python3}" "$(dirname "$0")/build.py" "$@"
