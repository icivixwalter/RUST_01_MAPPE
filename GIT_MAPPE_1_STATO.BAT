@echo off
REM GIT_MAPPE_1_STATO.BAT - RUST_01_MAPPE (01_MAPPE): stato git della repository, micro compresi (sola lettura).
REM Generato da BAT\GENERA_BAT_GIT.ps1: non modificare a mano. La logica e' in BAT\GIT_REPOSITORY.ps1 (97_REGOLE\REGOLE.md, regola 2.1 Git).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\BAT\GIT_REPOSITORY.ps1" -Azione Stato -Cartella "01_MAPPE"
if not defined NAVIGATORE_RUST pause
