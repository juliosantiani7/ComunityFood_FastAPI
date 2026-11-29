@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Primero ejecuta Iniciar_ComunityFood.bat una vez.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m pip install "torch>=2.6,<3" --index-url https://download.pytorch.org/whl/cpu
if errorlevel 1 (
    echo No se pudo instalar PyTorch para CPU. Revisa la conexion.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m pip install -r requirements-ia.txt
if errorlevel 1 (
    echo La instalacion no termino. Revisa el error y comparte una captura sin claves.
) else (
    echo Dependencias de IA instaladas. Completa GOOGLE_API_KEY en .env y reinicia el servidor.
    echo El modelo de sentimiento se descargara al pulsar Analizar resenas sin clasificar.
)
pause
