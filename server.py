#!/usr/bin/env python3
"""Servidor local para el mapa de calidad WiFi.

Corre esto en un computador conectado POR CABLE al router (para que el cuello de
botella medido sea el WiFi del teléfono y no el servidor).

  python3 wifimap/server.py

Sirve:
  https://<ip>:8443/   la app (HTTPS con certificado autofirmado: los sensores del
                       teléfono exigen contexto seguro, hay que aceptar el aviso)
  /down?bytes=N        descarga de N bytes (prueba de velocidad)
  /up   (POST)         subida (prueba de velocidad)
  /ping                respuesta vacía (latencia)
  http://<ip>:8080/api/rssi?rssi=-61&ssid=..&bssid=..&ch=..&tx=..
                       entrada opcional del dBm (Atajos de iOS, Termux en Android).
                       Va por HTTP plano a propósito: los Atajos rechazan certificados
                       autofirmados.
  /api/latest          última lectura de dBm recibida (la usa la app)
"""
import json
import os
import socket
import ssl
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
HTTPS_PORT = int(os.environ.get("HTTPS_PORT", 8443))
HTTP_PORT = int(os.environ.get("HTTP_PORT", 8080))
MAX_BYTES = 64 * 1024 * 1024
BLOCK = os.urandom(64 * 1024)  # incompresible
LATEST = {}
LOCK = threading.Lock()


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _send(self, code, body=b"", ctype="text/plain; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                return self._send(200, f.read(), "text/html; charset=utf-8")
        if u.path == "/ping":
            return self._send(204)
        if u.path == "/down":
            n = max(0, min(int(q.get("bytes", 1_000_000)), MAX_BYTES))
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(n))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            left = n
            while left > 0:
                chunk = BLOCK[: min(left, len(BLOCK))]
                self.wfile.write(chunk)
                left -= len(chunk)
            return
        if u.path == "/api/rssi":
            return self._store(q)
        if u.path == "/api/latest":
            with LOCK:
                d = dict(LATEST)
            if d:
                d["age"] = round(time.time() - d["t"], 1)
            return self._send(200, json.dumps(d).encode(), "application/json")
        self._send(404, b"not found")

    def do_POST(self):
        u = urlparse(self.path)
        n = int(self.headers.get("Content-Length") or 0)
        body = b""
        left = n
        while left > 0:  # descarta (subida) o guarda si es JSON pequeño
            chunk = self.rfile.read(min(left, 65536))
            if not chunk:
                break
            if u.path == "/api/rssi" and len(body) < 4096:
                body += chunk
            left -= len(chunk)
        if u.path == "/up":
            return self._send(200, str(n).encode())
        if u.path == "/api/rssi":
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            try:
                q.update(json.loads(body or b"{}"))
            except ValueError:
                pass
            return self._store(q)
        self._send(404, b"not found")

    def _store(self, q):
        try:
            rssi = float(q["rssi"])
        except (KeyError, ValueError):
            return self._send(400, b"falta rssi")
        d = {"rssi": rssi, "t": time.time()}
        for k in ("ssid", "bssid", "ch", "tx", "rx", "noise"):
            if k in q and q[k] != "":
                d[k] = q[k]
        with LOCK:
            LATEST.clear()
            LATEST.update(d)
        self._send(200, b"ok")


def make_cert(ip):
    crt = os.path.join(HERE, "cert.pem")
    key = os.path.join(HERE, "key.pem")
    stamp = os.path.join(HERE, "cert.ip")
    if os.path.exists(crt) and os.path.exists(key) and os.path.exists(stamp) \
            and open(stamp).read() == ip:
        return crt, key
    subprocess.run(
        ["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "365",
         "-keyout", key, "-out", crt, "-subj", "/CN=wifimap",
         "-addext", f"subjectAltName=IP:{ip},DNS:localhost"],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    open(stamp, "w").write(ip)
    return crt, key


def main():
    ip = lan_ip()
    crt, key = make_cert(ip)
    https = ThreadingHTTPServer(("0.0.0.0", HTTPS_PORT), Handler)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(crt, key)
    https.socket = ctx.wrap_socket(https.socket, server_side=True)
    http = ThreadingHTTPServer(("0.0.0.0", HTTP_PORT), Handler)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    print(f"\n  App (abre esto en el teléfono):  https://{ip}:{HTTPS_PORT}/")
    print(f"  Entrada de dBm (Atajos/Termux):   http://{ip}:{HTTP_PORT}/api/rssi?rssi=-60\n")
    try:
        https.serve_forever()
    except KeyboardInterrupt:
        sys.exit(0)


if __name__ == "__main__":
    main()
