# -*- mode: python ; coding: utf-8 -*-

# Spec dong goi Scan2CAD V20 ban Cloud Run cho may Thay
# Luu y: potrace.exe va configV20_*.json dat cung thu muc voi file EXE sau khi build.

block_cipher = None


a = Analysis(
    ['V20-scale-CloudRun-Thay.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[
        'cv2',
        'numpy',
        'ezdxf',
        'requests',
        'PIL',
        'PIL.Image',
        'cryptography',
        'cryptography.fernet',
        'tkinter',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='Scan2CAD_V20_CloudRun_Thay',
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
