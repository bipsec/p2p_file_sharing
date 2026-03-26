@echo off
REM Build script for Windows — produces dist\p2p_peer.exe
REM Run this on a Windows machine to create the .exe
REM PyInstaller cannot cross-compile (Linux cannot build Windows .exe)

echo === P2P Gnutella — Windows Build ===
cd /d "%~dp0"

echo Installing PyInstaller...
pip install pyinstaller --quiet

echo Building standalone executable...
pyinstaller --clean p2p_peer.spec

echo.
echo === Build complete ===
echo Executable: dist\p2p_peer.exe
echo.
echo Usage:
echo   dist\p2p_peer.exe --config config\peer1.conf
echo   dist\p2p_peer.exe --config config\peer1.conf --cli
echo   dist\p2p_peer.exe --config config\peer1.conf --no-interactive
pause
