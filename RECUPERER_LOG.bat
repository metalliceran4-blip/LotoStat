@echo off
title LotoStats - recuperer le journal de la construction
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\recuperer_log.ps1"
pause
