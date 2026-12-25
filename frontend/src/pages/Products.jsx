import { useCallback, useState } from "react";
import { api } from "../api";
import { useAuth } from "../auth";
import { useAction, useLoad } from "../hooks";
import { LoadState, Notice, PageHead, money } from "../components/ui";

const blank = { sku: "", name: "", price: "", reorder_level: 0 };

export default function Products() {
  const { isAdmin } = useAuth();
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState("");
  const [form, setForm] = useState(blank);
  const [editingId, setEditingId] = useState(null);
  const [notice, setNotice] = useState(null);
  const notify = useCallback((n) => setNotice(n), []);
  const { busy, run } = useAction(notify);

  const { data, error, loading, reload } = useLoad(() => api.products({ q: search }), [search]);

  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  const submit = async (e) => {
    e.preventDefault();
    const body = { name: form.name, price: String(form.price), reorder_level: Number(form.reorder_level) };
    const ok =
      editingId === null
        ? await run(() => api.createProduct({ ...body, sku: form.sku }), "Product created.")
        : await run(() => api.updateProduct(editingId, body), "Product updated.");
    if (ok) {
      setForm(blank);
      setEditingId(null);
      reload();
    }
  };

  const startEdit = (p) => {
    setEditingId(p.id);
    setForm({ sku: p.sku, name: p.name, price: p.price, reorder_level: p.reorder_level });
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const remove = async (p) => {
    if (!window.confirm(`Delete ${p.name} (${p.sku})?`)) return;
    const result = await run(() => api.deleteProduct(p.id).then(() => true), "Product deleted.");
    if (result) reload();
  };

  return (
    <>
      <PageHead title="Products" />
      <Notice notice={notice} onClose={() => setNotice(null)} />

      <form className="card form" onSubmit={submit}>
        <h2>{editingId === null ? "Add product" : `Edit ${form.sku}`}</h2>
        <div className="row">
          <label>
            SKU
            <input value={form.sku} onChange={set("sku")} required disabled={editingId !== null} maxLength={64} />
          </label>
          <label className="grow">
            Name
            <input value={form.name} onChange={set("name")} required maxLength={255} />
          </label>
          <label className="narrow">
            Price
            <input type="number" min="0" step="0.01" value={form.price} onChange={set("price")} required />
          </label>
          <label className="narrow">
            Reorder level
            <input type="number" min="0" step="1" value={form.reorder_level} onChange={set("reorder_level")} required />
          </label>
        </div>
        <div className="row">
          <button className="btn primary" disabled={busy}>
            {editingId === null ? "Add product" : "Save changes"}
          </button>
          {editingId !== null && (
            <button
              type="button"
              className="btn ghost"
              onClick={() => {
                setEditingId(null);
                setForm(blank);
              }}
            >
              Cancel edit
            </button>
          )}
        </div>
      </form>

      <div className="card">
        <div className="row between">
          <h2>All products</h2>
          <form
            className="row"
            onSubmit={(e) => {
              e.preventDefault();
              setSearch(query.trim());
            }}
          >
            <input placeholder="Search SKU or name" value={query} onChange={(e) => setQuery(e.target.value)} />
            <button className="btn">Search</button>
            {search && (
              <button
                type="button"
                className="btn ghost"
                onClick={() => {
                  setQuery("");
                  setSearch("");
                }}
              >
                Clear
              </button>
            )}
          </form>
        </div>
        <LoadState loading={loading} error={error} onRetry={reload} />
        {data && data.length === 0 && <p className="muted">No products found.</p>}
        {data && data.length > 0 && (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>SKU</th>
                  <th>Name</th>
                  <th className="num">Price</th>
                  <th className="num">Reorder level</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {data.map((p) => (
                  <tr key={p.id}>
                    <td>{p.sku}</td>
                    <td>{p.name}</td>
                    <td className="num">{money(p.price)}</td>
                    <td className="num">{p.reorder_level}</td>
                    <td className="actions">
                      <button className="btn small" onClick={() => startEdit(p)}>
                        Edit
                      </button>
                      {isAdmin && (
                        <button className="btn small danger" disabled={busy} onClick={() => remove(p)}>
                          Delete
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
