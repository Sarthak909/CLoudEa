# -*- mode: python ; coding: utf-8 -*-
import sys
import os
from pathlib import Path
import ctypes.util

block_cipher = None

# Locate ffi.dll that _ctypes.pyd depends on at runtime.
# On Anaconda/conda this lives in Library\bin; we bundle it explicitly
# so the frozen exe works on machines without Anaconda installed.
_ffi_dll = ctypes.util.find_library('ffi')
_extra_binaries = [(_ffi_dll, '.')] if _ffi_dll else []

a = Analysis(
    ['main.py'],
    pathex=[str(Path('.').resolve())],
    binaries=_extra_binaries,
    datas=[
        ('config.py', '.'),
        ('database.py', '.'),
        ('models', 'models'),
        ('schemas', 'schemas'),
        ('routers', 'routers'),
        ('services', 'services'),
        ('utils', 'utils'),
    ],
    hiddenimports=[
        # ctypes / ffi — must be explicit on Python 3.13 + Anaconda
        'ctypes',
        '_ctypes',
        'ctypes.util',
        'ctypes._endian',
        # uvicorn internals
        'uvicorn.logging',
        'uvicorn.loops',
        'uvicorn.loops.auto',
        'uvicorn.protocols',
        'uvicorn.protocols.http',
        'uvicorn.protocols.http.auto',
        'uvicorn.protocols.websockets',
        'uvicorn.protocols.websockets.auto',
        'uvicorn.lifespan',
        'uvicorn.lifespan.on',
        # app dependencies
        'fastapi',
        'pydantic',
        'pydantic_settings',
        'sqlalchemy',
        'aiosqlite',
        'httpx',
        'apscheduler',
        'email.mime.text',
        'email.mime.multipart',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='backend',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,  # must be True when running as sidecar — no stdout causes uvicorn to crash
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
