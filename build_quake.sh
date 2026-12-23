#!/bin/sh
# Uso: ./build_quake.sh PAK0.PAK e1m1 [opciones]   sin nivel abre el menu
exec "${PYTHON:-python3}" "$(dirname "$0")/build.py" "$@"
