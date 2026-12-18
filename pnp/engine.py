import json
import os
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager

import psutil

from . import bounds, discovery, streams
from .agents import barriers, catalogue, prioritize
from .proofs import proof_input
from .store import ROOT, activity, database, item, uid

MODES = ("bounds", "mixed", "discover", "stream", "baseline")
ROTATION = ("discover", "baseline", "stream", "baseline")


@contextmanager
def director_lock():
    with (ROOT / "director.lock").open("a+b") as f:
        f.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def options(
    iterations=4, seconds=120, memory=768, model="", cpu=False, mode="bounds", seed=1729
):
    if mode not in MODES:
        raise ValueError("invalid research mode")
    if not (1 <= iterations <= 1000 and 1 <= seconds <= 86400 and 64 <= memory <= 8192):
        raise ValueError("limits outside supported ranges")
    return {
        "iterations": iterations,
        "seconds": seconds,
        "memory": memory,
        "model": model,
        "cpu": cpu,
        "mode": mode,
        "seed": seed,
    }


def create(config):
    sid = uid()
    with database() as db:
        db.execute(
            "insert into sessions values(?,?,?,0)", (sid, json.dumps(config), "ready")
        )
    return sid


def stop(sid):
    with database() as db:
        db.execute(
            "update sessions set state='stopping' where id=? and state in ('ready','running')",
            (sid,),
        )


def available(db):
    rows = list(db.execute("select key,status from attempts order by rowid"))
    done = {r["key"] for r in rows}
    # Propose composition laws only after an operation survives an earlier test.
    promising = {
        int(r["key"].split("/")[1])
        for r in rows
        if r["key"].startswith(("comm/", "assoc/"))
        and r["status"] == "FORMALLY_VERIFIED"
    }
    derived = [
        f"distribute/{g}/{h}" for g in sorted(promising) for h in sorted(promising)
    ]
    failures = [
        r["key"].split("/")[0] for r in rows if r["status"] == "COUNTEREXAMPLE_FOUND"
    ]
    return prioritize(
        [k for k in catalogue()[:6] + derived + catalogue()[6:] if k not in done],
        failures,
    )


def proposals(db, mode, seed, sid=None):
    batch = {}
    if mode == "bounds":
        batch.update(bounds.propose(db, seed, sid=sid))
    if mode in ("mixed", "discover"):
        batch.update(discovery.propose(db, seed))
    if mode in ("mixed", "stream"):
        batch.update(streams.propose(db, seed))
    return batch


def explicit_task(db, key):
    if db.execute("select 1 from attempts where key=?", (key,)).fetchone():
        raise ValueError("hypothesis already attempted or reserved")
    if key.startswith("bound/"):
        if key not in {item[0] for item in bounds.pool()[0]}:
            raise ValueError("not an eligible graph bound")
    elif key.startswith("synth/"):
        discovery.terms(key)
    elif key.startswith("stream/"):
        streams.machines(key)
    elif key in available(db):
        return {}
    else:
        raise ValueError("unknown hypothesis")
    row = db.execute("select provenance from proposals where key=?", (key,)).fetchone()
    return {"discovery": json.loads(row[0]) if row else {"method": "explicit input"}}


def select_task(db, config, iteration, deadline, sid):
    """Select one task, keeping user inputs and model observations distinct."""
    if config.get("key"):
        key = config["key"]
        return key, explicit_task(db, key)
    mode = config.get("mode", "baseline")
    if mode == "mixed":
        primary = ROTATION[iteration % len(ROTATION)]
        modes = list(dict.fromkeys((primary, "discover", "stream", "baseline")))
    else:
        modes = [mode]
    for current in modes:
        generated = proposals(db, current, config.get("seed", 1729), sid)
        keys = available(db) if current == "baseline" else list(generated)
        if keys:
            break
    else:
        return None, {}
    checkpoint = {}
    key = keys[0]
    if config["model"]:
        planner, _ = bounded(None, config, deadline, sid, None, choices=keys)
        candidate = planner["key"]
        if current == "discover" and planner["accepted"]:
            discovery.terms(candidate)
            _, left, right = candidate.split("/")
            learned = generated[key]["learned_indices"]
            if db.execute(
                "select 1 from attempts where key=?", (candidate,)
            ).fetchone():
                planner.update(key=key, accepted=False, reason="duplicate equation")
            elif any(
                discovery.evaluate(left, discovery.POINTS[i])
                != discovery.evaluate(right, discovery.POINTS[i])
                for i in learned
            ):
                planner.update(
                    key=key, accepted=False, reason="contradicted by a previous witness"
                )
            elif not discovery.is_useful(candidate, discovery.verified_signatures(db)):
                planner.update(
                    key=key,
                    accepted=False,
                    reason="trivial or previously covered function",
                )
            elif candidate in generated:
                key = candidate
                planner.update(reason="matched a symbolic candidate")
            else:
                key = candidate
                generated[key] = {
                    "method": "local model synthesis",
                    "model": config["model"],
                    "inspiration": [k.split("/")[1] for k in keys],
                    "learned_indices": learned,
                }
        elif candidate in keys[:12]:
            key = candidate
        else:
            raise ValueError("planner selected a key outside the offered choices")
        checkpoint["local_inference"] = planner
    if key in generated:
        checkpoint["discovery"] = generated[key]
    return key, checkpoint


def bounded(key, config, deadline, sid, aid, *, choices=None):
    arguments = (
        [key, aid]
        if choices is None
        else [
            "--rank",
            json.dumps(
                {
                    "keys": choices[:12],
                    "model": config["model"],
                    "cpu": config["cpu"],
                    "timeout": max(1, deadline - time.monotonic()),
                }
            ),
        ]
    )
    with tempfile.TemporaryFile() as out:
        proc = subprocess.Popen(
            [sys.executable, "-m", "pnp.worker", *arguments], stdout=out, stderr=out
        )
        process = psutil.Process(proc.pid)
        peak = 0
        try:
            while proc.poll() is None:
                try:
                    children = process.children(recursive=True)
                    rss = sum(p.memory_info().rss for p in [process, *children])
                    peak = max(peak, rss)
                except psutil.NoSuchProcess:
                    pass
                with database() as db:
                    stopping = (
                        db.execute(
                            "select state from sessions where id=?", (sid,)
                        ).fetchone()[0]
                        == "stopping"
                    )
                if (
                    stopping
                    or time.monotonic() >= deadline
                    or peak > config["memory"] * 1048576
                ):
                    reason = (
                        "requested stop"
                        if stopping
                        else "wall-time limit"
                        if time.monotonic() >= deadline
                        else "worker RSS limit"
                    )
                    raise InterruptedError(f"{reason}; sampled peak {peak} bytes")
                time.sleep(0.05)
            out.seek(0)
            log = out.read(100000).decode("utf-8", errors="replace")
            if proc.returncode:
                raise RuntimeError(log[-3000:])
            return json.loads(log), peak
        finally:
            if proc.poll() is None:
                for child in process.children(recursive=True):
                    try:
                        child.kill()
                    except psutil.NoSuchProcess:
                        pass
                proc.kill()
                proc.wait()


def run(sid, resume=False, limits=None):
    with director_lock():
        return run_locked(sid, resume, limits)


def run_locked(sid, resume=False, limits=None):
    with database() as db:
        db.execute("begin immediate")
        row = db.execute("select * from sessions where id=?", (sid,)).fetchone()
        if row is None:
            raise ValueError("unknown session")
        if row["state"] == "stopping" and not resume:
            db.execute("update sessions set state='paused' where id=?", (sid,))
            return {"id": sid, "state": "paused"}
        config = json.loads(row["config"])
        if limits:
            checked = options(
                config["iterations"],
                limits.get("seconds", config["seconds"]),
                limits.get("memory", config["memory"]),
                config["model"],
                config["cpu"],
                config.get("mode", "baseline"),
                config.get("seed", 1729),
            )
            config.update(checked)
            db.execute(
                "update sessions set config=? where id=?", (json.dumps(config), sid)
            )
        db.execute("update sessions set state='running' where id=?", (sid,))
    deadline = time.monotonic() + config["seconds"]
    final = "completed"
    aid = None
    reason = None
    try:
        for iteration in range(row["completed"], config["iterations"]):
            aid = None
            with database() as db:
                pending = db.execute(
                    "select id,key,evidence from attempts where session=? and status='UNTESTED'",
                    (sid,),
                ).fetchone()
                if pending:
                    aid, key = pending["id"], pending["key"]
                    checkpoint = json.loads(pending["evidence"])
                else:
                    key, checkpoint = select_task(db, config, iteration, deadline, sid)
                    if key is None:
                        final = "exhausted"
                        break
                    aid = uid()
                planner = checkpoint.get("local_inference")
                term = {
                    "bound": "circuit",
                    "synth": "bool",
                    "stream": "automata",
                    "comm": "bool",
                    "assoc": "bool",
                    "distribute": "bool",
                    "width": "resolution",
                    "truncate": "sat",
                    "eliminate": "sat",
                    "nand": "circuit",
                }[key.split("/")[0]]
                papers = checkpoint.get("literature")
                if papers is None:
                    papers = [
                        r[0]
                        for r in db.execute(
                            "select id from items where kind='paper' and (lower(body) like ? or lower(title) like ?) limit 8",
                            ("%" + term + "%", "%" + term + "%"),
                        )
                    ]
                    checkpoint["literature"] = papers
                if not pending:
                    db.execute(
                        "insert into attempts values(?,?,?,'UNTESTED',?)",
                        (aid, sid, key, json.dumps(checkpoint)),
                    )
                activity(db, aid, "Research Director", "Allocate bounded worker")
                activity(
                    db,
                    aid,
                    "Hypothesis Generator",
                    (
                        "Investigate generated conjecture "
                        if "discovery" in checkpoint
                        else "Select canonical conjecture "
                    )
                    + key,
                )
                activity(
                    db,
                    aid,
                    "Literature",
                    "Retrieved " + str(len(papers)) + " matching local papers",
                )
            start = time.monotonic()
            result, peak = bounded(key, config, deadline, sid, aid)
            if result["status"] == "FORMALLY_VERIFIED":
                expected = proof_input(key)
                proof = result.get("proof") or {}
                if (
                    result["statement"] != expected["statement"]
                    or proof.get("status") != result["status"]
                    or any(proof.get(k) != v for k, v in expected.items())
                    or proof.get("diagnostic")
                    != "'pnpChecked' does not depend on any axioms"
                ):
                    raise ValueError(
                        "verification evidence does not match the scheduled theorem"
                    )
            approach = [
                result["statement"],
                result.get("reasoning", ""),
                result.get("scope", ""),
            ]
            approach.extend(result.get("algorithm", {}).values())
            result.update(barrier_flags=barriers(" ".join(approach)), literature=papers)
            if planner:
                result["local_inference"] = planner
            if "discovery" in checkpoint:
                result["discovery"] = checkpoint["discovery"]
            status = result["status"]
            with database() as db:
                parents = []
                for previous in checkpoint.get("discovery", {}).get(
                    "previous_terms", []
                ):
                    origin = db.execute(
                        "select i.id from items i join attempts a on i.source=a.id where i.kind='conjecture' and a.key=? and i.status='FORMALLY_VERIFIED'",
                        (previous,),
                    ).fetchone()
                    if origin:
                        parents.append(origin[0])
                if key.startswith("distribute/"):
                    for gate_id in set(key.split("/")[1:]):
                        row = db.execute(
                            "select i.id from items i join attempts a on i.source=a.id where i.kind='conjecture' and a.key in (?,?) and i.status='FORMALLY_VERIFIED' limit 1",
                            ("comm/" + gate_id, "assoc/" + gate_id),
                        ).fetchone()
                        if row:
                            parents.append(row[0])
                hypothesis = item(
                    db,
                    "conjecture",
                    result["statement"],
                    {
                        "key": key,
                        "track": result["track"],
                        "dependencies": "research provenance",
                        **(
                            {"discovery": result["discovery"]}
                            if "discovery" in result
                            else {}
                        ),
                    },
                    aid,
                    status,
                    parents,
                    [
                        result.get("scope")
                        or {
                            "A": "Finite Boolean CNF; decision semantics",
                            "B": "Fixed instance, procedure and stated bound",
                            "C": "Boolean truth-table operations",
                        }[result["track"]]
                    ],
                )
                for field, kind in (
                    ("counterexample", "counterexample"),
                    ("algorithm", "algorithm"),
                    (
                        "proof",
                        "formal_proof"
                        if status == "FORMALLY_VERIFIED"
                        else "proof_candidate",
                    ),
                ):
                    if result.get(field):
                        item(db, kind, key, result[field], aid, status, [hypothesis])
                if status == "COUNTEREXAMPLE_FOUND":
                    item(
                        db,
                        "failed_path",
                        key,
                        "Exclude this bound and reuse its witness in later sessions."
                        if key.startswith("bound/")
                        else "Exclude this key and retain the counterexample for future sampling."
                        if "discovery" in checkpoint
                        else "Deprioritize this family. Exclude this canonical key.",
                        aid,
                        status,
                        [hypothesis],
                    )
                item(
                    db,
                    "discussion",
                    "Adversarial review",
                    {
                        "scope": result["track"],
                        "barriers": result["barrier_flags"],
                        "evidence": result.get("solver_result"),
                        "limitations": "No general complexity conclusion.",
                    },
                    aid,
                    parents=[hypothesis],
                )
                item(
                    db,
                    "resource",
                    key,
                    {"seconds": time.monotonic() - start, "sampled_peak_rss": peak},
                    aid,
                    parents=[hypothesis],
                )
                db.execute(
                    "update attempts set status=?,evidence=? where id=?",
                    (status, json.dumps(result), aid),
                )
                db.execute(
                    "update sessions set completed=completed+1 where id=?", (sid,)
                )
                activity(
                    db,
                    aid,
                    "Meta-Research",
                    "Checkpoint outcome for failure-based prioritization",
                )
    except (KeyboardInterrupt, InterruptedError) as exc:
        final = "paused"
        reason = str(exc) or "keyboard interrupt"
    except BaseException as exc:
        final = "error"
        reason = str(exc)[:3000]
        raise
    finally:
        with database() as db:
            db.execute("update sessions set state=? where id=?", (final, sid))
            if reason:
                activity(
                    db, aid, "Research Director", f"Session {sid} {final}: {reason}"
                )
    return {"id": sid, "state": final}
