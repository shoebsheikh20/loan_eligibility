@echo off
echo ===================================================
echo   Loan Eligibility Checker - Setup and Run Script
echo ===================================================

if not exist venv (
    echo.
    echo [1/3] Creating virtual environment...
    python -m venv venv
) else (
    echo.
    echo [1/3] Virtual environment found.
)

echo.
echo [2/3] Activating virtual environment...
call venv\Scripts\activate.bat

echo.
echo [3/3] Installing/verifying dependencies...
pip install -r requirements.txt -q

echo.
echo Starting the application...
echo Press CTRL+C to stop the server.
echo.
python app.py
pause
