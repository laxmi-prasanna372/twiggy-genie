# Twiggy Genie Architecture

## Service view

```mermaid
flowchart LR
  R[React + Vite] -->|HTTPS REST| API[FastAPI Commerce API]
  S[Streamlit Community Cloud] -->|HTTPS REST| API
  AI[Gemini assistant in API] -->|Streamable HTTP + bearer JWT| MCP[Standalone MCP service]
  MCP --> DB[(Render PostgreSQL)]
  API --> DB
  API --> GEM[Google Gemini API]
```

## Responsibilities and flow

- React and Streamlit render the client, gather user intent, and send authenticated requests. Business validation stays in the API.
- FastAPI owns registration/login, user profile, restaurant/menu/search, cart, order preview/approval/placement, cancellation, and chat routes.
- SQLAlchemy models describe restaurants, dishes, users, carts, orders and confirmation records. The user ID comes from a verified bearer token, not a client-supplied ID.
- The MCP module uses the official Python SDK and `TwiggyTokenVerifier`. The standalone `app.mcp_entry` process mounts its Streamable HTTP app at `/mcp`; Render health is `/health`.
- Eight MCP tools cover search, menu, cart, preview, placement, tracking and cancellation. `place_order` and `cancel_order` call the existing authenticated commerce routes with the token attached to the MCP request. Gemini's tool allowlist still blocks order placement.
- The agent in `app.ai_agent` invokes a whitelist of MCP tools. It blocks model-driven placement; order approval and placement remain REST actions after the user reviews a preview.

## Order confirmation security

The REST preview creates a cryptographically random token and stores it in `order_confirmations`, bound to the authenticated user, a cart snapshot, total and expiration. Approval and placement reload the record, lock the cart, recalculate safety and amount, compare the snapshot, and mark the confirmation used during placement. This prevents the browser or model from deciding authoritative prices and supports one-use handling. High-value orders require the separate approval endpoint.

## Data relationships

```mermaid
erDiagram
  RESTAURANTS ||--o{ DISHES : offers
  USERS ||--o| CARTS : owns
  CARTS ||--o{ CART_ITEMS : contains
  DISHES ||--o{ CART_ITEMS : selected
  USERS ||--o{ ORDERS : places
  RESTAURANTS ||--o{ ORDERS : receives
  ORDERS ||--o{ ORDER_ITEMS : contains
  USERS ||--o{ ORDER_CONFIRMATIONS : authorizes
```

## Deployment choices and caveats

The Render blueprint defines a Postgres database and separate API and MCP web services. They run the same backend package but different entrypoints. Streamlit is a small compatibility client and does not replace the existing React application. Cross-origin browser requests use explicit `CORS_ORIGINS`; `CORS_ORIGIN_REGEX` supports a Streamlit host pattern where needed. The owner must set identical MCP issuer/resource URLs and a correct public MCP URL in service settings.

The first migration is a metadata bootstrap for a new empty database, not a reviewed schema evolution migration. For an existing database, take a backup and create/test a proper migration before applying changes. No deployment, live database operation, or paid Gemini request was executed during preparation.
