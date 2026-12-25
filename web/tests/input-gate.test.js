import test from "node:test";
import assert from "node:assert/strict";
import { commandError, withInputGate } from "../lib/input-gate.js";

const warning = { code: "input_ack_required", warning: { version: 4, text: "Warning <test>" } };
const bindings = {
  code: "bindings_missing", message: "Check keys",
  missing: [
    { action: "A", label: "First", reason: "Unbound" },
    { action: "B", label: "Second", reason: "Conflict" },
  ],
};

function mockDialogs(t, onShow) {
  const previous = globalThis.document;
  t.after(() => { globalThis.document = previous; });
  globalThis.document = {
    body: { append() {} },
    createElement() {
      const fields = {};
      return {
        children: [],
        append(item) { this.children.push(item); },
        after(...items) { this.siblings = items; },
        setAttribute() {},
        querySelector(key) { return fields[key] ??= document.createElement(); },
        addEventListener(name, callback) { this[name] = callback; },
        showModal() { this.returnValue = onShow(fields); this.close(); },
        remove() {},
      };
    },
  };
}

test("accept acknowledges the displayed version before retrying the same input", async (t) => {
  const calls = [];
  const dialogs = [];
  mockDialogs(t, fields => { dialogs.push(fields); return "confirm"; });
  const input = { raw_input: "dock" };
  const send = async (type, payload) => {
    calls.push([type, payload]);
    if (calls.length === 1) throw commandError(warning);
    if (calls.length === 3) throw commandError(bindings);
    return "ok";
  };
  const command = ["command.submit_input", input];
  assert.equal(await withInputGate(send, () => 1, ...command), "ok");
  assert.deepEqual(calls, [command, ["command.ack_input", { version: 4 }], command, command]);
  assert.equal(dialogs[0].p.textContent, warning.warning.text);
  assert.equal(dialogs[0][".primary"].textContent, "Accept");
  assert.equal(dialogs[1][".primary"].textContent, "Retry");
  const [list, guide] = dialogs[1].p.siblings;
  assert.deepEqual(list.children.map(item => item.textContent), ["First (A) — Unbound", "Second (B) — Conflict"]);
  assert.match(guide.href, /docs\/user\/bindings-setup\.md$/);
});

for (const scenario of ["cancel", "reconnect", "timeout", "ack failure"]) {
  test(scenario + " prevents replay", async (t) => {
    let socket = 1;
    let calls = 0;
    mockDialogs(t, () => {
      if (scenario === "reconnect") socket++;
      return scenario === "cancel" ? "" : "confirm";
    });
    const send = async () => {
      calls++;
      if (scenario === "timeout" || calls > 1) throw new Error("Failed");
      throw commandError(warning);
    };
    await assert.rejects(withInputGate(send, () => socket, "command.dispatch_travel", {}),
      /Failed|Command cancelled|Connection changed/);
    assert.equal(calls, scenario === "ack failure" ? 2 : 1);
  });
}
