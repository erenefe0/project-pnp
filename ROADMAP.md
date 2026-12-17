# Implementation roadmap

1. Establish finite SAT and resolution baselines, differential tests and durable evidence.
2. Bind a small approved statement catalogue to Lean declarations and audit dependencies.
3. Schedule bounded workers and expose optional local inference.
4. Generate falsifiable hypotheses from observations and reuse counterexamples.
5. Expose stored evidence and controls in a local dashboard.
6. Expand restricted lower-bound and algorithm experiments only after validating their baselines.

## Current boundary

The December review added iterator-safe CNF ingestion, checkpointed planner provenance, theorem-to-attempt checks and an axiom-free Boolean iteration proof. The discovery release added symbolic and local-model equation generation, machine equivalence conjectures, counterexample feedback, generated induction invariants and a dashboard evidence view.

The vertical slice covers all three tracks, from candidate selection to persistent evidence. Hypotheses can be new combinations within the supported grammars. The proof builder uses reviewed tactics. The literature index supports text, Markdown and arXiv metadata. It cannot certify originality.

## Next experiments

- Compare strategies on independent fresh databases using counts of distinct conjectures, witnesses, verified proofs and resource usage.
- Explore how to reduce redundant Boolean identities and simplify the generated inductive invariants.
- Extend formal coverage of preprocessing lemmas and certificates for restricted computational models. Meta-complexity and algebraic complexity beyond these experiments remain future work.
