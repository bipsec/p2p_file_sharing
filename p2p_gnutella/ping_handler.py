#!/usr/bin/env python3
from .message import Message


class PingHandler:
    def __init__(self, peer):
        self.peer = peer

    def send_ping_to_known(self):
        ping = Message(Message.PING, ttl=5, payload={
            'sender_ip': self.peer.host,
            'sender_port': self.peer.port
        })
        for host, port in self.peer.known_peers:
            self.peer.send(host, port, ping)

    def handle_ping(self, addr, msg):
        # Reply with PONG
        pong = Message(Message.PONG, ttl=5, payload={
            'ip': self.peer.host,
            'port': self.peer.port,
            'peer_id': self.peer.peer_id
        })
        sender_ip = msg.payload.get('sender_ip', addr[0])
        sender_port = msg.payload.get('sender_port')
        if sender_port:
            self.peer.send(sender_ip, int(sender_port), pong)
        # Forward if TTL > 0
        if not msg.is_expired():
            msg.decrement_ttl()
            # Embed sender info so forwarded pings can be replied to
            msg.payload['sender_ip'] = self.peer.host
            msg.payload['sender_port'] = self.peer.port
            for (h, p) in self.peer.get_neighbors():
                if (h, p) != (sender_ip, sender_port):
                    self.peer.send(h, p, msg)

    def handle_pong(self, addr, msg):
        ip = msg.payload.get('ip', addr[0])
        port = msg.payload.get('port')
        pid = msg.payload.get('peer_id')
        if port:
            self.peer.add_neighbor(ip, int(port), pid)
            print(f'[{self.peer.peer_id}] Added neighbor {ip}:{port}')
