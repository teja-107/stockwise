import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../auth";

const links = [
  ["/", "Dashboard"],
  ["/products", "Products"],
  ["/warehouses", "Warehouses"],
  ["/purchase-orders", "Purchase orders"],
  ["/sales-orders", "Sales orders"],
  ["/ledger", "Stock ledger"],
];

export default function Layout() {
  const { user, logout } = useAuth();
  return (
    <div className="shell">
      <header className="topbar">
        <div className="brand">StockWise</div>
        <nav>
          {links.map(([to, label]) => (
            <NavLink key={to} to={to} end={to === "/"} className={({ isActive }) => (isActive ? "active" : "")}>
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="who">
          <span className="who-email">{user.email}</span>
          <span className={`badge ${user.role}`}>{user.role}</span>
          <button className="btn small ghost" onClick={logout}>
            Log out
          </button>
        </div>
      </header>
      <main className="content">
        <Outlet />
      </main>
    </div>
  );
}
