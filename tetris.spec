# -*- mode: python ; coding: utf-8 -*-
# tetris.spec — конфигурация PyInstaller для сборки в один .exe

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('assets/bg.png', 'assets'),
        ('assets/sounds', 'assets/sounds'),
        ('assets/images', 'assets/images'),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='Tetris_AcademyCity',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,          # без чёрного окна консоли
    icon=None,              # можешь добавить .ico: icon='assets/icon.ico'
)
