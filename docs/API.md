# REST surface

See http://localhost:8000/docs for schemas. Use a bearer token from login or registration. Session operations check ownership. Admin paths require the admin role.

- `GET /api/health/ready` — Health
- `GET /api/health` — Health
- `POST /api/auth/{mode}` — Login
- `GET /api/auth/me` — Me
- `GET /api/catalogue` — Catalogue
- `PUT /api/admin/catalogue` — Update
- `POST /api/admin/knowledge/reindex` — Reindex
- `GET /api/admin/evaluations` — Evaluation
- `POST /api/sessions` — New
- `GET /api/sessions` — Sessions
- `GET /api/admin/leads` — Leads
- `GET /api/sessions/{sid}` — Get
- `DELETE /api/sessions/{sid}` — Delete
- `POST /api/sessions/{sid}/chat` — Chat
- `PUT /api/requirements/{sid}` — Edit
- `POST /api/sessions/{sid}/upload` — Upload
- `POST /api/sessions/{sid}/proposal` — Proposal
- `PATCH /api/admin/leads/{sid}` — Review
- `GET /api/proposals/{pid}/{fmt}` — Download
