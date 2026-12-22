# Frontend (React + Vite + Tailwind)

```bash
npm install
cp .env.example .env     # VITE_API_URL=http://localhost:8000
npm run dev              # http://localhost:5173
```

| Folder | What's there |
|---|---|
| `src/pages/` | One component per screen: Home (samples + upload), Auth (login/signup), Analysis (dashboard), History |
| `src/components/` | Dashboard pieces: stat cards, monthly chart, category chart, eligibility card, transactions table |
| `src/lib/api.js` | `fetch` wrapper: adds the JWT, refreshes it once on 401, turns errors into readable messages |
