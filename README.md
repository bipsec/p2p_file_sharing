# CSci846 Project 2 - Simplified Gnutella P2P System

A simplified implementation of a Gnutella-like peer-to-peer file sharing system in Python 3.

## Prerequisites

- Python 3.7 or higher
- Linux operating system
- No external Python dependencies required (uses only standard library)

## Project Structure

```
p2p_file_sharing/
├── src/                      # Python source modules
│   ├── message.py           # Message class (PING/PONG/QUERY/QUERYHIT)
│   ├── network_handler.py   # TCP networking layer
│   ├── peer.py              # Core peer logic and CLI
│   ├── ping_handler.py      # Network formation handler
│   └── query_handler.py     # Search handler
├── config/                   # Peer configuration files
│   ├── peer1.conf           # Peer 1 config (port 5001)
│   ├── peer2.conf           # Peer 2 config (port 5002)
│   └── peer3.conf           # Peer 3 config (port 5003)
├── report/                   # Design documentation
│   ├── flowchart_*.txt      # ASCII flowcharts
│   └── report.md            # Design report
├── demo.sh                   # Automated demo script
└── README.md                 # This file
```

## Configuration

Each peer is configured using a JSON file with the following format:

```json
{
  "peer_id": "peer1",
  "host": "127.0.0.1",
  "port": 5001,
  "words": ["apple", "banana", "cloud"],
  "known_peers": [["127.0.0.1", 5002]]
}
```

- **peer_id**: Unique identifier for the peer
- **host**: IP address to bind to
- **port**: TCP port to listen on
- **words**: List of keywords this peer can respond to
- **known_peers**: List of [host, port] pairs to connect to on startup

## Running the System

### Automated Demo

The easiest way to test the system is to run the automated demo:

```bash
chmod +x demo.sh
./demo.sh
```

This script:
1. Launches 3 peers in the background
2. Waits for network formation
3. Performs keyword searches from peer1
4. Displays all peer logs
5. Cleans up processes

### Manual Mode (Interactive)

To run a single peer in interactive mode:

```bash
python3 src/peer.py --config config/peer1.conf
```

Once started, you can use these commands:
- `search <keyword>` - Search for a keyword across the network
- `neighbors` - Display current neighbor connections
- `quit` - Exit the peer

Example session:
```
[peer1] Listening on 127.0.0.1:5001
[peer1] Words: ['apple', 'banana', 'cloud']
Commands: search <keyword> | neighbors | quit
> neighbors
[('127.0.0.1', 5002)]
> search gnutella
[peer1] Searching for: gnutella
[peer1] *** QUERYHIT: "gnutella" found at peer3 (127.0.0.1:5003) ***
> quit
```

### Background Mode (Non-interactive)

To run a peer in the background without the interactive prompt:

```bash
python3 src/peer.py --config config/peer1.conf --no-interactive
```

This mode keeps the peer running silently, useful for automated deployments.

### Search Mode

To perform a single search and exit:

```bash
echo "gnutella" | python3 src/peer.py --config config/peer1.conf --search-mode
```

## Architecture Overview

### Message Types

The system implements four message types from the Gnutella protocol:

1. **PING** - Discover peers on the network
2. **PONG** - Response to PING with peer information
3. **QUERY** - Search for keywords across the network
4. **QUERYHIT** - Response indicating a keyword match

Each message contains:
- `msg_id`: Unique UUID for deduplication
- `msg_type`: One of the four types above
- `ttl`: Time-to-live (decrements with each hop)
- `hops`: Number of hops from origin
- `payload`: Message-specific data

### Network Formation

1. On startup, each peer sends PING messages to known_peers
2. Recipients reply with PONG messages containing their info
3. PINGs are flooded to neighbors (with TTL decrement)
4. Each peer maintains up to 3 neighbors (MAX_NEIGHBORS)
5. Periodic PINGs every 30 seconds maintain the network

### Search Protocol

1. User initiates search with a keyword
2. Peer creates QUERY message with origin_ip/origin_port
3. QUERY is flooded to all neighbors (TTL-based)
4. Each peer checks local word list
5. On match, QUERYHIT sent directly back to origin
6. Origin peer displays all hits received

### Key Parameters

```python
MAX_NEIGHBORS = 3      # Maximum neighbor connections
DEFAULT_TTL = 5        # Default time-to-live
PING_INTERVAL = 30     # Seconds between PINGs
BUFFER_SIZE = 4096     # TCP buffer size
```

## Testing

### Syntax Validation

```bash
python3 -m py_compile src/*.py
```

### Single Peer Test

```bash
timeout 3 python3 src/peer.py --config config/peer2.conf --no-interactive
```

Expected output:
```
[peer2] Listening on 127.0.0.1:5002
[peer2] Words: ['database', 'network', 'socket']
```

### Multi-Peer Test

Open 3 terminals and run:

**Terminal 1:**
```bash
python3 src/peer.py --config config/peer1.conf
```

**Terminal 2:**
```bash
python3 src/peer.py --config config/peer2.conf
```

**Terminal 3:**
```bash
python3 src/peer.py --config config/peer3.conf
```

Wait 5 seconds for network formation, then in Terminal 1:
```
> search gnutella
```

You should see QUERYHIT responses from peer3.

## Implementation Notes

- **Thread Safety**: All shared state (neighbors, seen_messages) is protected by locks
- **Message Deduplication**: UUID-based msg_id prevents infinite loops
- **Direct Routing**: QUERYHIT messages route directly to origin using embedded IP/port
- **Daemon Threads**: All background threads are daemons for clean shutdown
- **No External Dependencies**: Uses only Python standard library

## Troubleshooting

**Port already in use:**
- Kill existing processes: `pkill -f peer.py`
- Change port numbers in config files

**No QUERYHIT responses:**
- Verify network formation with `neighbors` command
- Check that keyword exists in target peer's word list
- Ensure TTL is sufficient (default 5)

**Connection errors:**
- Verify known_peers addresses are correct
- Ensure target peers are running
- Check firewall settings

## License

Educational project for CSci846 - Computer Networks
