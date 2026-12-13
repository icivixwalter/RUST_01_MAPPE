@echo off
REM GIT_MASTER_PLAN_2_SALVA.BAT - RUST_01_MASTER_PLAN (01_MASTER_PLAN): commit (chiede il messaggio) e push con SI, anche dei micro che ha sotto.
REM Generato da BAT\GENERA_BAT_GIT.ps1: non modificare a mano. La logica e' in BAT\GIT_REPOSITORY.ps1 (97_REGOLE\PROCESSO.md, sezione Git).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\BAT\GIT_REPOSITORY.ps1" -Azione Salva -Chiedi -Cartella "01_MASTER_PLAN"
if not defined NAVIGATORE_RUST pause
