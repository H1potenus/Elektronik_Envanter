@echo off
rem Elektronik Envanter - tek dosya .exe derleme
cd /d "%~dp0"
set PY=python
if exist "C:\python_314\python.exe" set PY=C:\python_314\python.exe
"%PY%" -m pip install -r requirements.txt pyinstaller
"%PY%" tools\ikon_olustur.py
"%PY%" -m PyInstaller --noconfirm --clean ElektronikEnvanter.spec
echo.
echo Hazir: dist\ElektronikEnvanter.exe
pause
