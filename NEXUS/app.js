const titles = {
  workspace: "Workspace",
  dock: "Dock",
  intelligence: "Intelligence",
  knowledge: "Knowledge",
};

let toastTimer;

function showToast(message) {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.classList.add("is-visible");
  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => toast.classList.remove("is-visible"), 2400);
}

function showView(viewName) {
  document.querySelectorAll(".content > section").forEach((section) => {
    section.hidden = true;
  });

  if (viewName === "workspace") {
    document.querySelectorAll("[data-workspace-view]").forEach((section) => {
      section.hidden = false;
    });
  } else {
    document.getElementById(viewName).hidden = false;
  }

  document.querySelectorAll(".nav-item").forEach((item) => {
    item.classList.toggle("is-active", item.dataset.view === viewName);
  });

  document.getElementById("breadcrumb-title").textContent = titles[viewName];
  window.scrollTo({ top: 0, behavior: "smooth" });
}

document.querySelectorAll(".nav-item").forEach((item) => {
  item.addEventListener("click", () => showView(item.dataset.view));
});

document.querySelectorAll("[data-view]").forEach((item) => {
  if (item.classList.contains("nav-item")) return;
  item.addEventListener("click", () => showView(item.dataset.view));
});

const openDockButton = document.getElementById("open-dock");
if (openDockButton) {
  openDockButton.addEventListener("click", () => showView("dock"));
}

document.querySelectorAll(".dock-tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".dock-tab").forEach((item) => item.classList.remove("is-active"));
    tab.classList.add("is-active");

    document.querySelectorAll(".integration-card").forEach((card) => {
      card.classList.toggle("is-hidden", tab.dataset.filter !== "all" && card.dataset.type !== tab.dataset.filter);
    });
  });
});

document.querySelectorAll(".connect-action").forEach((button) => {
  button.addEventListener("click", () => {
    const card = button.closest(".integration-card");
    const integrationId = card.dataset.integration;
    fetch(`http://127.0.0.1:8000/api/dock/${integrationId}/connect`, { method: "POST" })
      .then((response) => response.json())
      .then((result) => {
        if (!result.connected) {
          showToast(result.detail || `${card.dataset.name} is unavailable`);
          return;
        }
        badgeForCard(card, "Connected");
        showToast(`${card.dataset.name} connected`);
      })
      .catch(() => showToast(`Could not reach the NEXUS Dock`));

    const badge = card.querySelector(".connection-badge");
    button.innerHTML = "Configure <span>→</span>";
    button.classList.remove("connect-action");
  });
});

document.querySelectorAll(".integration-action:not(.connect-action)").forEach((button) => {
  button.addEventListener("click", () => {
    const card = button.closest(".integration-card");
    const integrationId = card.dataset.integration;
    const actionMap = {
      sentinel: "dashboard",
      relocity: "archive.list",
      ldp: "portfolio",
    };
    const action = actionMap[integrationId];
    if (!action) {
      showToast(`${card.dataset.name} configuration will open here`);
      return;
    }
    fetch(`http://127.0.0.1:8000/api/dock/${integrationId}/execute`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action, payload: { limit: 5 } }),
    })
      .then((response) => {
        if (!response.ok) throw new Error("Execution failed");
        return response.json();
      })
      .then((result) => {
        if (integrationId === "sentinel") {
          showToast(`SENTINEL: ${result.kpis?.totalCustomers ?? 0} customer profiles loaded`);
        } else if (integrationId === "relocity") {
          showToast(`RELOCITY: ${result.count ?? 0} archive items accessible`);
        } else {
          showToast(`LDP: ${result.kpis?.borrowers ?? 0} demo borrowers available`);
        }
      })
      .catch(() => showToast(`${card.dataset.name} execution is unavailable`));
  });
});

document.querySelectorAll(".suggestion-card").forEach((card) => {
  card.addEventListener("click", () => {
    showView("intelligence");
    document.getElementById("prompt-input").value = card.dataset.prompt;
    document.getElementById("prompt-input").focus();
  });
});

document.querySelectorAll("[data-prompt]").forEach((button) => {
  if (button.classList.contains("suggestion-card")) return;
  button.addEventListener("click", () => {
    showView("intelligence");
    document.getElementById("prompt-input").value = button.dataset.prompt;
    document.getElementById("prompt-input").focus();
  });
});

const fieldPrompt = document.getElementById("field-prompt-input");
const fieldSend = document.getElementById("field-send");

fieldSend.addEventListener("click", () => {
  if (!fieldPrompt.value.trim()) {
    showToast("Enter a thought for NEXUS");
    fieldPrompt.focus();
    return;
  }
  showView("intelligence");
  document.getElementById("prompt-input").value = fieldPrompt.value;
  fieldPrompt.value = "";
});

fieldPrompt.addEventListener("keydown", (event) => {
  if (event.key === "Enter") fieldSend.click();
});

document.querySelectorAll(".system-row").forEach((row) => {
  row.addEventListener("click", () => showToast(`${row.dataset.system} is healthy and ready`));
});

document.getElementById("send-prompt").addEventListener("click", () => {
  const input = document.getElementById("prompt-input");
  if (!input.value.trim()) {
    showToast("Enter a question for NEXUS");
    input.focus();
    return;
  }
  const query = input.value.trim();
  fetch("http://127.0.0.1:8000/api/intelligence/process", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query }),
  })
    .then((response) => {
      if (!response.ok) throw new Error("Intelligence request failed");
      return response.json();
    })
    .then((result) => renderIntelligenceResult(result))
    .catch(() => showToast("NEXUS native intelligence is unavailable"));
});

function renderIntelligenceResult(result) {
  const empty = document.getElementById("intelligence-empty");
  const panel = document.getElementById("intelligence-result");
  const title = document.getElementById("intelligence-response-title");
  const confidence = document.getElementById("intelligence-confidence");
  const route = document.getElementById("intelligence-route");
  const evidence = document.getElementById("intelligence-evidence");

  empty.hidden = true;
  panel.hidden = false;
  title.textContent = result.response;
  confidence.innerHTML = `<i></i>${Math.round((result.intent?.confidence || 0) * 100)}% intent`;
  route.innerHTML = `
    <span>Intent: ${result.intent?.intent || "general"}</span>
    <span>Route: ${result.route?.integration || "NEXUS"}</span>
    <span>Action: ${result.route?.action || "status"}</span>
  `;

  const evidenceRows = (result.evidence || []).map((item) =>
    `<div><strong>${item.title}</strong><span>${item.source} · ${Math.round(item.score * 100)}%</span></div>`
  );
  const limitations = (result.limitations || []).map((item) =>
    `<div><strong>Limitation</strong><span>${item}</span></div>`
  );
  evidence.innerHTML = evidenceRows.concat(limitations).join("");
}

function badgeForCard(card, label) {
  const badge = card.querySelector(".connection-badge");
  badge.classList.toggle("disconnected", label !== "Connected");
  badge.innerHTML = `<i></i>${label}`;
}

async function refreshDockStatus() {
  try {
    const response = await fetch("http://127.0.0.1:8000/api/dock");
    if (!response.ok) throw new Error("Dock unavailable");
    const dock = await response.json();
    dock.integrations.forEach((integration) => {
      const card = document.querySelector(`[data-integration="${integration.id}"]`);
      if (!card) return;
      badgeForCard(card, integration.connected ? "Connected" : (integration.status === "offline" ? "Offline" : "Available"));
      if (integration.connected) {
        const action = card.querySelector(".integration-action");
        action.innerHTML = integration.kind === "provider" ? "Configure <span>→</span>" : "Open module <span>↗</span>";
        action.classList.remove("connect-action");
      }
    });
  } catch {
    document.querySelectorAll(".integration-card").forEach((card) => {
      badgeForCard(card, "Backend offline");
    });
  }
}

refreshDockStatus();
