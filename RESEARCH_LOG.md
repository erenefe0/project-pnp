# Research log

## 2026-12-18 · Restricted representation bounds

The previous 100 trials included 46 verified automata pairs representing 22 distinct languages. Applying the new single-equation filter to the 50 previous Boolean candidates independently excludes 40 of them. This retrospective check uses no verified history.

For the new study the symbolic generator screened 193,800 primitive forms and retained 243 after filtering. It selected 100 with distinct feature sets and distinct equality sets. Forty-six involve multiple representation measures. The [ordered plan](research/bounds/plan.json) was saved before the measured run. Training used 139 graphs, and each inequality was checked on the same 1,024 additional graphs. Seed 1729, no language model, 768 MiB sampled worker limit, 1,200 second session limit. The first and last recorded events were 72.86 seconds apart.

| Observation | Count |
|---|---:|
| Candidate–graph checks beyond training | 102,400 |
| Inequalities refuted on seven vertices | 29 |
| Additional inequalities refuted by eight- or nine-vertex examples | 8 |
| Conjectures surviving the finite test set | 63 |
| Individual violations across all candidates | 879 |

All 100 keys, statuses, violation counts and selected witnesses matched the [replay](scripts/bounds_replay.py). The [outcome table](research/bounds/results.tsv) retains the original experimental classifications. Each witness is a dot-separated list of two-digit edges with vertices numbered from zero.

- Candidate 2 proposed P ≤ L + 2. The eight-vertex wheel has D = 8, L = 3 and P = 6. Eleven graphs violated the inequality.
- Candidate 99 had one violation in the test set. On the tree with edges 01, 04, 07, 08, 12, 13, 45, 46 the expression D + 2 open is 9, while bridge + 2 is 10.
- Candidate 8 proposed D ≥ support + 1. After selection, we separately constructed a general [Lean proof](lean/GraphDNF.lean) of this lower bound. For a connected loopless symmetric graph with decidable vertex equality and a third vertex outside any given pair, k distinct vertices with a leaf neighbor force every DNF representing the graph CNF to use at least k + 1 terms, even with negative literals. Choose one leaf per support. One cover omits all chosen leaves. Each of k additional covers instead omits one support and the other chosen leaves. No term can match two such covers, since their intersection misses both ends of some edge. The theorem `dnfTermsGeSupportPlusOne` and six supporting declarations passed Lean 4.19.0 with zero axiom dependencies. Run `pnp proof verify graph_support`. The proof applies to the abstract representation, with no reliance on the corpus or implementation of its counters.

The other 62 surviving inequalities remain unproved in this study. No priority claim is made. These bounds concern restricted representations of satisfiable graph formulas and imply no P versus NP separation.

Windows passed 92 tests. A Linux Python 3.13 container passed 87 tests and skipped five requiring Lean. The dashboard production build and Ruff passed. In Chrome the candidate 99 witness showed 9 versus 10 at a 390-pixel viewport.

## 2026-12-18 · Release checks

The Windows suite passed all 60 tests on the final run. An earlier run returned `PROOF_CANDIDATE` for resolution. Its diagnostic was absent from the assertion output and the cause remains unknown. Five direct rechecks passed the zero-axiom audit. The integration test now includes diagnostics and checks that the false associativity claim produces a Lean error. The Linux Python 3.13 container passed 56 tests and skipped the four checks requiring Lean. Ruff and the TypeScript production build passed.

In Chrome, selecting stream equivalence and starting a four-iteration session produced three verified results and a disagreement on `0000`. Searching for `1001` also surfaced the earlier witness at a 390-pixel viewport. The discovery list now names the individual machines and shows the witness or reachable-pair count.

## 2026-12-17 · Discovery from observations

The [demo](scripts/discovery_demo.py) used seed 1729 and an empty database to propose six Boolean equations and six automata pairs before feeding back any counterexamples. Lean 4.19.0 checked eight generated proofs with no axiom dependencies. Four conjectures had concrete counterexamples. [Results, observations and SHA-256 digests](research/examples/results.json) accompany the individual Lean files.

| Family | Verified | Refuted | Example |
|---|---|---|---|
| Boolean expressions | 5 | 1 | [Example 04](research/examples/Example04.lean) proves that a OR ((a XOR b) AND (b OR c)) equals a OR b. The refuted equation failed at true, true, false with the identity function. |
| Binary automata | 3 | 3 | All six pairs agreed on 15 words through length three. The shortest disagreements for three pairs were `1001`, `0001` and `0110`. [Example 08](research/examples/Example08.lean) uses three reachable state pairs to prove equality for all finite words. |

A separate eight-iteration `stream` session updated its samples after each attempt. Its first pair failed on `1001` and the next seven proofs passed the audit. These runs have different histories. The comparisons establish no general success rate. The small local Qwen2.5 0.5B Q4_K_M model also produced unusable suggestions. In a three-iteration CPU run two suggestions conflicted with earlier counterexamples and one failed validation. The director used symbolic proposals in those three iterations.

These are bounded discovery experiments. No literature-wide novelty or result about P versus NP follows.

## 2026-12-17 · Integrity review

Windows passed 27 tests. Linux passed 26 and skipped the Lean integration test in the Python-only container. A fresh Windows session verified `comm/6` and refuted `assoc/2`. Regression tests also cover rejecting proof evidence for a different theorem and retaining the model selection and literature snapshot on resume.

The exhaustive, DPLL and SCC solvers consumed one-shot clause iterators during validation. All three returned a model for the contradictory stream [(1,), (-1,)]. Validation now materializes each clause before solving. The seeded replay matched all 42 previous decisions, all seven experiment records and both stored proofs. Timings and memory samples were excluded from comparison.

Lean 4.19.0 verified the case analysis in `pnp proof verify bool_iterate_cases` with zero axiom dependencies. For every Boolean endofunction f and input x, f(f(f(x))) = f(x). The proof splits on x and both outputs of f. The older Mathlib-based proof retains its original audit result. Source SHA-256 is `0b741a64f3172eb20eda8e94f5374efbba2f63a915b71f28033eca0bf4669d35`.

## 2026-11-26 · First Windows baseline

Hardware inspection reported an Intel Core i7-14650HX, 34,066,239,488 bytes of physical RAM and an RTX 5070 Laptop GPU with 8,151 MiB of VRAM. The SAT and kernel checks ran on the CPU.

The first eight-attempt session was `a8125251-1843-47d9-8afa-dbbf65f9fbe7`. Four gate laws passed Lean verification and four conjectures had counterexamples. One of the four failures concerned the specific resolution procedure at a zero-resolvent budget. Its SAT decision remained UNKNOWN.

| Experiment | Observed result |
|---|---|
| Delete the third literal of every ternary clause | The CNF with clauses (x ∨ y ∨ z), ¬x, ¬y has model (false, false, true). After truncation the reduced formula is unsatisfiable. |
| Bound-two variable elimination | All 28 generated, structured and boundary cases agreed with Glucose. The algorithm retains an exponential DPLL fallback. |
| Two-input NAND circuits for XOR | Enumeration found no XOR circuit through three gates and produced a replayable four-gate circuit. Inputs and fan-out are free. Complementation and constants have no free implementation. |
| Associativity of truth table 2 | The triple (true, false, true) produces different left and right values. |
| XOR commutativity | The case proof passed Lean and the axiom audit. |
| Double Boolean negation and propositional resolution | Lean 4.19.0 checked both individual declarations with zero axiom dependencies. The first tool invocation failed on an unsupported memory flag. Those failed candidates remain in the local database. |
| Differential benchmark | The final seeded run produced 42 measurements including Glucose. Every applicable solver matched the reference decision and every returned assignment satisfied the original CNF. |

The restricted NAND experiment and heuristic timings give no conclusion about asymptotic circuit lower bounds or P versus NP. The initial suite uses familiar mathematical facts to validate the equipment. No claim of priority or novelty has been made.

[Machine-readable observations, exact Lean source and benchmark timings](research/baseline.json) · [Reproduction script](scripts/reproduce.py)

## Cross-platform and integration checks

- Windows ran 21 tests successfully. A disposable Linux Python 3.13 container ran 20 tests successfully and completed two research iterations. Its Lean kernel test was skipped because that container contained only the Python stack.
- Mathlib v4.19.0 supplied 54 cached modules. Both baseline declarations passed again with `Mathlib.Data.Bool.Basic` imported. The library proof of the Boolean iteration identity `f (f (f x)) = f x` compiled, but its axiom report included `propext`. The strict zero-axiom audit kept this proof at `PROOF_CANDIDATE`. Reproduce with `pnp proof verify bool_iterate`.
- Ollama returned two accepted research keys using Qwen2.5 0.5B Q4_K_M. The explicit CPU run selected `distribute/1/1`; the automatic-device run selected `assoc/3`. The latter session recovered from an earlier wall-time limit. GPU layer placement was not instrumented.
- The built dashboard displayed stored attempts and agent events in Chrome. Its benchmark chart and numeric table rendered at a 390 × 844 viewport. Local API session `8c321972-3bee-4483-bb35-e86d4ff28f86` paused, resumed, completed four attempts and appeared in the report export. The API rejected a control request missing its required header.


## Five graph bounds

Lean 4.19.0 checked bound48, bound60, bound31, bound49 and bound95 without axioms. Tactic search filled one intermediate step per proof. [Scope and evidence](research/bounds/five-tr.md). Original experiment statuses remain unchanged.
Graph bound 48 follow-up. Plan 178 compiled with three Lean axioms. Status PROOF_CANDIDATE. See [analysis](research/bounds/48-tr.md).
Bound 48 follow-up. The residual graph count and equality criterion matched 853 held-out graphs. See [scope](research/bounds/equality-tr.md).
Lean 4.19.0 accepted Fibers.formula and Fibers.equality with three standard axioms. Both remain PROOF_CANDIDATE. See [prior work and scope](research/bounds/equality-tr.md).
Excess study, seed 48773. All 100 upper bounds refuted by seven first witnesses. [Details](research/novelty/report-tr.md).
Seed 481005. All 100 descendants refuted, including 42 in a follow-up stress family. See [report](research/novelty/repairs-tr.md).
Adaptive run 483001. 100 inequalities, 42 initial and 8 additional refutations. [Scope and audit](research/novelty/adaptive-tr.md).
Adaptive triage refuted six additional claims and set aside 42 elementary consequences. Two finite counting lemmas compiled without axioms. See [scope](research/novelty/triage-tr.md).
Seed 91373. All 100 proposed conditional strengthenings of the monotone CLIQUE protocol leaf bound were refuted. [Evidence](research/clique/report-tr.md).
Method study 913740. 100 distinct programs, 66 training output vectors. Winner 24 improved 37 of 200 validation bounds. [Scope and results](research/clique/methods-tr.md).
Paired comparison. Both methods reached 344/400 on new tables. Method 24 matched inverse neighborhood priority on all 600. [Evidence](research/clique/paired-tr.md).
