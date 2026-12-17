import hashlib
import json
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

ROOT = Path(".pnp")
KINDS = {
    "definition",
    "theorem",
    "conjecture",
    "lemma",
    "proof_candidate",
    "formal_proof",
    "counterexample",
    "paper",
    "algorithm",
    "benchmark",
    "discussion",
    "failed_path",
    "resource",
}
STATES = {
    "UNTESTED",
    "EXPERIMENTALLY_SUPPORTED",
    "COUNTEREXAMPLE_FOUND",
    "PROOF_CANDIDATE",
    "FORMALLY_VERIFIED",
    "REJECTED",
}


def uid():
    return str(uuid4())


@contextmanager
def database():
    ROOT.mkdir(exist_ok=True)
    db = sqlite3.connect(ROOT / "research.sqlite", timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("pragma foreign_keys=on")
    try:
        with db:
            yield db
    finally:
        db.close()


def init():
    with database() as db:
        db.executescript("""
        pragma journal_mode=WAL;
        create table if not exists sessions(id text primary key, config text not null, state text not null, completed integer default 0);
        create table if not exists attempts(id text primary key, session text references sessions, key text unique, status text not null, evidence text not null);
        create table if not exists proposals(key text primary key, provenance text not null);
        create table if not exists items(id text primary key, kind text not null, title text not null, status text not null, source text not null, assumptions text not null, body text not null, created text not null);
        create table if not exists edges(child text references items, parent text references items, primary key(child,parent));
        create table if not exists activity(id integer primary key,attempt text references attempts,agent text,task text,created text);
        """)
        db.execute("begin immediate")
        if not db.execute("select 1 from items where kind='definition'").fetchone():
            item(
                db,
                "definition",
                "CNF satisfiability",
                "A conjunction of clauses has a satisfying Boolean assignment.",
                "baseline definitions",
            )
            item(
                db,
                "paper",
                "Algebrization: A New Barrier in Complexity Theory",
                "Scott Aaronson and Avi Wigderson. Barrier reference for review.",
                "https://www.scottaaronson.com/papers/alg.pdf",
            )
        papers = [
            (
                "Relativizations of the P =? NP Question",
                "Theodore Baker, John Gill and Robert Solovay. Oracle barriers in complexity theory.",
                "https://doi.org/10.1137/0204037",
            ),
            (
                "Natural Proofs",
                "Alexander Razborov and Steven Rudich. Conditional barrier for circuit lower bounds.",
                "https://www.cs.toronto.edu/tss/files/papers/1-s2.0-S002200009791494X-main.pdf",
            ),
        ]
        for title, body, source in papers:
            if not db.execute(
                "select 1 from items where kind='paper' and source=?", (source,)
            ).fetchone():
                item(db, "paper", title, body, source)


def item(db, kind, title, body, source, status="UNTESTED", parents=(), assumptions=()):
    if kind not in KINDS or status not in STATES:
        raise ValueError("unknown record type or status")
    ident = uid()
    db.execute(
        "insert into items values(?,?,?,?,?,?,?,?)",
        (
            ident,
            kind,
            title,
            status,
            source,
            json.dumps(assumptions),
            json.dumps(body),
            datetime.now(UTC).isoformat(),
        ),
    )
    db.executemany("insert into edges values(?,?)", [(ident, p) for p in parents])
    return ident


def ingest(path):
    path = Path(path)
    if path.suffix.lower() not in {".txt", ".md"}:
        raise ValueError("ingest UTF-8 text or Markdown")
    with path.open("rb") as stream:
        raw = stream.read(1_000_001)
    if len(raw) > 1_000_000:
        raise ValueError("maximum document size is 1 MB")
    with database() as db:
        return item(
            db,
            "paper",
            path.name,
            raw.decode("utf-8"),
            f"{path.name} sha256:{hashlib.sha256(raw).hexdigest()}",
        )


def activity(db, attempt, agent, task):
    db.execute(
        "insert into activity(attempt,agent,task,created) values(?,?,?,?)",
        (attempt, agent, task, datetime.now(UTC).isoformat()),
    )


def snapshot():
    with database() as db:
        db.execute("begin")
        return {
            table: [
                dict(row)
                for row in db.execute("select * from " + table + " order by rowid desc")
            ]
            for table in ("sessions", "attempts", "items", "edges", "activity")
        }
