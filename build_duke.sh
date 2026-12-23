#!/bin/sh
# Uso: ./build_duke.sh DUKE3D.GRP E1L1 [opciones]   sin nivel abre el menu
exec "${PYTHON:-python3}" "$(dirname "$0")/build.py" "$@"
