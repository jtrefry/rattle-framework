#!/usr/bin/env node
// SPDX-License-Identifier: MIT
//
// Use the app in main.rt as a person would: in Chrome, with a passkey. Run it
// in the app's folder, with the `PG...` settings of a PostgreSQL server that
// has no records yet. With `--https`, the app encrypts its connections itself.
// Needs Node 22.19 or later, and npm to fetch TypeScript.
//
//     node libs/rattle-framework/tests/together/check.mjs bazel-bin/my-app [--https] [chrome]

import { execFileSync } from "node:child_process";
import { createHash, X509Certificate } from "node:crypto";
import { mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { createServer as createSecureServer } from "node:https";
import { createServer } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { getCACertificates, setDefaultCACertificates } from "node:tls";

import { check, finish, freePort, open, start, stop, until } from "./browser.mjs";

const words = process.argv.slice(2);
const isSecure = words.includes("--https");
const [program, chrome = "google-chrome"] = words.filter((word) => word !== "--https");
const here = import.meta.dirname;
const work = mkdtempSync(join(tmpdir(), "together-"));

/** The browser's code, checked against the routes of the app. */
function build() {
  const client = execFileSync(program, ["typescript"], { encoding: "utf8" });
  writeFileSync(join(work, "page.ts"), client + readFileSync(join(here, "page.ts"), "utf8"));
  writeFileSync(join(work, "package.json"), '{"private":true,"type":"module"}');
  const run = (command, ...words) => execFileSync(command, words, { cwd: work, stdio: ["ignore", "inherit", "inherit"] });
  run("npm", "install", "--silent", "--no-audit", "--no-fund", "typescript@5.9.3");
  run("npx", "tsc", "--strict", "--noUncheckedIndexedAccess", "--exactOptionalPropertyTypes", "--target", "es2022", "--module", "esnext",
    "--moduleResolution", "bundler", "--lib", "es2022,dom,dom.iterable", "--outDir", "assets", "page.ts");
}

/** A mail program that is away until it is asked to come. */
function mailProgram(port) {
  const mails = [];
  const server = createServer((socket) => {
    let mail;
    socket.on("error", () => {});
    socket.write("220 ready\r\n");
    socket.on("data", (data) => {
      if (mail !== undefined) {
        mail += data;
        if (mail.endsWith("\r\n.\r\n")) {
          mails.push(mail);
          mail = undefined;
          socket.write("250 ok\r\n");
        }
      } else if (/^data/i.test(data)) {
        mail = "";
        socket.write("354 go\r\n");
      } else {
        socket.write("250 ok\r\n");
      }
    });
  });
  return { mails, come: () => new Promise((done) => server.listen(port, "127.0.0.1", done)) };
}

/**
 * A certificate for `localhost` and its key, from an authority of its own. Each of
 * the three is a file.
 */
function certificate(name) {
  const file = (end) => join(work, `${name}${end}`);
  const openssl = (...words) => execFileSync("openssl", words, { stdio: "pipe" });
  const key = ["-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes"];
  openssl("req", "-x509", ...key, "-keyout", file("-ca.key"), "-out", file("-ca.pem"), "-subj", `/CN=${name}`, "-days", "2",
    "-addext", "keyUsage=critical,keyCertSign");
  openssl("req", "-x509", ...key, "-keyout", file(".key"), "-out", file(".pem"), "-subj", "/CN=localhost", "-days", "2",
    "-CA", file("-ca.pem"), "-CAkey", file("-ca.key"), "-addext", "subjectAltName=DNS:localhost",
    "-addext", "basicConstraints=critical,CA:FALSE");
  return { key: file(".key"), own: file(".pem"), authority: file("-ca.pem") };
}

/** A weather service on `https://`, with Node's TLS. */
async function weatherService(name, sky) {
  const { key, own, authority } = certificate(name);
  const service = { asked: 0, version: "", authority };
  const options = { key: readFileSync(key), cert: readFileSync(own) };
  const server = createSecureServer(options, (request, answer) => {
    service.asked += 1;
    service.version = request.socket.getProtocol();
    // Without a length, Node sends this in chunks.
    answer.writeHead(200, { "Content-Type": "application/json" });
    answer.write('{"sky":');
    answer.end(JSON.stringify(sky) + "}");
  });
  server.on("tlsClientError", () => {});
  await new Promise((done) => server.listen(0, "127.0.0.1", done));
  service.url = `https://localhost:${server.address().port}/today`;
  return service;
}

await finish(async () => {
  build();
  const [port, mailPort] = [await freePort(), await freePort()];
  const [weather, stranger] = [await weatherService("weather", "sunny, 31 °C"), await weatherService("stranger", "a lie")];
  const files = join(work, "files");
  mkdirSync(files);
  const settings = {
    PORT: String(port),
    MAIL_PORT: String(mailPort),
    SESSION_KEY: "only for this test, only for this test",
    API_KEYS: "counter:only-for-this-test",
    ASSETS: join(work, "assets"),
    FILES: files,
    AUTHORITIES: weather.authority,
    WEATHER: weather.url,
  };
  let [home, door, keys] = [`http://localhost:${port}`, `http://localhost:${port}`, []];
  if (isSecure) {
    const { key, own, authority } = certificate("app");
    const plainPort = String(await freePort());
    Object.assign(settings, { CERTIFICATE: own, CERTIFICATE_KEY: key, PLAIN_PORT: plainPort });
    const owner = new X509Certificate(readFileSync(own)).publicKey.export({ type: "spki", format: "der" });
    // People come to the address without encryption.
    [home, door, keys] = [`https://localhost:${port}`, `http://localhost:${plainPort}`, [createHash("sha256").update(owner).digest("base64")]];
    setDefaultCACertificates([...getCACertificates("default"), readFileSync(authority, "utf8")]);
  }
  const serve = async (more = {}) => {
    const app = start(program, [], { ...settings, ...more });
    await until("the app starts", async () => {
      check(app.exitCode === null, app.said);
      return (await fetch(`${home}/health`)).ok;
    });
    return app;
  };
  let app = await serve();
  const mail = mailProgram(mailPort);

  const tab = await open(chrome, `${door}/welcome?from=door`, keys);
  check((await tab.run("location.href")) === `${home}/welcome?from=door`, `Chrome is at ${await tab.run("location.href")}`);
  if (isSecure) {
    const { protocol, keyExchangeGroup, cipher } = tab.encryption();
    check(protocol === "TLS 1.3" && keyExchangeGroup === "X25519MLKEM768", `${protocol} with ${keyExchangeGroup}`);
    console.log(`ok      from http:// to https://, with ${keyExchangeGroup} and ${cipher}`);
  }
  await tab.send("WebAuthn.enable");
  const device = { protocol: "ctap2", transport: "internal", hasResidentKey: true, hasUserVerification: true, isUserVerified: true };
  await tab.send("WebAuthn.addVirtualAuthenticator", { options: { ...device, automaticPresenceSimulation: true } });
  await until("the browser's code", () => tab.run("typeof signUp === 'function'"));

  check((await tab.run('refusal(save("one", "a"))')) === 401, "a stranger can write");
  await tab.run('signUp("ana")');
  console.log("ok      sign up with a passkey");

  await tab.run('save("one", "<b>water</b> the ferns")');
  await tab.run('save("one", "<b>water</b> the ferns!")');
  await tab.run('save("two", "feed the snake")');
  // The routes refuse a hidden path, and the store a name that it cannot keep.
  check((await tab.run('refusal(save("a/../b", "x"))')) === 404, "a name that is a path");
  check((await tab.run('refusal(save("a b", "x"))')) === 400, "a name that cannot be kept");
  check((await tab.run('ask("ana")')) === 2 && (await tab.run('ask("ben")')) === 0, "the socket counts the notes");
  console.log("ok      notes, and a question over a WebSocket");

  const picture = await tab.run("send(90000)");
  check(picture.bytes === 90000 && statSync(join(files, picture.name)).size === 90000, "the picture is there");
  check((await tab.run("refusal(send(100001))")) === 413, "a picture can be too large");
  check(readdirSync(files).length === 1, `something is left over: ${readdirSync(files)}`);
  console.log("ok      a picture, and none that is too large");

  const count = (headers) => fetch(`${home}/api/count/ana`, { headers });
  check((await count({})).status === 401 && (await count({ Authorization: "Bearer only-for-this-tesT" })).status === 401, "no key");
  check((await (await count({ Authorization: "Bearer only-for-this-test" })).json()).notes === 2, "a program with a key");
  console.log("ok      a route for programs with a key");

  check((await tab.run('api("GET /weather")')).sky === "sunny, 31 °C", "what the service says");
  check(weather.asked === 1 && weather.version === "TLSv1.3", `asked ${weather.asked} times, with ${weather.version}`);
  console.log("ok      a question to another service, over https://");

  // The mail program was away until now, and the app stops in between. The two
  // mails must come all the same, and no more than two.
  check((await stop(app)) === 0, `it did not stop well: ${app.said}`);
  await mail.come();
  app = await serve();
  await until("the mails", () => mail.mails.length === 2);
  check(mail.mails.every((text) => text.includes("Subject: A new note\r\n")), mail.mails[0]);
  await tab.send("Page.reload");
  await until("still signed in", () => tab.run('document.body.innerText.includes("Welcome")'));
  await tab.run('(() => { const link = document.createElement("a"); link.href = "/"; document.body.append(link); link.click(); })()');
  await until("the notes", () => tab.run('document.body.innerText.includes("<b>water</b> the ferns!")'));
  console.log("ok      after a restart: the session, the notes and the jobs");

  await until("the browser's code", () => tab.run("typeof signIn === 'function'"));
  await tab.run('api("POST /sign-out")').catch(() => {});
  check((await tab.run('refusal(save("three", "x"))')) === 401, "signed out");
  check((await tab.run('refusal(signIn("ben"))')) === 401, "somebody who never signed up");
  await tab.run('signIn("ana")');
  check((await tab.run('ask("ana")')) === 2, "signed in again");
  // Last, because the device now has another passkey in place of the first.
  check((await tab.run('refusal(signUp("ana"))')) === 409, "a name can be taken twice");
  console.log("ok      sign in with the passkey");

  check((await stop(app, "SIGINT")) === 0, `it did not stop well: ${app.said}`);
  app = await serve({ PER_MINUTE: "20", WEATHER: stranger.url });
  check((await tab.run('refusal(api("GET /weather"))')) === 503, "an answer from a service that can't prove who it is");
  check(stranger.asked === 0 && app.said.includes("no authority that this computer trusts has issued it"), app.said);
  console.log("ok      no question to a service that can't prove who it is");
  const answers = await Promise.all(Array.from({ length: 40 }, () => fetch(`${home}/welcome`)));
  const many = answers.filter((answer) => answer.status === 429).length;
  check(many >= 19 && many < 40, `${many} of 40 were too many`);
  check(mail.mails.length === 2, `${mail.mails.length} mails`);
  console.log("ok      too many requests, and no mail twice");
  rmSync(work, { recursive: true, force: true });
});
