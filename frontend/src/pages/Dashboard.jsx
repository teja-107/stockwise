import { api } from "../api";
import { useLoad } from "../hooks";
import { LoadState, PageHead, Status, byId, fmtDate } from "../components/ui";

export default function Dashboard() {
  const { data, error, loading, reload } = useLoad(async () => {
    const [products, warehouses, lowStock, movements, sales, purchases] = await Promise.all([
      api.products(),
      api.warehouses(),
      api.lowStock(),
      api.movements({ limit: 8 }),
      api.salesOrders(),
      api.purchaseOrders(),
    ]);
    return { products, warehouses, lowStock, movements, sales, purchases };
  }, []);

  if (loading || error) {
    return (
      <>
        <PageHead title="Dashboard" />
        <LoadState loading={loading} error={error} onRetry={reload} />
      </>
    );
  }

  const { products, warehouses, lowStock, movements, sales, purchases } = data;
  const productMap = byId(products);
  const whMap = byId(warehouses);
  const openSales = sales.filter((o) => o.status === "draft").length;
  const openPurchases = purchases.filter((o) => o.status === "draft").length;

  return (
    <>
      <PageHead title="Dashboard">
        <button className="btn ghost" onClick={reload}>
          Refresh
        </button>
      </PageHead>

      <div className="stats">
        <div className="stat">
          <span className="stat-n">{products.length}</span>
          <span className="stat-l">Products</span>
        </div>
        <div className="stat">
          <span className="stat-n">{warehouses.length}</span>
          <span className="stat-l">Warehouses</span>
        </div>
        <div className={`stat ${lowStock.length ? "warn" : ""}`}>
          <span className="stat-n">{lowStock.length}</span>
          <span className="stat-l">Low-stock products</span>
        </div>
        <div className="stat">
          <span className="stat-n">{openSales}</span>
          <span className="stat-l">Draft sales orders</span>
        </div>
        <div className="stat">
          <span className="stat-n">{openPurchases}</span>
          <span className="stat-l">Draft purchase orders</span>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <h2>Low stock</h2>
          {lowStock.length === 0 ? (
            <p className="muted">Everything is above its reorder level.</p>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>SKU</th>
                    <th>Product</th>
                    <th className="num">On hand</th>
                    <th className="num">Reorder at</th>
                  </tr>
                </thead>
                <tbody>
                  {lowStock.map((p) => (
                    <tr key={p.product_id}>
                      <td>{p.sku}</td>
                      <td>{p.name}</td>
                      <td className="num bad">{p.total_quantity}</td>
                      <td className="num">{p.reorder_level}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="card">
          <h2>Recent stock movements</h2>
          {movements.length === 0 ? (
            <p className="muted">No movements yet. Receive a purchase order to add stock.</p>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>When</th>
                    <th>Product</th>
                    <th>Warehouse</th>
                    <th className="num">Change</th>
                    <th>Reason</th>
                  </tr>
                </thead>
                <tbody>
                  {movements.map((m) => (
                    <tr key={m.id}>
                      <td>{fmtDate(m.created_at)}</td>
                      <td>{productMap[m.product_id]?.name ?? m.product_id}</td>
                      <td>{whMap[m.warehouse_id]?.name ?? m.warehouse_id}</td>
                      <td className={`num ${m.change < 0 ? "bad" : "good"}`}>{m.change > 0 ? `+${m.change}` : m.change}</td>
                      <td>
                        <Status value={m.reason} />
                      </td>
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
