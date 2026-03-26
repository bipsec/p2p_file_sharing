# CSci846 Project 2 Report — Simplified Gnutella P2P System

**Course**: CSci846 — Computer Networks
**Date**: March 2026

---

## 1. Design Description

### Architecture Overview

The system implements a simplified Gnutella-like peer-to-peer network where each peer operates as an autonomous node. Each peer runs:

- **TCP server** via NetworkHandler that accepts incoming connections
- **Tkinter GUI** for user interaction (or CLI/daemon modes via command-line flags)
- **Background threads** for periodic PING broadcasts and connection handling
- **Thread-safe state management** with locks protecting shared data structures

The architecture follows a decentralized flooding model with no central coordination or routing tables. All peers are equal participants in the network.

### Message Types

The system implements four message types from the Gnutella protocol:

**1. PING** - Network topology discovery
- Purpose: Discover peers on the network
- Behavior: Flooded to neighbors with TTL decrement
- Response: Triggers PONG reply from recipients

**2. PONG** - Topology discovery response
- Purpose: Announce peer existence and connection details
- Payload: `{ip, port, peer_id}`
- Routing: Sent directly back to PING sender (not flooded)

**3. QUERY** - Distributed keyword search
- Purpose: Search for keywords across the network
- Payload: `{keyword, origin_ip, origin_port}`
- Behavior: Flooded to all neighbors with TTL decrement

**4. QUERYHIT** - Search result response
- Purpose: Indicate a keyword match
- Payload: `{keyword, ip, port, peer_id}`
- Routing: Sent directly to origin peer (not flooded)

**Common Message Fields**:
- `msg_id`: Unique UUID for deduplication
- `msg_type`: One of the four types above
- `ttl`: Time-to-live, decrements with each hop (default: 5)
- `hops`: Number of hops from origin, increments with each hop
- `payload`: Dictionary containing message-specific data

### Network Formation Protocol

The network formation process follows these steps:

1. **Startup**: Peer loads configuration including `known_peers` list
2. **Initial PING**: Peer sends PING messages to all known_peers
3. **PONG Reply**: Recipients respond with PONG containing their IP/port/ID
4. **Neighbor Addition**: Peer extracts connection info from PONG payload and adds to neighbors dictionary (maximum 3 neighbors enforced)
5. **PING Forwarding**: PINGs with TTL > 0 are forwarded to existing neighbors
6. **Periodic Refresh**: Every 30 seconds, peers broadcast PINGs to maintain connectivity

**Key Parameters**:
- `MAX_NEIGHBORS = 3`: Maximum simultaneous connections per peer
- `DEFAULT_TTL = 5`: Initial time-to-live for all messages
- `PING_INTERVAL = 30`: Seconds between periodic PING broadcasts

### Search Protocol

The distributed search mechanism operates as follows:

**Search Initiation**:
1. User types a keyword in the GUI search bar (or `search <keyword>` in CLI mode)
2. Peer creates QUERY message with:
   - `keyword`: search term
   - `origin_ip`: originating peer's IP address
   - `origin_port`: originating peer's port
   - `TTL = 5`: allows search to propagate 5 hops

**Query Processing**:
1. Each peer receiving a QUERY checks local `word_list`
2. If keyword matches: create QUERYHIT and send directly to `origin_ip:origin_port`
3. If TTL > 0: decrement TTL, increment hops, forward to all neighbors
4. If TTL expired: drop message (prevents infinite propagation)

**Result Delivery**:
1. QUERYHIT messages route directly to origin using embedded coordinates
2. Origin peer receives all hits and displays them in the GUI results panel
3. No reverse-path routing required (origin info travels in QUERY payload)

### Deduplication Strategy

To prevent infinite message loops in cyclic network topologies, the system implements UUID-based deduplication:

- **seen_messages**: Set storing msg_id (UUID) of all processed messages
- **Check on arrival**: Before processing any message, check if `msg_id in seen_messages`
- **Drop duplicates**: If seen before, silently discard message
- **Add to set**: If new, add to seen_messages and process normally

This mechanism is critical for correctness in unstructured P2P networks where:
- Messages are flooded without path tracking
- Network topology may contain cycles
- Same message can arrive via multiple paths

### Threading Model

The system uses Python's threading module with daemon threads for background operations:

**NetworkHandler Threads**:
- Main accept loop: Daemon thread running `_accept_loop()` accepting incoming connections
- Connection handlers: One daemon thread per connection running `_handle_conn()`
- All threads automatically terminate when main program exits

**Peer Background Threads**:
- Periodic PING thread: Daemon thread sleeping 30s between PING broadcasts
- No explicit thread cleanup required (daemon threads exit automatically)

**Thread Safety**:
- `_neighbors_lock`: Protects `neighbors` dictionary from concurrent modification
- `_seen_lock`: Protects `seen_messages` set from race conditions
- All access to shared state guarded by appropriate lock acquisition

**GUI Thread Integration**:
- Tkinter's `mainloop()` runs in the main thread
- Network threads put QUERYHIT results into a `queue.Queue`
- GUI polls the queue every 200ms via `root.after()` — a thread-safe pattern for updating Tkinter widgets from background threads

**Callback Architecture**:
- NetworkHandler calls `on_message(addr, msg)` callback for each received message
- Callback executes in connection handler thread (not main thread)
- Lock acquisition in callback prevents data races

---

## 2. Flowchart Diagrams

### Diagram 1: Peer Startup Sequence

This diagram illustrates the initialization process when a peer starts:

```
+---------------------------+
|          START            |
+---------------------------+
            |
            v
+---------------------------+
|   Load config (.conf)     |
|   peer_id, host, port,    |
|   words, known_peers      |
+---------------------------+
            |
            v
+---------------------------+
|  Initialize seen_messages |
|  neighbors dict, locks    |
|  result_queue             |
+---------------------------+
            |
            v
+---------------------------+
|  Start NetworkHandler     |
|  (TCP server thread)      |
+---------------------------+
            |
            v
+---------------------------+
|  Send PING to known_peers |
+---------------------------+
            |
            v
+---------------------------+
|  Start periodic PING      |
|  timer (every 30s)        |
+---------------------------+
            |
            v
+---------------------------+
|  Launch Tkinter GUI       |
|  (or CLI / daemon mode)   |
+---------------------------+
```

### Diagram 2: Message Routing Main Loop

This diagram shows the core message processing logic with deduplication:

```
+-----------------------------+
|   Receive incoming message  |
+-----------------------------+
              |
              v
+-----------------------------+
|  msg_id in seen_messages?   |
+-----------------------------+
       |              |
      YES             NO
       |              |
       v              v
   [DROP]    +-------------------+
             | Add to seen_msgs  |
             +-------------------+
                      |
              +-------+-------+
              |               |
           PING/PONG      QUERY/QUERYHIT
              |               |
              v               v
      PingHandler       QueryHandler
      .handle()         .handle()
```

### Diagram 3: PING/PONG Network Formation Flow

This diagram details the topology discovery protocol:

```
HANDLE PING:
+-------------------------------+
|   Receive PING message        |
+-------------------------------+
              |
              v
+-------------------------------+
|  Build PONG with own IP:port  |
|  Send PONG back to sender     |
+-------------------------------+
              |
              v
+-------------------------------+
|        TTL > 0 ?              |
+-------------------------------+
       |              |
      YES              NO
       |              |
       v           [DROP]
+----------------+
| Decrement TTL  |
| Increment hops |
+----------------+
       |
       v
+-------------------------------+
| Forward PING to all neighbors |
| (except original sender)      |
+-------------------------------+

HANDLE PONG:
+-------------------------------+
|   Receive PONG message        |
+-------------------------------+
              |
              v
+-------------------------------+
|  Extract IP, port, peer_id    |
+-------------------------------+
              |
              v
+-------------------------------+
| len(neighbors) < MAX (3)?     |
+-------------------------------+
       |              |
      YES              NO
       |              |
       v           [SKIP ADD]
+----------------+
| Add to         |
| neighbors dict |
+----------------+
```

### Diagram 4: QUERY/QUERYHIT Search Flow

This diagram illustrates the distributed search mechanism:

```
SEARCH (user initiates):
+-------------------------------+
|  User enters: search <kw>     |
|  (GUI search bar or CLI)      |
+-------------------------------+
              |
              v
+-------------------------------+
|  Build QUERY message with:    |
|  keyword, origin_ip/port, TTL |
+-------------------------------+
              |
              v
+-------------------------------+
|  Send to all known neighbors  |
+-------------------------------+

HANDLE QUERY (received):
+-------------------------------+
|   Receive QUERY message       |
+-------------------------------+
              |
              v
+-------------------------------+
|  keyword in local word_list?  |
+-------------------------------+
       |              |
      YES              NO
       |              |
       v              |
+------------------+  |
| Build QUERYHIT   |  |
| Send to origin   |  |
+------------------+  |
       |              |
       +------+-------+
              |
              v
+-------------------------------+
|        TTL > 0 ?              |
+-------------------------------+
       |              |
      YES              NO
       |              |
       v           [DROP]
+-------------------------------+
| Decrement TTL, increment hops |
| Forward QUERY to all neighbors|
+-------------------------------+

HANDLE QUERYHIT (received):
+-------------------------------+
|  Receive QUERYHIT message     |
+-------------------------------+
              |
              v
+-------------------------------+
|  Print result + put in queue  |
|  GUI polls queue & displays   |
+-------------------------------+
```

---

## 3. Challenges, Lessons, and Observations

### Challenge 1: Infinite Message Loops

**Problem**: In an unstructured P2P overlay with cyclic topology, messages can loop indefinitely. For example, if peer A sends to B, B forwards to C, and C forwards back to A, the message cycles forever, causing network flooding and resource exhaustion.

**Solution**: The `seen_messages` set keyed on `msg_id` (UUID) ensures each message is processed at most once per peer. When a message arrives, we first check `if msg_id in seen_messages`. If true, drop immediately. This breaks the loop because the peer refuses to reprocess the same message.

**Lesson**: Message deduplication is the single most critical correctness mechanism in unstructured P2P systems. Without it, even simple topologies (triangle of 3 peers) would cause infinite message storms.

### Challenge 2: Thread Safety

**Problem**: Multiple threads concurrently access shared data structures:
- NetworkHandler spawns one thread per connection, all calling `_on_message()`
- `_on_message()` reads/writes `seen_messages` set and calls handlers that read/write `neighbors` dict
- Race conditions can corrupt data structures (e.g., simultaneous neighbor additions exceeding MAX_NEIGHBORS)

**Solution**: Python's `threading.Lock()` guards all accesses to shared state:
- `_seen_lock` protects `seen_messages` set (checked and modified in `_on_message()`)
- `_neighbors_lock` protects `neighbors` dict (read in `get_neighbors()`, modified in `add_neighbor()`)

**Observation**: Lock granularity is a tradeoff. Fine-grained locking (separate lock per data structure) maximizes concurrency but increases complexity. Coarse-grained locking (single global lock) simplifies design but serializes all operations. Our approach uses separate locks for logically independent structures.

**Lesson**: In concurrent systems, identify all shared mutable state and explicitly protect it. Python's GIL does NOT prevent race conditions in data structure operations.

### Challenge 3: QueryHit Routing Without Source Routing

**Problem**: In structured P2P systems (Chord, Kademlia), routing tables enable reverse-path forwarding. Gnutella has no routing tables. How do QUERYHIT messages return to the origin peer without knowing the path the QUERY took?

**Solution**: The QUERY message embeds `origin_ip` and `origin_port` in its payload. When a peer matches the keyword, it sends QUERYHIT directly to the origin coordinates, bypassing the query path entirely.

**Tradeoff**:
- **Pro**: Simpler than maintaining per-message routing state
- **Pro**: QUERYHIT messages take the shortest path back (direct connection)
- **Con**: Reveals query originator's identity (privacy concern in real deployments)
- **Con**: Requires origin peer to be directly reachable (no NAT traversal)

**Lesson**: Direct routing using embedded coordinates is elegant but exposes network topology information that structured overlays can hide.

### Challenge 4: TTL Tuning

**Problem**: TTL controls query propagation distance. Too low means poor network coverage (queries don't reach distant peers). Too high means excessive flooding (queries propagate through entire network unnecessarily).

**Solution**: We use TTL=5, the Gnutella standard. This allows queries to reach peers up to 5 hops away, sufficient for small-to-medium networks while limiting flooding.

**Observation**: In a fully connected network of N peers, a TTL=1 query reaches N-1 peers. In a tree topology with branching factor B, TTL=T reaches O(B^T) peers. Network structure significantly affects TTL effectiveness.

**Lesson**: Pure flooding doesn't scale. Gnutella's success was limited to small networks (thousands of peers). Modern P2P systems use structured overlays (Chord, Kademlia) with O(log N) routing complexity.

### Challenge 5: GUI Thread Safety (Tkinter)

**Problem**: Tkinter is not thread-safe — widget methods (insert, configure) must be called from the main thread. However, QUERYHIT messages arrive on background network threads, which must update the results display.

**Solution**: Use `queue.Queue` as a thread-safe bridge. Network threads put result strings into `peer.result_queue`. The GUI polls this queue every 200ms using `root.after(200, _poll_results)`, which runs in the main Tkinter thread and safely calls widget methods.

**Lesson**: Never update Tkinter widgets from background threads. Use `queue.Queue` + `root.after()` polling as the standard pattern for thread-to-GUI communication.

### Additional Lessons Learned

**Lesson 1: Daemon Threads Enable Clean Shutdown**
- All background threads use `daemon=True` flag
- When main thread exits (user closes GUI or Ctrl+C), daemon threads terminate automatically
- No explicit thread cleanup or join() calls required

**Lesson 2: JSON Serialization vs Binary Protocols**
- JSON is human-readable and easy to debug (can inspect messages in logs)
- JSON is inefficient: message size ~3x larger than binary encoding
- For production P2P systems, binary protocols (Protocol Buffers, MessagePack) reduce bandwidth

**Lesson 3: TCP vs UDP for P2P**
- We use TCP for reliable, ordered delivery
- Gnutella uses TCP for QUERY/QUERYHIT to ensure result delivery
- UDP would reduce overhead but require application-layer reliability mechanisms

**Lesson 4: Scalability Limitations**
- Unstructured flooding is O(N) message complexity per query
- Structured overlays (DHT) achieve O(log N) with routing tables
- Gnutella's flooding worked for early P2P (2000-2002) but doesn't scale to millions of peers
- Modern systems (BitTorrent DHT, IPFS) use Kademlia or similar structured protocols

---

## 4. Pseudocode

### 4.1 Peer Initialization and Main Loop

```python
class Peer:
    def __init__(config_path):
        # Load configuration from JSON file
        cfg = load_json(config_path)
        peer_id = cfg['peer_id']
        host = cfg['host']
        port = cfg['port']
        word_list = cfg['words']
        known_peers = cfg['known_peers']

        # Initialize state
        neighbors = {}              # {(host, port): peer_id}
        seen_messages = set()       # Set of msg_id (UUID)
        result_queue = Queue()      # Thread-safe queue for GUI results
        neighbors_lock = Lock()
        seen_lock = Lock()

        # Create handlers
        net = NetworkHandler(host, port, on_message_callback)
        ping_h = PingHandler(self)
        query_h = QueryHandler(self)

    def start():
        print(f"[{peer_id}] Listening on {host}:{port}")
        print(f"[{peer_id}] Words: {word_list}")

        # Send initial PING to known peers
        ping_h.send_ping_to_known()

        # Start periodic PING thread (every 30 seconds)
        spawn_daemon_thread(ping_loop)

    def on_message(addr, msg):
        # Deduplication check
        with seen_lock:
            if msg.msg_id in seen_messages:
                return  # Drop duplicate
            seen_messages.add(msg.msg_id)

        # Route to appropriate handler
        if msg.msg_type == PING:
            ping_h.handle_ping(addr, msg)
        elif msg.msg_type == PONG:
            ping_h.handle_pong(addr, msg)
        elif msg.msg_type == QUERY:
            query_h.handle_query(addr, msg)
        elif msg.msg_type == QUERYHIT:
            query_h.handle_queryhit(addr, msg)

    def add_neighbor(host, port, peer_id):
        with neighbors_lock:
            if len(neighbors) < MAX_NEIGHBORS:
                neighbors[(host, port)] = peer_id

    def get_neighbors():
        with neighbors_lock:
            return list(neighbors.keys())
```

### 4.2 NetworkHandler (TCP Server)

```python
class NetworkHandler:
    def __init__(host, port, on_message_callback):
        on_message = on_message_callback

        # Create and bind TCP socket
        server = socket(AF_INET, SOCK_STREAM)
        server.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)
        server.bind((host, port))
        server.listen(20)

        # Start accept loop in background thread
        spawn_daemon_thread(accept_loop)

    def accept_loop():
        while True:
            conn, addr = server.accept()
            spawn_daemon_thread(handle_conn, args=(conn, addr))

    def handle_conn(conn, addr):
        try:
            data = b''
            while True:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                data += chunk
                if data.endswith(b'\n'):
                    break

            if data:
                msg = Message.from_json(data.decode().strip())
                on_message(addr, msg)
        except Exception as e:
            print(f"[NET ERROR] {e}")
        finally:
            conn.close()

    def send_message(host, port, message):
        try:
            s = socket(AF_INET, SOCK_STREAM)
            s.settimeout(3)
            s.connect((host, port))
            s.sendall((message.to_json() + '\n').encode())
            s.close()
        except Exception as e:
            print(f"[SEND ERROR] -> {host}:{port} {e}")
```

### 4.3 handle_ping()

```python
def handle_ping(addr, msg):
    # Build PONG reply with own information
    pong = Message(PONG, ttl=5, payload={
        'ip': peer.host,
        'port': peer.port,
        'peer_id': peer.peer_id
    })

    # Send PONG back to sender
    sender_ip = msg.payload.get('sender_ip', addr[0])
    sender_port = msg.payload.get('sender_port')
    if sender_port:
        peer.send(sender_ip, sender_port, pong)

    # Forward PING if not expired
    if not msg.is_expired():
        msg.decrement_ttl()

        # Embed own coordinates as sender for forwarded PING
        msg.payload['sender_ip'] = peer.host
        msg.payload['sender_port'] = peer.port

        # Forward to all neighbors except original sender
        for (h, p) in peer.get_neighbors():
            if (h, p) != (sender_ip, sender_port):
                peer.send(h, p, msg)
```

### 4.4 handle_pong()

```python
def handle_pong(addr, msg):
    # Extract peer information from PONG payload
    ip = msg.payload.get('ip', addr[0])
    port = msg.payload.get('port')
    peer_id = msg.payload.get('peer_id')

    # Add to neighbors if we have capacity
    if port:
        peer.add_neighbor(ip, int(port), peer_id)
        print(f"[{peer.peer_id}] Added neighbor {ip}:{port}")
```

### 4.5 handle_query()

```python
def handle_query(addr, msg):
    keyword = msg.payload.get('keyword', '')
    origin_ip = msg.payload.get('origin_ip')
    origin_port = msg.payload.get('origin_port')

    # Check local word list for match
    if keyword in peer.word_list:
        # Build QUERYHIT with own information
        hit = Message(QUERYHIT, ttl=5, payload={
            'keyword': keyword,
            'ip': peer.host,
            'port': peer.port,
            'peer_id': peer.peer_id
        })

        # Send directly to origin peer
        if origin_ip and origin_port:
            peer.send(origin_ip, int(origin_port), hit)

    # Forward query if not expired
    if not msg.is_expired():
        msg.decrement_ttl()

        # Forward to all neighbors
        for (h, p) in peer.get_neighbors():
            peer.send(h, p, msg)
```

### 4.6 handle_queryhit()

```python
def handle_queryhit(addr, msg):
    # Extract result information
    keyword = msg.payload.get('keyword')
    found_ip = msg.payload.get('ip')
    found_port = msg.payload.get('port')
    found_id = msg.payload.get('peer_id', f'{found_ip}:{found_port}')

    result = f'QUERYHIT: "{keyword}" found at {found_id} ({found_ip}:{found_port})'

    # Display result to user
    print(f"[{peer.peer_id}] *** {result} ***")

    # Put in queue — GUI polls this every 200ms and displays in results panel
    peer.result_queue.put(result)
```

### 4.7 GnutellaGUI (Tkinter)

```python
class GnutellaGUI:
    def __init__(peer):
        root = Tk()
        root.title(f"P2P Gnutella — {peer.peer_id}")
        build_ui()                          # Header, search bar, results, neighbors
        root.after(200, poll_results)       # Start result queue polling
        root.after(3000, refresh_neighbors) # Start neighbors refresh

    def on_search():
        keyword = search_entry.get().strip()
        if keyword:
            spawn_daemon_thread(peer.query_h.search, args=(keyword,))
            status_var.set(f'Searching for "{keyword}"...')

    def poll_results():
        # Drain result queue, append to results text widget (main-thread safe)
        while not peer.result_queue.empty():
            result = peer.result_queue.get_nowait()
            results_text.insert(END, result + '\n')
            results_text.see(END)
        root.after(200, poll_results)       # Re-schedule

    def refresh_neighbors():
        neighbors = peer.get_neighbors()
        nbr_var.set(' | '.join(f'{h}:{p}' for h, p in neighbors))
        root.after(3000, refresh_neighbors) # Re-schedule

    def run():
        root.mainloop()
```

---

## 5. Packaging and Distribution

### Package Structure

The project is organized as an installable Python package named `p2p_gnutella`:

```
p2p_file_sharing/
├── p2p_gnutella/           # Python package
│   ├── __init__.py         # Package marker + version
│   ├── __main__.py         # Enables: python -m p2p_gnutella
│   ├── message.py          # Message class (PING/PONG/QUERY/QUERYHIT)
│   ├── network_handler.py  # TCP server and send_message()
│   ├── ping_handler.py     # PING/PONG handlers
│   ├── query_handler.py    # QUERY/QUERYHIT handlers
│   ├── peer.py             # Peer class + main() entry point
│   └── gui.py              # Tkinter GUI (GnutellaGUI class)
├── config/                 # Runtime configuration files
│   ├── peer1.conf, peer2.conf, peer3.conf, search_client.conf
├── pyproject.toml          # pip-installable package config
├── p2p_peer.spec           # PyInstaller build spec
├── build.sh                # Linux build script
├── build.bat               # Windows build script
└── demo.sh                 # Automated demo
```

### Installation

```bash
# Install from project directory
pip install .

# Or editable install for development
pip install -e .

# Then run the CLI entry point
p2p-peer --config config/peer1.conf
```

### Running Without Installation

```bash
# Works from the project root directory
python3 -m p2p_gnutella --config config/peer1.conf       # GUI mode (default)
python3 -m p2p_gnutella --config config/peer1.conf --cli # CLI mode
python3 -m p2p_gnutella --config config/peer1.conf --no-interactive  # daemon
```

### Building a Standalone Executable

PyInstaller bundles the Python interpreter, all dependencies, and source code into a single executable. The same `p2p_peer.spec` file works on both Linux and Windows.

**Linux (produces `dist/p2p_peer`):**
```bash
bash build.sh
./dist/p2p_peer --config config/peer1.conf
```

**Windows (produces `dist\p2p_peer.exe`):**
```bat
build.bat
dist\p2p_peer.exe --config config\peer1.conf
```

> **Note**: PyInstaller does NOT cross-compile. A Windows `.exe` can only be built by running `build.bat` on a Windows machine (or Windows VM). Copy the project folder to Windows and run `build.bat` there.

---

## Conclusion

This project successfully implements a simplified Gnutella-like P2P system demonstrating:

1. **Unstructured flooding protocols** - Message propagation without routing tables
2. **Thread-safe network programming** - Concurrent TCP connections with proper synchronization
3. **Distributed search** - Keyword queries across decentralized peers
4. **Message deduplication** - Loop prevention in cyclic topologies
5. **GUI application** - Tkinter interface with thread-safe result display via queue polling
6. **Packaging** - pip-installable package + PyInstaller standalone executable

The implementation highlights both the simplicity and scalability limitations of flooding-based P2P. While elegant for small networks, the O(N) message complexity motivates modern structured overlays (DHT) for production systems.

Key takeaways:
- Deduplication is essential for correctness in unstructured P2P
- Thread safety requires explicit lock protection in concurrent systems
- Direct routing (embedded coordinates) simplifies design but reveals topology
- Pure flooding doesn't scale; structured overlays needed for large networks
- GUI-to-thread communication must use thread-safe patterns (Queue + root.after)

The working demo validates the design, successfully forming a 3-peer network and performing distributed keyword searches with proper QUERYHIT delivery.
