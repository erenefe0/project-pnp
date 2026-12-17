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

- `pnp/discovery.py` composes at most 1,500 expression fragments per batch. A postfix term contains up to 31 tokens. Variables are `a b c`, unary operators are negation `N` and application `F` of one shared arbitrary Boolean function. Binary operators are AND `A`, OR `O` and XOR `X`. A key such as `synth/aabXbcOAO/abO` denotes equality of the two expressions. Normalization accounts for exchange of sides, variable permutations and commutative operand order.
- Proposals agree on 20 sampled points plus previously failing assignments. Points enumerate `(a,b,c,f(false),f(true))` lexicographically with false first. Canonical terms must agree on the recorded sample after renaming. The director prioritizes unseen output signatures, variable dependence and differences in expression cost. Prior verified subterms can enter the pool. A proof never assumes these earlier equations.
- Ollama may supply two new postfix terms through a constrained JSON response. The parser checks their structure and the director checks earlier witnesses and duplicate keys. Model proposals have their own provenance and can fail even on the initial observations. All candidates go through the same full evaluator and Z3 cross-check. For a universal equation, the generated proof splits on the Boolean arguments and the two possible inputs to the unary function.
- `pnp/streams.py` samples up to 2,400 deterministic binary machines per batch. In `stream/1010-01/121210-010` each side encodes pairs of successors for inputs 0 and 1 followed by a dash and the accepting-state bits. State zero is initial. Breadth-first renumbering removes unreachable states. A proposed pair agrees on the empty word, all words of lengths one through three and previous distinguishing words.
- Breadth-first exploration of the product either returns a shortest distinguishing word for independent replay or finds a closed relation of at most 16 pairs. The generated Lean proof strengthens the goal to simultaneous equality at each reachable pair, proves the empty word by computation, then uses closure under each possible first bit for the inductive step. The theorem quantifies over every `List Bool`.

Seeds advance with the number of attempts in that family. A generated batch is saved in the proposals table when requested from the CLI. Earlier keys remain usable as history changes. An explicit key that was never generated is marked as user input. The director preserves each reserved key and its evidence across interruptions. A bounded proposal search may return no candidates. This says nothing about mathematical completeness.

## Integrity and security

The formal verifier constructs its entire Lean input from a closed grammar, bounded Boolean table identifiers and reviewed tactics. The stored SHA-256 identifies the exact UTF-8 source. Verification requires a successful Lean exit and the single expected zero-axiom audit line for that theorem. A failed tactic, missing toolchain, timeout or unexpected diagnostic leaves a proof candidate. User documents and model responses cannot introduce Lean commands, source files or executable code. The certificate checker is independently implemented in Python. Only the resolution inference rule has a Lean theorem here.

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
