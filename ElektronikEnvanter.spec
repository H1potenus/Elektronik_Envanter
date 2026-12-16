# PyInstaller tanımı — derlemek için: build.bat (ya da: pyinstaller ElektronikEnvanter.spec)
# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_data_files

datas = collect_data_files("customtkinter") + [
    ("assets/icon.ico", "assets"),
    ("assets/icon.png", "assets"),
]

a = Analysis(
    ["elektronik_envanter.py"],
    pathex=[],
    datas=datas,
    hiddenimports=["darkdetect"],
    excludes=["numpy", "pandas", "matplotlib", "scipy", "pytest", "IPython"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="ElektronikEnvanter",
    icon="assets/icon.ico",
    version="version_info.txt",
    console=False,
    upx=False,
    debug=False,
    strip=False,
)
