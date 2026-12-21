@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Preparando la app en este PC, solo la primera vez...
  python -m venv .venv
)
.venv\Scripts\python.exe -c "import streamlit" 2>nul || .venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py
pause
