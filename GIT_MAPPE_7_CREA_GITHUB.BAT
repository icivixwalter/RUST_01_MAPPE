@echo off
REM GIT_MAPPE_7_CREA_GITHUB.BAT - RUST_01_MAPPE (01_MAPPE): dalla cartella a GitHub: git init, .gitignore, origin e pagina per creare la repository vuota.
REM Generato da BAT\GENERA_BAT_GIT.ps1: non modificare a mano. La logica e' in BAT\GIT_REPOSITORY.ps1 (97_REGOLE\REGOLE.md, regola 2.1 Git).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\BAT\GIT_REPOSITORY.ps1" -Azione Crea -Cartella "01_MAPPE"
if not defined NAVIGATORE_RUST pause
