export function commandError(payload) {
  const error = new Error(payload.message || payload.error_message || "Backend command failed.");
  error.payload = payload;
  return error;
}

// Only an explicit gate rejection is safe to retry. A timeout may mean the
// command already ran, and a replacement socket may target another node.
export async function withInputGate(send, currentSocket, type, payload) {
  const socket = currentSocket();
  function checkSession() {
    if (socket !== currentSocket()) throw new Error("Connection changed. Submit the command again.");
  }
  while (true) {
    checkSession();
    try {
      return await send(type, payload);
    } catch (error) {
      const gate = error.payload;
      const needsAck = gate?.code === "input_ack_required";
      if (!needsAck && gate?.code !== "bindings_missing") throw error;
      if (!await confirmInput(gate, needsAck)) throw new Error("Command cancelled.");
      if (needsAck) {
        checkSession();
        await send("command.ack_input", { version: gate.warning.version });
      }
    }
  }
}

function confirmInput(gate, needsAck) {
  const dialog = document.createElement("dialog");
  dialog.className = "token-dialog input-gate";
  const title = needsAck ? gate.warning.title : "Missing bindings";
  dialog.setAttribute("aria-label", title);
  dialog.innerHTML = `
    <form method="dialog" class="token-dialog-card">
      <h2 class="token-dialog-title"></h2>
      <p></p>
      <div class="token-dialog-actions">
        <button class="btn ghost" value="cancel" autofocus>Cancel</button>
        <button class="btn primary" value="confirm"></button>
      </div>
    </form>`;
  dialog.querySelector("h2").textContent = title;
  dialog.querySelector(".primary").textContent = needsAck ? "I understand, continue" : "Retry";
  const body = dialog.querySelector("p");
  if (needsAck) {
    const { lead, bullets, link, footnote } = gate.warning;
    body.textContent = lead;
    const list = document.createElement("ul");
    bullets.forEach((text, index) => {
      const item = document.createElement("li");
      item.textContent = text;
      if (index === 1 && link.url.startsWith("https://forums.frontier.co.uk/")) {
        const source = document.createElement("a");
        source.href = link.url;
        source.target = "_blank";
        source.rel = "noopener";
        source.textContent = link.text;
        item.append(" ", source);
      }
      list.append(item);
    });
    const note = document.createElement("small");
    note.textContent = footnote;
    body.after(list, note);
  } else {
    body.textContent = gate.message;
    const list = document.createElement("ul");
    for (const { label, action, reason } of gate.missing) {
      const item = document.createElement("li");
      item.textContent = `${label} (${action}) — ${reason}`;
      list.append(item);
    }
    const guide = document.createElement("a");
    guide.href = "https://github.com/TheClooneyCollection/EDControlRoom/blob/main/docs/user/bindings-setup.md";
    guide.target = "_blank";
    guide.rel = "noopener noreferrer";
    guide.textContent = "Bindings setup guide";
    body.after(list, guide);
  }
  document.body.append(dialog);
  return new Promise((resolve) => {
    dialog.addEventListener("close", () => {
      dialog.remove();
      resolve(dialog.returnValue === "confirm");
    }, { once: true });
    dialog.showModal();
  });
}
