#!/usr/bin/env python3
import socket
import threading
from .message import Message


class NetworkHandler:
    def __init__(self, host, port, on_message_callback):
        self.host = host
        self.port = port
        self.on_message = on_message_callback
        self._server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._server.bind((host, port))
        self._server.listen(20)
        t = threading.Thread(target=self._accept_loop, daemon=True)
        t.start()

    def _accept_loop(self):
        while True:
            try:
                conn, addr = self._server.accept()
                threading.Thread(
                    target=self._handle_conn, args=(conn, addr), daemon=True
                ).start()
            except Exception:
                break

    def _handle_conn(self, conn, addr):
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
                self.on_message(addr, msg)
        except Exception as e:
            print(f'[NET ERROR] {e}')
        finally:
            conn.close()

    def send_message(self, host, port, message):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(3)
            s.connect((host, port))
            s.sendall((message.to_json() + '\n').encode())
            s.close()
        except Exception as e:
            print(f'[SEND ERROR] -> {host}:{port} {e}')
