"""Single-user, loopback-only audit workspace."""
import csv
import json
import re
import sqlite3
from collections import defaultdict
from contextlib import contextmanager
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal
from urllib.parse import urlsplit

from fastapi import FastAPI, Form, HTTPException, Response, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware

from adyield.audit import LIMIT, Goal, audit, canonical, export_csv, read_csv

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / ".local/audits.sqlite3"
app = FastAPI()
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])


@app.middleware("http")
async def local_only(request, call_next):
    origin = request.headers.get("origin")
    if origin and urlsplit(origin).netloc != request.headers.get("host"):
        return Response(status_code=403)
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@contextmanager
def database():
    DB.parent.mkdir(mode=0o700, exist_ok=True)
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    try:
        with db:
            db.execute("""CREATE TABLE IF NOT EXISTS audits (
                id TEXT UNIQUE, name TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP,
                report TEXT, decisions TEXT DEFAULT '{}')""")
            yield db
    finally:
        db.close()


def analyze(rows, goal, as_of, totals):
    report = audit(rows, goal, as_of, totals)
    flagged = {(f["campaign"], f["ad_group"], f["query"]) for f in report["findings"]}
    days = defaultdict(lambda: [0, 0])
    for row in rows:
        day = row["day"]
        amounts = days[day]
        if day <= report["cutoff"]:
            key = row["campaign_id"], row["ad_group_id"], canonical(row["query"])
            amounts[key in flagged] += int(row["cost_micros"])
    report["daily"] = [dict(day=d, other=str(a), review=str(b))
                       for d, (a, b) in sorted(days.items()) if d <= report["cutoff"]]
    return report


def demo():
    # Deliberately synthetic daily rows. All displayed values come from the audit engine.
    rows, totals = [], []
    terms = ["invoice software jobs", "free invoice template", "billing software careers",
             "invoice generator excel", "accounting jobs", "invoice software for teams"]
    for i, spend in enumerate([950, 1240, 870, 1450, 1180, 1600, 1320, 1750, 1200,
                               1540, 1960, 1420, 1780, 2170, 580]):
        day = str(date(2026, 11, 1) + timedelta(days=i))
        costs = [65 + i * 4, 90 + (i % 4) * 15, 60, 50, 40]
        costs.append(spend - sum(costs))
        for j, cost in enumerate(costs):
            credit = int(i % 4 == 0) if j == 1 else (cost // 140 if j == 5 else 0)
            rows.append(dict(day=day, campaign_id="101", ad_group_id=str(201 + j % 3),
                             query=terms[j], clicks=str(cost // 8),
                             cost_micros=str(cost * 10**6), events=str(credit)))
        totals.append(dict(day=day, campaign_id="101", clicks=str(spend // 6),
                           cost_micros=str(spend * 1250000), events=""))
    goal = Goal(200000000, 14, "binary_verified", True, unrelated=("careers", "jobs"),
                event="Trial signup")
    return analyze(rows, goal, date(2026, 11, 28), totals)


def latest(db):
    row = db.execute("SELECT id FROM audits WHERE id!='demo' ORDER BY rowid DESC LIMIT 1").fetchone()
    return row[0] if row else None


def load(db, key):
    row = db.execute("SELECT * FROM audits WHERE id=?", (key,)).fetchone()
    if not row and key == "demo":
        db.execute("INSERT OR IGNORE INTO audits(id,name,report) VALUES('demo','Sample audit',?)",
                   (json.dumps(demo()),))
        return load(db, key)
    if not row:
        raise HTTPException(404, "Audit not found")
    return dict(json.loads(row["report"]), id=key, name=row["name"],
                decisions=json.loads(row["decisions"]), readonly=key != "demo" and key != latest(db))


@app.get("/api/audits")
def history():
    with database() as db:
        return [dict(row) for row in db.execute(
            "SELECT id,name,created FROM audits WHERE id!='demo' ORDER BY rowid DESC")]


@app.get("/api/audits/{key}")
def get_audit(key: str):
    with database() as db:
        return load(db, key)


@app.post("/api/audits")
def upload(terms: UploadFile, as_of: date = Form(), target: str = Form(), lag: int = Form(),
           currency: str = Form(), event: str = Form(), verified: bool = Form(False),
           binary: bool = Form(False), unrelated: str = Form(""), protected: str = Form(""),
           campaigns: UploadFile | None = None):
    def phrases(value):
        return tuple(x.strip() for x in value.split(",") if x.strip())

    def parse(file, campaigns=False):
        path = Path(folder) / ("campaigns" if campaigns else "terms")
        path.write_bytes(file.file.read(LIMIT + 1))
        return read_csv(path, campaigns=campaigns)

    if not re.fullmatch(r"[0-9]{1,13}(?:\.[0-9]{1,6})?", target):
        raise HTTPException(400, "Enter a target amount with up to six decimal places.")
    goal = Goal(int(Decimal(target) * 10**6), lag, "binary_verified" if binary else "action_credit",
                verified, ("free trial", *phrases(protected)), phrases(unrelated), event, currency.upper())
    try:
        with TemporaryDirectory() as folder:
            report = analyze(parse(terms), goal, as_of, parse(campaigns, True) if campaigns else None)
    except (ValueError, OverflowError, csv.Error) as exc:
        raise HTTPException(400, str(exc)) from exc
    with database() as db:
        key = report["snapshot"]
        db.execute("INSERT OR IGNORE INTO audits(id,name,report) VALUES(?,?,?)",
                   (key, terms.filename or "Audit", json.dumps(report)))
        return load(db, key)


class Review(BaseModel):
    decision: Literal["accepted", "dismissed", "open"]


def current(db, key):
    report = load(db, key)
    if report["readonly"]:
        raise HTTPException(409, "Review the latest audit before exporting.")
    return report


@app.put("/api/audits/{key}/{index}")
def review(key: str, index: int, body: Review):
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        report = current(db, key)
        if not 0 <= index < len(report["findings"]):
            raise HTTPException(404, "Finding not found")
        if body.decision == "accepted" and "approval_id" not in report["findings"][index]:
            raise HTTPException(400, "This finding is for inspection only.")
        report["decisions"][str(index)] = body.decision
        db.execute("UPDATE audits SET decisions=? WHERE id=?", (json.dumps(report["decisions"]), key))
        return report["decisions"]


@app.get("/api/audits/{key}/export")
def download(key: str):
    with database() as db, TemporaryDirectory() as folder:
        db.execute("BEGIN IMMEDIATE")
        report = current(db, key)
        ids = [f["approval_id"] for i, f in enumerate(report["findings"])
               if report["decisions"].get(str(i)) == "accepted"]
        if not ids:
            raise HTTPException(400, "Approve at least one exclusion first.")
        path = Path(folder) / "export.csv"
        export_csv(report, ids, path)
        return Response(path.read_bytes(), media_type="text/csv", headers={
            "Content-Disposition": 'attachment; filename="adyield-exclusions.csv"'})


app.mount("/", StaticFiles(directory=ROOT / "web/dist", html=True, check_dir=False))
