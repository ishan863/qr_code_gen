@echo off
echo Starting QR Code Generator Pro...
echo.
echo Opening web browser at http://localhost:8501
echo Press Ctrl+C to stop the application
echo.
cd /d "%~dp0"
"C:/Users/R A J A/AppData/Local/Programs/Python/Python311/python.exe" -m streamlit run app.py --server.port 8501 --server.address localhost
pause