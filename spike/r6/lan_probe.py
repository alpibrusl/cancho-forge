import sys, socket, tempfile, time
sys.path.insert(0, "tests")  # run from the gateway tree
import proxy_test as P
lan = sys.argv[1]
def probe(host, port):
    try:
        s = socket.create_connection((host, port), timeout=3)
        s.sendall(b"GET /healthz HTTP/1.1\r\nHost: a\r\nConnection: close\r\n\r\n")
        d = s.recv(64); s.close(); return d[:15]
    except OSError as e:
        return "refused: %s" % e.__class__.__name__
with tempfile.TemporaryDirectory() as tmp:
    up = P.Upstream(P.free_port())
    gw = P.Gateway(tmp, P.free_port(), up.port, P.free_port(), P.free_port(), P.free_port(), admin=True)
    try:
        print("admin 127.0.0.1:", probe("127.0.0.1", gw.admin))
        print("admin %s:" % lan, probe(lan, gw.admin))
        print("plain %s:" % lan, probe(lan, gw.port))
    finally:
        gw.stop(); up.stop = True
