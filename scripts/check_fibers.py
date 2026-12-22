"""Replay the reviewed graph-counting proof without changing research statuses."""

import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

from pnp.proofs import lean_binary

PIN = "3aefee8171875a51aa11cd6fb6269c3dec815a18e72b4dada3ab03256341a5a1"
EXPECTED = [
    "'Fibers.supportLeaves' does not depend on any axioms",
    *[
        f"'Fibers.{name}' depends on axioms: [propext, Classical.choice, Quot.sound]"
        for name in ("formula", "equality")
    ],
]


def replay():
    raw = Path("lean/Fibers.lean").read_bytes()
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError("Review changed Lean input before replay")
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder, "Fibers.lean")
        path.write_bytes(raw)
        proc = subprocess.run(
            [lean_binary(), str(path)],
            timeout=45,
            cwd=folder,
            check=False,
            env={
                k: v for k, v in os.environ.items() if not k.upper().startswith("LEAN_")
            },
            capture_output=True,
            encoding="utf8",
        )
        if proc.returncode or proc.stderr or proc.stdout.splitlines() != EXPECTED:
            raise RuntimeError(proc.stderr + proc.stdout or "Unexpected Lean failure")
    return {"sha256": PIN, "lean_output": EXPECTED, "main_status": "PROOF_CANDIDATE"}


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
