# Optional hosting

For the local review build, follow the [demo instructions](../README.md#run-the-demo). The settings below apply to normal server mode.

## Host on Railway

The simplest setup uses one Railway service. Python serves both the dashboard and its API. Keep licensed data local unless your agreement allows hosted processing. Start with a synthetic CSV or data you own.

1. Use the repository root as the service root and Railpack as the builder. The existing `railpack.json` builds the client with Node 22. Set [`RAILPACK_PYTHON_VERSION`](https://railpack.com/languages/python/) to `3.14` for Zstandard support. Set the start command to `python app.py`. Railway provides `PORT`.
2. Generate a public HTTPS domain. The app uses [`RAILWAY_PUBLIC_DOMAIN`](https://docs.railway.com/variables/reference) to accept requests for that host. If the value is missing, set it to the hostname without `https://` or a trailing slash.
3. Set `SIGHT_SENSE_PASSWORD` to a long, random password in Railway's service variables. Keep it out of Git and Vercel's client build. Sign in with username `scout` and this password over HTTPS. Anyone with the password can read, export and import records.
4. Attach a persistent volume at `/data` and use one replica. The app reads `RAILWAY_VOLUME_MOUNT_PATH` automatically. An explicit `STL_DATA_DIR` overrides it, so remove any Windows path on Railway. A fresh volume starts empty. The database on your computer stays there.
5. Set the health check path to `/api/health`. Open that path on the Railway domain and expect `{"ok":true}`. Then open `/api/catalog` to verify sign-in and database access. An empty options list means the service needs data. Open the root page and use **Upload rounds**.

### Optional Vercel frontend

Set Vercel's root directory to `web`, use the Vite preset, build with `npm run build` and serve `dist`. The [external rewrite](https://vercel.com/docs/routing/rewrites) in [web/vercel.json](../web/vercel.json) forwards `/api/:path*` to the same path on Railway. Update the destination hostname if the Railway domain changes. Test `/api/health` on both domains, then `/api/catalog`. HTML on the Vercel API path indicates a routing problem. A 403 from Railway means the hostname or upload request was rejected. A 401 requires sign-in.
