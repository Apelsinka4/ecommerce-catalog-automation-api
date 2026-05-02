const state = {
  products: [],
  reviewQueue: [],
  runs: [],
  currentProduct: null,
};

const viewMeta = {
  dashboard: ["Dashboard", "Catalog processing overview"],
  products: ["Products", "Full product catalog"],
  review: ["Review Queue", "Generated content moderation"],
  create: ["Create Product", "Manual product creation"],
  editor: ["Edit Product", "Product content and moderation"],
};

document.addEventListener("DOMContentLoaded", () => {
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
      if (button.dataset.view === "products") loadProducts();
      if (button.dataset.view === "review") loadReviewQueue();
    });
  });
}

function bindActions() {
  document.getElementById("refresh-all").addEventListener("click", loadDashboard);
  document.getElementById("run-pipeline").addEventListener("click", runPipeline);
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
  const [products, reviewQueue, runs, publishable] = await Promise.all([
    api("/products"),
    api("/review-queue"),
    api("/runs"),
    api("/catalog/publishable"),
  ]);
  state.products = products;
  state.reviewQueue = reviewQueue;
  state.runs = runs;
  document.getElementById("stat-products").textContent = products.length;
  document.getElementById("stat-review").textContent = reviewQueue.length;
  document.getElementById("stat-runs").textContent = runs.length;
  document.getElementById("stat-publishable").textContent = publishable.publishable_count;
  renderRunsTable();
}

async function loadProducts() {
  state.products = await api("/products");
  renderProductsTable();
}

async function loadReviewQueue() {
  const filter = document.getElementById("review-filter").value;
  state.reviewQueue = await api(`/review-queue?review_status=${encodeURIComponent(filter)}`);
  renderReviewTable();
}

function renderRunsTable() {
  const rows = state.runs.map((run) => `
    <tr>
      <td>${run.id}</td>
      <td><span class="pill">${run.status}</span></td>
      <td>${run.total_products}</td>
      <td>${run.generated_products}</td>
      <td>${escapeHtml(run.created_at || "")}</td>
    </tr>
  `).join("");

  document.getElementById("runs-table").innerHTML = `
    <table>
      <thead><tr><th>ID</th><th>Status</th><th>Total</th><th>Generated</th><th>Created</th></tr></thead>
      <tbody>${rows || `<tr><td colspan="5">No runs yet</td></tr>`}</tbody>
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

async function createProduct(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const payload = {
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
  const result = await api("/pipeline/run", { method: "POST" });
  showFlash(
    `Pipeline finished: ${result.status}, generated ${result.generated_products}/${result.total_products}, publishable ${result.publishable_products}`
  );
  await loadDashboard();
}

function openView(view) {
  document.querySelectorAll(".view").forEach((section) => section.classList.remove("active"));
  document.getElementById(`${view}-view`).classList.add("active");
  const [title, subtitle] = viewMeta[view];
  document.getElementById("view-title").textContent = title;
  document.getElementById("view-subtitle").textContent = subtitle;
}

function showFlash(message) {
  const flash = document.getElementById("flash");
  flash.textContent = message;
  flash.classList.remove("hidden");
  setTimeout(() => flash.classList.add("hidden"), 3000);
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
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
