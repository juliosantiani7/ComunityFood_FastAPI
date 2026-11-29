@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto start
where py >nul 2>nul
if not errorlevel 1 (
    py -3 -m venv .venv
) else (
    python -m venv .venv
)
if not exist ".venv\Scripts\python.exe" (
    echo Instala Python 3.11 o 3.12 y vuelve a ejecutar este archivo.
    pause
    exit /b 1
)
:start
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo No se pudieron instalar las dependencias. Revisa Internet y tu version de Python.
    pause
    exit /b 1
)
if not exist ".env" copy ".env.example" ".env" >nul
echo.
echo Abre http://127.0.0.1:8000 en Chrome. Deja esta ventana abierta.
echo.
".venv\Scripts\python.exe" iniciar.py
pause
