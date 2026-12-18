import json
import subprocess
from contextlib import ExitStack
from pathlib import Path
from threading import Thread

import psutil
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .engine import MODES, create, director_lock, options, run_locked, stop
from .store import database, snapshot

app = FastAPI(title="Project PNP")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])


@app.middleware("http")
async def protect(request: Request, call_next):
    if request.method == "POST" and (
        request.headers.get("x-pnp-control") != "1"
        or request.headers.get("origin")
        not in (None, str(request.base_url).rstrip("/"))
    ):
        return JSONResponse({"detail": "same-origin control required"}, 403)
    return await call_next(request)


@app.get("/api/state")
def state():
    data = snapshot()
    try:
        gpu = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=utilization.gpu,memory.used",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=2,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        gpu = None
    return dict(
        data,
        metrics={
            "cpu": psutil.cpu_percent(),
            "ram": psutil.virtual_memory().percent,
            "gpu": gpu,
        },
    )


@app.get("/api/report")
def report():
    return Response(
        json.dumps(snapshot(), indent=2),
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=pnp-report.json"},
    )


@app.post("/api/control/{action}")
def control(action: str, sid: str = "", mode: str = "bounds"):
    if mode not in MODES:
        raise HTTPException(400, "unknown research mode")
    if action not in {"start", "resume", "stop"}:
        raise HTTPException(400, "unknown action")
    if action != "start":
        with database() as db:
            if not db.execute("select 1 from sessions where id=?", (sid,)).fetchone():
                raise HTTPException(404, "unknown session")
    if action == "stop":
        stop(sid)
        return {"id": sid}
    locks = ExitStack()
    try:
        locks.enter_context(director_lock())
    except OSError as exc:
        raise HTTPException(409, "director busy") from exc
    try:
        if action == "start":
            sid = create(options(mode=mode))

        def task():
            with locks:
                run_locked(sid, resume=action == "resume")

        Thread(target=task, name="pnp-director").start()
    except BaseException:
        locks.close()
        raise
    return {"id": sid}


def serve():
    import uvicorn

    dist = Path("dashboard/dist")
    if not dist.is_dir():
        raise SystemExit(
            "Build the dashboard first: cd dashboard && npm ci && npm run build"
        )
    app.mount("/", StaticFiles(directory=dist, html=True))
    uvicorn.run(app, host="127.0.0.1", port=8765)
