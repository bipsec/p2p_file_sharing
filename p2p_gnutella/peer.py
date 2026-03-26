#!/usr/bin/env python3
import json
import queue
import threading
import time
import sys
import argparse
from .message import Message
from .network_handler import NetworkHandler
from .ping_handler import PingHandler
from .query_handler import QueryHandler


class Peer:
    def __init__(self, config_path):
        with open(config_path) as f:
            cfg = json.load(f)
        self.peer_id = cfg['peer_id']
        self.host = cfg['host']
        self.port = cfg['port']
        self.word_list = cfg['words']
        self.known_peers = [tuple(p) for p in cfg.get('known_peers', [])]
        self.neighbors = {}  # {(host, port): peer_id}
        self._neighbors_lock = threading.Lock()
        self.seen_messages = set()
        self._seen_lock = threading.Lock()
        self.result_queue = queue.Queue()
        self.net = NetworkHandler(self.host, self.port, self._on_message)
        self.ping_h = PingHandler(self)
        self.query_h = QueryHandler(self)

    def start(self):
        print(f'[{self.peer_id}] Listening on {self.host}:{self.port}')
        print(f'[{self.peer_id}] Words: {self.word_list}')
        # Pre-populate neighbors from known_peers so PING forwarding works
        # immediately (known_peers are assumed already running per the spec)
        for host, port in self.known_peers:
            self.add_neighbor(host, port)
        # Small delay to ensure all peers' servers are listening
        time.sleep(0.5)
        self.ping_h.send_ping_to_known()
        # Periodic ping
        def _ping_loop():
            while True:
                time.sleep(30)
                self.ping_h.send_ping_to_known()
        threading.Thread(target=_ping_loop, daemon=True).start()

    def _on_message(self, addr, msg):
        with self._seen_lock:
            if msg.msg_id in self.seen_messages:
                return
            self.seen_messages.add(msg.msg_id)
        if msg.msg_type == Message.PING:
            self.ping_h.handle_ping(addr, msg)
        elif msg.msg_type == Message.PONG:
            self.ping_h.handle_pong(addr, msg)
        elif msg.msg_type == Message.QUERY:
            self.query_h.handle_query(addr, msg)
        elif msg.msg_type == Message.QUERYHIT:
            self.query_h.handle_queryhit(addr, msg)

    def add_neighbor(self, host, port, peer_id=None):
        with self._neighbors_lock:
            if len(self.neighbors) < 3:
                self.neighbors[(host, port)] = peer_id or f'{host}:{port}'

    def get_neighbors(self):
        with self._neighbors_lock:
            return list(self.neighbors.keys())

    def send(self, host, port, msg):
        self.net.send_message(host, port, msg)


def main():
    parser = argparse.ArgumentParser(description='P2P Gnutella peer node')
    parser.add_argument('--config', required=True, help='Path to .conf JSON file')
    parser.add_argument('--no-interactive', action='store_true',
                        help='Run as daemon (no user input)')
    parser.add_argument('--search-mode', action='store_true',
                        help='Read keyword from stdin, search, then exit')
    parser.add_argument('--cli', action='store_true',
                        help='Force terminal CLI mode instead of GUI')
    args = parser.parse_args()

    peer = Peer(args.config)
    peer.start()

    if args.search_mode:
        # Wait for network formation then search
        time.sleep(3)
        keyword = sys.stdin.read().strip()
        print(f'[{peer.peer_id}] Searching for: {keyword}')
        peer.query_h.search(keyword)
        # Wait long enough for SEARCH_TIMEOUT + buffer so "not found" can fire
        from .query_handler import SEARCH_TIMEOUT
        time.sleep(SEARCH_TIMEOUT + 0.5)
        sys.exit(0)

    time.sleep(1)

    if args.no_interactive:
        # Stay alive silently (daemon/background mode)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass
        sys.exit(0)

    if not args.cli:
        # Default: launch Tkinter GUI
        try:
            from .gui import GnutellaGUI
            gui = GnutellaGUI(peer)
            gui.run()
            return
        except Exception as e:
            print(f'[GUI] Could not launch GUI ({e}), falling back to CLI mode')

    # CLI interactive mode (--cli flag or GUI fallback)
    print('Commands: search <keyword> | neighbors | quit')
    while True:
        try:
            line = input('> ').strip().split()
        except (EOFError, KeyboardInterrupt):
            break
        if not line:
            continue
        if line[0] == 'search' and len(line) > 1:
            peer.query_h.search(line[1])
        elif line[0] == 'neighbors':
            print(peer.get_neighbors())
        elif line[0] == 'quit':
            break


if __name__ == '__main__':
    main()
