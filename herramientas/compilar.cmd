@echo off
rem Necesita QMK MSYS: https://msys.qmk.fm
set MSYSTEM=MINGW64
set CHERE_INVOKING=1
C:\QMK_MSYS\usr\bin\bash.exe -l "%~dp0compilar.sh" %*
