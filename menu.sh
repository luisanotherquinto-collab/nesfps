#!/bin/sh
# Abre el menu para elegir juego y nivel
exec "${PYTHON:-python3}" "$(dirname "$0")/build.py" "$@"
