"""Reads a page through DevTools, as a script that drives a browser does (patches 0079
and 0080). Standard library only: the build server has Python and no Node.

usage: cdp_probe.py <debug-port> <url> [newtab]
Prints one line, RESULT name=value ...:
  pptr     a page function called from Runtime.callFunctionOn, with Puppeteer's sourceURL
  evaluate the same from Runtime.evaluate
  eval     the same from code that Runtime.evaluate ran through eval
  page     the page's own function calling it (the control: its caller is seen)
           each as <clean|leak>,<frames>,<null|fn> (see driven.html)
  focus    document.hasFocus()/document.visibilityState
  behind   with newtab: the same for the page after a new tab was opened over it
"""
import base64
import json
import os
import socket
import struct
import sys
import time
import urllib.request

PORT = int(sys.argv[1])
URL = sys.argv[2]
NEWTAB = len(sys.argv) > 3 and sys.argv[3] == "newtab"


class Session:
    def __init__(self, ws_url):
        rest = ws_url.split("://", 1)[1]
        hostport, path = rest.split("/", 1)
        host, port = hostport.split(":")
        self.sock = socket.create_connection((host, int(port)), timeout=30)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall((
            "GET /%s HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
            "Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n" % (path, hostport, key)).encode())
        head = b""
        while b"\r\n\r\n" not in head:
            head += self.sock.recv(1)
        if b" 101 " not in head.split(b"\r\n", 1)[0]:
            raise SystemExit("no websocket: %r" % head[:80])
        self.buffer = b""
        self.next_id = 0

    def _read(self, count):
        while len(self.buffer) < count:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise SystemExit("the browser closed the connection")
            self.buffer += chunk
        data, self.buffer = self.buffer[:count], self.buffer[count:]
        return data

    def _message(self):
        parts = []
        while True:
            b0, b1 = self._read(2)
            length = b1 & 0x7F
            if length == 126:
                length = struct.unpack(">H", self._read(2))[0]
            elif length == 127:
                length = struct.unpack(">Q", self._read(8))[0]
            payload = self._read(length)
            if b0 & 0x0F >= 8:
                continue
            parts.append(payload)
            if b0 & 0x80:
                return json.loads(b"".join(parts).decode("utf-8"))

    def send(self, method, params=None):
        self.next_id += 1
        data = json.dumps({"id": self.next_id, "method": method, "params": params or {}}).encode()
        mask = os.urandom(4)
        header = bytes([0x81])
        if len(data) < 126:
            header += bytes([0x80 | len(data)])
        elif len(data) < 65536:
            header += bytes([0x80 | 126]) + struct.pack(">H", len(data))
        else:
            header += bytes([0x80 | 127]) + struct.pack(">Q", len(data))
        self.sock.sendall(header + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))
        while True:
            message = self._message()
            if message.get("id") == self.next_id:
                return message

    def value(self, method, params):
        message = self.send(method, dict(params, returnByValue=True))
        result = message.get("result", {})
        if "exceptionDetails" in result or "error" in message:
            return "(error)"
        return str(result.get("result", {}).get("value"))

    def evaluate(self, expression):
        return self.value("Runtime.evaluate", {"expression": expression})


def targets():
    with urllib.request.urlopen("http://127.0.0.1:%d/json/list" % PORT, timeout=10) as answer:
        return [t for t in json.load(answer) if t.get("type") == "page"]


page = Session(targets()[0]["webSocketDebuggerUrl"])
page.send("Page.navigate", {"url": URL})
for _ in range(60):
    time.sleep(0.25)
    if page.evaluate("document.readyState + ':' + (typeof whoCalls)") == "complete:function":
        break
fields = {}
# Puppeteer's way: a function declaration called on an object of the page.
window = page.send("Runtime.evaluate", {"expression": "window"})["result"]["result"]["objectId"]
fields["pptr"] = page.value("Runtime.callFunctionOn", {
    "functionDeclaration": "function () { return whoCalls(); }\n//# sourceURL=pptr:evaluate;driven\n",
    "objectId": window,
})
fields["evaluate"] = page.evaluate("whoCalls()")
fields["eval"] = page.evaluate("eval('whoCalls()')")
fields["page"] = page.evaluate("pageCalls()")
fields["focus"] = page.evaluate("document.hasFocus() + '/' + document.visibilityState")
if NEWTAB:
    page.send("Target.createTarget", {"url": "about:blank"})
    time.sleep(2)
    fields["behind"] = page.evaluate("document.hasFocus() + '/' + document.visibilityState")
print("RESULT " + " ".join("%s=%s" % (k, v) for k, v in fields.items()))
