const state = {
  clients: [],
  products: [],
  reviewQueue: [],
  jobs: [],
  currentProduct: null,
  selectedClientId: "",
};

const viewMeta = {
  dashboard: ["Dashboard", "Catalog processing overview"],
  clients: ["Projects", "Client-level catalog configuration"],
  jobs: ["Jobs", "Background pipeline execution"],
  products: ["Products", "Full product catalog"],
  review: ["Review Queue", "Generated content moderation"],
  create: ["Create Product", "Manual product creation"],
  editor: ["Edit Product", "Product content and moderation"],
};

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("api-key").value = localStorage.getItem("admin_api_key") || "dev-admin-key";
  bindNavigation();
  bindActions();
  loadDashboard();
});

function bindNavigation() {
  document.querySelectorAll(".nav-btn").forEach((button) => {
    button.addEventListener("click", () => {
      document.querySelectorAll(".nav-btn").forEach((item) => item.classList.remove("active"));
      button.classList.add("active");
      openView(button.dataset.view);
      if (button.dataset.view === "clients") loadClients();
      if (button.dataset.view === "jobs") loadJobs();
      if (button.dataset.view === "products") loadProducts();
      if (button.dataset.view === "review") loadReviewQueue();
    });
  });
}

function bindActions() {
  document.getElementById("save-api-key").addEventListener("click", saveApiKey);
  document.getElementById("refresh-all").addEventListener("click", loadDashboard);
  document.getElementById("run-pipeline").addEventListener("click", runPipeline);
  document.getElementById("client-select").addEventListener("change", selectClient);
  document.getElementById("client-form").addEventListener("submit", saveClient);
  document.getElementById("review-filter").addEventListener("change", loadReviewQueue);
  document.getElementById("product-search").addEventListener("input", renderProductsTable);
  document.getElementById("product-status-filter").addEventListener("change", renderProductsTable);
  document.getElementById("create-form").addEventListener("submit", createProduct);
  document.getElementById("edit-form").addEventListener("submit", saveProduct);
  document.getElementById("close-editor").addEventListener("click", () => openView("products"));
  document.getElementById("approve-btn").addEventListener("click", () => reviewAction("approve"));
  document.getElementById("reject-btn").addEventListener("click", () => reviewAction("reject"));
  document.getElementById("revision-btn").addEventListener("click", () => reviewAction("request-revision"));
  document.getElementById("delete-btn").addEventListener("click", deleteCurrentProduct);
}

async function loadDashboard() {
  openView("dashboard");
  await ensureClients();
  const query = clientQuery();
  const [products, reviewQueue, jobs, publishable] = await Promise.all([
    api(`/products${query}`),
    api(`/review-queue${query}`),
    api(`/jobs${query}`),
    api(`/catalog/publishable${query}`),
  ]);
  state.products = products;
  state.reviewQueue = reviewQueue;
  state.jobs = jobs;
  document.getElementById("stat-products").textContent = products.length;
  document.getElementById("stat-review").textContent = reviewQueue.length;
  document.getElementById("stat-jobs").textContent = jobs.length;
  document.getElementById("stat-publishable").textContent = publishable.publishable_count;
  renderJobsTable("dashboard-jobs-table", jobs.slice(0, 10));
}

async function ensureClients() {
  if (!state.clients.length) {
    await loadClients({ stayOnView: true });
  }
}

async function loadClients(options = {}) {
  state.clients = await api("/clients");
  if (!state.selectedClientId && state.clients.length) {
    state.selectedClientId = state.clients[0].client_id;
  }
  renderClientSelect();
  renderClientsTable();
  fillClientForm(state.clients.find((client) => client.client_id === state.selectedClientId) || state.clients[0]);
  if (!options.stayOnView) openView("clients");
}

async function loadJobs() {
  await ensureClients();
  state.jobs = await api(`/jobs${clientQuery()}`);
  renderJobsTable("jobs-table", state.jobs);
}

async function loadProducts() {
  await ensureClients();
  state.products = await api(`/products${clientQuery()}`);
  renderProductsTable();
}

async function loadReviewQueue() {
  await ensureClients();
  const filter = document.getElementById("review-filter").value;
  const separator = clientQuery() ? "&" : "?";
  state.reviewQueue = await api(`${`/review-queue${clientQuery()}`}${separator}review_status=${encodeURIComponent(filter)}`);
  renderReviewTable();
}

function renderClientSelect() {
  const select = document.getElementById("client-select");
  select.innerHTML = state.clients.map((client) => `
    <option value="${escapeHtml(client.client_id)}">${escapeHtml(client.shop_name || client.client_id)}</option>
  `).join("");
  select.value = state.selectedClientId;
}

function renderClientsTable() {
  const rows = state.clients.map((client) => `
    <tr>
      <td>${escapeHtml(client.client_id)}</td>
      <td>${escapeHtml(client.shop_name)}</td>
      <td>${escapeHtml(client.import_source)}</td>
      <td>${escapeHtml(client.github_repo || "")}</td>
      <td>${escapeHtml(client.feed_filename)}</td>
      <td class="row-actions"><button class="secondary" data-client="${client.client_id}">Edit</button></td>
    </tr>
  `).join("");

  document.getElementById("clients-table").innerHTML = `
    <table>
      <thead><tr><th>ID</th><th>Shop</th><th>Import</th><th>GitHub Repo</th><th>Feed</th><th>Actions</th></tr></thead>
      <tbody>${rows || `<tr><td colspan="6">No projects configured</td></tr>`}</tbody>
    </table>
  `;

  document.querySelectorAll("[data-client]").forEach((button) => {
    button.addEventListener("click", () => {
      state.selectedClientId = button.dataset.client;
      renderClientSelect();
      fillClientForm(state.clients.find((client) => client.client_id === state.selectedClientId));
    });
  });
}

function renderJobsTable(targetId, jobs) {
  const rows = jobs.map((job) => `
    <tr>
      <td>${job.id}</td>
      <td>${escapeHtml(job.client_id)}</td>
      <td><span class="pill">${escapeHtml(job.status)}</span></td>
      <td>${job.run_id || ""}</td>
      <td>${job.summary?.total_products ?? ""}</td>
      <td>${escapeHtml(job.error_message || "")}</td>
      <td>${escapeHtml(job.created_at || "")}</td>
    </tr>
  `).join("");

  document.getElementById(targetId).innerHTML = `
    <table>
      <thead><tr><th>ID</th><th>Client</th><th>Status</th><th>Run</th><th>Total</th><th>Error</th><th>Created</th></tr></thead>
      <tbody>${rows || `<tr><td colspan="7">No jobs yet</td></tr>`}</tbody>
    </table>
  `;
}

function renderProductsTable() {
  const query = document.getElementById("product-search").value.trim().toLowerCase();
  const statusFilter = document.getElementById("product-status-filter").value;

  const filtered = state.products.filter((product) => {
    const haystack = `${product.title || ""} ${product.sku || ""}`.toLowerCase();
    const matchesQuery = !query || haystack.includes(query);
    const matchesStatus = !statusFilter || product.status === statusFilter;
    return matchesQuery && matchesStatus;
  });

  const rows = filtered.map((product) => `
    <tr>
      <td>${escapeHtml(product.title || "")}</td>
      <td>${escapeHtml(product.brand || "")}</td>
      <td>${escapeHtml(product.category || "")}</td>
      <td>${escapeHtml(product.sku || "")}</td>
      <td><span class="pill">${escapeHtml(product.status || "")}</span></td>
      <td><span class="pill">${escapeHtml(product.review_status || "")}</span></td>
      <td class="row-actions">
        <button class="secondary" data-edit="${product.product_id}">Edit</button>
      </td>
    </tr>
  `).join("");

  document.getElementById("products-table").innerHTML = `
    <table>
      <thead><tr><th>Title</th><th>Brand</th><th>Category</th><th>SKU</th><th>Status</th><th>Review</th><th>Actions</th></tr></thead>
      <tbody>${rows || `<tr><td colspan="7">No products found</td></tr>`}</tbody>
    </table>
  `;

  document.querySelectorAll("[data-edit]").forEach((button) => {
    button.addEventListener("click", () => openEditor(button.dataset.edit));
  });
}

function renderReviewTable() {
  const rows = state.reviewQueue.map((product) => `
    <tr>
      <td>${escapeHtml(product.title || "")}</td>
      <td>${escapeHtml(product.brand || "")}</td>
      <td>${escapeHtml(product.category || "")}</td>
      <td>${escapeHtml(product.review_status || "")}</td>
      <td>${escapeHtml(product.reviewed_at || "")}</td>
      <td class="row-actions">
        <button class="secondary" data-edit="${product.product_id}">Open</button>
      </td>
    </tr>
  `).join("");

  document.getElementById("review-table").innerHTML = `
    <table>
      <thead><tr><th>Title</th><th>Brand</th><th>Category</th><th>Review</th><th>Reviewed At</th><th>Actions</th></tr></thead>
      <tbody>${rows || `<tr><td colspan="6">No items in queue</td></tr>`}</tbody>
    </table>
  `;

  document.querySelectorAll("[data-edit]").forEach((button) => {
    button.addEventListener("click", () => openEditor(button.dataset.edit));
  });
}

async function openEditor(productId) {
  const product = await api(`/products/${productId}`);
  state.currentProduct = product;
  const form = document.getElementById("edit-form");
  form.product_id.value = product.product_id || "";
  form.title.value = product.title || "";
  form.sku.value = product.sku || "";
  form.brand.value = product.brand || "";
  form.category.value = product.category || "";
  form.price.value = product.price || 0;
  form.currency.value = product.currency || "UAH";
  form.source_url.value = product.source_url || "";
  form.raw_description.value = product.raw_description || "";
  form.html_description.value = product.html_description || "";
  form.short_description.value = product.short_description || "";
  form.seo_title.value = product.seo_title || "";
  form.seo_description.value = product.seo_description || "";
  form.review_status.value = product.review_status || "pending";
  form.review_note.value = product.review_note || "";
  form.reviewed_by.value = product.reviewed_by || "";
  form.attributes.value = JSON.stringify(product.attributes_json || {}, null, 2);
  openView("editor");
}

async function saveClient(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const payload = Object.fromEntries(new FormData(form).entries());
  await api("/clients", { method: "POST", body: JSON.stringify(payload) });
  state.selectedClientId = payload.client_id;
  showFlash("Project saved");
  await loadClients({ stayOnView: true });
}

async function createProduct(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const payload = {
    client_id: state.selectedClientId,
    title: form.title.value,
    sku: form.sku.value,
    brand: form.brand.value,
    category: form.category.value,
    price: Number(form.price.value || 0),
    currency: form.currency.value,
    source_url: form.source_url.value,
    image_urls: form.image_url.value ? [form.image_url.value] : [],
    raw_description: form.raw_description.value,
    html_description: form.html_description.value,
    short_description: form.short_description.value,
    seo_title: form.seo_title.value,
    seo_description: form.seo_description.value,
    attributes: safeJson(form.attributes.value),
  };
  await api("/products", { method: "POST", body: JSON.stringify(payload) });
  form.reset();
  showFlash("Product created");
  await loadProducts();
  openView("products");
}

async function saveProduct(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const productId = form.product_id.value;
  const payload = {
    title: form.title.value,
    sku: form.sku.value,
    brand: form.brand.value,
    category: form.category.value,
    price: Number(form.price.value || 0),
    currency: form.currency.value,
    source_url: form.source_url.value,
    raw_description: form.raw_description.value,
    html_description: form.html_description.value,
    short_description: form.short_description.value,
    seo_title: form.seo_title.value,
    seo_description: form.seo_description.value,
    review_status: form.review_status.value,
    review_note: form.review_note.value,
    reviewed_by: form.reviewed_by.value,
    attributes: safeJson(form.attributes.value),
  };
  await api(`/products/${productId}`, { method: "PATCH", body: JSON.stringify(payload) });
  showFlash("Product updated");
  await loadProducts();
  await openEditor(productId);
}

async function reviewAction(action) {
  if (!state.currentProduct) return;
  const form = document.getElementById("edit-form");
  const payload = {
    reviewer: form.reviewed_by.value || "operator",
    note: form.review_note.value || "",
  };
  await api(`/products/${state.currentProduct.product_id}/${action}`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
  showFlash(`Review action applied: ${action}`);
  await loadProducts();
  await loadReviewQueue();
  await openEditor(state.currentProduct.product_id);
}

async function deleteCurrentProduct() {
  if (!state.currentProduct) return;
  if (!confirm(`Delete product ${state.currentProduct.product_id}?`)) return;
  await api(`/products/${state.currentProduct.product_id}`, { method: "DELETE" });
  showFlash("Product deleted");
  state.currentProduct = null;
  await loadProducts();
  openView("products");
}

async function runPipeline() {
  await ensureClients();
  const job = await api(`/pipeline/run${clientQuery()}`, { method: "POST" });
  showFlash(`Pipeline job queued: #${job.id}`);
  await loadJobs();
  openView("jobs");
}

function fillClientForm(client) {
  if (!client) return;
  const form = document.getElementById("client-form");
  form.client_id.value = client.client_id || "";
  form.shop_name.value = client.shop_name || "";
  form.company_name.value = client.company_name || "";
  form.google_sheet_id.value = client.google_sheet_id || "";
  form.sheet_name_import.value = client.sheet_name_import || "Import";
  form.sheet_name_export.value = client.sheet_name_export || "Export";
  form.github_repo.value = client.github_repo || "";
  form.github_token.value = "";
  form.default_currency.value = client.default_currency || "UAH";
  form.feed_filename.value = client.feed_filename || "feed.xml";
  form.import_source.value = client.import_source || "google_sheets";
  form.import_path.value = client.import_path || "";
}

function selectClient(event) {
  state.selectedClientId = event.target.value;
  fillClientForm(state.clients.find((client) => client.client_id === state.selectedClientId));
  loadDashboard();
}

function clientQuery() {
  return state.selectedClientId ? `?client_id=${encodeURIComponent(state.selectedClientId)}` : "";
}

function openView(view) {
  document.querySelectorAll(".view").forEach((section) => section.classList.remove("active"));
  document.getElementById(`${view}-view`).classList.add("active");
  const [title, subtitle] = viewMeta[view];
  document.getElementById("view-title").textContent = title;
  document.getElementById("view-subtitle").textContent = subtitle;
}

function saveApiKey() {
  localStorage.setItem("admin_api_key", document.getElementById("api-key").value);
  showFlash("API key saved");
}

function showFlash(message) {
  const flash = document.getElementById("flash");
  flash.textContent = message;
  flash.classList.remove("hidden");
  setTimeout(() => flash.classList.add("hidden"), 3000);
}

async function api(path, options = {}) {
  const apiKey = document.getElementById("api-key").value || localStorage.getItem("admin_api_key") || "dev-admin-key";
  const response = await fetch(path, {
    headers: {
      "Content-Type": "application/json",
      "X-API-Key": apiKey,
      ...(options.headers || {}),
    },
    ...options,
  });
  if (!response.ok) {
    const text = await response.text();
    showFlash(`Request failed: ${text}`);
    throw new Error(text);
  }
  return response.json();
}

function safeJson(text) {
  if (!text.trim()) return {};
  try {
    return JSON.parse(text);
  } catch {
    return {};
  }
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}
