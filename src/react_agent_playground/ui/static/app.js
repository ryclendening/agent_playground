const sessionId = crypto.randomUUID();
const form = document.querySelector("#chat-form");
const input = document.querySelector("#message");
const messages = document.querySelector("#messages");
const trace = document.querySelector("#trace");
const clear = document.querySelector("#clear");

function addMessage(role, content) {
  const node = document.createElement("article");
  node.className = `message ${role}`;
  node.innerHTML = `<strong>${role}</strong><p></p>`;
  node.querySelector("p").textContent = content;
  messages.appendChild(node);
  messages.scrollTop = messages.scrollHeight;
}

function renderTrace(events) {
  trace.innerHTML = "";
  for (const event of events) {
    const node = document.createElement("details");
    node.open = true;
    node.innerHTML = `<summary>${event.kind}: ${event.label}</summary><pre></pre>`;
    node.querySelector("pre").textContent = JSON.stringify(event.payload, null, 2);
    trace.appendChild(node);
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message) return;

  addMessage("user", message);
  input.value = "";
  addMessage("assistant", "Thinking...");
  const pending = messages.lastElementChild;

  const response = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      session_id: sessionId,
      message,
      trace_model: document.querySelector("#trace-model").checked,
      trace_tools: document.querySelector("#trace-tools").checked,
      trace_context: document.querySelector("#trace-context").checked,
    }),
  });

  const data = await response.json();
  pending.querySelector("p").textContent = data.answer || "No answer returned.";
  renderTrace(data.trace || []);
});

clear.addEventListener("click", async () => {
  await fetch(`/api/sessions/${sessionId}`, { method: "DELETE" });
  messages.innerHTML = "";
  trace.innerHTML = "";
});
