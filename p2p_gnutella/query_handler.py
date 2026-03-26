#!/usr/bin/env python3
from .message import Message


class QueryHandler:
    def __init__(self, peer):
        self.peer = peer

    def search(self, keyword):
        query = Message(Message.QUERY, ttl=5, payload={
            'keyword': keyword,
            'origin_ip': self.peer.host,
            'origin_port': self.peer.port,
        })
        neighbors = self.peer.get_neighbors()
        if not neighbors:
            print(f'[{self.peer.peer_id}] No neighbors yet — try again in a moment')
            return
        for (h, p) in neighbors:
            self.peer.send(h, p, query)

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
        # Put result in queue for GUI (no-op if not using GUI)
        self.peer.result_queue.put(result)
