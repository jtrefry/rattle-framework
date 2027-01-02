// SPDX-License-Identifier: MIT
//
// What check.mjs needs to use an app in a real browser. Needs Node 22.19 or
// later, and no packages.

import { spawn } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import { createServer } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";

export const wait = (time) => new Promise((done) => setTimeout(done, time));
const folder = mkdtempSync(join(tmpdir(), "chrome-"));
const programs = [];

/** Start a program that `finish` stops again. */
export function start(command, words, env) {
  const child = spawn(command, words, { env: { ...process.env, ...env }, stdio: ["ignore", "ignore", "pipe"] });
  child.said = "";
  child.stderr.on("data", (text) => (child.said += text));
  child.on("error", (error) => (child.said += error));
  programs.push(child);
  return child;
}

/** Wait until `check` gives something, for at most this many seconds. */
export async function until(what, check, seconds = 15) {
  const end = Date.now() + seconds * 1000;
  let last;
  while (Date.now() < end) {
    try {
      last = await check();
      if (last) return last;
    } catch (error) {
      last = error;
    }
    await wait(25);
  }
  throw new Error(`waited too long: ${what} (last: ${last})`);
}

export const freePort = () =>
  new Promise((done) => {
    const server = createServer().listen(0, "127.0.0.1", () => {
      const { port } = server.address();
      server.close(() => done(port));
    });
  });

/**
 * Chrome without a window, with one tab, over the DevTools protocol. It takes the
 * certificates with one of these public keys, whoever issued them.
 */
export async function open(chrome, url, keys = []) {
  const trusted = keys.length ? [`--ignore-certificate-errors-spki-list=${keys.join()}`] : [];
  const child = start(chrome, ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${folder}`, "--no-first-run", "--disable-gpu", ...trusted, "about:blank"]);
  const port = (await until("Chrome starts", () => child.said.match(/DevTools listening on ws:\/\/[^:]+:(\d+)/)))[1];
  const tabs = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  const socket = new WebSocket(tabs.find((tab) => tab.type === "page").webSocketDebuggerUrl);
  await new Promise((done, failed) => Object.assign(socket, { onopen: done, onerror: failed }));
  const waiting = new Map();
  const complaints = [];
  let [loads, encryption] = [0];
  socket.onmessage = ({ data }) => {
    const { id, method, params, result, error } = JSON.parse(data);
    if (id) waiting.get(id)(error ? { error } : result);
    if (method === "Page.loadEventFired") loads += 1;
    if (method === "Network.responseReceived" && params.type === "Document") encryption = params.response.securityDetails;
    if (method === "Runtime.exceptionThrown") complaints.push(params.exceptionDetails.exception?.description ?? params.exceptionDetails.text);
    // Chrome asks for an icon by itself, and the example has none.
    if (method === "Log.entryAdded" && params.entry.level === "error" && !params.entry.url?.endsWith("/favicon.ico")) complaints.push(`${params.entry.text} ${params.entry.url ?? ""}`);
  };
  let count = 0;
  const send = (method, params = {}) =>
    new Promise((done) => {
      waiting.set((count += 1), done);
      socket.send(JSON.stringify({ id: count, method, params }));
    });
  const run = async (expression) => {
    const { result, exceptionDetails, error } = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true, userGesture: true });
    if (error || exceptionDetails) throw new Error(`${expression}: ${error?.message ?? exceptionDetails.exception?.description}`);
    return result.value;
  };
  for (const part of ["Page", "Runtime", "Log", "Network"]) await send(`${part}.enable`);
  await send("Page.navigate", { url });
  await until("the first page", () => loads === 1);
  return { run, send, complaints, loads: () => loads, encryption: () => encryption };
}

export function check(condition, message) {
  if (!condition) throw new Error(message);
}

/** Tell a program to stop, as a service manager does, and give its exit code. */
export async function stop(child, signal = "SIGTERM") {
  if (child.exitCode === null && child.signalCode === null && child.pid) {
    const gone = new Promise((done) => child.on("exit", done));
    child.kill(signal);
    await Promise.race([gone, wait(5000)]);
  }
  return child.exitCode;
}

/** Run a test, and clean up after it. */
export async function finish(test) {
  let failed;
  try {
    await test();
  } catch (error) {
    failed = error;
  }
  for (const child of programs.reverse()) {
    await stop(child);
  }
  if (failed) {
    console.log(`FAILED  ${failed.message}`);
  }
  // Chrome's helpers may still write there for a moment after Chrome has ended.
  await until("the folder of Chrome is gone", () => {
    rmSync(folder, { recursive: true, force: true });
    return true;
  });
  process.exit(failed ? 1 : 0);
}
