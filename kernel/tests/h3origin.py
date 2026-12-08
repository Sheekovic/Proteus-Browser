"""A site that says it speaks HTTP/3, behind a SOCKS5 proxy, for tests.

An HTTPS server on 127.0.0.1:<port> answers every request with Alt-Svc h3 on the same
port, so a browser that has loaded it once tries QUIC next; its page asks for more
every half second, so that it does. The number of requests it answered is kept in
<hits-file>. A SOCKS5 proxy (CONNECT, no login) on 127.0.0.1:<socks-port> takes a
browser to it whatever name the browser asks for, as a proxy finds a site by its name.
usage: h3origin.py <certificate> <key> <port> <socks-port> <hits-file>"""
import http.server
import socket
import socketserver
import ssl
import sys
import threading

CERT, KEY, PORT, SOCKS_PORT, HITS = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
PAGE = b"""<!doctype html><title>h3</title><script>
let n = 0;
const again = () => fetch('/again?' + (++n), {cache: 'no-store'}).finally(() => n < 30 && setTimeout(again, 500));
again();
</script>"""
hits = 0
hits_lock = threading.Lock()
with open(HITS, "w") as f:
    f.write("0")


class Site(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        global hits
        with hits_lock:
            hits += 1
            with open(HITS, "w") as f:
                f.write(str(hits))
        body = PAGE if self.path == "/" else b"ok"
        self.send_response(200)
        self.send_header("Content-Type", "text/html" if self.path == "/" else "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Alt-Svc", 'h3=":%d"; ma=86400' % PORT)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class TlsServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


site = TlsServer(("127.0.0.1", PORT), Site)
context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
context.load_cert_chain(CERT, KEY)
context.set_alpn_protocols(["http/1.1"])
site.socket = context.wrap_socket(site.socket, server_side=True)
threading.Thread(target=site.serve_forever, daemon=True).start()


def pipe(source, target):
    try:
        while True:
            data = source.recv(65536)
            if not data:
                break
            target.sendall(data)
    except OSError:
        pass
    for sock in (source, target):
        try:
            sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass


def read_exactly(conn, count):
    data = b""
    while len(data) < count:
        more = conn.recv(count - len(data))
        if not more:
            raise OSError("closed")
        data += more
    return data


def socks(conn):
    try:
        greeting = read_exactly(conn, 2)
        read_exactly(conn, greeting[1])
        conn.sendall(b"\x05\x00")
        request = read_exactly(conn, 4)
        if request[3] == 1:
            read_exactly(conn, 4)
        elif request[3] == 3:
            read_exactly(conn, read_exactly(conn, 1)[0])
        elif request[3] == 4:
            read_exactly(conn, 16)
        port = int.from_bytes(read_exactly(conn, 2), "big")
        upstream = socket.create_connection(("127.0.0.1", port))
        conn.sendall(b"\x05\x00\x00\x01\x7f\x00\x00\x01" + port.to_bytes(2, "big"))
    except OSError:
        conn.close()
        return
    threading.Thread(target=pipe, args=(conn, upstream), daemon=True).start()
    pipe(upstream, conn)


listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
listener.bind(("127.0.0.1", SOCKS_PORT))
listener.listen(64)
while True:
    client, _ = listener.accept()
    threading.Thread(target=socks, args=(client,), daemon=True).start()
