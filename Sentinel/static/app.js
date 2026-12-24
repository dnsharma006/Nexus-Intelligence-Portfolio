const state = {
  dashboard: null,
  customers: [],
  risk: "All",
  search: "",
  sort: { key: "probability", direction: "desc" },
  page: 1,
  pageSize: 50,
  customerCount: 0,
  activeView: "overview",
  lastFocused: null,
};

const viewTitles = {
  overview: "Overview",
  customers: "Customers",
  interventions: "Interventions",
  models: "Model center",
};

const escapeHTML = value => String(value ?? "").replace(/[&<>"']/g, character => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
}[character]));

async function getJson(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      if (body.detail) detail = body.detail;
    } catch { /* The response may not contain JSON. */ }
    throw new Error(detail);
  }
  return response.json();
}

function formatMoney(value) {
  return new Intl.NumberFormat("en-US", {
    style: "currency", currency: "USD", maximumFractionDigits: 0,
  }).format(value);
}

function initials(customerId) {
  return String(customerId).slice(-2);
}

function tierClass(tier) {
  return ["high", "medium", "low"].includes(String(tier).toLowerCase())
    ? String(tier).toLowerCase() : "low";
}

function scoreColor(score) {
  if (score >= 70) return "var(--red)";
  if (score >= 40) return "var(--amber)";
  return "var(--green)";
}

function setConnectionStatus(connected) {
  const status = document.getElementById("systemStatus");
  const detail = document.getElementById("systemDetail");
  const dot = document.getElementById("systemDot");
  const top = document.querySelector(".top-status");
  dot.classList.toggle("online", connected);
  dot.classList.toggle("offline", !connected);
  top.classList.toggle("online", connected);
  top.classList.toggle("offline", !connected);
  status.textContent = connected ? "Service connected" : "Service unavailable";
  detail.textContent = connected ? "Local data service" : "Check the API connection";
  document.getElementById("topStatus").textContent = connected ? "Connected" : "Offline";
  document.getElementById("dataSourceLabel").textContent = connected
    ? "Telco customer dataset · local API"
    : "Portfolio data unavailable";
  document.querySelector(".live-pulse").classList.toggle("offline", !connected);
  document.querySelector(".live-pulse").classList.toggle("online", connected);
}

function renderDashboard(data) {
  state.dashboard = data;
  const { kpis } = data;
  const highShare = kpis.totalCustomers
    ? Math.round(kpis.highRisk / kpis.totalCustomers * 100) : 0;
  document.getElementById("totalCustomers").textContent = kpis.totalCustomers.toLocaleString();
  document.getElementById("highRisk").textContent = kpis.highRisk.toLocaleString();
  document.getElementById("highRiskShare").textContent = `${highShare}%`;
  document.getElementById("atRiskExposure").textContent = formatMoney(kpis.atRiskExposure);
  document.getElementById("avgRisk").textContent = `${kpis.avgRisk}%`;
  document.getElementById("riskProgress").style.width = `${kpis.avgRisk}%`;
  document.querySelector(".metric-progress").setAttribute("aria-valuenow", String(kpis.avgRisk));
  document.getElementById("navRiskCount").textContent = kpis.highRisk.toLocaleString();

  const chart = document.getElementById("tenureChart");
  const maxRate = Math.max(60, ...data.churnByTenure.map(item => item.rate));
  chart.innerHTML = data.churnByTenure.map(item => {
    const height = Math.max(item.rate / maxRate * 100, 2);
    return `<div class="bar-column" aria-label="${escapeHTML(item.period)} months: ${item.rate}% historical churn">
      <div class="bar-column-inner"><span class="bar-value">${item.rate}%</span><div class="bar" style="height:${height}%"></div></div>
      <span class="bar-label">${escapeHTML(item.period)} mo</span>
    </div>`;
  }).join("");

  document.getElementById("donutTotal").textContent = kpis.totalCustomers.toLocaleString();
  const total = kpis.totalCustomers;
  let start = 0;
  const colors = { High: "var(--red)", Medium: "var(--amber)", Low: "var(--green)" };
  const stops = data.riskDistribution.map(item => {
    const end = start + (total ? item.count / total * 100 : 0);
    const stop = `${colors[item.name] || "var(--blue)"} ${start}% ${end}%`;
    start = end;
    return stop;
  });
  document.getElementById("riskDonut").style.background = total
    ? `conic-gradient(${stops.join(", ")})` : "conic-gradient(#292b33 0 100%)";
  document.getElementById("riskLegend").innerHTML = data.riskDistribution.map(item => `
    <div class="risk-legend-row"><i style="background:${colors[item.name] || "var(--blue)"}"></i><span>${escapeHTML(item.name)}</span><strong>${item.count.toLocaleString()}</strong></div>`).join("");
  document.getElementById("signalsList").innerHTML = data.topSignals.map(item => `
    <div class="signal-row"><div><span>${escapeHTML(item.name)}</span><strong>${item.value}%</strong></div><div class="signal-track"><span style="width:${item.value}%"></span></div></div>`).join("");
}

function customerRow(customer, full = false) {
  const score = Math.round(customer.probability * 100);
  const id = escapeHTML(customer.customerID);
  const customerName = `Account ${id}`;
  if (!full) {
    return `<div class="table-row">
      <div class="customer-cell"><span class="customer-avatar" aria-hidden="true">${initials(customer.customerID)}</span><div><strong>${customerName}</strong><small>${id}</small></div></div>
      <div class="score"><strong>${score}%</strong><div class="score-track" aria-hidden="true"><span style="width:${score}%;background:${scoreColor(score)}"></span></div></div>
      <span class="tier ${tierClass(customer.tier)}">${escapeHTML(customer.tier)}</span>
      <span>${escapeHTML(customer.contract)}</span>
      <button class="row-action" data-customer="${id}" aria-label="Open account ${id}" title="Open account details">›</button>
    </div>`;
  }
  return `<div class="table-row">
    <div class="customer-cell"><span class="customer-avatar" aria-hidden="true">${initials(customer.customerID)}</span><div><strong>${customerName}</strong><small>${id}</small></div></div>
    <div class="score"><strong>${score}%</strong><div class="score-track" aria-hidden="true"><span style="width:${score}%;background:${scoreColor(score)}"></span></div></div>
    <span class="tier ${tierClass(customer.tier)}">${escapeHTML(customer.tier)}</span>
    <span>${escapeHTML(customer.contract)}</span>
    <span>${customer.tenure} mo</span>
    <span>${formatMoney(customer.monthlyCharges)}</span>
    <button class="row-action" data-customer="${id}" aria-label="Open account ${id}" title="Open account details">›</button>
  </div>`;
}

function renderPriority(customers) {
  const target = document.getElementById("priorityTable");
  if (!customers.length) {
    target.innerHTML = '<div class="empty-state">No high-risk customer records are available.</div>';
    return;
  }
  target.innerHTML = `<div class="table-row header"><span>Account</span><span>Risk score</span><span>Tier</span><span>Contract</span><span></span></div>${customers.map(customer => customerRow(customer)).join("")}`;
}

async function loadPriorityCustomers() {
  const data = await getJson("/api/customers?risk=High&limit=5");
  renderPriority(data.customers);
}

function compareCustomers(left, right, key) {
  const first = left[key];
  const second = right[key];
  if (typeof first === "string") return first.localeCompare(second);
  return Number(first) - Number(second);
}

function renderCustomers(data) {
  state.customers = data.customers;
  state.customerCount = data.count;
  const sorted = [...data.customers].sort((a, b) => {
    const result = compareCustomers(a, b, state.sort.key);
    return result * (state.sort.direction === "asc" ? 1 : -1);
  });
  const pageCount = Math.max(1, Math.ceil(sorted.length / state.pageSize));
  state.page = Math.min(state.page, pageCount);
  const first = (state.page - 1) * state.pageSize;
  const pageRows = sorted.slice(first, first + state.pageSize);
  const target = document.getElementById("customerTable");
  target.innerHTML = pageRows.length
    ? `<div class="table-row header">
        <span>Account</span>
        <button class="sort-btn" data-sort="probability" aria-label="Sort by risk score">Risk score${state.sort.key === "probability" ? (state.sort.direction === "asc" ? " ↑" : " ↓") : ""}</button>
        <span>Tier</span>
        <button class="sort-btn" data-sort="contract" aria-label="Sort by contract">Contract${state.sort.key === "contract" ? (state.sort.direction === "asc" ? " ↑" : " ↓") : ""}</button>
        <button class="sort-btn" data-sort="tenure" aria-label="Sort by tenure">Tenure${state.sort.key === "tenure" ? (state.sort.direction === "asc" ? " ↑" : " ↓") : ""}</button>
        <button class="sort-btn" data-sort="monthlyCharges" aria-label="Sort by monthly charges">Monthly${state.sort.key === "monthlyCharges" ? (state.sort.direction === "asc" ? " ↑" : " ↓") : ""}</button>
        <span></span>
      </div>${pageRows.map(customer => customerRow(customer, true)).join("")}`
    : '<div class="empty-state">No accounts match this search and risk filter.</div>';
  const loadedMessage = sorted.length < data.count ? ` · first ${sorted.length.toLocaleString()} loaded` : "";
  document.getElementById("customerSummary").textContent = `${data.count.toLocaleString()} matching accounts${loadedMessage}`;
  const rangeStart = sorted.length ? first + 1 : 0;
  const rangeEnd = Math.min(first + state.pageSize, sorted.length);
  document.getElementById("customerPageStatus").textContent = sorted.length
    ? `Showing ${rangeStart.toLocaleString()}–${rangeEnd.toLocaleString()} of ${sorted.length.toLocaleString()} loaded`
    : "No accounts to show";
  document.getElementById("customerPageIndicator").textContent = `Page ${state.page} of ${pageCount}`;
  document.getElementById("customerPrev").disabled = state.page <= 1;
  document.getElementById("customerNext").disabled = state.page >= pageCount;
}

async function loadCustomers() {
  const target = document.getElementById("customerTable");
  document.getElementById("customerSummary").textContent = "Updating customer records…";
  try {
    const params = new URLSearchParams({
      risk: state.risk, search: state.search, limit: "10000",
    });
    const data = await getJson(`/api/customers?${params}`);
    renderCustomers(data);
  } catch (error) {
    document.getElementById("customerSummary").textContent = "Customer records could not be loaded.";
    target.innerHTML = `<div class="error-state">${escapeHTML(error.message)}</div>`;
  }
}

async function openCustomer(customerId, trigger) {
  state.lastFocused = trigger;
  const drawer = document.getElementById("detailDrawer");
  document.getElementById("drawerContent").innerHTML = '<div class="loading-state">Loading account profile…</div>';
  drawer.classList.add("open");
  document.getElementById("drawerBackdrop").classList.add("open");
  drawer.setAttribute("aria-hidden", "false");
  drawer.focus();
  try {
    const data = await getJson(`/api/customers/${encodeURIComponent(customerId)}`);
    const score = Math.round(data.probability * 100);
    const row = data.customer;
    document.getElementById("drawerContent").innerHTML = `
      <div class="drawer-profile"><span class="customer-avatar" aria-hidden="true">${initials(customerId)}</span><div><h2 id="drawerTitle">Account ${escapeHTML(customerId)}</h2><p>${escapeHTML(customerId)} · ${escapeHTML(row.Contract)}</p></div></div>
      <div class="drawer-score">
        <div class="drawer-score-ring" style="--score:${score}%;--ring-color:${scoreColor(score)}"><strong>${score}%</strong></div>
        <div class="drawer-score-copy"><strong>${escapeHTML(data.tier)} estimated risk</strong><span>Model-estimated churn probability</span></div>
      </div>
      <div class="drawer-section"><h3>Profile</h3>
        <div class="factor"><i class="low"></i><div><strong>${row.tenure} months with service</strong><span>${escapeHTML(row.InternetService)} · ${formatMoney(row.MonthlyCharges)} / month</span></div></div>
        <div class="factor"><i class="low"></i><div><strong>${escapeHTML(row.PaymentMethod)}</strong><span>${escapeHTML(row.Contract)} contract</span></div></div>
      </div>
      <div class="drawer-section"><h3>Contributing factors</h3>
        ${data.factors.map(factor => `<div class="factor"><i class="${tierClass(factor.impact)}"></i><div><strong>${escapeHTML(factor.name)}</strong><span>${escapeHTML(factor.detail)}</span></div></div>`).join("")}
      </div>
      <div class="drawer-section"><h3>Possible interventions</h3>
        ${data.interventions.map(action => `<div class="action-card"><strong>${escapeHTML(action.title)}</strong><p>${escapeHTML(action.reason)}</p><span>${escapeHTML(action.channel)}</span></div>`).join("")}
        <p class="drawer-note">Suggestions are informational only. Sentinel does not contact customers or execute these actions.</p>
      </div>`;
  } catch (error) {
    document.getElementById("drawerContent").innerHTML = `<div class="error-state">${escapeHTML(error.message)}</div>`;
  }
}

function closeDrawer() {
  const drawer = document.getElementById("detailDrawer");
  drawer.classList.remove("open");
  document.getElementById("drawerBackdrop").classList.remove("open");
  drawer.setAttribute("aria-hidden", "true");
  if (state.lastFocused && document.contains(state.lastFocused)) state.lastFocused.focus();
}

function loadInterventions() {
  const actions = [
    ["✳", "Priority retention outreach", "A human-led check-in for accounts with a high predicted churn probability.", "Retention team", "High risk"],
    ["↗", "Contract conversation", "Review whether a longer-term plan and suitable incentive fit the customer.", "Customer success", "Contract"],
    ["◎", "Payment experience review", "Offer guidance on payment options to reduce avoidable billing friction.", "Billing support", "Service"],
    ["⌁", "Early-tenure check-in", "Help newer customers find value and resolve setup questions early.", "Onboarding", "Early tenure"],
    ["◇", "Plan value review", "Discuss service fit and monthly value with customers who may need support.", "Account team", "Value"],
    ["✓", "Service experience check", "Invite a customer to share unresolved technical or support concerns.", "Support", "Experience"],
  ];
  document.getElementById("interventionGrid").innerHTML = actions.map(([icon, title, text, owner, segment]) => `
    <article class="intervention-card"><div class="intervention-card-head"><span class="intervention-icon" aria-hidden="true">${icon}</span><span class="status-pill status-amber">${segment}</span></div><h3>${title}</h3><p>${text}</p><div class="intervention-meta"><span>Suggested owner · ${owner}</span><strong>Illustrative</strong></div></article>`).join("");
}

async function loadModels() {
  const data = await getJson("/api/models");
  renderModels(data.models, "Previously recorded");
}

function renderModels(models, label) {
  document.getElementById("modelTable").innerHTML = `
    <div class="model-row header"><span>Model</span><span>ROC-AUC</span><span>Precision</span><span>Recall</span><span>F1</span></div>
    ${models.map(model => `<div class="model-row"><strong>${escapeHTML(model.model)}<span class="model-status">${escapeHTML(model.status || label)}</span></strong><span>${model.roc_auc.toFixed(4)}</span><span>${model.precision.toFixed(4)}</span><span>${model.recall.toFixed(4)}</span><span>${model.f1.toFixed(4)}</span></div>`).join("")}`;
}

function showView(view, updateHash = true) {
  if (!viewTitles[view]) view = "overview";
  state.activeView = view;
  document.querySelectorAll(".view").forEach(element => element.classList.toggle("active", element.id === `${view}View`));
  document.querySelectorAll(".nav-item").forEach(item => {
    const active = item.dataset.view === view;
    item.classList.toggle("active", active);
    if (active) item.setAttribute("aria-current", "page");
    else item.removeAttribute("aria-current");
  });
  document.getElementById("crumbCurrent").textContent = viewTitles[view];
  if (updateHash && location.hash !== `#${view}`) history.pushState({ view }, "", `#${view}`);
  closeDrawer();
}

function showToast(message) {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(showToast.timeout);
  showToast.timeout = setTimeout(() => toast.classList.remove("show"), 2800);
}

document.querySelectorAll(".nav-item").forEach(item => item.addEventListener("click", () => showView(item.dataset.view)));
document.querySelectorAll("[data-view-link]").forEach(item => item.addEventListener("click", () => showView(item.dataset.viewLink)));
document.getElementById("customerSearch").addEventListener("input", event => {
  state.search = event.target.value.trim();
  state.page = 1;
  clearTimeout(loadCustomers.timeout);
  loadCustomers.timeout = setTimeout(loadCustomers, 180);
});
document.getElementById("riskFilter").addEventListener("click", event => {
  const button = event.target.closest("[data-risk]");
  if (!button) return;
  state.risk = button.dataset.risk;
  state.page = 1;
  document.querySelectorAll("#riskFilter button").forEach(item => {
    const active = item === button;
    item.classList.toggle("active", active);
    item.setAttribute("aria-pressed", String(active));
  });
  loadCustomers();
});
document.getElementById("customerTable").addEventListener("click", event => {
  const sortButton = event.target.closest("[data-sort]");
  if (sortButton) {
    if (state.sort.key === sortButton.dataset.sort) {
      state.sort.direction = state.sort.direction === "asc" ? "desc" : "asc";
    } else {
      state.sort = { key: sortButton.dataset.sort, direction: sortButton.dataset.sort === "probability" ? "desc" : "asc" };
    }
    renderCustomers({ customers: state.customers, count: state.customers.length });
    return;
  }
  const customerButton = event.target.closest("[data-customer]");
  if (customerButton) openCustomer(customerButton.dataset.customer, customerButton);
});
document.getElementById("customerPrev").addEventListener("click", () => {
  state.page = Math.max(1, state.page - 1);
  renderCustomers({ customers: state.customers, count: state.customerCount });
});
document.getElementById("customerNext").addEventListener("click", () => {
  state.page += 1;
  renderCustomers({ customers: state.customers, count: state.customerCount });
});
document.getElementById("priorityTable").addEventListener("click", event => {
  const customerButton = event.target.closest("[data-customer]");
  if (customerButton) openCustomer(customerButton.dataset.customer, customerButton);
});
document.getElementById("drawerClose").addEventListener("click", closeDrawer);
document.getElementById("drawerBackdrop").addEventListener("click", closeDrawer);
document.addEventListener("keydown", event => {
  if (event.key === "Escape" && document.getElementById("detailDrawer").classList.contains("open")) closeDrawer();
});
window.addEventListener("popstate", () => showView(location.hash.slice(1) || "overview", false));
window.addEventListener("hashchange", () => showView(location.hash.slice(1) || "overview", false));
document.getElementById("revalidateBtn").addEventListener("click", async event => {
  const button = event.currentTarget;
  button.disabled = true;
  button.textContent = "Validating…";
  try {
    const data = await getJson("/api/models/revalidate", { method: "POST" });
    renderModels(data.models, "Revalidated");
    document.getElementById("modelNotice").textContent = `Independent held-out validation complete: ${data.validation}, random state ${data.randomState}. These baseline results are for comparison.`;
  } catch (error) {
    showToast(`Validation could not complete: ${error.message}`);
  } finally {
    button.disabled = false;
    button.textContent = "Run independent validation";
  }
});

async function initialize() {
  showView(location.hash.slice(1) || "overview", false);
  loadInterventions();
  const healthPromise = getJson("/api/health").then(() => true).catch(() => false);
  const results = await Promise.allSettled([
    getJson("/api/dashboard").then(renderDashboard),
    loadPriorityCustomers(),
    loadCustomers(),
    loadModels(),
    healthPromise,
  ]);
  const dashboardFailure = results[0];
  if (dashboardFailure.status === "rejected") {
    document.getElementById("tenureChart").innerHTML = `<div class="error-state">${escapeHTML(dashboardFailure.reason.message)}</div>`;
    document.getElementById("riskLegend").innerHTML = '<div class="error-state">Portfolio summary unavailable.</div>';
    showToast(`Portfolio data could not load: ${dashboardFailure.reason.message}`);
  }
  if (results[1].status === "rejected") document.getElementById("priorityTable").innerHTML = `<div class="error-state">${escapeHTML(results[1].reason.message)}</div>`;
  setConnectionStatus(results[4].status === "fulfilled" && results[4].value);
  if (results[3].status === "rejected") {
    document.getElementById("modelTable").innerHTML = `<div class="error-state">${escapeHTML(results[3].reason.message)}</div>`;
  }
}

initialize();
