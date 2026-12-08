"""A stand-in for the manager's UDP relay (manager/src/udpRelay.ts) and the SOCKS5
proxy behind it, for tests. Datagrams arrive on 127.0.0.1:<port> with the SOCKS5 UDP
header in front, naming an IPv4 address or a name (as HTTP/3 through the relay names
its site); the header is taken off and the rest sent on from a socket of its own on
<out-ip> (127.0.0.1 if not given), as a proxy would send it from its address. Windows
sends from 127.0.0.1 only to 127.0.0.1, so there the out-ip is a LAN one. A name ending
in ".test" is found at <out-ip>, as a proxy finds a site by its name, and any other
name is dropped (a browser's own requests, which a test does not send out); each name
asked for, with its port, is kept in <count-file>.names. What comes back goes to the sender
with the header naming where it came from. The number of datagrams passed on is kept
in <count-file>.
usage: udprelay.py <port> <count-file> [<out-ip>]"""
import select
import socket
import sys

port, count_file = int(sys.argv[1]), sys.argv[2]
out_ip = sys.argv[3] if len(sys.argv) > 3 else "127.0.0.1"
local = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
local.bind(("127.0.0.1", port))
outward = {}  # kernel sender -> socket the "proxy" sends from
back = {}     # that socket -> kernel sender
names = set()
count = 0
with open(count_file, "w") as f:
    f.write("0")
open(count_file + ".names", "w").close()


def target_of(data):
    """(address, port) the datagram is for and the header's length, or None."""
    if len(data) < 4 or data[:3] != b"\0\0\0":
        return None
    if data[3] == 1 and len(data) >= 10:
        return (socket.inet_ntoa(data[4:8]), int.from_bytes(data[8:10], "big")), 10
    if data[3] == 3 and len(data) >= 5 and len(data) >= 7 + data[4]:
        name = data[5:5 + data[4]].decode("ascii", "replace")
        where = 5 + data[4]
        port = int.from_bytes(data[where:where + 2], "big")
        if "%s:%d" % (name, port) not in names:
            names.add("%s:%d" % (name, port))
            with open(count_file + ".names", "w") as f:
                f.write("\n".join(sorted(names)) + "\n")
        if not name.endswith(".test"):
            return None  # a test sends nothing out into the world
        return (out_ip, port), where + 2
    return None


while True:
    ready, _, _ = select.select([local] + list(back), [], [])
    for sock in ready:
        if sock is local:
            data, sender = local.recvfrom(4096)
            found = target_of(data)
            if found is None:
                continue
            target, header = found
            if sender not in outward:
                out = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                out.bind((out_ip, 0))
                outward[sender] = out
                back[out] = sender
            try:
                outward[sender].sendto(data[header:], target)
            except OSError:
                continue
            count += 1
            with open(count_file, "w") as f:
                f.write(str(count))
        else:
            try:
                data, source = sock.recvfrom(4096)
            except OSError:
                continue  # Windows: the last datagram sent found no one listening
            header = b"\0\0\0\1" + socket.inet_aton(source[0]) + source[1].to_bytes(2, "big")
            local.sendto(header + data, back[sock])
