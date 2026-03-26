# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec file for p2p_peer
# Build on Linux:   pyinstaller --clean p2p_peer.spec  -> dist/p2p_peer
# Build on Windows: pyinstaller --clean p2p_peer.spec  -> dist/p2p_peer.exe
#
# NOTE: PyInstaller does NOT cross-compile.
#   To get a Windows .exe, copy the project to a Windows machine and run:
#     pip install pyinstaller && pyinstaller --clean p2p_peer.spec

block_cipher = None

a = Analysis(
    ['p2p_gnutella/__main__.py'],
    pathex=['.'],
    binaries=[],
    datas=[('config', 'config')],
    hiddenimports=[
        'p2p_gnutella.message',
        'p2p_gnutella.network_handler',
        'p2p_gnutella.ping_handler',
        'p2p_gnutella.query_handler',
        'p2p_gnutella.peer',
        'p2p_gnutella.gui',
        'tkinter',
        'tkinter.scrolledtext',
    ],
    hookspath=[],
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
    name='p2p_peer',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    # console=True  keeps the terminal window visible (useful for debugging)
    # console=False hides the terminal on Windows (pure GUI mode)
    console=True,
    icon=None,
)
