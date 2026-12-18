import { useState } from "react";
import { BoundChecks, type BoundData } from "./Bounds";

export type Attempt = {
  id: string;
  key: string;
  session: string;
  status: string;
  evidence: string;
};

type Machine = { transitions: [number, number][]; accepting: number[] };
type Evidence = {
  statement?: string;
  description?: string;
  scope?: string;
  invariant?: unknown[];
  machines?: { left: Machine; right: Machine };
  discovery?: {
    method?: string;
    model?: string;
    seed?: number;
    sample_indices?: number[];
    sample_words?: string[];
    observations?: boolean[];
    learned_indices?: number[];
    observed_terms?: string[];
    previous_terms?: string[];
    inspiration?: string[];
    operator_count_difference?: number;
  };
  local_inference?: {
    accepted?: boolean;
    model?: string;
    quantization?: string;
    reason?: string;
  };
  assignments_checked?: number;
  failing_points?: number[];
  solver_result?: string;
  counterexample?: Record<string, unknown>;
  proof?: {
    status?: string;
    toolchain?: string;
    source?: string;
    diagnostic?: string;
    sha256?: string;
  };
};

function origin(evidence: Evidence) {
  const method = evidence.discovery?.method;
  if (method === "observational synthesis") return "Symbolic synthesis";
  if (method === "local model synthesis") return "Local model";
  if (method === "stream equivalence") return "Stream equivalence";
  if (method === "graph bounds") return "Graph bounds";
  return method ?? "Unspecified source";
}

export function generatedEquations(attempts: Attempt[]) {
  return attempts
    .filter((a) => /^(synth|stream|bound)\//.test(a.key))
    .map((attempt) => {
      const evidence: Evidence = JSON.parse(attempt.evidence);
      const bound = attempt.key.startsWith("bound/")
        ? (evidence as BoundData)
        : undefined;
      return { ...attempt, evidence, bound, origin: origin(evidence) };
    });
}

type Equation = ReturnType<typeof generatedEquations>[number];

export function Summary({
  equation,
  compact = false,
}: {
  equation: Equation;
  compact?: boolean;
}) {
  const { key, evidence, origin, bound } = equation;
  if (bound) {
    return (
      <span>
        <small>
          {origin} · Restricted circuits
          {bound.tested_graphs != null &&
            ` · ${bound.tested_graphs} graph${bound.tested_graphs === 1 ? "" : "s"} beyond training`}
          {bound.violations != null &&
            ` · ${bound.violations} violation${bound.violations === 1 ? "" : "s"}`}
        </small>
        <code>{evidence.statement ?? bound.discovery?.statement ?? key}</code>
      </span>
    );
  }
  if (compact || !evidence.machines || !key.startsWith("stream/")) {
    return (
      <span>
        <small>{origin}</small>
        <code>
          {(compact && evidence.description) || evidence.statement || key}
        </code>
      </span>
    );
  }
  const [, left, right] = key.split("/");
  const word = evidence.counterexample?.word;
  return (
    <span>
      <small>
        {origin} · {evidence.machines.left.transitions.length} and{" "}
        {evidence.machines.right.transitions.length} states
        {typeof word === "string"
          ? ` · Disagree on ${displayValue(word)}`
          : evidence.invariant &&
            ` · ${evidence.invariant.length} reachable pairs`}
      </small>
      <code>
        L({left}) = L({right})?
      </code>
    </span>
  );
}

function displayValue(value: unknown) {
  return value === "" ? "ε (empty word)" : JSON.stringify(value);
}

function Transitions({ side, machine }: { side: string; machine: Machine }) {
  return (
    <table>
      <caption>{side} automaton</caption>
      <thead>
        <tr>
          <th>State</th>
          <th>On 0</th>
          <th>On 1</th>
          <th>Accepts</th>
        </tr>
      </thead>
      <tbody>
        {machine.transitions.map(([zero, one], state) => (
          <tr key={state}>
            <th scope="row">{state}</th>
            <td>{zero}</td>
            <td>{one}</td>
            <td>{machine.accepting.includes(state) ? "Yes" : "No"}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function Witness({ values }: { values: Record<string, unknown> }) {
  const { lhs, rhs, ...inputs } = values;
  return (
    <div className="witness">
      <h3>Counterexample</h3>
      <div className="witness-inputs">
        {Object.entries(inputs).map(([name, value]) => (
          <code key={name}>
            {name} = {displayValue(value)}
          </code>
        ))}
      </div>
      <strong>
        Left side {JSON.stringify(lhs)} ≠ right side {JSON.stringify(rhs)}
      </strong>
    </div>
  );
}

function EquationChecks({ equation }: { equation: Equation }) {
  const { evidence, origin } = equation;
  const { discovery, local_inference: model, counterexample } = evidence;
  return (
    <>
      <div className="evidence-grid">
        <div>
          <h3>Generation</h3>
          <dl>
            <dt>Method</dt>
            <dd>{origin}</dd>
            {discovery?.seed != null && (
              <>
                <dt>Seed</dt>
                <dd>{discovery.seed}</dd>
              </>
            )}
            {discovery?.sample_indices && (
              <>
                <dt>Sampled inputs</dt>
                <dd>{discovery.sample_indices.length}</dd>
              </>
            )}
            {discovery?.sample_words && (
              <>
                <dt>Sampled words</dt>
                <dd>{discovery.sample_words.length}</dd>
              </>
            )}
            {discovery?.learned_indices && (
              <>
                <dt>Reused failing inputs</dt>
                <dd>{discovery.learned_indices.length}</dd>
              </>
            )}
            {discovery?.operator_count_difference != null && (
              <>
                <dt>Operator count difference</dt>
                <dd>{discovery.operator_count_difference}</dd>
              </>
            )}
            {(model || discovery?.model) && (
              <>
                <dt>
                  {model?.accepted === false ? "Declined proposal" : "Model"}
                </dt>
                <dd>
                  {model?.model ?? discovery?.model} {model?.quantization}{" "}
                  {model?.reason}
                </dd>
              </>
            )}
          </dl>
        </div>
        <div>
          <h3>Independent checks</h3>
          {evidence.assignments_checked == null &&
          !evidence.invariant &&
          !counterexample &&
          !evidence.solver_result ? (
            <small>Awaiting check results</small>
          ) : (
            <dl>
              {evidence.assignments_checked != null && (
                <>
                  <dt>Assignments checked</dt>
                  <dd>{evidence.assignments_checked}</dd>
                </>
              )}
              {evidence.invariant && (
                <>
                  <dt>State pairs in invariant</dt>
                  <dd>{evidence.invariant.length}</dd>
                </>
              )}
              {counterexample && "word" in counterexample && (
                <>
                  <dt>Distinguishing word</dt>
                  <dd>{displayValue(counterexample.word)}</dd>
                </>
              )}
              {evidence.failing_points && (
                <>
                  <dt>Assignments that fail</dt>
                  <dd>{evidence.failing_points.length}</dd>
                </>
              )}
              {evidence.solver_result && (
                <>
                  <dt>Z3 on disequality</dt>
                  <dd>{evidence.solver_result.toUpperCase()}</dd>
                </>
              )}
            </dl>
          )}
        </div>
      </div>
      {counterexample && <Witness values={counterexample} />}
    </>
  );
}

function EvidencePanel({ equation }: { equation: Equation }) {
  const { evidence, id, key, session, bound } = equation;
  const { discovery, local_inference: model, proof } = evidence;
  const words = discovery?.sample_words;
  const observations = discovery?.observations;
  return (
    <div className="evidence">
      {evidence.description && <p>{evidence.description}</p>}
      {evidence.scope && <p>{evidence.scope}</p>}
      {evidence.description && evidence.statement && (
        <details>
          <summary>Exact statement</summary>
          <pre>{evidence.statement}</pre>
        </details>
      )}
      {bound ? (
        <BoundChecks data={bound} />
      ) : (
        <EquationChecks equation={equation} />
      )}
      {words && observations && words.length === observations.length && (
        <details>
          <summary>Agreement on sampled words</summary>
          {[true, false].map((value) => (
            <div key={String(value)}>
              <h3>{value ? "Both accept" : "Both reject"}</h3>
              <code>
                {words
                  .filter((_, index) => observations[index] === value)
                  .map((word) => word || "ε")
                  .join(", ") || "None"}
              </code>
            </div>
          ))}
          <p>
            ε denotes the empty word. Agreement on a sample does not establish
            equivalence.
          </p>
        </details>
      )}
      {evidence.machines && (
        <details>
          <summary>State transitions</summary>
          <div className="evidence-grid">
            <Transitions side="Left" machine={evidence.machines.left} />
            <Transitions side="Right" machine={evidence.machines.right} />
          </div>
        </details>
      )}
      {evidence.invariant && (
        <details>
          <summary>Invariant state pairs</summary>
          <pre>{JSON.stringify(evidence.invariant)}</pre>
        </details>
      )}
      {proof && (
        <>
          <h3>Lean verification</h3>
          <small>{proof.toolchain}</small>
          {proof.diagnostic && <pre>{proof.diagnostic}</pre>}
          {proof.source && (
            <details>
              <summary>Proof source and SHA-256</summary>
              <pre>{proof.source}</pre>
              <code>{proof.sha256}</code>
            </details>
          )}
        </>
      )}
      <details>
        <summary>Provenance and raw observations</summary>
        <dl>
          <dt>Key</dt>
          <dd>
            <code>{key}</code>
          </dd>
          <dt>Attempt</dt>
          <dd>
            <code>{id}</code>
          </dd>
          <dt>Session</dt>
          <dd>
            <code>{session}</code>
          </dd>
        </dl>
        <pre>
          {JSON.stringify(
            {
              discovery,
              local_inference: model,
              failing_points: evidence.failing_points,
            },
            null,
            2,
          )}
        </pre>
      </details>
    </div>
  );
}

export function Discovery({
  equations,
  initialId,
}: {
  equations: Equation[];
  initialId?: string;
}) {
  const [active, setActive] = useState<string | undefined>(initialId);
  const [query, setQuery] = useState("");
  const [method, setMethod] = useState("");
  const [status, setStatus] = useState("");
  const search = query.trim().toLowerCase();
  const filtered = equations.filter(
    (row) =>
      (!method || row.origin === method) &&
      (!status || row.status === status) &&
      [
        row.id,
        row.session,
        row.key,
        row.evidence.statement,
        row.bound?.discovery?.statement,
        row.origin,
        row.evidence.description,
        typeof row.evidence.counterexample?.word === "string"
          ? row.evidence.counterexample.word
          : undefined,
        row.evidence.discovery?.model,
        row.evidence.local_inference?.model,
      ].some((field) => field?.toLowerCase().includes(search)),
  );
  const selected = filtered.findIndex((row) => row.id === initialId);
  if (selected > 0) filtered.unshift(...filtered.splice(selected, 1));
  return (
    <section className="discovery">
      <h2>Generated hypotheses</h2>
      {equations.length === 0 ? (
        <p>
          Start a circuit bounds, equation or stream session to inspect new
          hypotheses here.
        </p>
      ) : (
        <>
          <div className="filters">
            <input
              type="search"
              aria-label="Search generated hypotheses"
              placeholder="Statement, key, word, model or ID"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
            <select
              aria-label="Generation method"
              value={method}
              onChange={(e) => setMethod(e.target.value)}
            >
              <option value="">All sources</option>
              {[...new Set(equations.map((row) => row.origin))].map((name) => (
                <option key={name}>{name}</option>
              ))}
            </select>
            <select
              aria-label="Verification status"
              value={status}
              onChange={(e) => setStatus(e.target.value)}
            >
              <option value="">All outcomes</option>
              {[...new Set(equations.map((row) => row.status))].map((name) => (
                <option key={name} value={name}>
                  {name.replaceAll("_", " ").toLowerCase()}
                </option>
              ))}
            </select>
          </div>
          <small aria-live="polite">
            Showing {filtered.length} of {equations.length} hypotheses
          </small>
          {filtered.map((equation) => (
            <article className="equation" key={equation.id}>
              <button
                className="equation-toggle"
                aria-expanded={active === equation.id}
                onClick={() =>
                  setActive(active === equation.id ? undefined : equation.id)
                }
              >
                <Summary equation={equation} />
                <mark data-state={equation.status}>{equation.status}</mark>
              </button>
              {active === equation.id && <EvidencePanel equation={equation} />}
            </article>
          ))}
        </>
      )}
    </section>
  );
}
