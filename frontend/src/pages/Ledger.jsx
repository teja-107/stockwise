import { useCallback, useState } from "react";
import { api } from "../api";
import { useAuth } from "../auth";
import { useAction, useLoad } from "../hooks";
import { LoadState, Notice, PageHead, Status, byId, fmtDate } from "../components/ui";

export default function Ledger() {
  const { isAdmin } = useAuth();
  const [productId, setProductId] = useState("");
  const [warehouseId, setWarehouseId] = useState("");
  const [adj, setAdj] = useState({ product_id: "", warehouse_id: "", change: "" });
  const [notice, setNotice] = useState(null);
  const notify = useCallback((n) => setNotice(n), []);
  const { busy, run } = useAction(notify);

  const refs = useLoad(async () => {
    const [products, warehouses] = await Promise.all([api.products(), api.warehouses()]);
    return { products, warehouses };
  }, []);
  const moves = useLoad(() => api.movements({ product_id: productId, warehouse_id: warehouseId }), [productId, warehouseId]);

  const products = refs.data?.products || [];
  const warehouses = refs.data?.warehouses || [];
  const productMap = byId(products);
  const whMap = byId(warehouses);

  const adjust = async (e) => {
    e.preventDefault();
    const body = {
      product_id: Number(adj.product_id),
      warehouse_id: Number(adj.warehouse_id),
      change: Number(adj.change),
    };
    const ok = await run(() => api.adjustStock(body), "Adjustment recorded.");
    if (ok) {
      setAdj({ product_id: "", warehouse_id: "", change: "" });
      moves.reload();
    }
  };

  return (
    <>
      <PageHead title="Stock ledger" />
      <Notice notice={notice} onClose={() => setNotice(null)} />
      <p className="muted">
        Every change to stock is recorded here and never edited. The stock levels you see elsewhere are the sum of these rows.
      </p>

      {isAdmin && (
        <form className="card form" onSubmit={adjust}>
          <h2>Manual adjustment</h2>
          <p className="muted">Use a positive number to add stock and a negative number to remove it, for example after a stock count. Stock cannot go below zero.</p>
          <div className="row">
            <label className="grow">
              Product
              <select value={adj.product_id} onChange={(e) => setAdj({ ...adj, product_id: e.target.value })} required>
                <option value="">Select…</option>
                {products.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.sku} · {p.name}
                  </option>
                ))}
              </select>
            </label>
            <label className="grow">
              Warehouse
              <select value={adj.warehouse_id} onChange={(e) => setAdj({ ...adj, warehouse_id: e.target.value })} required>
                <option value="">Select…</option>
                {warehouses.map((w) => (
                  <option key={w.id} value={w.id}>
                    {w.name}
                  </option>
                ))}
              </select>
            </label>
            <label className="narrow">
              Change
              <input type="number" step="1" value={adj.change} onChange={(e) => setAdj({ ...adj, change: e.target.value })} required />
            </label>
            <button className="btn primary" disabled={busy}>
              Apply
            </button>
          </div>
        </form>
      )}

      <div className="card">
        <div className="row between">
          <h2>Movements</h2>
          <div className="row">
            <select value={productId} onChange={(e) => setProductId(e.target.value)}>
              <option value="">All products</option>
              {products.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
            <select value={warehouseId} onChange={(e) => setWarehouseId(e.target.value)}>
              <option value="">All warehouses</option>
              {warehouses.map((w) => (
                <option key={w.id} value={w.id}>
                  {w.name}
                </option>
              ))}
            </select>
          </div>
        </div>
        <LoadState loading={moves.loading} error={moves.error} onRetry={moves.reload} />
        {moves.data && moves.data.length === 0 && <p className="muted">No movements match.</p>}
        {moves.data && moves.data.length > 0 && (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>#</th>
                  <th>When</th>
                  <th>Product</th>
                  <th>Warehouse</th>
                  <th className="num">Change</th>
                  <th>Reason</th>
                  <th>Reference</th>
                </tr>
              </thead>
              <tbody>
                {moves.data.map((m) => (
                  <tr key={m.id}>
                    <td>{m.id}</td>
                    <td>{fmtDate(m.created_at)}</td>
                    <td>{productMap[m.product_id]?.name ?? m.product_id}</td>
                    <td>{whMap[m.warehouse_id]?.name ?? m.warehouse_id}</td>
                    <td className={`num ${m.change < 0 ? "bad" : "good"}`}>{m.change > 0 ? `+${m.change}` : m.change}</td>
                    <td>
                      <Status value={m.reason} />
                    </td>
                    <td>{m.reference_type ? `${m.reference_type.replace("_", " ")} #${m.reference_id ?? ""}` : "—"}</td>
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
