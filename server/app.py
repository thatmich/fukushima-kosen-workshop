"""Self-hosted workshop: FastAPI + SQLite, with no external scoring/storage services."""
from contextlib import contextmanager
import base64
import csv
import hashlib
import hmac
import io
import json
import os
from pathlib import Path
import re
import secrets
import statistics
import sqlite3
import time
import unicodedata
from urllib.parse import urlparse
import uuid
import zipfile

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StrictInt

ROOT = Path(__file__).resolve().parents[1]


class Join(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    team: str = Field(min_length=1, max_length=60)
    team_code: str = Field(default="", max_length=80)


class Identity(BaseModel):
    student_code: str = Field(min_length=1, max_length=128)


class Submission(Identity):
    name: str = Field(max_length=60)
    team: str = Field(max_length=60)
    request_id: str = Field(pattern=r"^[a-zA-Z0-9-]{16,64}$")
    version: str = Field(max_length=80)
    split: str = Field(pattern=r"^(visible|hidden)$")
    ids: list[str] = Field(max_length=200)
    predictions: list[StrictInt] = Field(max_length=200)


class Control(BaseModel):
    action: str
    visible_seconds: int = Field(default=3600, ge=1, le=14400)
    hidden_seconds: int = Field(default=300, ge=1, le=3600)


def score(labels, predictions):
    if len(labels) != len(predictions) or any(type(p) is not int or p not in (0, 1) for p in predictions):
        raise HTTPException(422, "Send one integer 0 or 1 for each image.")
    positives = sum(labels)
    tp = sum(y == 1 and p == 1 for y, p in zip(labels, predictions))
    fp = sum(y == 0 and p == 1 for y, p in zip(labels, predictions))
    return dict(score=max(0, 100 * (tp - 3 * fp) / positives), tp=tp, fp=fp, positives=positives)


def normalized(value):
    value = unicodedata.normalize("NFKC", value).strip()
    if not value or any(unicodedata.category(c).startswith("C") for c in value):
        raise HTTPException(422, "Use a non-empty name without control characters.")
    return value


class Workshop:
    def __init__(self, root, private, admin_token=None, clock=time.time):
        self.root, self.private, self.clock = Path(root), Path(private), clock
        self.private.mkdir(parents=True, exist_ok=True)
        self.benchmark = json.loads((self.private / "benchmark.json").read_text())
        for split, bundle in [("visible", self.root / "public/data/workshop.zip"), ("hidden", self.private / "hidden.zip")]:
            data = self.benchmark[split]
            if len(data["ids"]) != len(data["labels"]) or len(set(data["ids"])) != len(data["ids"]):
                raise ValueError("Invalid benchmark IDs.")
            if not any(data["labels"]) or any(type(x) is not int or x not in (0, 1) for x in data["labels"]):
                raise ValueError("Invalid labels.")
            with zipfile.ZipFile(bundle) as z:
                index = json.loads(z.read("index.json"))
            if index["version"] != self.benchmark["version"] or [r["id"] for r in index["images"] if r["split"] == split] != data["ids"]:
                raise ValueError("Bundle and benchmark disagree. Rebuild them together.")
        self.hidden_bytes = (self.private / "hidden.zip").read_bytes()
        self.hidden_sha = hashlib.sha256(self.hidden_bytes).hexdigest()
        if self.hidden_sha != self.benchmark["hidden_sha256"]:
            raise ValueError("Hidden bundle checksum mismatch.")
        self.public_sha = hashlib.sha256((self.root / "public/data/workshop.zip").read_bytes()).hexdigest()
        token_path = self.private / "admin-token.txt"
        if admin_token:
            self.admin_token = admin_token
        else:
            if not token_path.exists():
                try:
                    fd = os.open(token_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                    with os.fdopen(fd, "w") as f:
                        f.write(secrets.token_urlsafe(32) + "\n")
                except FileExistsError:
                    pass
            self.admin_token = token_path.read_text().strip()
        if len(self.admin_token) < 20:
            raise ValueError("Admin token must contain at least 20 characters.")
        self.db_path = self.private / "workshop.sqlite3"
        with self.connection() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, created REAL, state TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS teams (
                    id TEXT PRIMARY KEY, session TEXT NOT NULL, name TEXT NOT NULL,
                    name_key TEXT NOT NULL, code TEXT NOT NULL, UNIQUE(session,name_key));
                CREATE TABLE IF NOT EXISTS students (
                    id TEXT PRIMARY KEY, session TEXT NOT NULL, team_id TEXT NOT NULL,
                    name TEXT NOT NULL, name_key TEXT NOT NULL, token_hash TEXT UNIQUE NOT NULL,
                    UNIQUE(session,team_id,name_key));
                CREATE TABLE IF NOT EXISTS submissions (
                    id INTEGER PRIMARY KEY, session TEXT NOT NULL, student_id TEXT NOT NULL,
                    request_id TEXT NOT NULL, received REAL NOT NULL, split TEXT NOT NULL,
                    version TEXT NOT NULL, predictions TEXT NOT NULL,
                    UNIQUE(student_id,request_id));
                CREATE INDEX IF NOT EXISTS submissions_session ON submissions(session,split,student_id);
            """)
        fingerprint = hashlib.sha256(json.dumps(self.benchmark, sort_keys=True).encode()).hexdigest()
        with self.transaction() as db:
            previous = db.execute("SELECT value FROM settings WHERE key='benchmark'").fetchone()
            if previous and previous[0] != fingerprint:
                raise ValueError("Dataset changed while a database exists. Use a new WORKSHOP_PRIVATE_DIR/database for a new dataset.")
            db.execute("INSERT OR IGNORE INTO settings VALUES ('benchmark',?)", (fingerprint,))
            if not db.execute("SELECT 1 FROM settings WHERE key='active_session'").fetchone():
                self.new_session(db)

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.db_path, timeout=15, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            yield db
        finally:
            db.close()

    @contextmanager
    def transaction(self, write=True):
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            try:
                yield db
                db.commit()
            except BaseException:
                db.rollback()
                raise

    def new_session(self, db):
        session = str(uuid.uuid4())
        db.execute("INSERT INTO sessions VALUES (?,?,?)", (session, self.clock(), json.dumps({"phase": "setup"})))
        db.execute("INSERT OR REPLACE INTO settings VALUES ('active_session',?)", (session,))
        return session

    def state(self, db):
        session = db.execute("SELECT value FROM settings WHERE key='active_session'").fetchone()[0]
        state = json.loads(db.execute("SELECT state FROM sessions WHERE id=?", (session,)).fetchone()[0])
        now = self.clock()
        if state["phase"] == "visible" and now >= state["visible_deadline"]:
            state["phase"] = "waiting"
        elif state["phase"] == "hidden" and now >= state["hidden_deadline"]:
            state["phase"] = "closed"
        return session, state

    def public_state(self, db):
        session, state = self.state(db)
        deadline = state.get("visible_deadline") if state["phase"] in ("visible", "waiting") else state.get("hidden_deadline")
        return dict(session=session, phase=state["phase"], server_time=self.clock(), deadline=deadline,
                    version=self.benchmark["version"], hidden_available="hidden_started" in state)

    @staticmethod
    def token_hash(token):
        return hashlib.sha256(token.encode()).hexdigest()

    def student(self, db, token):
        session, _ = self.state(db)
        row = db.execute("""SELECT s.*,t.name AS team,t.code AS team_code FROM students s
                            JOIN teams t ON t.id=s.team_id WHERE s.token_hash=? AND s.session=?""",
                         (self.token_hash(token), session)).fetchone()
        if not row:
            raise HTTPException(401, "Student code is invalid for this workshop. Join on the website first.")
        return row

    def join(self, body):
        name, team_name = normalized(body.name), normalized(body.team)
        with self.transaction() as db:
            session, state = self.state(db)
            if state["phase"] not in ("setup", "visible"):
                raise HTTPException(409, "Registration has closed for this workshop.")
            if db.execute("SELECT COUNT(*) FROM students WHERE session=?", (session,)).fetchone()[0] >= 200:
                raise HTTPException(409, "This workshop has reached its registration limit.")
            team = db.execute("SELECT * FROM teams WHERE session=? AND name_key=?", (session, team_name.casefold())).fetchone()
            if team:
                if not hmac.compare_digest(team["code"].encode(), body.team_code.strip().upper().encode()):
                    raise HTTPException(403, "This team already exists. Ask a teammate for its team code.")
                team_id, team_name, team_code = team["id"], team["name"], team["code"]
            else:
                if body.team_code.strip():
                    raise HTTPException(404, "Team not found. Check the team name or leave the code blank to create one.")
                team_id, team_code = str(uuid.uuid4()), secrets.token_hex(4).upper()
                db.execute("INSERT INTO teams VALUES (?,?,?,?,?)", (team_id, session, team_name, team_name.casefold(), team_code))
            if db.execute("SELECT COUNT(*) FROM students WHERE team_id=?", (team_id,)).fetchone()[0] >= 3:
                raise HTTPException(409, "This team already has three members.")
            if db.execute("SELECT 1 FROM students WHERE team_id=? AND name_key=?", (team_id, name.casefold())).fetchone():
                raise HTTPException(409, "That name is already registered on this team. Restore your saved student code.")
            student_id, token = str(uuid.uuid4()), secrets.token_urlsafe(24)
            db.execute("INSERT INTO students VALUES (?,?,?,?,?,?)", (student_id, session, team_id, name, name.casefold(), self.token_hash(token)))
        return dict(name=name, team=team_name, student_code=token, team_code=team_code, session=session)

    def feedback(self, split, predictions):
        if split == "hidden":
            return dict(accepted=True, split=split, message="Hidden predictions saved. Scores appear after finalization.")
        data = self.benchmark[split]
        return dict(accepted=True, split=split, **score(data["labels"], predictions),
                    failures=[dict(id=i, predicted=p, actual=y) for i, p, y in zip(data["ids"], predictions, data["labels"]) if p != y])

    def submit(self, body):
        data = self.benchmark[body.split]
        if body.version != self.benchmark["version"] or body.ids != data["ids"]:
            raise HTTPException(422, "Dataset version or image ID order does not match.")
        score(data["labels"], body.predictions)
        predictions = json.dumps(body.predictions, separators=(",", ":"))
        with self.transaction() as db:
            # Deadline check happens after acquiring the SQLite write lock.
            now = self.clock()
            session, state = self.state(db)
            student = self.student(db, body.student_code)
            if body.name != student["name"] or body.team != student["team"]:
                raise HTTPException(403, "Use the exact name and team from your registration card.")
            old = db.execute("SELECT * FROM submissions WHERE student_id=? AND request_id=?", (student["id"], body.request_id)).fetchone()
            if old:
                if old["split"] != body.split or old["predictions"] != predictions:
                    raise HTTPException(409, "Request ID reused with different predictions.")
                return {**self.feedback(body.split, body.predictions), "duplicate": True}
            if state["phase"] != body.split:
                raise HTTPException(409, "This submission window is closed.")
            previous = db.execute("SELECT MAX(received) FROM submissions WHERE student_id=? AND split=?", (student["id"], body.split)).fetchone()[0]
            if previous is not None and now - previous < 10:
                raise HTTPException(429, "Please wait 10 seconds between new submissions.")
            db.execute("""INSERT INTO submissions(session,student_id,request_id,received,split,version,predictions)
                          VALUES (?,?,?,?,?,?,?)""", (session, student["id"], body.request_id, now, body.split, body.version, predictions))
        return self.feedback(body.split, body.predictions)

    def board(self, db):
        session, state = self.state(db)
        split = "hidden" if state["phase"] == "finalized" else "visible"
        best = {}
        for row in db.execute("SELECT * FROM submissions WHERE session=? AND split=?", (session, split)):
            if not (state.get(split + "_started", float("inf")) <= row["received"] < state.get(split + "_deadline", 0)):
                continue
            value = score(self.benchmark[split]["labels"], json.loads(row["predictions"]))["score"]
            best[row["student_id"]] = max(value, best.get(row["student_id"], 0))
        individual = [dict(id=r["id"], name=r["name"], team=r["team"], score=best.get(r["id"], 0), submitted=r["id"] in best)
                      for r in db.execute("SELECT s.id,s.name,t.name AS team FROM students s JOIN teams t ON t.id=s.team_id WHERE s.session=? ORDER BY s.rowid", (session,))]
        teams = []
        for row in db.execute("SELECT name FROM teams WHERE session=? ORDER BY rowid", (session,)):
            members = [r for r in individual if r["team"] == row["name"]]
            # Teams have 1-3 members; the team score is the median of the registered members' best scores.
            team_score = statistics.median([r["score"] for r in members]) if members else 0
            teams.append(dict(team=row["name"], score=team_score, members=len(members), submitted=sum(r["submitted"] for r in members)))
        for items in (individual, teams):
            items.sort(key=lambda r: -r["score"])
            for i, row in enumerate(items):
                row["rank"] = i + 1 if not i or row["score"] != items[i - 1]["score"] else items[i - 1]["rank"]
        return dict(split=split, individual=individual, teams=teams, state=self.public_state(db))

    def control(self, body):
        with self.transaction() as db:
            session, state = self.state(db)
            now = self.clock()
            if body.action == "new_session":
                self.new_session(db)  # Prior sessions and submissions remain in the database.
            elif body.action == "start":
                if state["phase"] != "setup":
                    raise HTTPException(409, "Already started. Create a new workshop to rehearse again.")
                state.update(phase="visible", visible_started=now, visible_deadline=now + body.visible_seconds)
            elif body.action == "reveal":
                if state["phase"] not in ("visible", "waiting"):
                    raise HTTPException(409, "Start visible scoring before revealing the hidden set.")
                state.update(phase="hidden", visible_deadline=min(now, state["visible_deadline"]), hidden_started=now, hidden_deadline=now + body.hidden_seconds)
            elif body.action == "finalize":
                if state["phase"] not in ("closed", "finalized"):
                    raise HTTPException(409, "Wait until the hidden submission deadline before finalizing.")
                state["phase"] = "finalized"
            elif body.action != "refresh":
                raise HTTPException(422, "Unknown control action.")
            if body.action != "new_session":
                db.execute("UPDATE sessions SET state=? WHERE id=?", (json.dumps(state), session))
            return dict(ok=True, state=self.public_state(db), board=self.board(db))


def create_app(root=ROOT, private=None, admin_token=None, clock=time.time, public_url=None):
    root = Path(root)
    workshop = Workshop(root, private or os.getenv("WORKSHOP_PRIVATE_DIR", str(root / "private")),
                        admin_token or os.getenv("WORKSHOP_ADMIN_TOKEN"), clock)
    public_url = (public_url or os.getenv("PUBLIC_URL", "")).rstrip("/")
    parsed = urlparse(public_url)
    if public_url and (parsed.scheme not in ("http", "https") or not parsed.netloc or parsed.path or parsed.query or parsed.fragment):
        raise ValueError("PUBLIC_URL must be an http(s) origin, such as https://fire.example.org")
    app = FastAPI(title="Fire detector challenge", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.workshop = workshop

    @app.exception_handler(HTTPException)
    async def error_handler(request, exc):
        return JSONResponse({"ok": False, "error": exc.detail}, status_code=exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request, exc):
        error = exc.errors()[0]
        return JSONResponse({"ok": False, "error": f"Invalid {'.'.join(map(str,error['loc']))}: {error['msg']}"}, status_code=422)

    @app.middleware("http")
    async def headers_and_limits(request: Request, call_next):
        if request.method == "POST":
            raw = bytearray()
            async for chunk in request.stream():
                raw.extend(chunk)
                if len(raw) > 20000:
                    return JSONResponse({"error": "Request too large."}, status_code=413)
            request._body = bytes(raw)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'"
        return response

    def admin(authorization):
        supplied = (authorization or "").removeprefix("Bearer ")
        if not hmac.compare_digest(supplied.encode(), workshop.admin_token.encode()):
            raise HTTPException(401, "Incorrect instructor password.")

    app.mount("/static", StaticFiles(directory=root / "server/web"), name="static")

    @app.get("/")
    def home():
        return FileResponse(root / "server/web/index.html")

    @app.get("/admin")
    def admin_page():
        return FileResponse(root / "server/web/admin.html")

    @app.get("/healthz")
    def health():
        return {"ok": True}

    @app.get("/api/status")
    def status():
        with workshop.transaction(False) as db:
            return {"ok": True, "state": workshop.public_state(db)}

    @app.get("/api/leaderboard")
    def leaderboard():
        with workshop.transaction(False) as db:
            return workshop.board(db)

    @app.post("/api/join")
    def join(body: Join):
        return workshop.join(body)

    @app.post("/api/me")
    def me(body: Identity):
        with workshop.transaction(False) as db:
            row = workshop.student(db, body.student_code)
            return dict(name=row["name"], team=row["team"], team_code=row["team_code"], student_code=body.student_code, session=row["session"])

    @app.post("/api/submit")
    def submit(body: Submission):
        return workshop.submit(body)

    @app.get("/api/hidden")
    def hidden():
        with workshop.transaction(False) as db:
            _, state = workshop.state(db)
            if "hidden_started" not in state:
                raise HTTPException(403, "Hidden images are not available yet.")
        return dict(ok=True, version=workshop.benchmark["version"], sha256=workshop.hidden_sha,
                    zip_base64=base64.b64encode(workshop.hidden_bytes).decode())

    @app.get("/assets/workshop.zip")
    def bundle():
        return FileResponse(root / "public/data/workshop.zip", media_type="application/zip")

    @app.get("/notebook.ipynb")
    def notebook(request: Request):
        origin = public_url or str(request.base_url).rstrip("/")
        book = json.loads((root / "public/fire_challenge.ipynb").read_text())
        replacements = {"SERVER_URL": origin, "BUNDLE_URL": origin + "/assets/workshop.zip", "BUNDLE_SHA256": workshop.public_sha}
        for cell in book["cells"]:
            if cell["cell_type"] == "code":
                source = "".join(cell["source"])
                for key, value in replacements.items():
                    source = re.sub(r"^" + key + r" = .*?$", lambda m: key + " = " + json.dumps(value), source, flags=re.M)
                cell.update(source=source.splitlines(keepends=True), outputs=[], execution_count=None)
        return Response(json.dumps(book), media_type="application/x-ipynb+json",
                        headers={"Content-Disposition": 'attachment; filename="fire_challenge.ipynb"'})

    @app.post("/api/admin/control")
    def control(body: Control, authorization: str | None = Header(default=None)):
        admin(authorization)
        return workshop.control(body)

    @app.get("/api/admin/overview")
    def overview(authorization: str | None = Header(default=None)):
        admin(authorization)
        with workshop.transaction(False) as db:
            session, _ = workshop.state(db)
            counts = {split: db.execute("SELECT COUNT(DISTINCT student_id) FROM submissions WHERE session=? AND split=?", (session, split)).fetchone()[0] for split in ("visible", "hidden")}
            return dict(state=workshop.public_state(db), board=workshop.board(db), submitted=counts,
                        sessions=db.execute("SELECT COUNT(*) FROM sessions").fetchone()[0])

    @app.get("/api/admin/submissions.csv")
    def export(authorization: str | None = Header(default=None)):
        admin(authorization)
        with workshop.transaction(False) as db:
            session, _ = workshop.state(db)
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(["received_unix", "name", "team", "split", "score", "request_id", "predictions"])
            for r in db.execute("""SELECT a.*,s.name,t.name AS team FROM submissions a JOIN students s ON s.id=a.student_id
                                 JOIN teams t ON t.id=s.team_id WHERE a.session=? ORDER BY a.id""", (session,)):
                safe = lambda v: "'" + v if v.startswith(("=", "+", "-", "@")) else v
                writer.writerow([r["received"], safe(r["name"]), safe(r["team"]), r["split"],
                                 score(workshop.benchmark[r["split"]]["labels"], json.loads(r["predictions"]))["score"], r["request_id"], r["predictions"]])
        return Response(output.getvalue(), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="submissions.csv"'})

    return app
