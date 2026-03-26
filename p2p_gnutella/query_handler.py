#!/usr/bin/env python3
import threading
from .message import Message

# Seconds to wait for QUERYHIT replies before declaring "not found"
SEARCH_TIMEOUT = 3.0


class QueryHandler:
    def __init__(self, peer):
        self.peer = peer
        # Maps keyword -> threading.Event; set when at least one QUERYHIT arrives
        self._pending = {}
        self._pending_lock = threading.Lock()

    def search(self, keyword):
        query = Message(Message.QUERY, ttl=5, payload={
            'keyword': keyword,
            'origin_ip': self.peer.host,
            'origin_port': self.peer.port,
        })
        neighbors = self.peer.get_neighbors()
        if not neighbors:
            msg = f'No neighbors yet — cannot search for "{keyword}"'
            print(f'[{self.peer.peer_id}] {msg}')
            self.peer.result_queue.put(f'[ERROR] {msg}')
            return

        # Register this keyword as pending before sending (avoids race where
        # a very fast QUERYHIT arrives before we register the event)
        event = threading.Event()
        with self._pending_lock:
            self._pending[keyword] = event

        for (h, p) in neighbors:
            self.peer.send(h, p, query)

        # Background thread watches for timeout
        threading.Thread(
            target=self._timeout_watcher,
            args=(keyword, event),
            daemon=True
        ).start()

    def _timeout_watcher(self, keyword, event):
        hit_received = event.wait(timeout=SEARCH_TIMEOUT)
        with self._pending_lock:
            self._pending.pop(keyword, None)
        if not hit_received:
            msg = f'No results found for "{keyword}" (searched {SEARCH_TIMEOUT:.0f}s)'
            print(f'[{self.peer.peer_id}] {msg}')
            self.peer.result_queue.put(f'[NOT FOUND] {msg}')

    def handle_query(self, addr, msg):
        keyword = msg.payload.get('keyword', '')
        origin_ip = msg.payload.get('origin_ip')
        origin_port = msg.payload.get('origin_port')
        # Check local word list
        if keyword in self.peer.word_list:
            hit = Message(Message.QUERYHIT, ttl=5, payload={
                'keyword': keyword,
                'ip': self.peer.host,
                'port': self.peer.port,
                'peer_id': self.peer.peer_id,
            })
            if origin_ip and origin_port:
                self.peer.send(origin_ip, int(origin_port), hit)
        # Forward if TTL > 0
        if not msg.is_expired():
            msg.decrement_ttl()
            for (h, p) in self.peer.get_neighbors():
                self.peer.send(h, p, msg)

    def handle_queryhit(self, addr, msg):
        keyword = msg.payload.get('keyword')
        found_ip = msg.payload.get('ip')
        found_pt = msg.payload.get('port')
        found_id = msg.payload.get('peer_id', f'{found_ip}:{found_pt}')
        result = f'QUERYHIT: "{keyword}" found at {found_id} ({found_ip}:{found_pt})'
        print(f'[{self.peer.peer_id}] *** {result} ***')
        self.peer.result_queue.put(result)
        # Signal the pending search so timeout thread knows a hit arrived
        with self._pending_lock:
            event = self._pending.get(keyword)
        if event:
            event.set()
