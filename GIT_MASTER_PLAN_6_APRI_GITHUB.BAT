@echo off
REM GIT_MASTER_PLAN_6_APRI_GITHUB.BAT - RUST_01_MASTER_PLAN (01_MASTER_PLAN): apre nel browser la pagina GitHub della cartella.
REM Generato da BAT\GENERA_BAT_GIT.ps1: non modificare a mano. La logica e' in BAT\GIT_REPOSITORY.ps1 (97_REGOLE\PROCESSO.md, sezione Git).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\BAT\GIT_REPOSITORY.ps1" -Azione GitHub -Cartella "01_MASTER_PLAN"
if not defined NAVIGATORE_RUST pause
