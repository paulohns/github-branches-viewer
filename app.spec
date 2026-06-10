# -*- mode: python ; coding: utf-8 -*-
import os
from PyInstaller.building.build_main import Analysis, PYZ, EXE

block_cipher = None
project_root = os.path.abspath(os.getcwd())

datas = []
for root, _, files in os.walk(os.path.join(project_root, 'templates')):
    for filename in files:
        source = os.path.join(root, filename)
        target = os.path.join('templates', os.path.relpath(root, os.path.join(project_root, 'templates')))
        datas.append((source, target))

# Uncomment the following line to bundle a local .env file too.
# datas.append((os.path.join(project_root, '.env'), '.'))

a = Analysis(
    ['app.py'],
    pathex=[project_root],
    binaries=[],
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    name='app',
    debug=False,
    strip=False,
    upx=True,
    console=True,
)
