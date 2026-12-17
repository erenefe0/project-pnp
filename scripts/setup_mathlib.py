"""Explicit developer installation of the pinned Boolean module and its imports."""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    project = root / "lean"
    packages = project / ".lake/packages"
    lock = json.loads((project / "lake-manifest.json").read_text())
    local = root / ".pnp/tools/lean-4.19.0-windows/bin/lake.exe"
    lake = str(local) if os.name == "nt" and local.is_file() else shutil.which("lake")
    if not lake:
        raise SystemExit("Install Lean 4.19.0 and put lake on PATH.")
    for package in lock["packages"]:
        name, rev, url = [package[k] for k in ("name", "rev", "url")]
        if (
            not re.fullmatch(r"[A-Za-z0-9]+", name)
            or not re.fullmatch("[a-f0-9]{40}", rev)
            or not re.fullmatch(
                r"https://github\.com/leanprover(?:-community)?/[A-Za-z0-9._-]+", url
            )
        ):
            raise ValueError("unexpected dependency in lockfile")
        dest = packages / name
        if not dest.exists():
            dest.mkdir(parents=True)
            subprocess.run(["git", "init", "--quiet", str(dest)], check=True)
            subprocess.run(
                ["git", "-C", str(dest), "remote", "add", "origin", url], check=True
            )

        def git(*args, check, directory=dest, **kwargs):
            return subprocess.run(
                ["git", "-C", str(directory), *args], check=check, **kwargs
            )

        origin = git(
            "remote", "get-url", "origin", check=True, capture_output=True, text=True
        ).stdout.strip()
        if origin != url:
            raise ValueError(f"unexpected remote for {name}")
        head = git(
            "rev-parse", "--verify", "HEAD", check=False, capture_output=True, text=True
        )
        if head.returncode == 0 and head.stdout.strip() != rev:
            raise ValueError(f"{name} already contains another revision")
        if head.returncode != 0:
            git("fetch", "--depth", "1", "--no-tags", "origin", rev, check=True)
            git("checkout", "--quiet", "--detach", rev, check=True)
        if git("diff", "--quiet", "HEAD", check=False).returncode:
            raise ValueError(f"locally modified dependency: {name}")
        tag = package["inputRev"]
        if re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag):
            if git(
                "show-ref", "--verify", "--quiet", "refs/tags/" + tag, check=False
            ).returncode:
                git("fetch", "--depth", "1", "origin", "tag", tag, check=True)
            target = git(
                "rev-parse",
                tag + "^{commit}",
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
            if target != rev:
                raise ValueError(f"release tag differs from lockfile for {name}")
    env = dict(
        os.environ,
        PATH=str(Path(lake).parent) + os.pathsep + os.environ["PATH"],
        MATHLIB_CACHE_DIR=str(root / ".pnp/mathlib-cache"),
        MATHLIB_NO_CACHE_ON_UPDATE="1",
    )
    subprocess.run(
        [lake, "exe", "cache", "get", "Mathlib.Data.Bool.Basic"],
        cwd=project,
        env=env,
        check=True,
    )


if __name__ == "__main__":
    main()
