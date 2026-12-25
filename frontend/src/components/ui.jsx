import { useEffect } from "react";

export function Notice({ notice, onClose }) {
  useEffect(() => {
    if (!notice || notice.kind === "error") return undefined;
    const t = setTimeout(onClose, 5000);
    return () => clearTimeout(t);
  }, [notice, onClose]);

  if (!notice) return null;
  return (
    <div className={`notice ${notice.kind}`} role="status">
      <span>{notice.text}</span>
      <button className="notice-close" onClick={onClose} aria-label="Dismiss">
        ×
      </button>
    </div>
  );
}

export function Status({ value }) {
  return <span className={`badge status-${value}`}>{String(value).replace(/_/g, " ")}</span>;
}

export function PageHead({ title, children }) {
  return (
    <div className="page-head">
      <h1>{title}</h1>
      <div className="page-actions">{children}</div>
    </div>
  );
}

export function LoadState({ loading, error, onRetry }) {
  if (loading) return <p className="muted">Loading…</p>;
  if (error)
    return (
      <div className="notice error">
        <span>{error}</span>
        {onRetry && (
          <button className="btn small" onClick={onRetry}>
            Retry
          </button>
        )}
      </div>
    );
  return null;
}

export const fmtDate = (iso) =>
  iso
    ? new Date(iso.endsWith("Z") || iso.includes("+") ? iso : `${iso}Z`).toLocaleString(undefined, {
        dateStyle: "medium",
        timeStyle: "short",
      })
    : "—";

export const money = (v) => `₹${Number(v).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

export const byId = (list) => Object.fromEntries((list || []).map((x) => [x.id, x]));
