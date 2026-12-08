"""A stand-in for the manager's WebRTC UDP relay (manager/src/udpRelay.ts) and the
SOCKS5 proxy behind it, for tests. Datagrams arrive on 127.0.0.1:<port> with the SOCKS5
UDP header in front; the header is taken off and the rest sent on from a socket of its
own on <out-ip> (127.0.0.1 if not given), as a proxy would send it from its address.
Windows sends from 127.0.0.1 only to 127.0.0.1, so there the out-ip is a LAN one. What comes back goes to
the sender with the header naming where it came from. The number of datagrams passed
on is kept in <count-file>.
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
count = 0
with open(count_file, "w") as f:
    f.write("0")

while True:
    ready, _, _ = select.select([local] + list(back), [], [])
    for sock in ready:
        if sock is local:
            data, sender = local.recvfrom(4096)
            if len(data) < 10 or data[:3] != b"\0\0\0" or data[3] != 1:
                continue
            target = (socket.inet_ntoa(data[4:8]), int.from_bytes(data[8:10], "big"))
            if sender not in outward:
                out = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                out.bind((out_ip, 0))
                outward[sender] = out
                back[out] = sender
            outward[sender].sendto(data[10:], target)
            count += 1
            with open(count_file, "w") as f:
                f.write(str(count))
        else:
            data, source = sock.recvfrom(4096)
            header = b"\0\0\0\1" + socket.inet_aton(source[0]) + source[1].to_bytes(2, "big")
            local.sendto(header + data, back[sock])
