@echo off
setlocal
cd /d "%~dp0"

echo ==================================================
echo   Microwave Amplifier Design Toolbox (De tai 9)
echo ==================================================

where py >nul 2>nul
if %errorlevel%==0 (
    set "PYTHON_CMD=py -3"
) else (
    where python >nul 2>nul
    if %errorlevel%==0 (
        set "PYTHON_CMD=python"
    ) else (
        echo [LOI] Khong tim thay Python. Vui long cai dat Python 3.10+ va chon "Add Python to PATH".
        pause
        exit /b 1
    )
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Dang tao moi truong ao .venv...
    %PYTHON_CMD% -m venv .venv
    if errorlevel 1 (
        echo [LOI] Khong the tao moi truong ao .venv.
        pause
        exit /b 1
    )
)

echo [2/3] Dang kiem tra va cai dat thu vien...
".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo [LOI] Cai dat thu vien that bai.
    pause
    exit /b 1
)

echo [3/3] Dang khoi chay Web App Streamlit...
echo Trinh duyet se mo tai: http://localhost:8501
".venv\Scripts\python.exe" -m streamlit run app.py

pause

