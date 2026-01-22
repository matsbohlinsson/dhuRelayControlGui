/* global bootstrap, APP_CONFIG */
const statusDot = document.getElementById("statusDot");
const statusText = document.getElementById("statusText");
const refreshBtn = document.getElementById("refreshBtn");
const allOffBtn = document.getElementById("allOffBtn");
const allOnBtn = document.getElementById("allOnBtn");

const toastEl = document.getElementById("toast");
const toastBody = document.getElementById("toastBody");
const toastTime = document.getElementById("toastTime");
const toast = new bootstrap.Toast(toastEl, { delay: 2500 });

const relayTimerEl = document.getElementById("relayTimer");
let relayTimerStartMs = Date.now();
function resetRelayTimer() {
  relayTimerStartMs = Date.now();
  if (relayTimerEl) relayTimerEl.textContent = "0 s";
}
function tickRelayTimer() {
  if (!relayTimerEl) return;
  const seconds = Math.floor((Date.now() - relayTimerStartMs) / 1000);
  relayTimerEl.textContent = `${seconds} s`;
}

function setStatus(ok, text) {
  statusDot.classList.remove("status-ok", "status-bad", "status-unknown");
  statusDot.classList.add(ok === true ? "status-ok" : ok === false ? "status-bad" : "status-unknown");
  statusText.textContent = text;
}

function nowLabel() {
  const d = new Date();
  return d.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

function showToast(msg) {
  toastTime.textContent = nowLabel();
  toastBody.textContent = msg;
  toast.show();
}

async function apiGet(path) {
  const r = await fetch(path, { cache: "no-store" });
  if (!r.ok) throw new Error(`GET ${path} -> ${r.status}`);
  return r.json();
}

async function apiPost(path, body) {
  const r = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body ?? {}),
  });
  const data = await r.json().catch(() => ({}));
  if (!r.ok || data.ok === false) {
    throw new Error(data.error || `POST ${path} -> ${r.status}`);
  }
  return data;
}

function setToggle(id, on) {
  const el = document.getElementById(`relay${id}`);
  if (!el) return;
  el.checked = !!on;
}

async function loadStates() {
  try {
    const states = await apiGet("/api/relays");
    Object.entries(states).forEach(([k, v]) => setToggle(Number(k), Number(v) === 1));
    setStatus(true, "online");
  } catch (e) {
    setStatus(false, "offline");
    showToast(`Could not read status: ${e.message}`);
  }
}

async function setRelay(id, on) {
  try {
    await apiPost(`/api/relays/${id}`, { value: on ? 1 : 0 });
    setToggle(id, on);
    setStatus(true, "online");
  } catch (e) {
    setToggle(id, !on); // revert in UI
    setStatus(false, "offline");
    showToast(`Relay #${id} error: ${e.message}`);
  }
}

async function setAll(on) {
  const ids = Array.from({ length: APP_CONFIG.relayCount }, (_, i) => i + 1);
  for (const id of ids) {
    // sequential to avoid spamming usbrelay too hard
    await setRelay(id, on);
  }
  showToast(on ? "All relays ON" : "All relays OFF");
}

function wireRelays() {
  document.querySelectorAll(".relay-toggle").forEach((el) => {
    el.addEventListener("change", async (ev) => {
      const id = Number(ev.target.dataset.relayId);
      const on = !!ev.target.checked;
      resetRelayTimer();
      await setRelay(id, on);
    });
  });
}

function wireActions() {
  document.querySelectorAll(".action-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const id = Number(btn.dataset.actionId);
      try {
        await apiPost(`/api/actions/${id}`, {});
        showToast(`Action ${id + 1} ran`);
      } catch (e) {
        showToast(`Action error: ${e.message}`);
      }
    });
  });
}

refreshBtn.addEventListener("click", loadStates);
allOffBtn.addEventListener("click", () => setAll(false));
allOnBtn.addEventListener("click", () => setAll(true));

wireRelays();
wireActions();
resetRelayTimer();
loadStates();

// Keep UI in sync
setInterval(loadStates, 3000);

// Update relay click timer UI
setInterval(tickRelayTimer, 250);

