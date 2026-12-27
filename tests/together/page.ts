
// What tests/together/check.mjs does in the browser. It puts the client that
// `rattle-framework-typescript` makes above this, in the same file.

const text = (bytes: ArrayBuffer) =>
  btoa(String.fromCharCode(...new Uint8Array(bytes))).replaceAll("+", "-").replaceAll("/", "_").replaceAll("=", "");
const bytes = (text: string) =>
  Uint8Array.from(atob(text.replaceAll("-", "+").replaceAll("_", "/")), (letter) => letter.charCodeAt(0));

async function signUp(name: string) {
  const { challenge, site } = await api("POST /challenge");
  const made = (await navigator.credentials.create({
    publicKey: {
      challenge: bytes(challenge),
      rp: { id: site, name: "Notebook" },
      user: { id: new TextEncoder().encode(name), name, displayName: name },
      pubKeyCredParams: [{ type: "public-key", alg: -7 }],
      attestation: "none",
      authenticatorSelection: { residentKey: "required", userVerification: "required" },
    },
  })) as PublicKeyCredential;
  const answer = made.response as AuthenticatorAttestationResponse;
  return api("POST /sign-up", { name, client: text(answer.clientDataJSON), device: text(answer.getAuthenticatorData()) });
}

async function signIn(name: string) {
  const { challenge, site } = await api("POST /challenge");
  const made = (await navigator.credentials.get({
    publicKey: { challenge: bytes(challenge), rpId: site, userVerification: "required" },
  })) as PublicKeyCredential;
  const answer = made.response as AuthenticatorAssertionResponse;
  return api("POST /sign-in", {
    name,
    client: text(answer.clientDataJSON),
    device: text(answer.authenticatorData),
    signature: text(answer.signature),
  });
}

const save = (id: string, note: string) => api("PUT /notes/{id}", { text: note }, { path: { id } });

function send(size: number) {
  const form = new FormData();
  form.append("picture", new Blob([new Uint8Array(size)]), "../../snake.png");
  return api("POST /pictures", form);
}

/** Ask over the WebSocket, and wait for the answer. */
const ask = (name: string) =>
  new Promise<number>((done, failed) => {
    const live = connect("/live", ({ notes }) => {
      live.socket.close();
      done(notes);
    });
    live.socket.addEventListener("open", () => live.send({ name }));
    live.socket.addEventListener("error", failed);
  });

/** What a call was refused with. */
const refusal = (call: Promise<unknown>) =>
  call.then(() => 0, (error: unknown) => (error instanceof ApiError ? error.status : -1));

Object.assign(window, { signUp, signIn, save, send, ask, refusal, api });
