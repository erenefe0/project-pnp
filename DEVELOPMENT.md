# Development

## Architecture

Python implements the coordinator, trusted computation workers, eight research roles and SQLite access in one installable package. The director serializes schedulers with an OS file lock. Workers run in separate processes. SQLite WAL and atomic outcome transactions bind the conjecture, witness, proof, resource sample and completed iteration together. On interruption the pending attempt retains its key. Starting a new worker from the checkpoint repeats the bounded computation. This version has no mid-solver checkpoint.

| Role | Responsibility |
|---|---|
| Research Director | Select a key, reserve an attempt and supervise time and process-tree memory |
| Hypothesis Generator | Compose expression trees, generate automata, group matching observations and retain the provenance of each candidate |
| Algorithm Discovery | Construct bounded-elimination variants, enumerate NAND programs, record assumptions and complexity |
| Proof Construction | Generate case proofs and synthesize inductive invariants over reachable pairs of machine states |
| Adversarial Mathematics | Compare independent SAT decisions, enumerate assignments, replay witnesses and inspect scope |
| Formal Verification | Compile trusted Lean source in a fresh directory and audit the exact declaration |
| Literature | Search local records, ingest bounded documents and retrieve arXiv metadata on explicit request |
| Meta-Research | Exclude attempted keys and adjust family priority from failed paths |

These roles are Python components. An optional Ollama model can propose equations or rank other research directions. Agent discussions record machine review evidence. Agent activity is an event log. The user can add mathematical techniques without setting up a hosted service.

## How the engine constructs hypotheses

### Restricted circuit bounds

For a simple connected graph G with at least four vertices take the AND of all edge clauses (xᵤ OR xᵥ). All these formulas are satisfiable. The question is how many terms or states are necessary to **represent the entire function**. No SAT search or claim about general computation follows.

- D is the minimum number of DNF terms, including when negative literals are allowed. A term matching an inclusion-minimal vertex cover must have that exact positive support. The positive terms of all minimal covers suffice on a finite graph. L is the ceiling of log₂ D.
- At a prefix of assigned variables, group partial assignments by their residual truth functions on the unread variables. Count constant functions too. W is the minimum count over prefixes of size floor(n/2). P minimizes peak count over complete orders. B minimizes the sum over all levels including root and output states. The two optima may use different orders. These are complete layered deterministic programs with a fixed order and no early exits. Equal residual functions at one level may share a state. Unequal ones must be distinguishable by a suffix.
- `pnp/graph_data.py` computes every prefix count. A violated edge gives constant false. Otherwise the prefix zeros force their suffix neighbors, and different forced sets can be distinguished by setting a single differing suffix variable to zero. `tests/test_graph_data.py` checks every count using direct truth-table restrictions, checks the total cost by shortest paths, and checks the peak by threshold reachability. It also tries every order through six vertices.
- Training uses 139 connected representatives of orders four to six from NetworkX's graph atlas. Tests use the 853 connected representatives at order seven and 171 selected nonisomorphic examples of orders eight and nine, including trees, cycles, wheels and seeded samples. The latter two sizes are sampled. `pnp/data` contains the measurements and `test_corpus_regenerates_from_descriptions` checks regeneration.
- `pnp/bounds.py` fits the sharp offset of primitive integer linear forms in two or three features with coefficients of magnitude one to three. It discards elementary cases, offsets above four in absolute value, and forms with fewer than four equalities or twenty strict examples. Equality must span multiple orders, include a nonregular graph without a universal vertex and vary the target measure. Three-feature boundaries must contain three non-collinear points. The search keeps one form per feature set and per equality set. Selection balances representation measures and favors short and cross-model comparisons.
- Linear upper bounds on D in the other listed measures are easy to defeat. A star with k arms subdivided once has 2^k maximal independent sets. With the hub selected there is one possibility. Otherwise choose one vertex in each arm, excluding the all-outer choice. Complements give minimal covers. Reading the hub first and each arm consecutively needs only bounded width and linear total states, so all other features grow at most polynomially in k.
- The first clean run uses a frozen ordering. A session excludes already attempted keys and remembers previous sessions' strongest witnesses. Outcomes within the session never affect that session's feature rankings. Later sessions reusing the same corpus are exploratory. Neither structural novelty nor passing all examples certifies a universal bound.

### Equations and automata

Before scheduling new equations, the engine rejects inert variables and functions, constant subterms, several short rewrites and previously verified truth tables up to variable permutation. The same check applies to model proposals. Automata must vary on mixed words even when an endpoint is fixed. Matching historical sample vectors trigger an exact product comparison to avoid repeated languages. Explicit replay keys remain available for audit.

- `pnp/discovery.py` composes at most 1,500 expression fragments per batch. A postfix term contains up to 31 tokens. Variables are `a b c`, unary operators are negation `N` and application `F` of one shared arbitrary Boolean function. Binary operators are AND `A`, OR `O` and XOR `X`. A key such as `synth/aabXbcOAO/abO` denotes equality of the two expressions. Normalization accounts for exchange of sides, variable permutations and commutative operand order.
- Proposals agree on 20 sampled points plus previously failing assignments. Points enumerate `(a,b,c,f(false),f(true))` lexicographically with false first. Canonical terms must agree on the recorded sample after renaming. The director prioritizes unseen output signatures, variable dependence and differences in expression cost. Prior verified subterms can enter the pool. A proof never assumes these earlier equations.
- Ollama may supply two new postfix terms through a constrained JSON response. The parser checks their structure and the director checks earlier witnesses and duplicate keys. Model proposals have their own provenance and can fail even on the initial observations. All candidates go through the same full evaluator and Z3 cross-check. For a universal equation, the generated proof splits on the Boolean arguments and the two possible inputs to the unary function.
- `pnp/streams.py` samples up to 2,400 deterministic binary machines per batch. In `stream/1010-01/121210-010` each side encodes pairs of successors for inputs 0 and 1 followed by a dash and the accepting-state bits. State zero is initial. Breadth-first renumbering removes unreachable states. A proposed pair agrees on the empty word, all words of lengths one through three and previous distinguishing words.
- Breadth-first exploration of the product either returns a shortest distinguishing word for independent replay or finds a closed relation of at most 16 pairs. The generated Lean proof strengthens the goal to simultaneous equality at each reachable pair, proves the empty word by computation, then uses closure under each possible first bit for the inductive step. The theorem quantifies over every `List Bool`.

Seeds advance with the number of attempts in that family. A generated batch is saved in the proposals table when requested from the CLI. Earlier keys remain usable as history changes. An explicit key that was never generated is marked as user input. The director preserves each reserved key and its evidence across interruptions. A bounded proposal search may return no candidates. This says nothing about mathematical completeness.

## Integrity and security

The formal verifier uses a closed grammar and reviewed tactics for generated statements. The separately authored `graph_support` proof uses a pinned source digest and seven named axiom audits. It is linked to the corresponding research item without changing the original experiment. The stored SHA-256 identifies the exact UTF-8 source. Verification requires a successful Lean exit and the exact expected zero-axiom audit output. A failed tactic, missing toolchain, timeout or unexpected diagnostic leaves a proof candidate. User documents and model responses cannot introduce Lean commands, source files or executable code. Resolution certificates are checked independently in Python, with the inference rule also checked in Lean.

The process supervisor samples aggregate worker and child RSS every 50 ms. Limits apply to each invocation of start/resume. CPU scheduling, a user-managed Ollama daemon and total host memory are outside that limit. Sampling permits a brief overshoot. A subprocess under the user's account is not a sandbox for arbitrary code. The execution interface accepts only built-in experiments. The API binds to IPv4 loopback, validates Host and requires a same-origin custom header for controls. SQLite and the installed toolchain belong to the local trust boundary.

Generated candidates have canonical grammar keys. Duplicate suppression covers that grammar. Semantic equivalence across different reductions, arbitrary mathematical prose and novelty against the entire literature remain open research tasks.

Pending attempts store the planner decision and matching paper IDs before launching the experiment. Resume reuses that evidence. Older checkpoints with an empty evidence object retrieve the literature again. Before committing a verified result, the director checks the worker's declaration, source, SHA-256, status and axiom report against the scheduled key. This consistency check assumes trusted worker code.

## Extending

1. Define a bounded representation, parser, canonical key and generator for the new family. Register the mode, retrieval term and validation in `pnp/engine.py` and dispatch in `pnp/agents.py`. Model output must pass the same validation as explicit inputs.
2. Implement a bounded algorithm and an independent witness checker. Include assumptions, model, input encoding, domain, termination, worst-case time and space in the result.
3. Add a trusted proof template in `pnp/proofs.py` only after reviewing its exact statement. A failed experiment can never promote a statement to a verified theorem.
4. Add differential and negative tests. Run `python -m pytest -q` and `python scripts/reproduce.py`. Use the observed status and certificate when comparing results. Runtime, memory, timestamps and UUIDs vary by run.
5. Build the frontend with `npm ci && npm run build` under `dashboard/`. The FastAPI server serves those files and the evidence API from one origin.

## Proof barriers

The review function searches approach descriptions for oracle invariance, constructive/large properties and algebraic oracle extensions. A match asks for mathematical review. An empty list gives no assurance that the method escapes a barrier.

- Baker, Gill and Solovay construct different oracle worlds for the P versus NP question. [Original paper](https://doi.org/10.1137/0204037)
- Razborov and Rudich relate natural circuit lower-bound arguments to a cryptographic hardness assumption. [Original paper](https://www.cs.toronto.edu/tss/files/papers/1-s2.0-S002200009791494X-main.pdf)
- Aaronson and Wigderson extend the oracle analysis to algebraic extensions. [Original paper](https://www.scottaaronson.com/papers/alg.pdf)

## Resource choices

Small truth tables and CNFs fit comfortably on the CPU. Glucose and Z3 already execute native solver kernels. Rust acceleration needs a measured hot path before adding a second systems implementation. The GPU is available for quantized Ollama inference and dashboard telemetry. The initial proof templates need only Lean core.


## Five graph bounds

After reviewing both Lean source fragments, check their pinned hashes in `scripts/check_five.py`. Replay with `python scripts/check_five.py` and independently check `lean research/bounds/Five.lean`.
Check scripts/pack.py with tests/test_pack.py. Review lean/Pack.lean.in before updating its normalized source pin.
The atlas split is by order. Run `python -m pytest tests/test_equality.py` to check the split, boundaries and a negative Z3 control.
The fiber replay pins lean/Fibers.lean and checks three axiom reports. Reassess the statements and assumptions before changing the pin.
Run `python -m pytest tests/test_novelty.py` for witness recounts. The archived metadata is separate from online refreshes.
Run `python -m pytest tests/test_repairs.py` for parent repairs, witness counts and bound comparison tests.
Use NetworkX 3.7 for adaptive replay. The audit overrides eight archived results when loading history.
The reviewed Distance.lean pin covers both source theorems. Test the emitted proof and new witnesses with tests/test_triage.py.
Run `python -m pytest tests/test_clique_study.py` to validate the restricted protocol certificates and both experiment stages.
The method archive fixes the winner before validation. Run `python -m pytest tests/test_methods.py` for capacity, partition and replay checks.
Check the normalized Dual.lean.in hash before search. Run `python -m pytest tests/test_paired.py` for paired replay and Lean axiom checks.
