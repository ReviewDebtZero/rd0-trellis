# web

The site for Trellis. Next.js 15, static export, no server.

Every number on the page comes from `src/data/trellis.json`, which `scripts/make_data.py` writes from
`research/results/`. Do not type a number into a component; re-run the script after any experiment re-run.

```sh
python3 scripts/make_data.py   # refresh src/data/trellis.json
npm ci
npm run dev                    # http://localhost:3000
npm run build                  # static site in out/
npm run lint && npm run typecheck
```

Netlify builds it from the repo root `netlify.toml` (base `web`, publish `out`).
