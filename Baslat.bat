@echo off
rem Kaynak koddan calistirma (exe kullanmiyorsan)
cd /d "%~dp0"
set PY=python
if exist "C:\python_314\python.exe" set PY=C:\python_314\python.exe
"%PY%" -m pip install -q -r requirements.txt
"%PY%" elektronik_envanter.py
if errorlevel 1 pause
