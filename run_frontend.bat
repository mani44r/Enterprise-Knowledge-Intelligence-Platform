@echo off
echo Starting Company Brain Frontend...
cd /d "%~dp0"
set PYTHONPATH=%CD%
.venv\Scripts\streamlit run frontend/app.py
