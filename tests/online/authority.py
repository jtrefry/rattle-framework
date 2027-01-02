#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""A pretend Let's Encrypt, for the test of docs/deploy.md.

    sudo python3 authority.py up PEBBLE NAME...
    sudo python3 authority.py down

Pebble is the small authority that Let's Encrypt has made for tests:
https://github.com/letsencrypt/pebble. After `up`, this computer finds two of them at
the addresses of Let's Encrypt and of its test server, and each NAME leads to this
computer. So a program can be tried out without any change. As on the internet, this
computer trusts the first authority, and not the one for tests.

They run in a network namespace, which is like a second computer: they visit the
website from outside, and both computers can use port 443. `up` changes /etc/hosts and
the list of trusted authorities, and `down` changes them back. Use it only on a
computer for tests.
"""

import http.client
import http.server
import json
import os
import shutil
import signal
import ssl
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path("/run/pretend-lets-encrypt")
SPACE = "authority"
OURS, THEIRS = "10.77.0.1", "10.77.0.2"
# Their names, and the port of the Pebble behind each.
PLACES = {"acme-v02.api.letsencrypt.org": 14000, "acme-staging-v02.api.letsencrypt.org": 14001}
MARK = "# pretend-lets-encrypt"
# Caddy asks this one if Let's Encrypt refuses. A test never should.
NOBODY = ["acme.zerossl.com", "api.zerossl.com"]
TRUSTED = Path("/usr/local/share/ca-certificates")


def run(*command, may_fail=False, **options):
    done = subprocess.run([str(part) for part in command], capture_output=True, text=True, **options)
    if done.returncode and not may_fail:
        sys.exit(f"{' '.join(map(str, command[:4]))} failed: {done.stderr.strip()}")
    return done.stdout


def make_certificates():
    """For the addresses of the two authorities, from one that only this computer knows."""
    key = ["-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes"]
    run("openssl", "req", "-x509", *key, "-keyout", "ca.key", "-out", "ca.pem", "-subj", "/CN=Pretend authority of the authority", "-days", "30", cwd=HERE)
    run("openssl", "req", *key, "-keyout", "site.key", "-out", "site.csr", "-subj", "/CN=pretend", cwd=HERE)
    (HERE / "names").write_text("subjectAltName=" + ",".join(f"DNS:{name}" for name in PLACES) + "\n")
    run("openssl", "x509", "-req", "-in", "site.csr", "-CA", "ca.pem", "-CAkey", "ca.key", "-days", "30", "-extfile", "names", "-out", "site.pem", cwd=HERE)


def up(pebble, names):
    down()
    HERE.mkdir(mode=0o700)
    make_certificates()
    run("ip", "netns", "add", SPACE)
    run("ip", "link", "add", "authority0", "type", "veth", "peer", "name", "eth0", "netns", SPACE)
    run("ip", "address", "add", f"{OURS}/24", "dev", "authority0")
    run("ip", "link", "set", "authority0", "up")
    run("ip", "-n", SPACE, "address", "add", f"{THEIRS}/24", "dev", "eth0")
    run("ip", "-n", SPACE, "link", "set", "eth0", "up")
    run("ip", "-n", SPACE, "link", "set", "lo", "up")
    # `ip netns exec` puts these two files in the place of those in /etc.
    etc = Path("/etc/netns") / SPACE
    etc.mkdir(parents=True)
    (etc / "hosts").write_text("127.0.0.1 localhost\n" + "".join(f"{OURS} {name}\n" for name in names))
    (etc / "resolv.conf").write_text("nameserver 127.0.0.1\n")
    with open("/etc/hosts", "a") as hosts:
        hosts.writelines(f"{OURS} {name} {MARK}\n" for name in names)
        hosts.writelines(f"{THEIRS} {name} {MARK}\n" for name in PLACES)
        hosts.writelines(f"0.0.0.0 {name} {MARK}\n" for name in NOBODY)
    with open(HERE / "log", "w") as log:
        command = ["ip", "netns", "exec", SPACE, sys.executable, __file__, "serve", shutil.which(pebble) or pebble]
        server = subprocess.Popen(command, stdout=log, stderr=log, start_new_session=True)
    (HERE / "pid").write_text(str(server.pid))
    trust = ssl.create_default_context(cafile=HERE / "ca.pem")
    roots = {}
    for name in PLACES:
        for _ in range(100):
            try:
                urllib.request.urlopen(f"https://{name}/directory", context=trust, timeout=5).read()
                roots[name] = urllib.request.urlopen(f"https://{name}/pretend-root", context=trust, timeout=5).read()
                break
            except OSError as error:
                problem = error
                time.sleep(0.1)
        else:
            sys.exit(f"{name} doesn't answer: {problem}\n{(HERE / 'log').read_text()}")
    shutil.copy(HERE / "ca.pem", TRUSTED / "pretend-authority.crt")
    (TRUSTED / "pretend-lets-encrypt.crt").write_bytes(roots["acme-v02.api.letsencrypt.org"])
    run("update-ca-certificates")


def down():
    if (HERE / "pid").exists():
        try:
            os.killpg(int((HERE / "pid").read_text()), signal.SIGTERM)
        except ProcessLookupError:
            pass
    run("ip", "link", "delete", "authority0", may_fail=True)
    run("ip", "netns", "delete", SPACE, may_fail=True)
    shutil.rmtree(Path("/etc/netns") / SPACE, ignore_errors=True)
    shutil.rmtree(HERE, ignore_errors=True)
    hosts = Path("/etc/hosts")
    lines = hosts.read_text().splitlines(keepends=True)
    if any(MARK in line for line in lines):
        hosts.write_text("".join(line for line in lines if MARK not in line))
    ours = [path for path in TRUSTED.glob("pretend-*.crt")]
    for path in ours:
        path.unlink()
    if ours:
        run("update-ca-certificates", "--fresh")


class Front(http.server.BaseHTTPRequestHandler):
    """Passes each request on to the Pebble of its host. Only the address of the
    directory differs: it is /directory at Let's Encrypt, and /dir at Pebble."""

    protocol_version = "HTTP/1.1"

    def answer(self):
        port = PLACES.get(self.headers.get("Host", ""))
        if port is None:
            return self.send_error(404)
        path = {"/directory": "/dir"}.get(self.path, self.path)
        if path == "/pretend-root":
            port, path = port + 1000, "/roots/0"
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        trust = ssl.create_default_context()
        trust.check_hostname, trust.verify_mode = False, ssl.CERT_NONE
        there = http.client.HTTPSConnection("127.0.0.1", port, timeout=30, context=trust)
        there.request(self.command, path, body, {name: value for name, value in self.headers.items() if name.lower() != "connection"})
        reply = there.getresponse()
        data = reply.read()
        self.send_response_only(reply.status)
        for name, value in reply.getheaders():
            if name.lower() not in ("content-length", "transfer-encoding", "connection"):
                self.send_header(name, value)
        if reply.status != 204:
            self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
        print(self.headers["Host"], self.command, self.path, reply.status, flush=True)

    do_GET = do_HEAD = do_POST = answer


def serve(pebble):
    """Runs in the namespace."""
    env = dict(os.environ, PEBBLE_VA_NOSLEEP="1", PEBBLE_AUTHZREUSE="0")
    for port in PLACES.values():
        config = {
            "listenAddress": f"127.0.0.1:{port}",
            "managementListenAddress": f"127.0.0.1:{port + 1000}",
            "certificate": "site.pem",
            "privateKey": "site.key",
            "httpPort": 80,
            "tlsPort": 443,
            "retryAfter": {"authz": 1, "order": 1},
            "keyAlgorithm": "ecdsa",
            "profiles": {"default": {"description": "for tests", "validityPeriod": 90 * 24 * 3600}},
        }
        (HERE / f"{port}.json").write_text(json.dumps({"pebble": config}))
        subprocess.Popen([pebble, "-config", f"{port}.json"], cwd=HERE, env=env)
    trust = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    trust.load_cert_chain(HERE / "site.pem", HERE / "site.key")
    server = http.server.ThreadingHTTPServer((THEIRS, 443), Front)
    server.socket = trust.wrap_socket(server.socket, server_side=True)
    server.serve_forever()


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["up", pebble, *names] if names:
            up(pebble, names)
        case ["down"]:
            down()
        case ["serve", pebble]:
            serve(pebble)
        case _:
            sys.exit(__doc__)
