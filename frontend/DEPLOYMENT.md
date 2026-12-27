# Frontend deployment

The Vite build is a static site. Deploy `frontend/dist` to Netlify or another
static host and configure `VITE_API_BASE_URL` to the public HTTPS origin of the
Twiggy API before the build. Leave it empty when a reverse proxy serves the UI
and API from the same origin. Never point a production browser at localhost.

For local development, the Vite server proxies `/api` and `/mcp` to
`http://127.0.0.1:8000`; override `VITE_DEV_API_TARGET` if the backend runs at
another address. Netlify's SPA rewrite and baseline security headers are in
`netlify.toml`.

Build and inspect locally:

```powershell
cd frontend
npm ci
npm run build
npm run preview
```

Set `VITE_API_BASE_URL` in the hosting provider's build environment. Vite
embeds this value in built JavaScript, so changing it requires a new build.

## Docker

Build the non-root Nginx image with the public API origin embedded at build
time:

```powershell
docker build --build-arg VITE_API_BASE_URL=https://api.example.com -t twiggy-genie-web .
docker run --rm -p 8080:8080 twiggy-genie-web
```

The image serves the SPA on port `8080`, supports client-side routes, adds
baseline security headers, and caches versioned static assets. It does not
contain API credentials or the backend; deploy the API separately and allow
the deployed frontend origin in the backend's `CORS_ORIGINS`.
