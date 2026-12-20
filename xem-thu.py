#!/usr/bin/env python3
"""Mở trang web trên máy để xem thử: python3 xem-thu.py  →  http://localhost:8765"""
import functools
import http.server
import socketserver
from pathlib import Path

THU_MUC = Path(__file__).resolve().parent / "docs"
CONG = 8765


class MayChu(socketserver.ThreadingMixIn, socketserver.TCPServer):
    # Không dùng HTTPServer vì nó tra tên máy (getfqdn) lúc khởi động, có máy bị treo ở bước đó.
    allow_reuse_address = True
    daemon_threads = True


xu_ly = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(THU_MUC))
with MayChu(("127.0.0.1", CONG), xu_ly) as m:
    print(f"Đang mở: http://localhost:{CONG}  (Ctrl+C để dừng)", flush=True)
    m.serve_forever()
