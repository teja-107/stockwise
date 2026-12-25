const BASE = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");
const KEY = "stockwise_token";

export const getToken = () => {
  try {
    return localStorage.getItem(KEY);
  } catch {
    return null;
  }
};

export const setToken = (token) => {
  try {
    if (token) localStorage.setItem(KEY, token);
    else localStorage.removeItem(KEY);
  } catch {
    /* storage unavailable: the session just won't persist */
  }
};

let onUnauthorized = () => {};
export const setUnauthorizedHandler = (fn) => {
  onUnauthorized = fn;
};

function formatError(data) {
  const detail = data && data.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail.map((e) => `${(e.loc || []).slice(1).join(".")}: ${e.msg}`).join("; ");
  }
  return null;
}

async function request(path, { method = "GET", body, form } = {}) {
  const headers = {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  let payload;
  if (form) {
    headers["Content-Type"] = "application/x-www-form-urlencoded";
    payload = new URLSearchParams(form);
  } else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }

  let res;
  try {
    res = await fetch(BASE + path, { method, headers, body: payload });
  } catch {
    throw new Error("Cannot reach the server. If it was idle it may be waking up, so try again in a minute.");
  }
  if (res.status === 204) return null;

  const data = await res.json().catch(() => null);
  if (!res.ok) {
    if (res.status === 401 && token) onUnauthorized();
    throw new Error(formatError(data) || `Request failed (${res.status})`);
  }
  return data;
}

const qs = (params) => {
  const p = new URLSearchParams();
  Object.entries(params || {}).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== "") p.set(k, v);
  });
  const s = p.toString();
  return s ? `?${s}` : "";
};

export const api = {
  // auth
  login: (email, password) => request("/auth/login", { method: "POST", form: { username: email, password } }),
  register: (email, password) => request("/auth/register", { method: "POST", body: { email, password } }),
  me: () => request("/auth/me"),

  // products
  products: (params) => request(`/products${qs({ limit: 200, ...params })}`),
  createProduct: (body) => request("/products", { method: "POST", body }),
  updateProduct: (id, body) => request(`/products/${id}`, { method: "PATCH", body }),
  deleteProduct: (id) => request(`/products/${id}`, { method: "DELETE" }),

  // warehouses
  warehouses: () => request("/warehouses"),
  createWarehouse: (body) => request("/warehouses", { method: "POST", body }),
  warehouseStock: (id) => request(`/warehouses/${id}/stock`),

  // purchase orders
  purchaseOrders: () => request("/purchase-orders"),
  createPurchaseOrder: (body) => request("/purchase-orders", { method: "POST", body }),
  receivePurchaseOrder: (id) => request(`/purchase-orders/${id}/receive`, { method: "POST" }),
  cancelPurchaseOrder: (id) => request(`/purchase-orders/${id}/cancel`, { method: "POST" }),

  // sales orders
  salesOrders: () => request("/sales-orders"),
  createSalesOrder: (body) => request("/sales-orders", { method: "POST", body }),
  confirmSalesOrder: (id) => request(`/sales-orders/${id}/confirm`, { method: "POST" }),
  cancelSalesOrder: (id) => request(`/sales-orders/${id}/cancel`, { method: "POST" }),

  // stock, ledger, reports
  lowStock: () => request("/reports/low-stock"),
  movements: (params) => request(`/movements${qs({ limit: 100, ...params })}`),
  adjustStock: (body) => request("/stock/adjust", { method: "POST", body }),
};
