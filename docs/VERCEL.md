# Vercel deployment

Deploy the repository root as the Vercel project root. `vercel.json` is the authoritative configuration: it installs the frontend lockfile, builds the static React dashboard with public-demo controls enabled, emits `frontend/dist`, routes `/api/:route` to the Python function, and sets its maximum duration to 10 seconds.

## Required environment variable

Set this server-side Vercel Project Environment Variable for Preview and Production:

| Name | Value |
| --- | --- |
| `DATABASE_URL` | PostgreSQL connection URI for the demo database, including `sslmode=require` when required by the provider |

Use the provider's pooled connection URI when available. Do not prefix this variable with `VITE_`, put it in a frontend setting, or commit it to Git. No Hindsight key or AI-provider key is used by this public demo. The API returns a generic unavailable response if the variable is missing or the database cannot be reached.

The API creates `opsmemory_demo_incidents` on first request; the database role needs permission to create tables and to select, insert, and update rows in its schema. The table constrains incident descriptions and outcomes to the supported synthetic demo values. The browser only offers the same prewritten sample inputs, and the API independently enforces those restrictions.

## Build and verification

Vercel uses these commands and output settings from the checked-in config:

```text
Install: npm --prefix frontend ci
Build:   npm --prefix frontend run build:vercel
Output:  frontend/dist
```

For local checks, run `npm ci` and `npm run build` from `frontend`, then run `python3 -m unittest` from `solo`. The Python tests mock database access; verifying a live deployment also requires a configured PostgreSQL database.

The previous repository history contains no Vercel deployment files or deployment branch. These files are a new implementation based on the checked-in dashboard and API behavior; they do not recover uncommitted files that were never pushed.
