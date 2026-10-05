"""Multithreaded HTTP/1.1 Web Server with custom ThreadPool queue."""

import argparse
import http.client
import json
import os
import queue
import socket
import threading
import time
import urllib.parse
from typing import Dict, Optional, Tuple

# ponytail: TLS/HTTPS and chunked transfer encoding omitted; add when secure edge proxy needed.

MIME_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".htm": "text/html; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".png": "image/png",
    ".jpg": "image/jpeg",
}


class ThreadPool:
    def __init__(self, num_workers: int = 4) -> None:
        self.num_workers = num_workers
        self.tasks: queue.Queue = queue.Queue()
        self.workers: list[threading.Thread] = []
        self.running = True

        for i in range(num_workers):
            t = threading.Thread(
                target=self._worker_loop, name=f"Worker-{i+1}", daemon=True
            )
            t.start()
            self.workers.append(t)

    def _worker_loop(self) -> None:
        while self.running:
            try:
                task = self.tasks.get(timeout=0.5)
            except queue.Empty:
                continue

            if task is None:
                self.tasks.task_done()
                break

            func, args = task
            try:
                func(*args)
            except Exception as e:
                print(f"[Worker Error] {e}")
            finally:
                self.tasks.task_done()

    def submit(self, func, *args) -> None:
        if self.running:
            self.tasks.put((func, args))

    def shutdown(self) -> None:
        self.running = False
        for _ in self.workers:
            self.tasks.put(None)
        for t in self.workers:
            t.join(timeout=1.0)


class HttpServer:
    def __init__(
        self, host: str = "127.0.0.1", port: int = 8080, pool_size: int = 4
    ) -> None:
        self.host = host
        self.port = port
        self.pool = ThreadPool(num_workers=pool_size)
        self.server_socket: Optional[socket.socket] = None
        self.running = False
        self.request_count = 0
        self._lock = threading.Lock()
        self.start_time = time.time()

    def start(self, blocking: bool = True) -> int:
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(64)
        self.port = self.server_socket.getsockname()[1]
        self.running = True

        if blocking:
            self._accept_loop()
        else:
            accept_thread = threading.Thread(target=self._accept_loop, daemon=True)
            accept_thread.start()
        return self.port

    def _accept_loop(self) -> None:
        assert self.server_socket is not None
        self.server_socket.settimeout(0.5)
        while self.running:
            try:
                client_sock, addr = self.server_socket.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            with self._lock:
                self.request_count += 1
            self.pool.submit(self._handle_client, client_sock)

    def _handle_client(self, client_sock: socket.socket) -> None:
        try:
            client_sock.settimeout(3.0)
            raw_data = bytearray()
            while b"\r\n\r\n" not in raw_data:
                chunk = client_sock.recv(1024)
                if not chunk:
                    break
                raw_data.extend(chunk)

            if not raw_data:
                client_sock.close()
                return

            header_part, _, body_start = raw_data.partition(b"\r\n\r\n")
            header_lines = header_part.decode("iso-8859-1", errors="replace").split(
                "\r\n"
            )
            if not header_lines:
                client_sock.close()
                return

            req_line = header_lines[0].split()
            if len(req_line) < 3:
                self._send_response(
                    client_sock,
                    400,
                    "Bad Request",
                    b"Malformed Request Line",
                    "text/plain",
                )
                return

            method, raw_path, _ = req_line
            headers: Dict[str, str] = {}
            for line in header_lines[1:]:
                if ":" in line:
                    k, v = line.split(":", 1)
                    headers[k.strip().lower()] = v.strip()

            content_len = int(headers.get("content-length", 0))
            body = bytearray(body_start)
            while len(body) < content_len:
                chunk = client_sock.recv(min(4096, content_len - len(body)))
                if not chunk:
                    break
                body.extend(chunk)

            self._route_request(
                client_sock, method.upper(), raw_path, headers, bytes(body)
            )
        except Exception:
            pass
        finally:
            try:
                client_sock.close()
            except Exception:
                pass

    def _route_request(
        self,
        sock: socket.socket,
        method: str,
        path: str,
        headers: Dict[str, str],
        body: bytes,
    ) -> None:
        parsed = urllib.parse.urlparse(path)
        clean_path = parsed.path

        if method not in ["GET", "POST", "HEAD"]:
            self._send_response(
                sock, 405, "Method Not Allowed", b"Method Not Allowed", "text/plain"
            )
            return

        if clean_path == "/":
            content = b"<html><body><h1>Multithreaded Web Server</h1><p>Worker ThreadPool Active</p></body></html>"
            self._send_response(sock, 200, "OK", content, "text/html; charset=utf-8")
        elif clean_path == "/status":
            uptime = round(time.time() - self.start_time, 2)
            payload = {
                "server": "OS-Multithreaded-Web-Server",
                "uptime_seconds": uptime,
                "total_requests": self.request_count,
                "workers": self.pool.num_workers,
            }
            self._send_response(
                sock, 200, "OK", json.dumps(payload).encode("utf-8"), "application/json"
            )
        elif clean_path == "/echo":
            if method == "POST":
                self._send_response(
                    sock,
                    200,
                    "OK",
                    body,
                    headers.get("content-type", "application/octet-stream"),
                )
            else:
                qs = urllib.parse.parse_qs(parsed.query)
                msg = qs.get("msg", [""])[0]
                self._send_response(sock, 200, "OK", msg.encode("utf-8"), "text/plain")
        else:
            self._send_response(sock, 404, "Not Found", b"404 Not Found", "text/plain")

    def _send_response(
        self,
        sock: socket.socket,
        code: int,
        reason: str,
        body: bytes,
        content_type: str,
    ) -> None:
        resp = (
            f"HTTP/1.1 {code} {reason}\r\n"
            f"Content-Type: {content_type}\r\n"
            f"Content-Length: {len(body)}\r\n"
            f"Connection: close\r\n"
            f"Server: MiniOSHttp/1.0\r\n"
            f"\r\n"
        ).encode("iso-8859-1") + body
        sock.sendall(resp)

    def stop(self) -> None:
        self.running = False
        if self.server_socket:
            try:
                self.server_socket.close()
            except Exception:
                pass
        self.pool.shutdown()


def run_tests() -> None:
    server = HttpServer(host="127.0.0.1", port=0, pool_size=4)
    bound_port = server.start(blocking=False)
    time.sleep(0.1)

    try:
        # 1. Test GET /
        conn = http.client.HTTPConnection("127.0.0.1", bound_port, timeout=3.0)
        conn.request("GET", "/")
        res = conn.getresponse()
        assert res.status == 200
        assert b"Multithreaded Web Server" in res.read()
        conn.close()

        # 2. Test GET /status (JSON)
        conn = http.client.HTTPConnection("127.0.0.1", bound_port, timeout=3.0)
        conn.request("GET", "/status")
        res = conn.getresponse()
        assert res.status == 200
        data = json.loads(res.read().decode("utf-8"))
        assert data["workers"] == 4
        conn.close()

        # 3. Test POST /echo
        payload = b"OS Kernel Buffer Test"
        conn = http.client.HTTPConnection("127.0.0.1", bound_port, timeout=3.0)
        conn.request(
            "POST", "/echo", body=payload, headers={"Content-Type": "text/plain"}
        )
        res = conn.getresponse()
        assert res.status == 200
        assert res.read() == payload
        conn.close()

        # 4. Test 404 Not Found
        conn = http.client.HTTPConnection("127.0.0.1", bound_port, timeout=3.0)
        conn.request("GET", "/missing-path")
        res = conn.getresponse()
        assert res.status == 404
        conn.close()

        # 5. Concurrent requests test
        errors = []

        def worker_req(idx: int) -> None:
            try:
                c = http.client.HTTPConnection("127.0.0.1", bound_port, timeout=3.0)
                c.request("GET", f"/echo?msg=worker-{idx}")
                r = c.getresponse()
                if r.status != 200 or r.read() != f"worker-{idx}".encode("utf-8"):
                    errors.append(f"Worker {idx} failed")
                c.close()
            except Exception as e:
                errors.append(str(e))

        threads = [threading.Thread(target=worker_req, args=(i,)) for i in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 0, f"Concurrent request errors: {errors}"
        print("[PASS] Multithreaded Web Server tests passed.")
    finally:
        server.stop()


def main() -> None:
    parser = argparse.ArgumentParser(description="Multithreaded HTTP/1.1 Web Server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    srv = HttpServer(host=args.host, port=args.port, pool_size=args.workers)
    port = srv.start(blocking=False)
    print(f"Server listening on http://{args.host}:{port} with {args.workers} workers.")
    print("Endpoints: GET /, GET /status, GET /echo?msg=..., POST /echo")
    print("Press Ctrl+C to stop.")
    try:
        while True:
            time.sleep(1.0)
    except KeyboardInterrupt:
        print("\nStopping server...")
        srv.stop()


if __name__ == "__main__":
    main()
