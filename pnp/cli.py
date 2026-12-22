import argparse
import importlib.metadata
import json
import shutil
from pathlib import Path

from .engine import (
    MODES,
    available,
    create,
    explicit_task,
    options,
    proposals,
    run,
    stop,
)
from .proofs import lean_binary, verify
from .store import database, ingest, init, item, snapshot


def main():
    p = argparse.ArgumentParser(prog="pnp")
    cmd = p.add_subparsers(dest="cmd", required=True)
    for name in ("init", "doctor", "dashboard"):
        cmd.add_parser(name)
    for group, verbs in {
        "research": ["start", "stop", "resume"],
        "hypothesis": ["generate", "test"],
        "proof": ["verify"],
        "literature": ["ingest", "arxiv", "search"],
        "benchmark": ["run"],
        "report": ["generate"],
    }.items():
        actions = cmd.add_parser(group).add_subparsers(dest="verb", required=True)
        for verb in verbs:
            sub = actions.add_parser(verb)
            if (
                verb in ("start", "test")
                or group == "hypothesis"
                and verb == "generate"
            ):
                sub.add_argument("--mode", choices=MODES, default="bounds")
                sub.add_argument("--seed", type=int, default=1729)
            if verb in {"resume", "stop"}:
                sub.add_argument("session")
            if verb == "resume":
                sub.add_argument("--seconds", type=int)
                sub.add_argument("--memory", type=int)
            if verb in {"test", "start"}:
                sub.add_argument(
                    "--iterations", type=int, default=1 if verb == "test" else 4
                )
                sub.add_argument("--seconds", type=int, default=120)
                sub.add_argument("--memory", type=int, default=768)
                sub.add_argument("--model", default="")
                sub.add_argument("--cpu", action="store_true")
            if verb == "verify":
                sub.add_argument(
                    "--mathlib",
                    action="store_true",
                    help="Import the pinned Mathlib Boolean module",
                )
                sub.add_argument(
                    "statement",
                    help="graph_support, baseline theorem or canonical synth/ or stream/ key",
                )
            if verb == "test":
                sub.add_argument(
                    "key", nargs="?", help="one available canonical hypothesis key"
                )
            if verb == "ingest":
                sub.add_argument("file")
            if verb in {"search", "arxiv"}:
                sub.add_argument("query")
            if group == "benchmark":
                sub.add_argument("--seed", type=int, default=1729)
            if group == "report":
                sub.add_argument("--output", type=Path)
                sub.add_argument("--format", choices=["json", "markdown"])
    clique = cmd.add_parser("clique-study")
    clique.add_argument(
        "--count", type=int, choices=range(1, 101), default=100, metavar="1..100"
    )
    clique.add_argument("--replay", action="store_true")
    methods = cmd.add_parser("clique-methods")
    methods.add_argument(
        "--count", type=int, choices=range(1, 101), default=100, metavar="1..100"
    )
    methods.add_argument("--replay", action="store_true")
    a = p.parse_args()
    init()
    if a.cmd == "clique-methods":
        from .methods import execute

        out = execute(a.count, a.replay)
    elif a.cmd == "clique-study":
        from .clique_study import execute

        out = execute(a.count, a.replay)
    elif a.cmd == "init":
        out = {"database": ".pnp/research.sqlite"}
    elif a.cmd == "doctor":
        out = {}
        for name in (
            "project-pnp",
            "networkx",
            "sympy",
            "python-sat",
            "z3-solver",
            "fastapi",
            "psutil",
        ):
            try:
                out[name] = importlib.metadata.version(name)
            except importlib.metadata.PackageNotFoundError:
                out[name] = None
        out.update(
            lean=lean_binary(),
            ollama=shutil.which("ollama"),
        )
    elif a.cmd == "dashboard":
        from .api import serve

        return serve()
    elif a.cmd == "proof":
        try:
            out = verify(a.statement, mathlib=a.mathlib)
        except ValueError as exc:
            p.error(str(exc))
        with database() as db:
            parents = []
            if "related_bound" in out:
                parents = [
                    r[0]
                    for r in db.execute(
                        "select i.id from items i join attempts a on i.source=a.id where i.kind='conjecture' and a.key=?",
                        (out["related_bound"],),
                    )
                ]
            item(
                db,
                "formal_proof"
                if out["status"] == "FORMALLY_VERIFIED"
                else "proof_candidate",
                out["statement"],
                out,
                a.statement,
                out["status"],
                parents=parents,
            )
    elif a.cmd == "literature":
        if a.verb == "search":
            with database() as db:
                out = [
                    dict(r)
                    for r in db.execute(
                        "select id,title,source from items where kind='paper' and (instr(lower(body),lower(?)) or instr(lower(title),lower(?)))",
                        (a.query, a.query),
                    )
                ]
        elif a.verb == "arxiv":
            from .literature import arxiv

            out = {"id": arxiv(a.query)}
        else:
            out = {"id": ingest(a.file)}
    elif a.cmd == "benchmark":
        from . import benchmark

        out = benchmark.run(a.seed)
        with database() as db:
            item(
                db,
                "benchmark",
                "SAT differential benchmark",
                out,
                f"seed={a.seed}",
                "EXPERIMENTALLY_SUPPORTED",
            )
    elif a.cmd == "report":
        from .reports import markdown

        out = snapshot()
        as_markdown = a.format == "markdown" or (
            a.format is None and a.output and a.output.suffix.lower() == ".md"
        )
        if as_markdown and not a.output:
            print(markdown(out))
            return
        if a.output:
            a.output.write_text(
                markdown(out) if as_markdown else json.dumps(out, indent=2),
                encoding="utf-8",
            )
            out = {"report": str(a.output)}
    elif a.verb == "generate":
        from . import bounds, discovery, streams

        with database() as db:
            generated = proposals(db, a.mode, a.seed)
            db.executemany(
                "insert or ignore into proposals values(?,?)",
                [(k, json.dumps(v)) for k, v in generated.items()],
            )
            baseline = available(db) if a.mode in ("mixed", "baseline") else []
            out = {
                "candidates": [*generated, *baseline],
                "bounds": {
                    k: bounds.statement(k) for k in generated if k.startswith("bound/")
                },
                "equations": {
                    k: discovery.theorem(k)[0]
                    for k in generated
                    if k.startswith("synth/")
                },
                "automata": {
                    k: streams.statement(*streams.machines(k))
                    for k in generated
                    if k.startswith("stream/")
                },
            }
    elif a.verb == "stop":
        stop(a.session)
        out = {"stop_requested": a.session}
    elif a.verb == "resume":
        limits = {
            k: v
            for k, v in {"seconds": a.seconds, "memory": a.memory}.items()
            if v is not None
        }
        out = run(a.session, resume=True, limits=limits)
    else:
        config = options(
            a.iterations, a.seconds, a.memory, a.model, a.cpu, a.mode, a.seed
        )
        if getattr(a, "key", None):
            with database() as db:
                try:
                    explicit_task(db, a.key)
                except ValueError as exc:
                    p.error(str(exc))
            config.update(key=a.key, iterations=1)
        sid = create(config)
        print(json.dumps({"session": sid}), flush=True)
        out = run(sid)
        if a.cmd == "hypothesis":
            with database() as db:
                out["attempts"] = [
                    {
                        "id": row["id"],
                        "key": row["key"],
                        "status": row["status"],
                        **{
                            k: v
                            for k, v in json.loads(row["evidence"]).items()
                            if k in {"statement", "counterexample", "description"}
                        },
                    }
                    for row in db.execute(
                        "select * from attempts where session=? order by rowid", (sid,)
                    )
                ]
    print(json.dumps(out, indent=2))
    if a.cmd == "proof" and out["status"] != "FORMALLY_VERIFIED":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
