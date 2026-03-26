# CSci846 Project 2 — Simplified Gnutella P2P System

A simplified implementation of a Gnutella-like peer-to-peer network in Python 3, featuring a Tkinter GUI and support for building standalone executables (Linux binary and Windows `.exe`).

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Project Structure](#project-structure)
3. [Configuration](#configuration)
4. [Running the System](#running-the-system)
   - [Option A: Python directly (no install)](#option-a-python-directly-no-install)
   - [Option B: pip install](#option-b-pip-install)
   - [Option C: Standalone executable](#option-c-standalone-executable)
5. [Building the Executable](#building-the-executable)
   - [Linux binary](#linux-binary)
   - [Windows exe](#windows-exe)
6. [GUI Interface](#gui-interface)
7. [Architecture Overview](#architecture-overview)
8. [Testing](#testing)
9. [Troubleshooting](#troubleshooting)

---

## Prerequisites

| Platform | Requirement |
|----------|-------------|
| Linux    | Python 3.7+, `tkinter` (usually pre-installed) |
| Windows  | Python 3.7+ from python.org (includes tkinter), or use the pre-built `.exe` |
| Both     | No external Python packages required for running |
| Build only | `pip install pyinstaller` (only needed to compile the executable) |

---

## Project Structure

```
p2p_file_sharing/
├── p2p_gnutella/           # Python package (source)
│   ├── __init__.py
│   ├── __main__.py         # Enables: python -m p2p_gnutella
│   ├── message.py          # Message class (PING/PONG/QUERY/QUERYHIT)
│   ├── network_handler.py  # TCP networking layer
│   ├── peer.py             # Core peer logic + CLI entry point
│   ├── ping_handler.py     # Network formation (PING/PONG)
│   ├── query_handler.py    # Distributed search (QUERY/QUERYHIT)
│   └── gui.py              # Tkinter GUI
├── config/                 # Peer configuration files
│   ├── peer1.conf          # Port 5001 — words: apple, banana, cloud
│   ├── peer2.conf          # Port 5002 — words: database, network, socket
│   ├── peer3.conf          # Port 5003 — words: gnutella, protocol, peer
│   └── search_client.conf  # Port 5000 — demo search node
├── report/                 # Design documentation
│   ├── report.md
│   └── flowchart_*.txt
├── pyproject.toml          # pip package config
├── p2p_peer.spec           # PyInstaller spec (Linux + Windows)
├── build.sh                # Linux build script
├── build.bat               # Windows build script
└── demo.sh                 # Automated demo (Linux/macOS)
```

---

## Configuration

Each peer reads a JSON config file:

```json
{
  "peer_id": "peer1",
  "host": "127.0.0.1",
  "port": 5001,
  "words": ["apple", "banana", "cloud"],
  "known_peers": [["127.0.0.1", 5002]]
}
```

| Field | Description |
|-------|-------------|
| `peer_id` | Unique name for this node |
| `host` | IP address to bind (use `127.0.0.1` for localhost) |
| `port` | TCP port to listen on |
| `words` | Keywords this peer owns and can respond to |
| `known_peers` | Bootstrap peers already running in the network |

---

## Running the System

### Option A: Python directly (no install)

Run from the project root directory (works on Linux and Windows):

```bash
# GUI mode (default) — opens the Tkinter window
python3 -m p2p_gnutella --config config/peer1.conf

# CLI / terminal mode
python3 -m p2p_gnutella --config config/peer1.conf --cli

# Daemon / background mode (no UI)
python3 -m p2p_gnutella --config config/peer1.conf --no-interactive

# Single search then exit
echo "gnutella" | python3 -m p2p_gnutella --config config/search_client.conf --search-mode
```

**Windows command prompt** (use `python` instead of `python3`):

```cmd
python -m p2p_gnutella --config config\peer1.conf
python -m p2p_gnutella --config config\peer1.conf --cli
```

### Option B: pip install

```bash
pip install .
# or editable install for development:
pip install -e .

# Then use the registered command:
p2p-peer --config config/peer1.conf
p2p-peer --config config/peer1.conf --cli
p2p-peer --config config/peer1.conf --no-interactive
```

### Option C: Standalone executable

After building (see [Building the Executable](#building-the-executable)):

**Linux:**
```bash
./dist/p2p_peer --config config/peer1.conf          # GUI
./dist/p2p_peer --config config/peer1.conf --cli    # terminal
./dist/p2p_peer --config config/peer1.conf --no-interactive
```

**Windows** (Command Prompt):
```cmd
dist\p2p_peer.exe --config config\peer1.conf
dist\p2p_peer.exe --config config\peer1.conf --cli
dist\p2p_peer.exe --config config\peer1.conf --no-interactive
```

**Windows** (double-click): Double-click `dist\p2p_peer.exe` — it will open a file dialog asking for a config file, then launch the GUI.

> **Note**: The config files must be accessible from wherever you run the executable. Keep the `config/` folder next to the executable, or pass an absolute path with `--config`.

---

## Building the Executable

PyInstaller bundles the Python interpreter and all source code into a single self-contained binary. The same `p2p_peer.spec` file is used on both platforms.

> **Important**: PyInstaller **cannot cross-compile**. A Linux binary must be built on Linux; a Windows `.exe` must be built on Windows. You cannot build a `.exe` from a Linux machine.

### Linux binary

```bash
# From the project root:
bash build.sh

# Output: dist/p2p_peer
./dist/p2p_peer --config config/peer1.conf
```

Or manually:

```bash
pip install pyinstaller
pyinstaller --clean p2p_peer.spec
```

### Windows exe

**Step 1** — Copy the project to a Windows machine (USB, zip, or git clone):

```cmd
git clone <repo-url>
cd p2p_file_sharing
```

Or copy the folder manually. You need at minimum:
```
p2p_file_sharing\
├── p2p_gnutella\
├── config\
├── p2p_peer.spec
└── build.bat
```

**Step 2** — Install Python 3.7+ from [python.org](https://www.python.org/downloads/) if not already installed. Make sure to check **"Add Python to PATH"** during installation.

**Step 3** — Open Command Prompt in the project folder and run:

```cmd
build.bat
```

Or manually:

```cmd
pip install pyinstaller
pyinstaller --clean p2p_peer.spec
```

**Step 4** — The executable is at `dist\p2p_peer.exe`:

```cmd
dist\p2p_peer.exe --config config\peer1.conf
```

**Step 5 (optional)** — To run all three peers at once on Windows, create a `run_demo.bat` file:

```bat
@echo off
start "Peer 1" dist\p2p_peer.exe --config config\peer1.conf
start "Peer 2" dist\p2p_peer.exe --config config\peer2.conf
start "Peer 3" dist\p2p_peer.exe --config config\peer3.conf
```

This opens three separate GUI windows, one per peer.

---

## GUI Interface

When launched in default mode, the application opens a Tkinter window:

```
+-----------------------------------------------+
|  P2P Gnutella  |  Node: peer1  |  127.0.0.1:5001  |  Words: apple, banana, cloud  |
+-----------------------------------------------+
|  Search: [________________________] [ Search ] |
+-----------------------------------------------+
|  Results                                       |
|  QUERYHIT: "gnutella" found at peer3 (...)     |  ← green
|  [NOT FOUND] No results found for "python"...  |  ← red
+-----------------------------------------------+
|  Neighbors: 127.0.0.1:5002  |  127.0.0.1:5003 |
+-----------------------------------------------+
|  [ Clear Results ]            Status: Ready   |
+-----------------------------------------------+
```

- Type a keyword in the search box and press **Enter** or click **Search**
- Results appear in real time (green = found, red = not found after 3s timeout)
- Neighbors panel refreshes every 3 seconds
- All network operations run in background threads — the window stays responsive

### Command-line flags

| Flag | Effect |
|------|--------|
| *(none)* | Launch GUI (default) |
| `--cli` | Force terminal CLI mode |
| `--no-interactive` | Daemon mode — no UI, stays running silently |
| `--search-mode` | Read keyword from stdin, search, print result, exit |

---

## Architecture Overview

### Message Types

| Type | Direction | Purpose |
|------|-----------|---------|
| PING | Flooded | Discover peers on the network |
| PONG | Direct (to sender) | Reply with own IP/port/peer_id |
| QUERY | Flooded | Search for a keyword (TTL-limited) |
| QUERYHIT | Direct (to origin) | Report a keyword match |

### Network Formation

1. Peer reads `known_peers` from config and pre-populates its neighbor list
2. Sends PING to all known_peers on startup
3. PING recipients reply with PONG and forward the PING to their own neighbors (preserving original sender address so distant peers can reply directly)
4. Periodic PING every 30 seconds refreshes the neighbor list
5. Maximum 3 simultaneous neighbors per peer

### Search Protocol

1. User types keyword → QUERY message created with `origin_ip:origin_port` embedded
2. QUERY floods to all neighbors with TTL=5 (decrements each hop, dropped at 0)
3. Each peer checks its local word list
4. On match: QUERYHIT sent directly back to `origin_ip:origin_port`
5. After **3 seconds** with no QUERYHIT: "No results found" message displayed
6. Message deduplication (UUID-based) prevents infinite loops in cyclic topologies

---

## Testing

### Automated demo (Linux)

```bash
bash demo.sh
```

Expected output: QUERYHIT responses for `gnutella`, `database`, and `apple`.

### Manual multi-peer test

Open 3 terminals (or Command Prompt windows on Windows):

**Terminal 1:**
```bash
python3 -m p2p_gnutella --config config/peer1.conf --cli
```

**Terminal 2:**
```bash
python3 -m p2p_gnutella --config config/peer2.conf --cli
```

**Terminal 3:**
```bash
python3 -m p2p_gnutella --config config/peer3.conf --cli
```

Wait ~2 seconds, then in Terminal 1:
```
> search gnutella       # should return QUERYHIT from peer3
> search python         # should return [NOT FOUND] after 3 seconds
> neighbors             # should show peer2 and peer3
> quit
```

### Syntax check

```bash
python3 -m py_compile p2p_gnutella/*.py
```

---

## Troubleshooting

**Port already in use:**
```bash
# Linux
pkill -f p2p_gnutella
fuser -k 5001/tcp 5002/tcp 5003/tcp

# Windows (find and kill by port)
netstat -ano | findstr :5001
taskkill /PID <pid> /F
```

**`tkinter` not found (Linux):**
```bash
sudo apt install python3-tk      # Debian/Ubuntu
sudo dnf install python3-tkinter # Fedora
```

**`tkinter` not found (Windows):**
Reinstall Python from [python.org](https://www.python.org/downloads/) and enable the `tcl/tk` optional feature during setup.

**PyInstaller build fails on Windows — `upx` warning:**
UPX is optional. Edit `p2p_peer.spec` and set `upx=False` if it causes errors.

**`.exe` opens and closes instantly:**
Run from Command Prompt so you can read the error message:
```cmd
dist\p2p_peer.exe --config config\peer1.conf --cli
```

**No QUERYHIT responses:**
- Run `neighbors` in CLI mode — if empty, network hasn't formed yet (wait 2–3s)
- Verify the keyword is in the target peer's `words` list in its `.conf` file
- Check that all peers are running and their ports are not blocked by a firewall

---

## License

Educational project for CSci846 — Computer Networks
