# Implementation roadmap

1. Establish finite SAT and resolution baselines, differential tests and durable evidence.
2. Bind a small approved statement catalogue to Lean declarations and audit dependencies.
3. Schedule bounded workers and expose optional local inference.
4. Generate falsifiable hypotheses from observations and reuse counterexamples.
5. Expose stored evidence and controls in a local dashboard.
6. Expand restricted lower-bound and algorithm experiments only after validating their baselines.

## Current boundary

The December review added iterator-safe CNF ingestion, checkpointed planner provenance, theorem-to-attempt checks and an axiom-free Boolean iteration proof. The discovery release added symbolic and local-model equation generation, machine equivalence conjectures, counterexample feedback, generated induction invariants and a dashboard evidence view.

The default mode now screens graph inequalities with a separate test corpus and records counterexamples. The 100-candidate study led to a separately verified DNF lower bound. The older modes now screen for redundant truth functions and automata languages. Hypotheses can be new combinations within the supported grammars. The proof builder uses reviewed tactics. The literature index supports text, Markdown and arXiv metadata. It cannot certify originality.

## Next experiments

- Compare strategies on independent fresh databases using counts of distinct conjectures, witnesses, verified proofs and resource usage.
- Challenge the surviving graph bounds on independent graph families and formalize supporting arguments. Track which proof steps were generated and which were added during review.
- Extend formal coverage of preprocessing lemmas and certificates for restricted computational models. Meta-complexity and algebraic complexity beyond these experiments remain future work.


## Five graph bounds

Open work includes deriving the Cut assumptions from full branching program semantics and formalizing the graph-to-cover lists and logarithm conversion for bounds 49 and 95.
Open work includes selection across proof methods and axiom-free certificate generation for Pack.
Formalize residual graph counting and equality in Lean. Method selection still depends on a hand-designed grammar.
The residual counting identity and equality criterion now compile. Connecting the minimum DNF representation to these counts in Lean remains open.
Expand prior-art checking beyond metadata overlap and compare theorem assumptions explicitly.
Add reviewed theorem records beyond the two published upper-bound specializations and two local consequences.
Prioritize filtering direct definitional consequences among the 50 remaining experimental inequalities.
Connect finite slot cardinalities in Distance.lean to graph sums and maxima.
Explore distinct lower-bound measures beyond the one-extra-leaf family, keeping restricted protocol conclusions separate from general complexity.
Compare method selection across more independent samples and add a formal account of the weight capacity lemma.
Connect concrete allocation traces and first partition enumeration to the abstract Dual.lean hypotheses.
