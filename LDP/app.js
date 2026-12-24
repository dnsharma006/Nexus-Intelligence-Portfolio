const borrowers = [
  { id: "BRW-1042", initials: "42", segment: "Salaried · 5+ years", amount: 24800, probability: 1.8, risk: "low" },
  { id: "BRW-0871", initials: "71", segment: "Self-employed · 3 years", amount: 12600, probability: 3.2, risk: "low" },
  { id: "BRW-1196", initials: "96", segment: "Salaried · 2 years", amount: 31900, probability: 8.7, risk: "moderate" },
  { id: "BRW-0634", initials: "34", segment: "Small business · 6 years", amount: 18400, probability: 5.4, risk: "moderate" },
  { id: "BRW-0928", initials: "28", segment: "Contractor · 4 years", amount: 9700, probability: 12.1, risk: "high" },
  { id: "BRW-1405", initials: "05", segment: "Salaried · 8+ years", amount: 45200, probability: 2.4, risk: "low" },
  { id: "BRW-0783", initials: "83", segment: "Small business · 2 years", amount: 22100, probability: 9.6, risk: "moderate" },
  { id: "BRW-1129", initials: "29", segment: "Self-employed · 1 year", amount: 11500, probability: 18.3, risk: "high" },
];

const riskLabels = { low: "Low", moderate: "Moderate", high: "High" };
const borrowerRows = document.querySelector("#borrower-rows");
const searchInput = document.querySelector("#borrower-search");
const emptyState = document.querySelector("#empty-state");
const filterButtons = document.querySelectorAll(".filter-button");
let activeFilter = "all";

function formatCurrency(value) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(value);
}

function renderBorrowers() {
  const search = searchInput.value.trim().toLowerCase();
  const visibleBorrowers = borrowers.filter((borrower) => {
    const matchesRisk = activeFilter === "all" || borrower.risk === activeFilter;
    const matchesSearch = `${borrower.id} ${borrower.segment}`.toLowerCase().includes(search);
    return matchesRisk && matchesSearch;
  });

  borrowerRows.innerHTML = visibleBorrowers.map((borrower) => `
    <tr>
      <td><span class="borrower-id"><span class="borrower-avatar">${borrower.initials}</span>${borrower.id}</span></td>
      <td><span class="segment-label">${borrower.segment}</span></td>
      <td>${formatCurrency(borrower.amount)}</td>
      <td><span class="probability">${borrower.probability.toFixed(1)}%</span></td>
      <td><span class="risk-pill ${borrower.risk}">${riskLabels[borrower.risk]}</span></td>
      <td><button class="row-link" type="button" aria-label="Profile details for ${borrower.id}, coming later" title="Profile details coming later" disabled>↗</button></td>
    </tr>
  `).join("");
  emptyState.hidden = visibleBorrowers.length > 0;
}

searchInput.addEventListener("input", renderBorrowers);

filterButtons.forEach((button) => {
  button.addEventListener("click", () => {
    activeFilter = button.dataset.filter;
    filterButtons.forEach((filterButton) => {
      const selected = filterButton === button;
      filterButton.classList.toggle("is-selected", selected);
      filterButton.setAttribute("aria-pressed", String(selected));
    });
    renderBorrowers();
  });
});

document.querySelector("#view-all-button").addEventListener("click", () => {
  activeFilter = "all";
  searchInput.value = "";
  filterButtons.forEach((button) => {
    const selected = button.dataset.filter === "all";
    button.classList.toggle("is-selected", selected);
    button.setAttribute("aria-pressed", String(selected));
  });
  renderBorrowers();
});

const navLinks = document.querySelectorAll(".nav-link");

function syncActiveNav() {
  const activeHash = window.location.hash || "#overview";
  navLinks.forEach((link) => link.classList.toggle("is-active", link.hash === activeHash));
}

window.addEventListener("hashchange", syncActiveNav);
syncActiveNav();

document.addEventListener("keydown", (event) => {
  if (event.key === "/" && !["INPUT", "TEXTAREA"].includes(document.activeElement.tagName)) {
    event.preventDefault();
    searchInput.focus();
  }
});

document.querySelector("#today-date").textContent = new Intl.DateTimeFormat("en-US", {
  month: "short",
  day: "numeric",
  year: "numeric",
}).format(new Date());

renderBorrowers();
