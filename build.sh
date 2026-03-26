#!/bin/bash
# Build script for Linux — produces dist/p2p_peer
set -e

echo "=== P2P Gnutella — Linux Build ==="
cd "$(dirname "$0")"

echo "Installing PyInstaller..."
pip install pyinstaller --quiet

echo "Building standalone binary..."
pyinstaller --clean p2p_peer.spec

echo ""
echo "=== Build complete ==="
echo "Binary: dist/p2p_peer"
echo ""
echo "Usage:"
echo "  ./dist/p2p_peer --config config/peer1.conf"
echo "  ./dist/p2p_peer --config config/peer1.conf --cli"
echo "  ./dist/p2p_peer --config config/peer1.conf --no-interactive"
