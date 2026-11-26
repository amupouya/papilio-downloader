# Papilio Downloader Admin

The admin app provides administrator sign-in and sign-out, Telegram bot registration, and a paged inventory with the latest stored connection status. It supports Persian and English layouts and light and dark themes.

## Development

Run these commands from this directory with Node.js 20.19 or 22.12 and newer, and the pnpm version pinned in `package.json`.

```bash
pnpm install --frozen-lockfile
pnpm dev
```

Start the [backend API](../../backend/README.md#quick-start) to sign in with an existing administrator. The Vite server forwards `/api` to `http://127.0.0.1:8080` and removes that prefix. Set `PAPILIO_API_ORIGIN` when starting Vite to use a different upstream origin. The browser keeps credentials in memory, so a reload requires signing in again.

Open `/preview.html` on the dev server to inspect the workspace without calling the API. Add `?empty=1` to try the first-bot flow. This entrypoint uses in-memory sample data and is excluded from the production build.

## Build and test

```bash
pnpm build
pnpm exec playwright install chromium
pnpm test
```

Browser tests use controlled responses for authentication. For a production deployment, serve `dist/` and route `/api/admin/` to the backend's `/admin/` on the same origin.
