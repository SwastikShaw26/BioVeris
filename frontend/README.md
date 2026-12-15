# BioVeris frontend

React 19, TypeScript, Tailwind CSS 4 and Three.js, wired to the BioVeris FastAPI backend.

## Run it

Start the backend from the repository root, using the backend as it is:

```bash
pip install -r requirements.txt
pip install "numpy==2.2.6"   # see note below
python -m uvicorn backend.main:app --port 8000
```

Note: `requirements.txt` does not pin NumPy, so a fresh install pulls NumPy 2.4,
which the existing job code cannot run (`only 0-dimensional arrays can be converted
to Python scalars`). Installing `numpy==2.2.6` in your environment fixes that without
changing any backend file.

Then, in a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

The dev server is pinned to port 5173 (`strictPort`) because the backend only allows
CORS requests from `localhost` / `127.0.0.1` on ports 3000 and 5173.

To point the app at a different backend, copy `.env.example` to `.env` and set
`VITE_API_URL`. The backend must allow that page's origin.

## Scripts

| Command             | What it does                        |
| ------------------- | ----------------------------------- |
| `npm run dev`       | Vite dev server on port 5173        |
| `npm run typecheck` | `tsc --noEmit`                      |
| `npm run build`     | Type-check, then production build   |
| `npm run preview`   | Serve the production build          |

## What talks to the backend

| Screen element        | Endpoint                                          |
| --------------------- | ------------------------------------------------- |
| Status in the nav     | `GET /health`                                     |
| Model list and labels | `GET /api/v1/models`                              |
| Run simulation        | `POST /api/v1/simulations`, then poll `GET /api/v1/simulations/{id}` |
| Explain               | `POST /api/v1/simulations/{id}/explain`           |
| Replay                | `POST /api/v1/simulations/{id}/replay`            |

The API has no endpoint that lists past runs, so the run history is kept in this
browser's `localStorage` (the last 20 runs).

## Layout

```
src/
  lib/         api client, types, formatting, replay verdicts, shared scroll store
  hooks/       useHealth, useModels, useRunner, useRuns
  scene/       Three.js scene (loaded on demand) and its canvas wrapper
  components/  Story (scroll sequence), Nav, SetupForm, Chart, panels, history
```

If WebGL is unavailable the 3D scene is skipped and the page shows a flat hero. When
the visitor prefers reduced motion, the scroll sequence follows the scrollbar directly
instead of easing, and smooth scrolling is turned off.
