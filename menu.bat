@echo off
setlocal
title Menu nesfps a NES
set "HERE=%~dp0"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo Falta Python 3.10 o mas nuevo: https://www.python.org/downloads/
  echo Marca "Add python.exe to PATH" al instalar.
  pause
  exit /b 1
)
rem  Abre el menu para elegir juego y nivel; tambien puedes arrastrar un archivo encima
%PY% "%HERE%build.py" %*
if errorlevel 1 (echo. & echo Hubo un error, revisa el mensaje de arriba. & pause & exit /b 1)
exit /b 0
