# -*- mode: python ; coding: utf-8 -*-
# macOS .app build with config.json + oauth_client.json baked in.
# Those two files are written by the CI job from repo secrets before this runs,
# so they never live in the repo. Produces dist/"Signature Manager.app".

a = Analysis(
    ['src/launcher.py'],
    pathex=['src'],
    binaries=[],
    datas=[
        ('src/templates', 'templates'),
        ('config.json', '.'),         # baked-in tenant config (from CI secret)
        ('oauth_client.json', '.'),   # baked-in OAuth client (from CI secret)
    ],
    hiddenimports=['google_auth_oauthlib'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

# onedir, not onefile: PyInstaller 7 refuses a one-file .app (a bundle is a folder anyway)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='gwtools-signatures',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,            # windowed: no Terminal window for the end user
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name='gwtools-signatures',
)

app = BUNDLE(
    coll,
    name='Signature Manager.app',
    icon=None,
    bundle_identifier='au.com.jnjconcretecutting.signaturemanager',
    info_plist={
        'CFBundleName': 'Signature Manager',
        'CFBundleDisplayName': 'Signature Manager',
        'NSHighResolutionCapable': True,
    },
)
