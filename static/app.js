const form = document.getElementById("patient-form");
const queueEl = document.getElementById("queue");
const statsEl = document.getElementById("stats");
const errorEl = document.getElementById("form-error");

async function loadStats() {
  try {
    const res = await fetch("/api/stats");
    const data = await res.json();
    statsEl.innerHTML = Object.entries(data)
      .map(([level, count]) => `<span class="stat-chip">${level}: ${count}</span>`)
      .join("");
  } catch (e) {
    statsEl.innerHTML = "";
  }
}

async function loadQueue() {
  queueEl.innerHTML = "<p class='empty'>Loading…</p>";
  try {
    const res = await fetch("/api/patients");
    const patients = await res.json();
    if (!patients.length) {
      queueEl.innerHTML = "<p class='empty'>No patients registered yet.</p>";
      return;
    }
    queueEl.innerHTML = patients
      .map(
        (p) => `
      <div class="patient-card">
        <div class="patient-info">
          <h3>${escapeHtml(p.name)}</h3>
          <p>Age: ${p.age ?? "—"} · HR: ${p.heart_rate ?? "—"} bpm · Temp: ${p.temperature ?? "—"}°C · BP: ${p.systolic_bp ?? "—"} · SpO2: ${p.spo2 ?? "—"}%</p>
          ${p.symptoms ? `<p>Symptoms: ${escapeHtml(p.symptoms)}</p>` : ""}
          <p class="reasons">${escapeHtml(p.reasons || "")}</p>
          <button class="remove-btn" data-id="${p.id}">Remove</button>
        </div>
        <span class="badge ${p.priority_level}">${p.priority_level} · ${p.priority_score}</span>
      </div>
    `
      )
      .join("");

    document.querySelectorAll(".remove-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        await fetch(`/api/patients/${btn.dataset.id}`, { method: "DELETE" });
        loadQueue();
        loadStats();
      });
    });
  } catch (e) {
    queueEl.innerHTML = "<p class='empty'>Could not load patients.</p>";
  }
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  errorEl.textContent = "";
  const fd = new FormData(form);
  const payload = Object.fromEntries(fd.entries());

  try {
    const res = await fetch("/api/patients", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      errorEl.textContent = data.error || "Something went wrong.";
      return;
    }
    form.reset();
    loadQueue();
    loadStats();
  } catch (e) {
    errorEl.textContent = "Network error. Please try again.";
  }
});

loadQueue();
loadStats();
