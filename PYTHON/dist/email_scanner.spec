# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['email_scanner.py'],
    pathex=['D:\\PYTHON'],
    binaries=[],
    datas=[('1.xlsx', '.')],
    hiddenimports=[
        'scipy._lib._util',
        'scipy._lib.six',
        'scipy.linalg.cython_blas',
        'scipy.linalg.cython_lapack',
        'sklearn.utils._cython_blas',
        'sklearn.utils._cython_lapack',
        'scipy.stats._distn_infrastructure'
    ],
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='email_scanner',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
