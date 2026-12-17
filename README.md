# Fukushima Kosen — fire detector challenge

A 90-minute competition with **Google Colab for coding and your own website for everything else**. FastAPI serves the site, notebook, images, and scoring API. SQLite stores registrations and predictions on your server. No external storage, spreadsheet, authentication provider, or scoring service is required.

## Run locally

```sh
./run.sh
```

Open **http://127.0.0.1:8000**. The site is in Japanese by default; the header picker switches between 日本語 and English and remembers the choice per browser. Register with any name and team; no roster is needed. Open **http://127.0.0.1:8000/admin** and use the password generated in `private/admin-token.txt`. Click **Use short test timings**, then **Start visible scoring**. Solo testing works: a one-person team is allowed, so its team score equals your individual score.

The site downloads a notebook with the correct server and data URLs already filled in. A local Jupyter runtime can use localhost; **Colab needs a publicly reachable server URL**. For a quick test, `./scripts/tunnel.sh` starts a Cloudflare quick tunnel and runs the server with `PUBLIC_URL` set to it (new URL each run — see [setup](docs/setup.md#temporary-public-url-for-testing)). Follow [setup and HTTPS deployment](docs/setup.md) to host on your own machine or VPS.

## Included

| Deliverable | Location |
|---|---|
| Student notebook | [public/fire_challenge.ipynb](public/fire_challenge.ipynb), configured download at `/notebook.ipynb` |
| Student site and live team/individual boards | `/` and `/?view=board` |
| Instructor controls and CSV export | `/admin` |
| Japanese/English interface | [server/web/i18n.js](server/web/i18n.js), picker in the site header |
| Scoring service | [server/app.py](server/app.py) |
| Optional instructor notebook | [instructor/control.ipynb](instructor/control.ipynb) |
| Public images, embeddings, index | [public/data/assets/](public/data/assets/), bundled in [workshop.zip](public/data/workshop.zip) |
| Hidden images and labels | `private/hidden.zip`, `private/benchmark.json` — server only |
| One-page run sheet | [PDF](docs/run-of-show.pdf), [HTML](docs/run-of-show.html), [Markdown](docs/run-of-show.md) |
| Editable presentation slide | [PPTX](docs/presentation-template.pptx), [preview](docs/presentation-template-preview.pdf) |

## Competition behavior

Score: `max(0, 100 * (TP - 3 * FP) / total_positives)`. Team score is the median of the registered members' individual best scores (solo: own best; pair: mean of the two; trio: middle value). Teams self-register with one to three members; the first member shares a team code. Personal submission codes stay private. Both boards refresh every five seconds.

Start opens 60 minutes of visible scoring. Reveal closes visible scoring and serves the previously inaccessible hidden ZIP for a five-minute submission window. Students rerun their frozen detector and submit. Finalize recalculates scores from stored hidden predictions and publishes hidden-only rankings. The server rejects new submissions at or after the deadline; retrying an already accepted request is safe. New workshop archives the rehearsal and starts fresh registration.

The bundle contains 72 visible images and 100 distinct gallery images, with precomputed **DINOv3 ViT-S/16 embeddings** for the whole frame and nine overlapping crops. Students download no model and need no GPU. There are 30 additional hidden images. Images and labels were visually reviewed; source metadata remains private. No further licensing review was performed after the request to skip it.

## Instructor reference results

| Detector | Visible | Hidden |
|---|---:|---:|
| Starter rules | 61.1 | 46.7 |
| k-NN with all correctly curated examples | 80.6 | 53.3 |
| Reference region proposals + example verification | 94.4 | 60.0 |

Reference parameters were selected on the visible set. These are teaching-dataset results, not general fire-detection accuracy. See `private/reference.json` and `scripts/reference_detector.py`. The student notebook leaves the alternative dormant and the combination undisclosed except in the final hint.

## Development

The prepared dataset is sufficient to run the server; installing ML packages or rebuilding embeddings is unnecessary. Server dependencies are in `requirements-server.txt`. To run backend tests, also install `httpx`, then:

```sh
.venv/bin/python -m unittest discover -s tests -p 'test_server.py' -v
```

Notebook, image, and reference checks require `requirements-build.txt`:

```sh
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/evaluate.py
```

Optional full browser rehearsal: install `playwright` and Chrome, then run `.venv/bin/python scripts/smoke_site.py`. It uses a temporary database and checks registration, instructor controls, the downloaded notebook over HTTP, hidden submissions, final rankings, CSV export, mobile layout, and the Japanese/English toggle without changing the real session.

Notebook and material sources are `scripts/make_notebooks.py` and `scripts/make_materials.py`. Dataset rebuilding needs the private reviewed sources and cached DINOv3 model (`facebook/dinov3-vits16-pretrain-lvd1689m`, revision `114c1379950215c8b35dfcd4e90a5c251dde0d32`). Rebuild bundles, benchmark, and notebook together. Use a new database for a changed dataset; startup rejects mismatched data.

## Sharing boundary

Share the website URL with students. The application exposes only explicit public routes; it never serves the project directory. Keep this instructor repository and all of `private/` off public hosting. The Docker image excludes private files, which are mounted at runtime. Optional public repository publication must contain only `public/`.

Visible failure feedback necessarily lets students infer visible answers. The hidden set provides the overfitting lesson. The minute-60 code freeze is supervised; prediction-only submissions cannot enforce it. Fresh-runtime Colab download timing and school-network access need a rehearsal on the deployed URL.
