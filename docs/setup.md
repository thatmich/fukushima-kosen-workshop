# Self-hosted setup

The website, registration, leaderboard, image downloads, and scoring run on your server. Google Colab is only the coding environment. Existing cloud uploads are unused; this application reads local files.

## Test as one student

1. From the project directory, run `./run.sh`. It creates a Python environment and installs the small server dependencies if needed. The prepared `private/benchmark.json` and `private/hidden.zip` must be present.
2. Open `http://127.0.0.1:8000`. Enter a name and team, leaving team code blank to create the team. Save your personal student code. No roster or attendance count is needed.
3. Open `http://127.0.0.1:8000/admin` in another tab. Read the generated instructor password with `cat private/admin-token.txt` and log in. Click **Use short test timings**, then **Start visible scoring**. This opens one minute of visible submissions; reveal can happen earlier.
4. Download the notebook from the student page. For a localhost test, open it in local Jupyter, run all, paste the three registration values into the scoring cell, and run that cell. With the project's build dependencies installed, local Jupyter can be started using `.venv/bin/python -m jupyter lab` (install `jupyterlab` if missing).
5. Confirm your score and failure thumbnails. A one-person team is allowed, so your team score equals your individual score.
6. Click **Reveal hidden set** in the instructor tab. Run `use_hidden_set()` and `submit(NAME, TEAM)` in the notebook. The short test gives 15 seconds; change the duration before reveal if you need more time. Hidden submissions return receipts without scores.
7. After the countdown ends, click **Finalize hidden scores**. Both boards now use only hidden scores, recalculated from stored predictions. Download CSV if desired.
8. Click **New workshop** to clear the live board and open fresh registration. Previous records remain in SQLite. Use 60 minutes visible and 5 minutes hidden for class. A revealed dataset is no longer secret to people who downloaded it during rehearsal; keep the rehearsal instructor-only.

**Colab cannot reach your computer's `localhost`.** Deploy a reachable HTTPS URL below, then download a fresh notebook from that URL and upload it to Colab. The server automatically inserts its URL and the bundle checksum. No notebook source editing is needed.

## Docker on your own server

Copy the project to a server with Docker Compose installed. Only these private files are needed initially: `private/benchmark.json` and `private/hidden.zip`. The application creates its password and database there. Do not copy ML caches or source downloads unless rebuilding the dataset on that server.

For a local test:

```sh
docker compose up -d --build
docker compose logs --tail 50 app
```

The default port is bound to localhost. To access from a school LAN, set `BIND_ADDRESS=0.0.0.0` and `PUBLIC_URL=http://YOUR_SERVER_LAN_IP:8000` in `.env`, then recreate the container. A LAN-only server usually remains unreachable from Colab; use public HTTPS for the workshop.

If the Linux Docker build reports a DNS resolution failure while downloading Python packages, run `docker compose -f compose.yaml -f compose.build-host.yaml build`, then `docker compose up -d --no-build`. This optional override uses host networking only during the image build. It was needed on the development machine; normal deployment uses the default build network.

## Temporary public URL for testing

For a rehearsal or a quick Colab test, a Cloudflare quick tunnel gives a public HTTPS URL with no
account, domain, or certificate. Install `cloudflared` once:

```sh
mkdir -p ~/.local/bin && curl -fsSL -o ~/.local/bin/cloudflared \
  https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 \
  && chmod +x ~/.local/bin/cloudflared
```

Then start the tunnel and the server together:

```sh
./scripts/tunnel.sh
```

It prints the student, instructor, and projector URLs, then runs the server with `PUBLIC_URL` set to
the tunnel address. Ctrl+C stops both.

**The URL is different on every run.** The site bakes `PUBLIC_URL` into the notebook it serves, so a
notebook downloaded from an earlier tunnel points at a dead address and its submissions fail.
Students must download the notebook from the URL in use. Quick tunnels are rate-limited, unmetered,
and have no uptime guarantee; use a real domain for the actual workshop.

## Public HTTPS with your domain

1. Point a domain's DNS record to your server's public IP. Allow inbound TCP ports 80 and 443. Keep port 8000 bound to localhost.
2. Copy `.env.example` to `.env` and change both domain values:

   ```dotenv
   WORKSHOP_DOMAIN=fire.your-domain.example
   PUBLIC_URL=https://fire.your-domain.example
   BIND_ADDRESS=127.0.0.1
   PORT=8000
   ```

3. Start the app and bundled Caddy HTTPS proxy:

   ```sh
   docker compose -f compose.yaml -f compose.https.yaml up -d --build
   docker compose -f compose.yaml -f compose.https.yaml logs --tail 50
   ```

4. Open your HTTPS URL from another network. Caddy obtains and renews the TLS certificate. Read `private/admin-token.txt` on the server for instructor login. If Docker created it as root, use `sudo cat private/admin-token.txt`.
5. Register, download the configured notebook, open **Google Colab → File → Upload notebook**, run all, and submit after starting the clock. Project `https://YOUR_DOMAIN/?view=board`.

If you already run a reverse proxy, forward your domain to the app on port 8000 and set `PUBLIC_URL` to the HTTPS origin. Serve this application at the domain root. Run one app instance with local persistent SQLite storage. Keep the machine clock synchronized; it decides submission deadlines.

`PUBLIC_URL` can also be exported before `./run.sh`; that script does not read `.env`. Docker Compose does. A standalone notebook can optionally be configured with `.venv/bin/python scripts/configure_notebook.py --server-url https://YOUR_DOMAIN`, but the site download handles this automatically.

## Class operation

The first member creates a team and, if working with others, shares its team code with up to two teammates. Students may also work alone or in a pair. Each member gets a separate personal code. Teams hold at most three students. Students can restore registration using their saved personal code. Registration closes at the visible deadline or reveal. Missing scores and missing team slots count as zero; announce how incomplete teams will be handled before class.

Use `/admin`: **Start visible scoring** at minute 0, **Reveal hidden set** at 60, **Finalize hidden scores** after 65. The optional `instructor/control.ipynb` calls the same API with a private password. Start and reveal set fixed server deadlines. Reveal can close visible scoring early; it cannot reopen it. No scheduled instructor process must remain running.

The hidden endpoint rejects requests until reveal; hidden files have no static URL. During hidden submissions the public board retains visible scores. After finalization, it shows each person's best hidden score and each team's median. Boards refresh every five seconds. New requests are limited to one per student per split per ten seconds. Use `send_pending()` for network retries; accepted request IDs remain valid after the deadline.

## Storage and recovery

`private/benchmark.json` is input data (IDs, labels, version, checksum), not the server. `server/app.py` is the running server. `private/workshop.sqlite3` stores sessions, teams, students, and every accepted prediction. `private/admin-token.txt` stores the instructor password. An optional `WORKSHOP_ADMIN_TOKEN` environment variable overrides the file. Keep all of these private.

Export the active session's submissions from `/admin`. Restarting the app preserves registrations, records, and deadlines. **New workshop** archives records instead of deleting them; archived sessions remain in SQLite but are not shown on the current board or current-session CSV. Old student codes do not enter the new session. For a consistent full backup, stop the app before copying the private directory, or use SQLite's online backup API. Preserve the password and benchmark alongside the database.

If the service is unavailable, pause the competition for everyone and announce a revised schedule. The UI deliberately does not silently extend deadlines; use a new session for a full restart. Before class, rehearse on the actual network with multiple CPU Colab runtimes, including hidden download, a late rejection, and final ranking. Local tests cannot establish school-network access or a cold Colab runtime's download time.

Visible mistakes include predicted/actual labels so students can learn from failures. Hidden scores are withheld until finalization. Freeze detector edits at minute 60 by supervision; submitted predictions cannot prove that code was unchanged.
