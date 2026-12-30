# Deploy the public demo (Render + Neon)

The public demo is read-only, uses a separate synthetic PostgreSQL database, and does not ask visitors for credentials. It deliberately disables team management, admin, and writes. Run the project locally for full owner/staff functionality.

1. Create a new, empty Neon **free** PostgreSQL project for BizPulse. Use its direct PostgreSQL connection string, never the password or URL from the local database.
2. Create a Render **free** Docker web service using the public GitHub repository. Use the root Dockerfile, not a separate static site. Alternatively use the included Render Blueprint.
3. Set server-side environment variables:

| Key | Value |
| --- | --- |
| DJANGO_DEBUG | 0 |
| BIZPULSE_PUBLIC_DEMO | 1 |
| DJANGO_SECRET_KEY | Generate a strong random secret in Render |
| DATABASE_URL | The new Neon PostgreSQL connection string (secret) |

Render supplies RENDER_EXTERNAL_HOSTNAME automatically. No credentials belong in source code or frontend environment variables. The PostgreSQL connection verifies the server certificate and hostname.

The container builds React, installs locked Python dependencies, migrates the database, validates and seeds the empty demo database, collects static assets, and starts Gunicorn. It refuses a database containing user accounts or non-demo customer/product records.

4. Verify the live URL and /api/health/. Open Overview, Inventory, Customers, Orders and Sales analytics. Verify anonymous writes and /admin/ are denied.
5. The initial free-host wake-up may take a minute. Neon and Render free plans are quota-limited; check their billing dashboards before enabling any paid tier.

Official references: [Render free services](https://render.com/docs/free), [Render Docker](https://render.com/docs/docker), [Neon plans](https://neon.com/docs/introduction/plans), [Neon secure connections](https://neon.com/docs/connect/connect-securely).

