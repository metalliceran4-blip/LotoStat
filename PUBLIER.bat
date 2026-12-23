@echo off
title LotoStats - publier une nouvelle version
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\publier.ps1"
pause
