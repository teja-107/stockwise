import { useCallback, useState } from "react";
import { api } from "../api";
import { useAction, useLoad } from "../hooks";
import { LoadState, Notice, PageHead, Status, byId, fmtDate, money } from "./ui";

const CONFIG = {
  purchase: {
    title: "Purchase orders",
    party: "Supplier",
    list: () => api.purchaseOrders(),
    create: (b) => api.createPurchaseOrder(b),
    partyField: "supplier_name",
    hint: "A purchase order adds stock to a warehouse when you mark it received.",
  },
  sales: {
    title: "Sales orders",
    party: "Customer",
    list: () => api.salesOrders(),
    create: (b) => api.createSalesOrder(b),
    partyField: "customer_name",
    hint: "Confirming a sales order removes stock. If there isn't enough, it is rejected and nothing changes.",
  },
};

const emptyLine = { product_id: "", quantity: 1, unit_cost: "" };

function OrderForm({ kind, products, warehouses, onCreated, notify }) {
  const cfg = CONFIG[kind];
  const [party, setParty] = useState("");
  const [warehouseId, setWarehouseId] = useState("");
  const [lines, setLines] = useState([{ ...emptyLine }]);
  const { busy, run } = useAction(notify);

  const setLine = (i, patch) => setLines((ls) => ls.map((l, idx) => (idx === i ? { ...l, ...patch } : l)));

  const submit = async (e) => {
    e.preventDefault();
    const items = lines.map((l) =>
      kind === "purchase"
        ? { product_id: Number(l.product_id), quantity: Number(l.quantity), unit_cost: String(l.unit_cost || "0") }
        : { product_id: Number(l.product_id), quantity: Number(l.quantity) }
    );
    const body = { [cfg.partyField]: party, warehouse_id: Number(warehouseId), items };
    const created = await run(() => cfg.create(body));
    if (created) {
      notify({ kind: "ok", text: `Order #${created.id} created as a draft.` });
      setParty("");
      setLines([{ ...emptyLine }]);
      onCreated();
    }
  };

  return (
    <form className="card form" onSubmit={submit}>
      <h2>New {kind} order</h2>
      <p className="muted">{cfg.hint}</p>
      <div className="row">
        <label>
          {cfg.party}
          <input value={party} onChange={(e) => setParty(e.target.value)} required maxLength={255} />
        </label>
        <label>
          Warehouse
          <select value={warehouseId} onChange={(e) => setWarehouseId(e.target.value)} required>
            <option value="">Select…</option>
            {warehouses.map((w) => (
              <option key={w.id} value={w.id}>
                {w.name}
              </option>
            ))}
          </select>
        </label>
      </div>

      <div className="lines">
        {lines.map((l, i) => (
          <div className="row line" key={i}>
            <label className="grow">
              Product
              <select value={l.product_id} onChange={(e) => setLine(i, { product_id: e.target.value })} required>
                <option value="">Select…</option>
                {products.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.sku} · {p.name}
                  </option>
                ))}
              </select>
            </label>
            <label className="narrow">
              Qty
              <input
                type="number"
                min="1"
                step="1"
                value={l.quantity}
                onChange={(e) => setLine(i, { quantity: e.target.value })}
                required
              />
            </label>
            {kind === "purchase" && (
              <label className="narrow">
                Unit cost
                <input
                  type="number"
                  min="0"
                  step="0.01"
                  value={l.unit_cost}
                  onChange={(e) => setLine(i, { unit_cost: e.target.value })}
                  required
                />
              </label>
            )}
            {lines.length > 1 && (
              <button type="button" className="btn small ghost" onClick={() => setLines((ls) => ls.filter((_, x) => x !== i))}>
                Remove
              </button>
            )}
          </div>
        ))}
      </div>

      <div className="row">
        <button type="button" className="btn ghost" onClick={() => setLines((ls) => [...ls, { ...emptyLine }])}>
          + Add line
        </button>
        <button className="btn primary" disabled={busy}>
          {busy ? "Saving…" : "Create draft order"}
        </button>
      </div>
    </form>
  );
}

export default function OrdersPage({ kind }) {
  const cfg = CONFIG[kind];
  const [notice, setNotice] = useState(null);
  const notify = useCallback((n) => setNotice(n), []);
  const { busy, run } = useAction(notify);

  const orders = useLoad(cfg.list, [kind]);
  const refs = useLoad(async () => {
    const [products, warehouses] = await Promise.all([api.products(), api.warehouses()]);
    return { products, warehouses };
  }, []);

  const products = refs.data?.products || [];
  const warehouses = refs.data?.warehouses || [];
  const productMap = byId(products);
  const whMap = byId(warehouses);

  // Always reload afterwards, even on failure, so the table shows the real state.
  const act = (fn, msg) => async () => {
    await run(() => fn().then((r) => r ?? true), msg);
    orders.reload();
  };

  const total = (o) =>
    kind === "sales" ? money(o.items.reduce((s, i) => s + Number(i.unit_price) * i.quantity, 0)) : money(o.items.reduce((s, i) => s + Number(i.unit_cost) * i.quantity, 0));

  const actions = (o) => {
    if (kind === "purchase") {
      return o.status === "draft" ? (
        <>
          <button className="btn small primary" disabled={busy} onClick={act(() => api.receivePurchaseOrder(o.id), `Order #${o.id} received. Stock added.`)}>
            Receive
          </button>
          <button className="btn small ghost" disabled={busy} onClick={act(() => api.cancelPurchaseOrder(o.id), `Order #${o.id} cancelled.`)}>
            Cancel
          </button>
        </>
      ) : null;
    }
    if (o.status === "draft")
      return (
        <>
          <button className="btn small primary" disabled={busy} onClick={act(() => api.confirmSalesOrder(o.id), `Order #${o.id} confirmed. Stock removed.`)}>
            Confirm
          </button>
          <button className="btn small ghost" disabled={busy} onClick={act(() => api.cancelSalesOrder(o.id), `Order #${o.id} cancelled.`)}>
            Cancel
          </button>
        </>
      );
    if (o.status === "confirmed")
      return (
        <button className="btn small ghost" disabled={busy} onClick={act(() => api.cancelSalesOrder(o.id), `Order #${o.id} cancelled. Stock returned.`)}>
          Cancel &amp; return stock
        </button>
      );
    return null;
  };

  return (
    <>
      <PageHead title={cfg.title} />
      <Notice notice={notice} onClose={() => setNotice(null)} />
      <LoadState loading={refs.loading} error={refs.error} onRetry={refs.reload} />
      {!refs.loading && !refs.error && (
        products.length === 0 || warehouses.length === 0 ? (
          <div className="notice info">Create at least one product and one warehouse first.</div>
        ) : (
          <OrderForm kind={kind} products={products} warehouses={warehouses} notify={notify} onCreated={orders.reload} />
        )
      )}

      <div className="card">
        <h2>All orders</h2>
        <LoadState loading={orders.loading} error={orders.error} onRetry={orders.reload} />
        {orders.data && orders.data.length === 0 && <p className="muted">No orders yet.</p>}
        {orders.data && orders.data.length > 0 && (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>#</th>
                  <th>{cfg.party}</th>
                  <th>Warehouse</th>
                  <th>Items</th>
                  <th className="num">Total</th>
                  <th>Status</th>
                  <th>Created</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {orders.data.map((o) => (
                  <tr key={o.id}>
                    <td>{o.id}</td>
                    <td>{o[cfg.partyField]}</td>
                    <td>{whMap[o.warehouse_id]?.name ?? o.warehouse_id}</td>
                    <td>
                      {o.items.map((i) => (
                        <div key={i.id}>
                          {i.quantity} × {productMap[i.product_id]?.name ?? `#${i.product_id}`}
                        </div>
                      ))}
                    </td>
                    <td className="num">{total(o)}</td>
                    <td>
                      <Status value={o.status} />
                    </td>
                    <td>{fmtDate(o.created_at)}</td>
                    <td className="actions">{actions(o)}</td>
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
