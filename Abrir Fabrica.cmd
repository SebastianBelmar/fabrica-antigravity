@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Fabrica de YouTube (Antigravity) - deja esta ventana abierta (Ctrl+C para parar)
set URL=http://127.0.0.1:8420

rem Si el panel ya esta corriendo, solo abre el navegador.
curl.exe -s -o nul --max-time 2 %URL%/ && (
  echo El panel ya estaba abierto: %URL%
  start "" %URL%
  timeout /t 3 >nul
  exit /b 0
)

rem Abre el navegador cuando el panel conteste (hasta 30 s), sin bloquear esta ventana.
start "" /b powershell -NoProfile -WindowStyle Hidden -Command "for($i=0;$i -lt 30;$i++){try{$null=Invoke-WebRequest -UseBasicParsing -TimeoutSec 1 '%URL%/';Start-Process '%URL%';break}catch{Start-Sleep 1}}"

python panel\servidor.py
pause
