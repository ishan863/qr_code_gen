@echo off
echo Starting QR Code Generator Pro...
echo.
echo Opening in your default browser...
echo Press Ctrl+C to stop the application
echo.

cd /d "%~dp0"
python -m streamlit run app_new.py --server.port 8502 --server.headless false

pause