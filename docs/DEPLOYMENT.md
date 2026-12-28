# Deployment notes

1. Run backend/setup_env.py from backend. For a local API container run docker compose up --build from the root. Run the Vite frontend separately. The demo volume persists SQLite. The Docker build uses the small TF-IDF configuration and trains the classifier before startup.
2. Create a dedicated Atlas database and a least-privilege user. Allow only required server network access. Save its URI as a Render secret. Use an authorised Groq project key with the configured model.
3. Review render.yaml in the repository root. The Dockerfile needs the repository root build context. Supply ADMIN_EMAIL, a strong ADMIN_PASSWORD, MONGODB_URI, GROQ_API_KEY and the exact HTTPS FRONTEND_URL without a trailing slash. Keep the generated JWT key stable and private across restarts. Use one worker until concurrency is tested.
4. Select frontend as the Vercel project root. Set VITE_API_BASE_URL to the HTTPS API origin plus /api. Build with npm run build and serve dist. The rewrite handles React routes. Redeploy after changing build variables.
5. Check /api/health/ready, then sign in and test a synthetic enquiry, full model extraction, proposal download, restart persistence and deletion. Confirm the active provider badge and CORS origin. Do not publish or allocate resources until approved.

The manifest and container were prepared only. Docker was unavailable locally. The optional encoder needs semantic.txt and a cached model available to the runtime user. Measure memory and cold start before enabling it. No production sizing or spend is assumed.

## Before any public launch

Review data consent and vendor agreements. Add managed secret rotation, stronger account lifecycle controls, shared throttling, explicit retention, sanitised structured logs, abuse controls, database transactions, parser sandboxing and backups. Test replica consistency and failure recovery. Keep synthetic sessions separate. Verify catalogue terms and offer allocation manually.

References: [Render Blueprint](https://render.com/docs/blueprint-spec) and [Vite on Vercel](https://vercel.com/docs/frameworks/frontend/vite).
