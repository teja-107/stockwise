import { useCallback, useState } from "react";
import { api } from "../api";
import { useAuth } from "../auth";
import { useAction, useLoad } from "../hooks";
import { LoadState, Notice, PageHead, byId } from "../components/ui";

export default function Warehouses() {
  const { isAdmin } = useAuth();
  const [name, setName] = useState("");
  const [location, setLocation] = useState("");
  const [selected, setSelected] = useState(null);
  const [notice, setNotice] = useState(null);
  const notify = useCallback((n) => setNotice(n), []);
  const { busy, run } = useAction(notify);

  const warehouses = useLoad(() => api.warehouses(), []);
  const products = useLoad(() => api.products(), []);
  const stock = useLoad(() => (selected ? api.warehouseStock(selected.id) : Promise.resolve(null)), [selected?.id]);
  const productMap = byId(products.data);

  const create = async (e) => {
    e.preventDefault();
    const ok = await run(() => api.createWarehouse({ name, location }), "Warehouse created.");
    if (ok) {
      setName("");
      setLocation("");
      warehouses.reload();
    }
  };

  return (
    <>
      <PageHead title="Warehouses" />
      <Notice notice={notice} onClose={() => setNotice(null)} />

      {isAdmin ? (
        <form className="card form" onSubmit={create}>
          <h2>Add warehouse</h2>
          <div className="row">
            <label className="grow">
              Name
              <input value={name} onChange={(e) => setName(e.target.value)} required maxLength={255} />
            </label>
            <label className="grow">
              Location
              <input value={location} onChange={(e) => setLocation(e.target.value)} maxLength={255} />
            </label>
            <button className="btn primary" disabled={busy}>
              Add
            </button>
          </div>
        </form>
      ) : (
        <div className="notice info">Only admins can add warehouses.</div>
      )}

      <div className="grid-2">
        <div className="card">
          <h2>All warehouses</h2>
          <LoadState loading={warehouses.loading} error={warehouses.error} onRetry={warehouses.reload} />
          {warehouses.data && warehouses.data.length === 0 && <p className="muted">No warehouses yet.</p>}
          {warehouses.data && warehouses.data.length > 0 && (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Location</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {warehouses.data.map((w) => (
                    <tr key={w.id} className={selected?.id === w.id ? "selected" : ""}>
                      <td>{w.name}</td>
                      <td>{w.location || "—"}</td>
                      <td className="actions">
                        <button className="btn small" onClick={() => setSelected(w)}>
                          View stock
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="card">
          <h2>{selected ? `Stock in ${selected.name}` : "Stock"}</h2>
          {!selected && <p className="muted">Choose a warehouse to see what it holds.</p>}
          {selected && <LoadState loading={stock.loading} error={stock.error} onRetry={stock.reload} />}
          {selected && stock.data && stock.data.length === 0 && <p className="muted">No stock here yet.</p>}
          {selected && stock.data && stock.data.length > 0 && (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>SKU</th>
                    <th>Product</th>
                    <th className="num">Quantity</th>
                  </tr>
                </thead>
                <tbody>
                  {stock.data.map((s) => (
                    <tr key={s.product_id}>
                      <td>{productMap[s.product_id]?.sku ?? "—"}</td>
                      <td>{productMap[s.product_id]?.name ?? `#${s.product_id}`}</td>
                      <td className="num">{s.quantity}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </>
  );
}
