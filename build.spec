# -*- mode: python ; coding: utf-8 -*-
# PyInstaller one-file spec for the portable signature tool.
# Build with:  pyinstaller build.spec   ->   dist/gwtools-signatures.exe

a = Analysis(
    ['src/launcher.py'],
    pathex=['src'],
    binaries=[],
    # Bundle the Jinja templates into the exe (extracted to _MEIPASS at runtime).
    datas=[('src/templates', 'templates')],
    hiddenimports=['google_auth_oauthlib'],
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
    name='gwtools-signatures',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    # console=True so the operator sees the local URL and any errors.
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
