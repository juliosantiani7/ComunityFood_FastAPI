document.querySelectorAll("[data-auto-submit]").forEach(el => el.addEventListener("change", () => el.form.requestSubmit()));
document.querySelectorAll("[data-confirm]").forEach(form => form.addEventListener("submit", e => {
  if (!confirm(form.dataset.confirm)) e.preventDefault();
}));
document.querySelectorAll(".show-password").forEach(button => button.addEventListener("click", () => {
  const input = button.parentElement.querySelector("input");
  input.type = input.type === "password" ? "text" : "password";
  button.textContent = input.type === "password" ? "Ver" : "Ocultar";
  button.setAttribute("aria-label", input.type === "password" ? "Mostrar contraseña" : "Ocultar contraseña");
}));
const link = document.querySelector("[data-invite-link]");
if (link) {
  link.textContent = new URL(link.getAttribute("href"), window.location.origin).href;
  document.querySelector("[data-copy-link]").addEventListener("click", async event => {
    try { await navigator.clipboard.writeText(link.href); event.target.textContent = "Enlace copiado"; }
    catch { event.target.textContent = "Selecciona y copia el enlace"; }
  });
}
document.querySelectorAll("[data-busy-form]").forEach(form => form.addEventListener("submit", () => {
  form.querySelector("button").textContent = "Analizando… espera a que termine";
  form.querySelector("button").disabled = true;
}));
const form = document.querySelector("#agent-form");
if (form) {
  const question = document.querySelector("#question");
  const chat = document.querySelector("#conversation");
  const ask = document.querySelector("#ask-button");
  document.querySelectorAll("[data-question]").forEach(button => button.addEventListener("click", () => {
    question.value = button.dataset.question; question.focus();
  }));
  function message(text, cls) {
    const element = document.createElement("div");
    element.className = cls;
    element.textContent = text; // El texto del modelo nunca se ejecuta como HTML.
    chat.appendChild(element); chat.scrollTop = chat.scrollHeight;
    return element;
  }
  form.addEventListener("submit", async event => {
    event.preventDefault();
    if (ask.disabled || !question.value.trim()) return;
    message(question.value, "user-message");
    ask.disabled = true; ask.textContent = "Consultando…";
    const loading = message("Consultando las reseñas autorizadas…", "assistant-message");
    try {
      const response = await fetch(form.action, { method: "POST", body: new FormData(form) });
      const result = await response.json();
      loading.textContent = result.error || result.answer;
      if (result.tools) message("Herramientas consultadas: " + result.tools.join(", "), "tool-note");
      question.value = "";
    } catch { loading.textContent = "No se pudo completar la consulta. Revisa la conexión e inténtalo de nuevo."; }
    finally { ask.disabled = false; ask.textContent = "Consultar →"; chat.scrollTop = chat.scrollHeight; }
  });
}
