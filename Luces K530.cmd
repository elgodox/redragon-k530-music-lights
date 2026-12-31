@echo off
rem Abre el programa desde el codigo. Preparacion: py -3.13 -m venv .venv && .venv\Scripts\pip install -r requisitos.txt
set "P=%~dp0.venv\Scripts\pythonw.exe"
if not exist "%P%" set "P=%~dp0..\k530-py\Scripts\pythonw.exe"
if not exist "%P%" set "P=pythonw.exe"
start "" "%P%" "%~dp0luces\app.py"
