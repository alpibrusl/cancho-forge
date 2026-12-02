A script test of this repository is a Python file in tests/e2e/. It is run from the root of a built copy as `python3 tests/e2e/NAME.py`,
inside a sandbox: no network but the loopback, no writing outside the copy and the temporary directory. It passes when it exits 0.

What the script may assume:
* `cancho build` has already run in the copy, so build/deps/ holds the packages the gateway needs.
* The compiler is in the environment variable CANCHO. `cancho` is NOT on PATH and there is no gateway binary: never start `cancho`,
  `gateway` or `build/gateway` by name.
* The repository's helper tests/proxy_test.py does the building and starting for you. Import it as the existing tests do:
      import pathlib, sys
      sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
      import proxy_test as P
  It reads CANCHO itself (P.LEX). P.free_port() gives a free loopback port; P.Upstream(port) is an upstream to forward to;
  P.Gateway(tmp, P.free_port(), up.port, P.free_port(), P.free_port(), P.free_port(), admin=True) writes a deploy.toml, builds the gateway
  and starts it on the loopback (its admin port, when asked for, is gw.admin); P.request(gw, raw_bytes) sends one request and returns the
  answer; gw.log_lines() and gw.log_since(n, want) read its access log; gw.stop() stops it. Read tests/proxy_test.py for the rest.
* Python 3 with the standard library; no other package.

What the script may NOT assume:
* Linux. The sandbox is macOS's (sandbox-exec): there is no /proc (no /proc/net/tcp, no /proc/self), and no ss, netstat or ip.
* That it can see the network from outside. Only the loopback is reachable, so a script cannot tell whether a port is reachable
  from another machine; test the address a listener is given where the code chooses it (a test function under tests/), and
  keep the script to what a client on the loopback can observe.

A script prints one line per case and exits 1 if any case failed, as:
      def main():
          ok = True
          with tempfile.TemporaryDirectory() as tmp:
              up = P.Upstream(P.free_port())
              gw = P.Gateway(tmp, P.free_port(), up.port, P.free_port(), P.free_port(), P.free_port())
              try:
                  ...   # each case: compute case_ok, print it, ok = ok and case_ok
              finally:
                  gw.stop()
                  up.stop = True
          sys.exit(0 if ok else 1)
