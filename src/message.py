#!/usr/bin/env python3
import json
import uuid


class Message:
    PING = 'PING'
    PONG = 'PONG'
    QUERY = 'QUERY'
    QUERYHIT = 'QUERYHIT'

    def __init__(self, msg_type, ttl=5, hops=0, payload=None, msg_id=None):
        self.msg_id = msg_id or str(uuid.uuid4())
        self.msg_type = msg_type
        self.ttl = ttl
        self.hops = hops
        self.payload = payload or {}

    def to_json(self):
        return json.dumps({
            'msg_id': self.msg_id,
            'msg_type': self.msg_type,
            'ttl': self.ttl,
            'hops': self.hops,
            'payload': self.payload
        })

    @classmethod
    def from_json(cls, s):
        d = json.loads(s)
        return cls(d['msg_type'], d['ttl'], d['hops'], d['payload'], d['msg_id'])

    def is_expired(self):
        return self.ttl <= 0

    def decrement_ttl(self):
        self.ttl -= 1
        self.hops += 1
        return self
