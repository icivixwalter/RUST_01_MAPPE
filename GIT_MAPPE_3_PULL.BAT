@echo off
REM GIT_MAPPE_3_PULL.BAT - RUST_01_MAPPE (01_MAPPE): pull da GitHub (solo --ff-only, solo se non ci sono commit da inviare), micro compresi.
REM Generato da BAT\GENERA_BAT_GIT.ps1: non modificare a mano. La logica e' in BAT\GIT_REPOSITORY.ps1 (97_REGOLE\REGOLE.md, regola 2.1 Git).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\BAT\GIT_REPOSITORY.ps1" -Azione Pull -Cartella "01_MAPPE"
if not defined NAVIGATORE_RUST pause
