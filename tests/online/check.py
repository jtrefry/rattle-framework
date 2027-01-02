#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Puts an app online, by doing what docs/deploy.md says.

    python3 libs/rattle-framework/tests/online/check.py KIND PEBBLE CADDY

KIND is `web`, `api` or `both`, PEBBLE is the program that authority.py needs, and
CADDY is the Debian package of the Caddy project. Run this in the folder of an app
that is called my-app and that nobody has changed, on a computer that is only for
tests: it installs the app and Caddy as services.

The commands, the service and the settings come from the page itself. So if the page is
wrong, this fails. The name of the website is the only thing that is replaced.
"""

import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = "website.test"
PAGE = (HERE.parent.parent / "docs/deploy.md").read_text().replace("example.com", NAME)
SERVICE = Path("/etc/systemd/system/my-app.service")


def section(title):
    """What the page says under a heading, up to the next one of the same level or a
    higher one. A `#` in a block of code starts no heading."""
    level, is_code, found = 0, False, []
    for line in PAGE.splitlines(keepends=True):
        is_code ^= line.startswith("```")
        heading = None if is_code else re.match(r"(#+) (.*)", line)
        if heading and level and len(heading[1]) <= level:
            break
        if level:
            found.append(line)
        elif heading and heading[2] == title:
            level = len(heading[1])
    assert level, f"docs/deploy.md has no heading {title!r}"
    return "".join(found)


def block(title, language, number=0):
    found = re.findall(r"^```(\w*)\n(.*?)^```\n", section(title), re.M | re.S)
    blocks = [text for kind, text in found if kind == language]
    assert number < len(blocks), f"{title!r} has no block {number} of {language or 'plain text'}"
    return blocks[number]


def shell(commands):
    print(commands.strip(), flush=True)
    subprocess.run(["bash", "-euo", "pipefail", "-c", commands], check=True)


def read(*command, may_fail=False):
    done = subprocess.run(command, capture_output=True, text=True)
    if done.returncode and not may_fail:
        sys.exit(f"{' '.join(command)} failed: {done.stderr}\n{log()}")
    return done.stdout


def log():
    return subprocess.run(["sudo", "journalctl", "-u", "my-app", "--no-pager", "-o", "cat"], capture_output=True, text=True).stdout


def write(path, text):
    subprocess.run(["sudo", "tee", str(path)], input=text, text=True, stdout=subprocess.DEVNULL, check=True)


def wait_until(what, is_done, seconds=60):
    until = time.monotonic() + seconds
    while not is_done():
        if time.monotonic() > until:
            caddy = read("sudo", "journalctl", "-u", "caddy", "--no-pager", "-n", "30", "-o", "cat", may_fail=True)
            sys.exit(f"after {seconds} seconds: {what}\n--- my-app\n{log()}\n--- caddy\n{caddy}")
        time.sleep(0.2)


def start():
    shell(block("3. Make it a service", "sh"))


def answers(kind):
    """The two commands in the table of step 5, and whether their answers are right."""
    redirect, page = re.findall(r"^\| `(curl [^`]+)`", section("5. Check that it works"), re.M)
    if kind == "api":
        page = page.replace(f"https://{NAME}/", f"https://{NAME}/health")
    sent = read("bash", "-c", redirect, may_fail=True)
    code = read("bash", "-c", page, may_fail=True).strip()
    is_sent_on = " 308" in sent.split("\n")[0] and f"location: https://{NAME}/\r" in sent.lower().replace("\n", "\r")
    return is_sent_on and code == "200"


def from_outside(port):
    """Whether another computer can connect to this port."""
    probe = f"import socket; socket.create_connection(({NAME!r}, {port}), 3)"
    return subprocess.run(["sudo", "ip", "netns", "exec", "authority", sys.executable, "-c", probe], capture_output=True).returncode == 0


def with_a_proxy(kind, caddy):
    shell(block("1. Build the program", "sh"))
    shell(block("2. Write down the secrets", "sh"))
    if kind != "web":
        shell(block("2. Write down the secrets", "sh", 1))
    assert read("sudo", "stat", "-c", "%a %U", "/etc/my-app.env").strip() == "600 root"
    write(SERVICE, block("3. Make it a service", "ini"))
    start()
    wait_until("the app doesn't listen", lambda: "listening on http://127.0.0.1:8080" in log())
    shell(f"sudo dpkg --install {caddy} > /dev/null")
    write("/etc/caddy/Caddyfile", block("A proxy encrypts the connections", ""))
    shell(block("A proxy encrypts the connections", "sh"))
    wait_until("the website doesn't answer", lambda: answers(kind))
    assert from_outside(443) and not from_outside(8080), "the wrong ports are open"
    # The program is not the administrator.
    assert read("ps", "-o", "user=", "-C", "my-app").split() not in ([], ["root"])
    shell("sudo systemctl stop caddy my-app")


def without_a_proxy(kind):
    title = "The app encrypts the connections itself"
    shell(block(title, "sh"))
    shell(f"cp {HERE / kind}.rt src/main.rt")
    shell(block("1. Build the program", "sh"))
    service, more = block("3. Make it a service", "ini"), block(title, "ini")
    write(SERVICE, service.replace("[Service]\n", "[Service]\n" + more))
    # The same line, once from the test server and once from the real one.
    for_tests = block(title, "").strip()
    real = for_tests.replace("acme-staging-v02", "acme-v02")
    assert real != for_tests, for_tests
    count = lambda message: log().count(message)

    # First with the test server, whose certificates nobody trusts.
    start()
    wait_until("there is no certificate for tests", lambda: count(for_tests) == 1)
    untrusted = subprocess.run(["curl", "-sS", f"https://{NAME}/health"], capture_output=True, text=True)
    assert untrusted.returncode == 60, f"curl trusts the test server: {untrusted}"

    line = "Environment=CERTIFICATES=test\n"
    assert line in more
    write(SERVICE, service.replace("[Service]\n", "[Service]\n" + more.replace(line, "")))
    start()
    wait_until("there is no certificate", lambda: count(real) == 1)
    wait_until("the website doesn't answer", lambda: answers(kind))
    assert from_outside(443) and from_outside(80) and not from_outside(8080), "the wrong ports are open"
    assert read("ps", "-o", "user=", "-C", "my-app").split() not in ([], ["root"])

    # The app keeps its certificate when a new version comes, and nobody else can read it.
    shell(block("6. Install a new version", "sh"))
    wait_until("the website doesn't answer after an update", lambda: answers(kind))
    assert (count(for_tests), count(real)) == (1, 1), f"the app asked for another certificate\n{log()}"
    others = read("sudo", "find", "-L", "/var/lib/my-app/certificates", "-perm", "/077")
    assert not others, f"others can use these files: {others}"


def main(kind, pebble, caddy):
    assert Path.cwd().name == "my-app" and (HERE / f"{kind}.rt").is_file(), __doc__
    authority = ["sudo", sys.executable, str(HERE / "authority.py")]
    subprocess.run([*authority, "up", pebble, NAME], check=True)
    try:
        with_a_proxy(kind, caddy)
        print("\nIt works with a proxy.\n", flush=True)
        without_a_proxy(kind)
        print("\nIt works without a proxy.", flush=True)
    finally:
        subprocess.run([*authority, "down"], check=True)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
