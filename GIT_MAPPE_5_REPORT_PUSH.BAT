@echo off
REM GIT_MAPPE_5_REPORT_PUSH.BAT - RUST_01_MAPPE (01_MAPPE): report dei push, collettivi e singoli.
REM Generato da BAT\GENERA_BAT_GIT.ps1: non modificare a mano. La logica e' in BAT\GIT_REPOSITORY.ps1 (97_REGOLE\REGOLE.md, regola 2.1 Git).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\BAT\GIT_REPOSITORY.ps1" -Azione ReportPush -Cartella "01_MAPPE"
if not defined NAVIGATORE_RUST pause
