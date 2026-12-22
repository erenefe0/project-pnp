# Project PNP

A local, MIT-licensed research engine for bounded experiments related to P versus NP. Project PNP generates mathematical conjectures, searches for counterexamples and builds Lean 4 proofs for specific statements. It also runs SAT, resolution and restricted circuit experiments. The search takes no position on P versus NP.

**The restricted circuit study** selected 100 inequalities from 139 small graphs, then tested them on a separate set of 1,024 graphs. The search found counterexamples for 37. Of the 63 survivors, the eighth conjecture received a separate [Lean proof](lean/GraphDNF.lean) after selection. The original finite experiment and the subsequent proof have distinct records. [Read the research log](RESEARCH_LOG.md) or [inspect all 100 outcomes](research/bounds/results.tsv). Literature-wide novelty is unknown.

## Install

Use Python 3.11 or newer and run from the repository root. Windows PowerShell commands follow.

```powershell
git clone https://github.com/erenefe0/project-pnp.git
cd project-pnp
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[test]"
.\.venv\Scripts\Activate.ps1
pnp init
pnp doctor
python -m pytest -q
```

On Linux, create the environment with `python3 -m venv .venv`, activate it with `source .venv/bin/activate`, then run `python -m pip install -e '.[test]'`. If PowerShell activation is disabled, invoke `.\.venv\Scripts\pnp.exe` directly. Installation downloads dependencies. Default research runs locally.

For formal verification install the toolchain in [lean/lean-toolchain](lean/lean-toolchain) and expose `lean` on PATH. If using elan, select `leanprover/lean4:v4.19.0` via `ELAN_TOOLCHAIN` in your shell so the compiler also works in temporary directories. A project-local Windows installation under `.pnp/tools/lean-4.19.0-windows/` is recognized automatically. Core proofs need no Mathlib cache. Without Lean, successful proof searches stay at `PROOF_CANDIDATE`.

## Discover and challenge conjectures

```shell
pnp research start --mode bounds --iterations 100 --seed 1729 --seconds 1200
python scripts/bounds_replay.py research/bounds/plan.json --check
pnp proof verify graph_support
pnp research start --mode discover --iterations 8 --seed 1729
pnp research start --mode stream --iterations 8 --seed 1729
pnp hypothesis generate --mode discover --seed 37
pnp hypothesis test synth/aabXbcOAO/abO
pnp proof verify stream/1010-01/121210-010
python scripts/discovery_demo.py --output-dir replay
```

| Mode | What the engine does |
|---|---|
| `bounds` | Default. Learns inequalities for minimum DNF size and ordered branching programs on monotone graph 2-CNFs. Screens weak or repeated predictions, then searches for violating graphs. |
| `discover` | Composes Boolean expression trees, groups terms with matching observations and proposes equations. Checks every assignment and both outputs of an arbitrary unary Boolean function, cross-checks with Z3 and generates Lean case proofs. |
| `stream` | Generates two- to four-state binary automata that agree on short words. Searches their product for a shortest disagreement or synthesizes an induction invariant for **every finite input length**. |
| `baseline` | Runs the curated SAT, circuit, resolution and gate-law experiments. |
| `mixed` | Rotates through an equation, a baseline task, an automata pair and another baseline task. |

The director remembers counterexamples, reuses subexpressions from verified conjectures and skips attempted keys. A seed reproduces proposals for the same history. Copy any key returned by `hypothesis generate` to `hypothesis test`. Each key can be scheduled once per database. You can independently rerun `proof verify` at any time.

The bounds replay command uses an in-memory history and checks the recorded order and graph data digests before repeating the measurements. It works even if the local database already contains these attempts. To freeze a new clean plan use `python scripts/bounds_replay.py my-plan.json`. A finite candidate pool can be exhausted. See [the generation rules](DEVELOPMENT.md) for the exact filters and scope.

The older discovery demo generates equations and automata from an empty temporary database. Use a fresh output directory each time. It writes results and individual Lean sources. The [previous examples](research/examples/results.json) were generated at revision `97c2dba` before stricter semantic filters. To check a historical proof independently, run `lean research/examples/Example08.lean`. A match on sampled inputs only suggests a conjecture.

## Run

```shell
pnp research start --iterations 8 --seconds 120 --memory 768
pnp research stop SESSION_UUID
pnp research resume SESSION_UUID
pnp hypothesis generate
pnp hypothesis test eliminate/2
pnp proof verify resolution
pnp proof verify double_neg
pnp proof verify bool_iterate_cases
pnp benchmark run --seed 1729
pnp literature ingest paper.txt
pnp literature search circuit
pnp literature arxiv 1706.03762
pnp report generate --output report.json
pnp report generate --output report.md
python scripts/reproduce.py --output replay.json
```

Start runs in the foreground and prints its session UUID immediately. Use a second terminal to stop it. Resume retries a pending attempt under its original UUID. A completed session retains its iteration quota. Start a new session for additional work. The explicit arXiv command retrieves public title, abstract and authors. Local ingestion accepts UTF-8 text and Markdown up to 1 MB. Ingested prose remains unverified. Exported reports may contain local documents. Review them before sharing.

## Dashboard

```shell
cd dashboard
npm ci
npm run build
cd ..
pnp dashboard
```

Open http://127.0.0.1:8765. Select a research mode under **Activity**. Open **Discovery** to inspect observations, counterexamples, transition tables, generated proofs and axiom reports. The console also displays dependencies, live agent events and benchmark comparisons, with session controls and JSON export. Benchmark memory measures peak Python-traced allocations. Native solver allocations are outside that metric. Process-tree RSS is sampled separately during research.

## Research scope

| Track | Implemented experiment | Evidence |
|---|---|---|
| A | Truncate ternary clauses or eliminate low-cost pivots before SCC/DPLL | Concrete failing reduction or Glucose differential tests, algorithm description and complexity accounting |
| B | Mine restricted representation bounds, enumerate bounded two-input NAND circuits or run bounded resolution | Witness graph, finite measurements, replayable circuit or derivation |
| C | Synthesize Boolean equations and automata equivalences, test gate laws | Replayable witnesses or a generated proof, exact Lean statement and axiom report |

When it verifies a gate property, the director can propose distributivity questions involving that gate. It favors families with fewer refuted candidates. UUIDs, canonical keys, provenance, assumptions, resource samples and evidence edges live in `.pnp/research.sqlite`. The dependency view includes discovery provenance. Lean's own axiom report appears on the proof record.

Optional local inference uses `pnp research start --mode discover --model qwen2.5:0.5b --cpu`. Install the quantized model through Ollama first. Omit `--cpu` to allow Ollama to choose the device. The model can compose both sides of a new equation using a restricted expression language. Invalid, repeated or previously refuted proposals fall back to symbolic synthesis. In the other families it can rank candidates. The model has no execution or verification authority. The separate Ollama service manages model memory and device placement. Default runs require no model or paid service.

See [the research log](RESEARCH_LOG.md), [development notes](DEVELOPMENT.md) and [roadmap](ROADMAP.md).

For an independent Mathlib check, run `python scripts/setup_mathlib.py` once and then `pnp proof verify double_neg --mathlib`. The installer checks pinned Git revisions and requests the cache for the Boolean module and its imports. For an interrupted session, `pnp research resume SESSION_UUID --seconds 120 --memory 1024` changes the next execution budget.


## Five graph bounds

Run `python scripts/check_five.py` with Lean 4.19.0 to replay five graph bounds. See the [Turkish review](research/bounds/five-tr.md) for assumptions and literature.
Run `python scripts/pack.py` for bounded witness synthesis. See [hypothesis 48](research/bounds/48-tr.md).
Run `python scripts/equality.py` to reproduce the [equality study](research/bounds/equality-tr.md).
Replay the counting identity and equality characterization with `python scripts/check_fibers.py` using Lean 4.19.0.
Replay the [100 graph conjectures](research/novelty/report-tr.md) with `python -m pnp.novelty --replay`. Use --online for a new public OpenAlex search.
Run `python -m pnp.repairs` to reproduce the [second 100 graph conjectures](research/novelty/repairs-tr.md).
Run `python -m pnp.adaptive --replay` and `python -m pnp.adaptive_audit` for the [adaptive graph experiment](research/novelty/adaptive-tr.md).
Run `python scripts/triage.py` with Lean 4.19.0 for the [50-candidate review](research/novelty/triage-tr.md).
Use `pnp clique-study --count 100` for restricted monotone CLIQUE lower bounds. See [the experiment and replay commands](research/clique/report-tr.md).
Run `pnp clique-methods --replay` to reproduce the [bounded method synthesis experiment](research/clique/methods-tr.md).
Compare methods 24 and 54 with `python scripts/paired.py` and replay the Lean search with `python scripts/search_dual.py`. [Findings and limitations](research/clique/paired-tr.md).
