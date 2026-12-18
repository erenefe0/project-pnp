"""Construct Lean inputs exclusively from reviewed templates and bounded integers."""

import hashlib
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

GRAPH_DIGEST = "e556d0779c64ddf25532edfeb59cb30a504839a5fba692025982a56dc88f4408"
GRAPH_DECLARATIONS = (
    "matchingSupport",
    "minimalCoverOccurs",
    "sameTermSameCover",
    "minimalCoversSuffice",
    "supportLowerBound",
    "connectedSupportLowerBound",
    "dnfTermsGeSupportPlusOne",
)


def graph_support_input():
    """Accept only the reviewed theorem, never a path or source from an agent."""
    path = Path("lean/GraphDNF.lean")
    if not path.is_file():
        raise ValueError("run graph_support from the Project PNP checkout")
    with path.open("rb") as stream:
        raw = stream.read(65537).replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != GRAPH_DIGEST:
        raise ValueError("graph proof differs from the reviewed source")
    source = raw.decode()
    name = GRAPH_DECLARATIONS[-1]
    statement = source[source.index("theorem " + name) :].split(" := by", 1)[0]
    return {
        "source": source,
        "sha256": GRAPH_DIGEST,
        "statement": statement,
        "related_bound": "bound/1D,-1support/1",
        "declaration": "ProjectPNP.GraphDNF." + name,
    }


def gate(mask, a, b):
    return bool(mask >> (2 * int(a) + int(b)) & 1)


def gate_term(mask):
    if type(mask) is not int or not 0 <= mask < 16:
        raise ValueError("expected four-bit truth table")
    values = [
        "true" if gate(mask, a, b) else "false"
        for a, b in ((1, 1), (1, 0), (0, 1), (0, 0))
    ]
    return f"fun (a b : Bool) => if a then (if b then {values[0]} else {values[1]}) else (if b then {values[2]} else {values[3]})"


def construct(key):
    if key.startswith("stream/"):
        from .streams import theorem

        return theorem(key)
    if key.startswith("synth/"):
        from .discovery import theorem

        return theorem(key)
    if key == "bool_iterate_cases":
        return (
            "(f : Bool → Bool) (x : Bool) : f (f (f x)) = f x",
            (
                "cases x <;> cases h₀ : f false <;> cases h₁ : f true <;>\n"
                "    repeat' first | rw [h₀] | rw [h₁] | rfl"
            ),
        )
    if key == "bool_iterate":
        return (
            "(f : Bool → Bool) (x : Bool) : f (f (f x)) = f x",
            "exact Bool.apply_apply_apply f x",
        )
    if key.startswith("distribute/"):
        _, left, right = key.split("/")
        g, h = gate_term(int(left)), gate_term(int(right))
        body = f"let g := {g}; let h := {h}; g a (h b c) = h (g a b) (g a c)"
        return f"(a b c : Bool) : ({body})", "cases a <;> cases b <;> cases c <;> rfl"
    if key == "resolution":
        return (
            "(p a b : Prop) (h : p ∨ a) (k : ¬p ∨ b) : a ∨ b",
            "exact h.elim (fun hp => k.elim (fun hn => False.elim (hn hp)) Or.inr) Or.inl",
        )
    if key == "double_neg":
        return "(a : Bool) : (!(!a)) = a", "cases a <;> rfl"
    family, raw = key.split("/")
    term = gate_term(int(raw))
    if family == "comm":
        return (
            f"(a b : Bool) : (let g := {term}; g a b = g b a)",
            "cases a <;> cases b <;> rfl",
        )
    if family == "assoc":
        return (
            f"(a b c : Bool) : (let g := {term}; g (g a b) c = g a (g b c))",
            "cases a <;> cases b <;> cases c <;> rfl",
        )
    raise ValueError("unknown statement")


def lean_binary():
    local = Path(".pnp/tools/lean-4.19.0-windows/bin/lean.exe").resolve()
    return str(local) if os.name == "nt" and local.is_file() else shutil.which("lean")


def proof_input(key, mathlib=False):
    if key == "graph_support":
        if mathlib:
            raise ValueError("the reviewed graph proof uses Lean core")
        return graph_support_input()
    if key.startswith("bound/"):
        raise ValueError(
            "a finite study has no automatic proof. Use graph_support for the separate leaf-neighbor theorem"
        )
    statement, tactic = construct(key)
    source = (
        f"theorem pnpChecked {statement} := by\n  {tactic}\n#print axioms pnpChecked\n"
    )
    if mathlib:
        source = "import Mathlib.Data.Bool.Basic\n" + source
    return {
        "statement": statement,
        "source": source,
        "sha256": hashlib.sha256(source.encode()).hexdigest(),
    }


def verify(key, mathlib=False):
    mathlib = mathlib or key == "bool_iterate"
    record = proof_input(key, mathlib)
    lean = lean_binary()
    if not lean:
        return dict(record, status="PROOF_CANDIDATE", diagnostic="Lean unavailable")
    with tempfile.TemporaryDirectory() as work:
        path = Path(work, "Check.lean")
        path.write_bytes(record["source"].encode())
        env = {
            k: v
            for k, v in os.environ.items()
            if k.upper() not in {"LEAN_PATH", "LEAN_SRC_PATH"}
        }
        if mathlib:
            packages = Path("lean/.lake/packages").resolve()
            modules = [
                packages / name / ".lake/build/lib/lean"
                for name in (
                    "mathlib",
                    "aesop",
                    "batteries",
                    "Qq",
                    "proofwidgets",
                    "importGraph",
                    "LeanSearchClient",
                    "plausible",
                    "Cli",
                )
            ]
            if not (modules[0] / "Mathlib/Data/Bool/Basic.olean").is_file():
                return dict(
                    record,
                    status="PROOF_CANDIDATE",
                    diagnostic="Install the pinned Mathlib Boolean cache",
                )
            env["LEAN_PATH"] = os.pathsep.join(
                str(module) for module in modules if module.is_dir()
            )
        try:
            version = subprocess.run(
                [lean, "--version"],
                capture_output=True,
                text=True,
                timeout=5,
                cwd=work,
                env=env,
                check=True,
            )
            record["toolchain"] = version.stdout.strip()
            proc = subprocess.run(
                [lean, "-DmaxHeartbeats=500000", str(path)],
                cwd=work,
                env=env,
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=30,
                check=False,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            return dict(record, status="PROOF_CANDIDATE", diagnostic=str(exc))
    log = (proc.stdout + proc.stderr).strip()
    names = (
        ["ProjectPNP.GraphDNF." + name for name in GRAPH_DECLARATIONS]
        if key == "graph_support"
        else ["pnpChecked"]
    )
    expected = "\n".join(f"'{name}' does not depend on any axioms" for name in names)
    ok = proc.returncode == 0 and log == expected
    return dict(
        record, status="FORMALLY_VERIFIED" if ok else "PROOF_CANDIDATE", diagnostic=log
    )
