# StockWise frontend

React + Vite dashboard for the [StockWise API](https://github.com/teja-107/stockwise).

**Pages:** login/register, dashboard (stats, low stock, recent movements), products, warehouses (with per-warehouse stock), purchase orders, sales orders, stock ledger (with admin-only manual adjustments).

Admin-only actions (delete product, add warehouse, adjust stock) are hidden for staff, and the API enforces them regardless.

## Run locally

Start the backend first (see the backend README), then:

```bash
npm install
cp .env.example .env      # Windows: copy .env.example .env
npm run dev
```

Open http://localhost:5173. The first account you register is the admin.

`VITE_API_URL` in `.env` must point at your backend, for example `http://localhost:8000` or your deployed URL.

## Backend setting you need

The browser blocks calls to another origin unless the API allows it. The backend reads allowed origins from `CORS_ORIGINS` (comma-separated):

```
CORS_ORIGINS=http://localhost:5173,https://your-frontend.vercel.app
```

Set this on your backend host and redeploy whenever the frontend URL changes.

## Deploy (Vercel or Netlify)

1. Push this folder to its own GitHub repo.
2. Import it in Vercel or Netlify. The build command is `npm run build` and the output folder is `dist`.
3. Add the environment variable `VITE_API_URL` set to your deployed backend URL (no trailing slash), then deploy.
4. Copy the frontend URL into `CORS_ORIGINS` on the backend.

`vercel.json` and `public/_redirects` make page refreshes work on both hosts.

## Notes

- The JWT is kept in `localStorage`. That is fine for a portfolio project; a production app might prefer httpOnly cookies.
- Free backend hosts sleep when idle, so the first request can take up to a minute.
