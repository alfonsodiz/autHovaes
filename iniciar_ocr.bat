@echo off
REM Lanza el servidor HTTP local del pipeline OCR (ADR-001).
REM Uso: iniciar_ocr.bat                 -> arranca el servidor HTTP en 127.0.0.1:<puerto efímero>
REM      iniciar_ocr.bat <ruta_al_pdf>   -> ejecucion unica del pipeline OCR sobre el PDF

setlocal
set SCRIPT_DIR=%~dp0

REM Indra OCR requiere Python 3.12 (libs_indra instalado para ese interprete)
set PYTHON=%SCRIPT_DIR%python312-temp\python.exe

if not exist "%PYTHON%" (
    echo ERROR: no se encuentra %PYTHON%
    exit /b 1
)

if "%~1"=="" (
    REM Arrancar el servidor HTTP local
    echo Arrancando servidor HTTP OCR (ADR-001)...
    "%PYTHON%" "%SCRIPT_DIR%scripts\servidor_ocr.py"
    exit /b %ERRORLEVEL%
) else (
    REM Ejecucion unica del pipeline OCR sobre un PDF
    echo Ejecutando pipeline OCR sobre: %~1
    "%PYTHON%" "%SCRIPT_DIR%scripts\ocr.py" %*
    exit /b %ERRORLEVEL%
)