"""파티 주문 서버.

  python3 server.py          이 컴퓨터에서만 접속
  python3 server.py --lan    같은 와이파이의 휴대폰에서도 접속

손님 화면: /          관리자 화면: /admin
주문은 같은 폴더의 orders.json 에 저장됩니다.
"""
import base64
import json
import socket
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "orders.json"
PORT = 8765
ADMIN_ID, ADMIN_PW = "infox", "infox"
# 여기 적힌 파일만 내보낸다 (백업 파일, 서버 코드, 주문 파일은 접속 불가)
PAGES = {"/": "ai_qr.html", "/ai_qr.html": "ai_qr.html", "/admin": "admin.html", "/admin.html": "admin.html"}
lock = threading.Lock()


def load():
    try:
        return json.loads(DATA.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []


def save(orders):
    tmp = DATA.with_suffix(".tmp")
    tmp.write_text(json.dumps(orders, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(DATA)


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body=b"", kind="application/json; charset=utf-8"):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def is_admin(self):
        expected = "Basic " + base64.b64encode(f"{ADMIN_ID}:{ADMIN_PW}".encode()).decode()
        return self.headers.get("Authorization") == expected

    def read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        if not 0 < length <= 4096:
            raise ValueError("size")
        # JSON 요청만 받는다 (다른 웹사이트의 폼 전송 차단)
        if not (self.headers.get("Content-Type") or "").startswith("application/json"):
            raise ValueError("type")
        data = json.loads(self.rfile.read(length))
        if not isinstance(data, dict):
            raise ValueError("shape")
        return data

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in PAGES:
            return self.send(200, (ROOT / PAGES[path]).read_bytes(), "text/html; charset=utf-8")
        if path == "/api/orders":
            if not self.is_admin():
                return self.send(401, {"error": "login"})
            with lock:
                return self.send(200, load())
        self.send(404, {"error": "not found"})

    def do_POST(self):
        path = self.path.split("?")[0]
        try:
            data = self.read_json()
            if path == "/api/orders":
                table = int(data["tableNum"])
                items = str(data["items"]).strip()[:200]
                if not (1 <= table <= 5 and items):
                    raise ValueError("order")
                order = {
                    "id": uuid.uuid4().hex,
                    "tableNum": table,
                    "items": items,
                    "nickname": str(data.get("nickname", "")).strip()[:30],
                    "note": str(data.get("note", "")).strip()[:100],
                    "status": "pending",
                    "createdAt": int(time.time() * 1000),
                }
                with lock:
                    save(load() + [order])
                return self.send(201, {"ok": True})
            if path == "/api/status":
                if not self.is_admin():
                    return self.send(401, {"error": "login"})
                if data["status"] not in ("pending", "done"):
                    raise ValueError("status")
                with lock:
                    orders = load()
                    for order in orders:
                        if order["id"] == data["id"]:
                            order["status"] = data["status"]
                    save(orders)
                return self.send(200, {"ok": True})
        except (KeyError, ValueError, TypeError):
            return self.send(400, {"error": "bad request"})
        self.send(404, {"error": "not found"})

    def log_message(self, *args):
        pass


def lan_ip():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        try:
            sock.connect(("10.255.255.255", 1))  # 실제로 전송하지 않음
            return sock.getsockname()[0]
        except OSError:
            return "?"


if __name__ == "__main__":
    lan = "--lan" in sys.argv
    port = int(next((a for a in sys.argv[1:] if a.isdigit()), PORT))
    server = ThreadingHTTPServer(("0.0.0.0" if lan else "127.0.0.1", port), Handler)
    host = lan_ip() if lan else "127.0.0.1"
    print(f"손님: http://{host}:{port}/\n관리자: http://{host}:{port}/admin", flush=True)
    server.serve_forever()
