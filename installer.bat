@echo off
chcp 65001 >nul
rem Installe les dépendances de ClipsTwitch (une fois, puis après chaque mise à jour du code).
setlocal

echo === Serveur (Python) ===
cd /d "%~dp0backend"
if not exist .venv (
    py -3.12 -m venv .venv || goto :error
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip || goto :error
pip install -e ".[detection,transcription]" || goto :error

echo === Interface (Node.js) ===
cd /d "%~dp0frontend"
call npm install || goto :error

echo.
echo Installation terminée. Lance ClipsTwitch avec lancer.bat
pause
exit /b 0

:error
echo.
echo L'installation a échoué : lis le message au-dessus.
pause
exit /b 1
