@echo off
title LotoStats - build local
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\build_local.ps1"
pause
