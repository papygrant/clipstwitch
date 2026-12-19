@echo off
chcp 65001 >nul
rem Démarre le serveur et l'interface de ClipsTwitch, puis ouvre le navigateur.
start "ClipsTwitch - serveur" /D "%~dp0backend" cmd /k .venv\Scripts\python -m uvicorn clipstwitch.main:create_app --factory --port 8000
start "ClipsTwitch - interface" /D "%~dp0frontend" cmd /k npm run dev
timeout /t 5 /nobreak >nul
start "" http://localhost:5173
