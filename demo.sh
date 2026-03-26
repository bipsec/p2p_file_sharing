#!/bin/bash
set -e

echo "=== Gnutella P2P Demo ==="
cd "$(dirname "$0")"

# Launch peers in background, redirect output to logs
# Start all peers first to ensure servers are listening
echo "Starting peer1..."
python3 -u -m p2p_gnutella --config config/peer1.conf --no-interactive > /tmp/peer1.log 2>&1 &
P1=$!

echo "Starting peer2..."
python3 -u -m p2p_gnutella --config config/peer2.conf --no-interactive > /tmp/peer2.log 2>&1 &
P2=$!

echo "Starting peer3..."
python3 -u -m p2p_gnutella --config config/peer3.conf --no-interactive > /tmp/peer3.log 2>&1 &
P3=$!

echo "Peers started (PIDs: P1=$P1, P2=$P2, P3=$P3)"
echo "Waiting for network formation..."
sleep 3

echo ""
echo "=== Test 1: Searching for 'gnutella' from search client ==="
echo "gnutella" | python3 -m p2p_gnutella --config config/search_client.conf --search-mode

echo ""
echo "=== Test 2: Searching for 'database' from search client ==="
echo "database" | python3 -m p2p_gnutella --config config/search_client.conf --search-mode

echo ""
echo "=== Test 3: Searching for 'apple' from search client ==="
echo "apple" | python3 -m p2p_gnutella --config config/search_client.conf --search-mode

echo ""
echo "=== Peer Logs ==="
echo "--- Peer1 Log ---"
cat /tmp/peer1.log
echo ""
echo "--- Peer2 Log ---"
cat /tmp/peer2.log
echo ""
echo "--- Peer3 Log ---"
cat /tmp/peer3.log

echo ""
echo "Cleaning up..."
kill $P1 $P2 $P3 2>/dev/null || true
rm -f /tmp/peer1.log /tmp/peer2.log /tmp/peer3.log

echo "=== Demo complete ==="
