# Papilio Downloader Admin

The admin workspace shows confirmed downloads by source, searchable bot users with lifetime usage, and the selected user's download requests. Operators can queue a single link or paste text containing multiple links. The Stats view charts recorded downloader results and stored volume by time and source, separately from confirmed Telegram deliveries. The bot inventory manages registration, webhook status, appearance, and promotion channels. The workspace supports Persian and English layouts and light and dark themes.

## Development

Run these commands from this directory with Node.js 20.19 or 22.12 and newer, and the pnpm version pinned in `package.json`.

```bash
pnpm install --frozen-lockfile
pnpm dev
```

Start the [backend API](../../backend/README.md#quick-start) and open `http://127.0.0.1:5173`. Sign in with the mobile number and password of an administrator in that backend. For a fresh database, create the first administrator with `papilio-downloader users owner` using the same backend configuration. There is no default login.

The Vite server forwards `/api` to `http://127.0.0.1:8080` and removes that prefix. Set `PAPILIO_API_ORIGIN` when starting Vite to use a different upstream origin. The browser keeps credentials in memory, so a reload requires signing in again.

To register a webhook, use the public HTTPS base address of the backend, not the admin app's address. Papilio adds the selected bot's callback path and secret. A loopback preview can manage the setting but cannot receive updates from Telegram.

In **Bot appearance → Messages**, choose plain text or Markdown independently for the welcome and help messages. The editor includes formatting controls, undo and redo, and a live preview. Existing plain messages keep their format until explicitly changed.

In **Bot appearance → Search button → Choose emoji**, browse Unicode emoji or open a Telegram pack by its short name or `t.me/addemoji/…` link. The picker marks animated items and previews the first TGS or WebM item when the pack opens. Any registered bot can be used to browse a pack. Using a custom emoji depends on the bot’s reported capability, and a regular emoji can be saved as a fallback. The editor does not upload animated assets.

## Build and test

```bash
pnpm build
pnpm exec playwright install chromium
pnpm test
```

Standard browser tests use controlled responses. To exercise download registration in a real local stack, set `PAPILIO_API_ORIGIN` to an isolated migrated backend, `PAPILIO_PREVIEW_MOBILE` and `PAPILIO_PREVIEW_PASSWORD` to a local administrator, and `PAPILIO_PREVIEW_AVA`, `PAPILIO_PREVIEW_NIMA`, and `PAPILIO_PREVIEW_SARA` to registered test profile IDs. Keep download workers stopped so requests remain in the queue.

```bash
PAPILIO_LIVE_E2E=1 pnpm test tests/download-admission.live.spec.ts
```

For a production deployment, serve `dist/` and route `/api/admin/` to the backend's `/admin/` on the same origin.

The app serves [Arad 2.5.1](https://github.com/MohamadDarvishi/Arad/tree/2.5.1) (non-Latin variable edition) and [Geist](https://github.com/vercel/geist-font) locally. Both are licensed under the SIL Open Font License 1.1. Their notices are included in [public/licenses](public/licenses/).
